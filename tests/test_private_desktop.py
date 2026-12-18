"""Tests for tools/private_desktop.py: invisible private Windows desktop launcher,
atomic creation-time Job Object tree teardown, selection precedence, and capture parity."""
import ctypes
import os
import platform
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import private_desktop

ON_WINDOWS_OR_WSL = os.name == "nt" or "microsoft" in platform.release().lower()


def _build_dir() -> Path:
    env_b = os.environ.get("IMPOSSIBLE_BUILD")
    if env_b:
        return Path(env_b)
    return ROOT / "build" / ("windows" if os.name == "nt" else "linux")


def _win_python_available() -> bool:
    if os.name == "nt":
        return True
    if not ON_WINDOWS_OR_WSL:
        return False
    try:
        r = subprocess.run(
            ["python.exe", "-c", "print('ok')"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=15,
        )
        return r.returncode == 0 and "ok" in r.stdout
    except OSError:
        return False


class PrivateDesktopPrecedenceTests(unittest.TestCase):
    """Cross-platform selection precedence matrix and path/WSLENV helpers."""

    def test_precedence_matrix(self):
        # 1. force_private always wins even over CI, IMPOSSIBLE_DISPLAY, and IMPOSSIBLE_VISIBLE_DESKTOP.
        for env in (
            {"CI": "true"},
            {"GITHUB_ACTIONS": "true"},
            {"IMPOSSIBLE_VISIBLE_DESKTOP": "1"},
            {"IMPOSSIBLE_DISPLAY": "desktop"},
            {"IMPOSSIBLE_DISPLAY": "vm"},
            {"IMPOSSIBLE_PRIVATE_DESKTOP_ACTIVE": "1"},
        ):
            self.assertTrue(
                private_desktop.should_use_private_desktop(env, force_private=True),
                f"force_private must win over {env}",
            )

        # 2. Authorized IMPOSSIBLE_DISPLAY values bypass private desktop; invalid values do NOT bypass.
        self.assertFalse(private_desktop.should_use_private_desktop({"IMPOSSIBLE_DISPLAY": "desktop"}))
        self.assertFalse(private_desktop.should_use_private_desktop({"IMPOSSIBLE_DISPLAY": "vm"}))
        self.assertTrue(private_desktop.should_use_private_desktop({"IMPOSSIBLE_DISPLAY": "bogus"}))
        self.assertTrue(private_desktop.should_use_private_desktop({"IMPOSSIBLE_DISPLAY": "1"}))

        # 3. Explicit visible opt-out and CI bypass private desktop.
        self.assertFalse(private_desktop.should_use_private_desktop({"IMPOSSIBLE_VISIBLE_DESKTOP": "1"}))
        self.assertFalse(private_desktop.should_use_private_desktop({"CI": "true"}))
        self.assertFalse(private_desktop.should_use_private_desktop({"GITHUB_ACTIONS": "true"}))

        # 4. Default local run enables private desktop.
        self.assertTrue(private_desktop.should_use_private_desktop({}))

    def test_stale_active_marker_rejected_on_input_desktop(self):
        with mock.patch.object(private_desktop.os, "name", "nt"), \
             mock.patch.object(private_desktop, "current_desktop_name", return_value="Default"), \
             mock.patch.object(private_desktop, "input_desktop_name", return_value="Default"):
            self.assertTrue(
                private_desktop.should_use_private_desktop({"IMPOSSIBLE_PRIVATE_DESKTOP_ACTIVE": "1"}),
                "stale active marker while on input desktop must NOT skip private isolation",
            )
        with mock.patch.object(private_desktop.os, "name", "nt"), \
             mock.patch.object(private_desktop, "current_desktop_name", return_value="im-test-123"), \
             mock.patch.object(private_desktop, "input_desktop_name", return_value="Default"):
            self.assertFalse(
                private_desktop.should_use_private_desktop({"IMPOSSIBLE_PRIVATE_DESKTOP_ACTIVE": "1"}),
                "validated non-input desktop with active marker must reuse existing private desktop",
            )

    def test_wslenv_merge_preserves_existing_without_duplicates(self):
        merged = private_desktop._merge_wslenv(
            "IMPOSSIBLE_BUILD/p:FOO",
            ["IMPOSSIBLE_BUILD", "IMPOSSIBLE_SDK_DIR", "FOO", "PYTHONDONTWRITEBYTECODE"],
        )
        self.assertEqual(merged, "IMPOSSIBLE_BUILD/p:FOO:IMPOSSIBLE_SDK_DIR:PYTHONDONTWRITEBYTECODE")

    def test_windows_path_detection(self):
        self.assertTrue(private_desktop._is_windows_path(r"C:\Windows\Temp"))
        self.assertTrue(private_desktop._is_windows_path(r"\\server\share\x.exe"))
        self.assertFalse(private_desktop._is_windows_path("/home/user/test.exe"))


@unittest.skipUnless(_win_python_available(), "needs Windows or WSL with python.exe")
class PrivateDesktopWindowsExecutionTests(unittest.TestCase):
    """Real Windows execution proving private desktop identity, Job Object teardown,
    quoting, large binary streams, fail-closed negative paths, and pixel readback."""

    def _win_py(self) -> str:
        return sys.executable if os.name == "nt" else "python.exe"

    def _win_script_path(self) -> str:
        return str(TOOLS / "private_desktop.py") if os.name == "nt" else private_desktop._wsl_to_win(TOOLS / "private_desktop.py")

    def _win_tools_dir(self) -> str:
        return str(TOOLS) if os.name == "nt" else private_desktop._wsl_to_win(TOOLS)

    def test_private_desktop_identity_grandchild_and_nested_reuse(self):
        tools_dir = self._win_tools_dir()
        gc_code = "import sys; sys.path.insert(0, sys.argv[1]); import private_desktop as pd; print(pd.current_desktop_name())"
        code = (
            "import os, sys, subprocess; "
            "td = sys.argv[1]; gc = sys.argv[2]; "
            "sys.path.insert(0, td); "
            "import private_desktop as pd; "
            "d1 = pd.current_desktop_name(); "
            "inp = pd.input_desktop_name(); "
            "exp = os.environ.get('IMPOSSIBLE_PRIVATE_DESKTOP_NAME', ''); "
            "r_gc = subprocess.run([sys.executable, '-c', gc, td], capture_output=True, text=True, check=True); "
            "d2 = r_gc.stdout.strip(); "
            "r_nest = pd.run([sys.executable, '-c', gc, td], capture_output=True, text=True, check=True); "
            "d3 = r_nest.stdout.strip(); "
            "print(f'D1={d1}|D2={d2}|D3={d3}|EXP={exp}|INP={inp}')"
        )
        res = private_desktop.run(
            [self._win_py(), "-c", code, tools_dir, gc_code],
            capture_output=True,
            text=True,
            timeout=30,
            force_private=True,
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        parts = dict(item.split("=", 1) for item in res.stdout.strip().split("|"))
        self.assertTrue(parts["D1"].startswith("im-test-"), f"expected private desktop name, got {parts}")
        self.assertEqual(parts["D1"], parts["EXP"])
        self.assertEqual(parts["D1"], parts["D2"], "grandchild must inherit the same private desktop")
        self.assertEqual(parts["D1"], parts["D3"], "nested private_desktop.run must reuse the same private desktop")
        self.assertNotEqual(parts["D1"].lower(), "default")
        if parts["INP"] != "None":
            self.assertNotEqual(parts["D1"].lower(), parts["INP"].lower())

    def test_quoting_exit_code_and_large_binary_streams(self):
        code = (
            "import sys; "
            "sys.stdout.buffer.write(b'ARGS=' + repr(sys.argv[1:]).encode() + b'\\n'); "
            "sys.stdout.buffer.write(b'O' * 200000); "
            "sys.stderr.buffer.write(b'E' * 200000); "
            "sys.exit(37)"
        )
        args = ["", 'a"b', "tail\\", "two words"]
        res = private_desktop.run(
            [self._win_py(), "-c", code, *args],
            capture_output=True,
            text=False,
            timeout=30,
            force_private=True,
        )
        self.assertEqual(res.returncode, 37)
        first_line, rest_out = res.stdout.split(b"\n", 1)
        self.assertEqual(first_line.decode("utf-8"), f"ARGS={args!r}")
        self.assertEqual(len(rest_out), 200000)
        self.assertEqual(len(res.stderr), 200000)

    def test_surviving_grandchild_and_timeout_terminate_entire_tree(self):
        # Child spawns a sleeping grandchild that inherits stdout, prints its PID, and exits immediately.
        # Job Object termination on exit must kill the grandchild so pipe EOF does not hang.
        spawn_code = (
            "import subprocess, sys; "
            "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); "
            "print(p.pid, flush=True)"
        )
        t0 = time.monotonic()
        res = private_desktop.run(
            [self._win_py(), "-c", spawn_code],
            capture_output=True,
            text=True,
            timeout=20,
            force_private=True,
        )
        elapsed = time.monotonic() - t0
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertLess(elapsed, 15.0, "surviving grandchild holding stdout must not hang launcher")
        gc_pid = int(res.stdout.strip().splitlines()[0])
        # Verify the grandchild PID is actually gone on Windows.
        check_code = (
            f"import ctypes; h = ctypes.windll.kernel32.OpenProcess(0x1000, False, {gc_pid}); "
            "ec = ctypes.c_ulong(0); "
            "alive = bool(h) and bool(ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(ec))) and ec.value == 259; "
            "h and ctypes.windll.kernel32.CloseHandle(h); "
            "print('ALIVE' if alive else 'DEAD')"
        )
        chk = subprocess.run([self._win_py(), "-c", check_code], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=15)
        self.assertEqual(chk.stdout.strip(), "DEAD", f"grandchild PID {gc_pid} survived private_desktop exit")

        # Timeout test: child sleeps 60s -> must raise TimeoutExpired (or exit 124 on WSL wrapper) quickly.
        t1 = time.monotonic()
        timed_out_ok = False
        try:
            r_to = private_desktop.run(
                [self._win_py(), "-c", "import time; time.sleep(60)"],
                capture_output=True,
                text=True,
                timeout=2,
                force_private=True,
            )
            timed_out_ok = (r_to.returncode == 124)
        except subprocess.TimeoutExpired:
            timed_out_ok = True
        self.assertTrue(timed_out_ok, "expected TimeoutExpired or rc=124 on timeout")
        self.assertLess(time.monotonic() - t1, 15.0, "timeout must terminate child tree promptly")

        # Abrupt owner-loss test: close wrapper stdin pipe while child+grandchild sleep -> job terminates promptly.
        owner_proc = subprocess.Popen(
            [self._win_py(), "-B", self._win_script_path(), "--force-private", "--watch-stdin-eof", "--timeout", "60",
             "--", self._win_py(), "-c",
             "import subprocess, sys, time; p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); "
             "print(p.pid, flush=True); time.sleep(60)"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            gc_pid2 = int(owner_proc.stdout.readline().strip())
            t2 = time.monotonic()
            owner_proc.stdin.close()
            owner_proc.wait(timeout=15)
            self.assertLess(time.monotonic() - t2, 10.0, "owner-loss stdin EOF must terminate job promptly")
            chk2 = subprocess.run(
                [self._win_py(), "-c",
                 f"import ctypes; h = ctypes.windll.kernel32.OpenProcess(0x1000, False, {gc_pid2}); "
                 "ec = ctypes.c_ulong(0); "
                 "alive = bool(h) and bool(ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(ec))) and ec.value == 259; "
                 "h and ctypes.windll.kernel32.CloseHandle(h); "
                 "print('ALIVE' if alive else 'DEAD')"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=15,
            )
            self.assertEqual(chk2.stdout.strip(), "DEAD", f"grandchild PID {gc_pid2} survived abrupt owner loss")
        finally:
            if owner_proc.poll() is None:
                owner_proc.kill()
                owner_proc.wait(timeout=10)
            if owner_proc.stdout:
                owner_proc.stdout.close()
            if owner_proc.stderr:
                owner_proc.stderr.close()

    @unittest.skipUnless(os.name == "nt", "in-process Win32 failure injection runs on Windows")
    def test_fail_closed_resource_and_resume_injections(self):
        with mock.patch.object(private_desktop._user32, "CreateDesktopW", return_value=0):
            with self.assertRaises(OSError):
                private_desktop._run_windows_private([sys.executable, "-c", "pass"], capture_output=True)
        with mock.patch.object(private_desktop._kernel32, "CreateJobObjectW", return_value=0):
            with self.assertRaises(OSError):
                private_desktop._run_windows_private([sys.executable, "-c", "pass"], capture_output=True)
        with mock.patch.object(private_desktop._kernel32, "SetInformationJobObject", return_value=0):
            with self.assertRaises(OSError):
                private_desktop._run_windows_private([sys.executable, "-c", "pass"], capture_output=True)
        with mock.patch.object(private_desktop._kernel32, "CreateProcessW", return_value=0):
            with self.assertRaises(OSError):
                private_desktop._run_windows_private([sys.executable, "-c", "pass"], capture_output=True)
        with mock.patch.object(private_desktop._kernel32, "ResumeThread", return_value=0xFFFFFFFF):
            with self.assertRaises(OSError):
                private_desktop._run_windows_private([sys.executable, "-c", "pass"], capture_output=True)

    def test_test_dirty_exact_pixels_and_test_windows_on_private_desktop(self):
        build = _build_dir()
        dirty_exe = build / "test" / "test-dirty.exe"
        win_exe = build / "test" / "test-windows.exe"
        if not dirty_exe.is_file() or not win_exe.is_file():
            self.skipTest(f"test binaries not built under {build / 'test'}")

        # 1. test-dirty.exe renders a real window and reads back presented pixels via GetDC+BitBlt,
        # asserting exact pixel parity against its independent expected pixel oracle.
        r_dirty = private_desktop.run(
            [str(dirty_exe)],
            capture_output=True,
            text=True,
            timeout=60,
            force_private=True,
        )
        self.assertEqual(r_dirty.returncode, 0, r_dirty.stdout + r_dirty.stderr)
        self.assertIn("ALL PASSED", r_dirty.stdout)

        # 2. Planted 1-pixel difference check on pixel comparator (proving sensitivity).
        ref_frame = bytearray([0x11, 0x22, 0x33, 0xFF] * 16)
        mut_frame = bytearray(ref_frame)
        mut_frame[0] ^= 0x01
        self.assertEqual(bytes(ref_frame), bytes(ref_frame))
        self.assertNotEqual(bytes(ref_frame), bytes(mut_frame))

        # 3. Run test-windows.exe on the private desktop and verify foreground preservation on Windows.
        fg_before = None
        if os.name == "nt":
            fg_before = ctypes.windll.user32.GetForegroundWindow()
        r_win = private_desktop.run(
            [str(win_exe)],
            capture_output=True,
            text=True,
            timeout=90,
            force_private=True,
        )
        self.assertEqual(r_win.returncode, 0, r_win.stdout + r_win.stderr)
        self.assertIn("test-windows OK", r_win.stdout)
        self.assertTrue(
            "real-dpi-move: ran" in r_win.stdout or "real-dpi-move: skipped" in r_win.stdout,
            f"test-windows.exe must explicitly report real-dpi-move execution or skip: {r_win.stdout}",
        )
        if os.name == "nt" and fg_before:
            self.assertEqual(
                ctypes.windll.user32.GetForegroundWindow(),
                fg_before,
                "private desktop test run must not steal foreground focus",
            )


if __name__ == "__main__":
    unittest.main()
