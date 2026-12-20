"""Push proof for work records and the Build that covers their code."""
import fnmatch
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class BuildScope(unittest.TestCase):
    def test_push_excludes_only_work_records(self):
        build = (ROOT / ".github/workflows/build.yml").read_text(encoding="utf-8")
        trigger = build.split("\non:\n", 1)[1].split("\npermissions:", 1)[0]
        push, pull = trigger.split("  pull_request:")
        self.assertFalse(pull.strip())
        self.assertIn("    branches: [main]", push)
        patterns = re.findall(r"^      - '([^']+)'$", push.partition("    paths-ignore:\n")[2], re.M)
        self.assertEqual(patterns, ["todo/**", "docs/reviews/**"])

        def builds(*paths):
            return any(not any(fnmatch.fnmatchcase(path, glob) for glob in patterns) for path in paths)

        records = ["todo/plan.json", "todo/07-windows/TODO-01.md", "docs/reviews/a.json", "docs/reviews/a/b.md"]
        self.assertFalse(builds(*records))
        for path in ("src/start.c", "tests/test_ui.py", ".github/workflows/build.yml", "CMakeLists.txt",
                     "docs/guide/first-window.md", "docs/reviews-old/a.md", "todo.md", "README.md"):
            self.assertTrue(builds(*records, path), path)

    def test_site_checks_work_records_before_publication(self):
        site = (ROOT / ".github/workflows/pages.yml").read_text(encoding="utf-8")
        self.assertNotIn("paths-ignore", site)
        self.assertIn("needs: [audit, work-list]", site)
        before_deploy = site.split("  deploy:", 1)[0]
        for check in ("scripts/todo-graph.py validate --all", "scripts/todo-graph.py plan --check",
                      "tools/inventory.py --check", "tools/check_roadmap.py", "tools/check_control.py --todo-refs",
                      "tests.test_windows_host.Plan", "tests.test_ui.GuideDocs.test_guide_documents_verified_limits"):
            self.assertIn(check, before_deploy)

    def test_site_rejects_missing_control_sections_without_winui(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "docs").mkdir()
            (root / "todo").mkdir()
            (root / "docs/winui-coverage.json").write_text(json.dumps({
                "controls_dev": {"sample": {"section": "D01 T01 §1"}},
                "generic_xaml_templates": {"sample": {"section": "D01 T01 §2"}},
            }), encoding="utf-8")
            result = subprocess.run([sys.executable, str(ROOT / "tools/check_control.py"), "--todo-refs",
                                     "--root", directory], text=True, capture_output=True)
            self.assertEqual(result.returncode, 1)
            for source in ("PHASE1_DEFERRED_OBLIGATIONS", "controls_dev:sample", "generic_xaml_templates:sample"):
                self.assertIn(source, result.stderr)

    def test_record_chain_uses_last_code_change_including_merge(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}

            def git(*args):
                return subprocess.check_output(["git", "-c", "user.name=T", "-c", "user.email=t@example.invalid",
                                                "-c", "core.hooksPath=", *args], cwd=root, env=env, text=True).strip()

            def commit(path):
                file = root / path
                file.parent.mkdir(exist_ok=True, parents=True)
                file.write_text(path, encoding="utf-8")
                git("add", path)
                git("commit", "-qm", path)
                return git("rev-parse", "HEAD")

            def proof():
                args = ["log", "-1", "--first-parent", "--format=%H", "HEAD", "--", ".",
                        ":(exclude)todo/**", ":(exclude)docs/reviews/**"]
                brief = (ROOT / "docs/codex-runner-prompt.md").read_text(encoding="utf-8")
                self.assertIn("git " + " ".join(args[:-2]) + " ':(exclude)todo/**' ':(exclude)docs/reviews/**'", brief)
                return git(*args)

            git("init", "-q", "-b", "main")
            first = commit("src/clock.c")
            commit("todo/plan.json")
            commit("docs/reviews/a.md")
            self.assertEqual(proof(), first)
            git("switch", "-qc", "pending")
            commit("tests/test_clock.py")
            git("switch", "-q", "main")
            commit("todo/other.md")
            git("merge", "--no-ff", "-qm", "merge", "pending")
            merged = git("rev-parse", "HEAD")
            commit("docs/reviews/b.json")
            self.assertEqual(proof(), merged)
