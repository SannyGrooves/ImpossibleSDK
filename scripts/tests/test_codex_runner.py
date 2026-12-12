"""The Codex runner's session control in `scripts/codex-runner.sh`, against a fake tmux: exact targets, and a stop or
status that tells a dead session from a tmux it could not ask."""

import os
import pathlib
import signal
import subprocess
import tempfile
import textwrap
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "codex-runner.sh"

# Answers has-session and kill-session the way tmux does for the state in FAKE_TMUX, and logs every call.
FAKE_TMUX = textwrap.dedent('''\
    #!/bin/sh
    echo "$*" >> "$FAKE_TMUX_LOG"
    case "$FAKE_TMUX:$3" in
      alive:has-session|alive:kill-session|killfail:has-session|foreign:has-session) exit 0 ;;
      alive:display-message|killfail:display-message|foreign:display-message) echo '$7'; exit 0 ;;
      alive:show-environment|killfail:show-environment) echo "CODEX_RUNNER_WORKTREE=$CODEX_RUNNER_WORKTREE"; exit 0 ;;
      foreign:show-environment) echo "-CODEX_RUNNER_WORKTREE"; exit 1 ;;
      dead:has-session) echo "can't find session: x" >&2; exit 1 ;;
      noserver:has-session) echo "no server running on /tmp/tmux-1000/default" >&2; exit 1 ;;
      refused:has-session) echo "error connecting to /tmp/tmux-1000/default (Permission denied)" >&2; exit 1 ;;
      *) exit 1 ;;
    esac
''')


class SessionControl(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name)
        (self.dir / "bin").mkdir()
        fake = self.dir / "bin" / "tmux"
        fake.write_text(FAKE_TMUX)
        fake.chmod(0o755)
        self.log = self.dir / "calls"

    def run_runner(self, state, *args, path=None):
        env = dict(os.environ, FAKE_TMUX=state, FAKE_TMUX_LOG=str(self.log),
                   PATH=path if path is not None else f"{self.dir / 'bin'}:{os.environ['PATH']}",
                   CODEX_RUNNER_SESSION="impossible-sdk-codex", CODEX_RUNNER_WORKTREE=str(self.dir / "wt"))
        proc = subprocess.Popen(["bash", str(SCRIPT), *args], env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True, start_new_session=True)
        try:
            out, err = proc.communicate(timeout=30)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)  # the whole tree, never only bash
            proc.communicate()
            raise
        return proc.returncode, out, err

    def calls(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def test_stop_kills_the_exact_session_only(self):
        code, out, _ = self.run_runner("alive", "stop")
        self.assertEqual(code, 0)
        self.assertIn("the Codex runner stopped", out)
        self.assertEqual([c.split(" ", 2)[2] for c in self.calls()],
                         ["has-session -t =impossible-sdk-codex",
                          "display-message -p -t =impossible-sdk-codex: #{session_id}",
                          "show-environment -t $7 CODEX_RUNNER_WORKTREE", "kill-session -t $7"])

    def test_a_session_of_the_same_name_that_is_not_the_runners_is_left_alone(self):
        for action in ("stop", "status", "start", "attach"):
            with self.subTest(action=action):
                code, out, err = self.run_runner("foreign", action)
                self.assertEqual(code, 1, (out, err))
                self.assertNotIn("kill-session", self.log.read_text())
        code, out, err = self.run_runner("foreign", "stop")
        self.assertIn("is not this runner's", err)

    def test_stop_of_a_dead_session_says_so(self):
        for state in ("dead", "noserver"):
            with self.subTest(state=state):
                code, out, _ = self.run_runner(state, "stop")
                self.assertEqual((code, out.strip()), (0, "the Codex runner is not running (impossible-sdk-codex)"))

    def test_stop_fails_when_tmux_cannot_be_asked_or_refuses_the_kill(self):
        for state in ("refused", "killfail"):
            with self.subTest(state=state):
                code, out, err = self.run_runner(state, "stop")
                self.assertEqual(code, 1)
                self.assertNotIn("stopped", out)
                self.assertNotIn("not running", out)
                self.assertTrue(err.strip())

    def test_stop_and_status_fail_without_tmux(self):
        # A tmux that is not there: the shell answers 127 and the runner must not read that as a dead session.
        (self.dir / "bin" / "tmux").write_text("#!/bin/sh\necho 'tmux: command not found' >&2\nexit 127\n")
        for action in ("stop", "status"):
            with self.subTest(action=action):
                code, out, err = self.run_runner("alive", action)
                self.assertEqual(code, 1, (out, err))
                self.assertIn("could not ask tmux", err)

    def test_status_reports_alive_and_dead(self):
        for state, line in (("alive", "session: alive (impossible-sdk-codex)"),
                            ("dead", "session: dead (impossible-sdk-codex)")):
            with self.subTest(state=state):
                code, out, err = self.run_runner(state, "status")
                self.assertEqual(code, 0, err)
                self.assertIn(line, out)
        code, out, _ = self.run_runner("refused", "status")
        self.assertEqual(code, 1)
        self.assertNotIn("session:", out)


class WorktreeOwnership(unittest.TestCase):
    """start moves only the runner's own detached worktree, and never one with work in it."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name).resolve()
        (self.dir / "bin").mkdir()
        for name, body in (("tmux", "#!/bin/sh\ncase $3 in has-session) echo \"can't find session\" >&2; exit 1;; "
                                    "new-session) echo \"started $*\" >> \"$FAKE_TMUX_LOG\"; case \"$*\" in *\"-P -F #{session_id}\"*) echo '$9';; esac;; "
                                    "attach) echo \"attach $*\" >> \"$FAKE_TMUX_LOG\";; esac\nexit 0\n"),
                           ("codex", "#!/bin/sh\nexit 0\n")):
            (self.dir / "bin" / name).write_text(body)
            (self.dir / "bin" / name).chmod(0o755)
        self.log = self.dir / "calls"
        git = lambda *a, cwd=self.dir: subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True)
        self.git = git
        git("init", "-q", "--bare", "origin.git")
        git("clone", "-q", "origin.git", "SDK")
        self.repo = self.dir / "SDK"
        (self.repo / "scripts").mkdir()
        (self.repo / "docs").mkdir()
        (self.repo / "scripts/codex-runner.sh").write_text(SCRIPT.read_text())
        (self.repo / "docs/codex-runner-prompt.md").write_text("brief\n")
        git("add", "-A", cwd=self.repo)
        git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "init", cwd=self.repo)
        git("push", "-q", "origin", "HEAD:main", cwd=self.repo)

    def start(self, worktree, session="runner-test"):
        env = dict(os.environ, PATH=f"{self.dir / 'bin'}:{os.environ['PATH']}", FAKE_TMUX_LOG=str(self.log),
                   CODEX_RUNNER_SESSION=session, CODEX_RUNNER_WORKTREE=str(worktree))
        proc = subprocess.Popen(["bash", "scripts/codex-runner.sh", "start"], cwd=self.repo, env=env,
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                start_new_session=True)
        try:
            out, err = proc.communicate(timeout=60)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.communicate()
            raise
        return proc.returncode, out + err

    def started(self):
        # A launch counts only with the mark the other commands check: the worktree and the session name.
        text = self.log.read_text() if self.log.exists() else ""
        return "started" in text and "-e CODEX_RUNNER_WORKTREE=" in text and "-e CODEX_RUNNER_SESSION=" in text

    def test_a_branch_worktree_or_the_main_tree_is_refused(self):
        self.git("worktree", "add", "-q", "-b", "dev", str(self.dir / "Dev"), "origin/main", cwd=self.repo)
        for tree, said in ((self.dir / "Dev", "a worktree on a branch is another writer's"),
                           (self.repo, "not a worktree of")):
            with self.subTest(tree=tree.name):
                code, text = self.start(tree)
                self.assertNotEqual(code, 0)
                self.assertIn(said, text)
                self.assertFalse(self.started())
        head = self.git("symbolic-ref", "--short", "HEAD", cwd=self.dir / "Dev").stdout.decode().strip()
        self.assertEqual(head, "dev")

    def test_unpushed_work_is_kept(self):
        tree = self.dir / "SDK-codex"
        code, text = self.start(tree)
        self.assertTrue(self.started(), text)
        (tree / "f").write_text("x\n")
        self.git("add", "f", cwd=tree)
        self.git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "local", cwd=tree)
        local = self.git("rev-parse", "HEAD", cwd=tree).stdout
        self.log.unlink()
        code, text = self.start(tree)
        self.assertEqual(code, 0, text)
        self.assertIn("has work in it; left as it is", text)
        self.assertTrue(self.started(), "the restart must launch the runner to resume the kept work")
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=tree).stdout, local)

    def test_a_fresh_start_attaches_to_the_session_it_made(self):
        # An empty target would let tmux attach to any other session on the server.
        code, text = self.start(self.dir / "SDK-codex")
        self.assertEqual(code, 0, text)
        self.assertTrue(self.started(), text)
        self.assertIn("attach -t $9", self.log.read_text())

    def test_a_pushed_row_in_progress_is_not_moved(self):
        # Stopped between a candidate's push and its review: nothing local, but the row is on file.
        tree = self.dir / "SDK-codex"
        self.start(tree)
        (tree / "f").write_text("x\n")
        self.git("add", "f", cwd=tree)
        self.git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "candidate", cwd=tree)
        self.git("push", "-q", "origin", "HEAD:main", cwd=tree)
        candidate = self.git("rev-parse", "HEAD", cwd=tree).stdout
        gitdir = pathlib.Path(self.git("rev-parse", "--path-format=absolute", "--git-dir", cwd=tree).stdout.decode()
                              .strip())
        (gitdir / "codex-runner-row").write_text("D01 T01 §2\n")
        self.log.unlink()
        (self.repo / "g").write_text("y\n")
        self.git("add", "g", cwd=self.repo)
        self.git("-c", "user.email=t@t", "-c", "user.name=t", "pull", "-q", "--no-rebase", "origin", "main", cwd=self.repo)
        self.git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "main moves", cwd=self.repo)
        self.git("push", "-q", "origin", "HEAD:main", cwd=self.repo)
        code, text = self.start(tree)
        self.assertEqual(code, 0, text)
        self.assertIn("row in progress: D01 T01 §2", text)
        self.assertTrue(self.started(), "the restart must launch the runner to resume the row")
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=tree).stdout, candidate)

    def test_another_session_cannot_share_the_worktree(self):
        tree = self.dir / "SDK-codex"
        self.start(tree)
        self.log.unlink()
        code, text = self.start(tree, session="runner-second")
        self.assertNotEqual(code, 0)
        self.assertIn("belongs to session runner-test, not runner-second", text)
        self.assertFalse(self.started())

    def test_a_detached_worktree_the_runner_did_not_make_is_refused(self):
        other = self.dir / "Review"
        self.git("worktree", "add", "-q", "--detach", str(other), "origin/main", cwd=self.repo)
        code, text = self.start(other)
        self.assertNotEqual(code, 0)
        self.assertIn("a worktree the Codex runner did not make", text)
        self.assertFalse(self.started())

if __name__ == "__main__":
    unittest.main()
