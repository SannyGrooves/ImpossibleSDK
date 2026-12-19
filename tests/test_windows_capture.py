"""Tests for tools/windows_capture.py (D08 T01 section 14)."""
from __future__ import annotations

import json
import math
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

SDK = Path(__file__).resolve().parents[1]
TOOLS = SDK / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import private_desktop
import windows_capture


def _pid_alive_posix(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def _wait_pid_dead_posix(pid: int, timeout: float = 3.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not _pid_alive_posix(pid):
            return True
        time.sleep(0.05)
    return not _pid_alive_posix(pid)


def _win_pid_alive(win_python: list[str], pid: int) -> bool:
    code = (
        "import ctypes, sys\n"
        "k = ctypes.WinDLL('kernel32', use_last_error=True)\n"
        "h = k.OpenProcess(0x1000, False, int(sys.argv[1]))\n"
        "ec = ctypes.c_ulong(0)\n"
        "alive = bool(h and k.GetExitCodeProcess(h, ctypes.byref(ec)) and ec.value == 259)\n"
        "if h:\n"
        "    k.CloseHandle(h)\n"
        "sys.exit(0 if alive else 1)\n"
    )
    res = subprocess.run(
        [*win_python, "-c", code, str(pid)],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=15,
    )
    if res.returncode not in (0, 1):
        raise AssertionError(f"_win_pid_alive probe failed rc={res.returncode}: {res.stderr}")
    return res.returncode == 0


def _win_kill_pid(win_python: list[str], pid: int) -> None:
    code = (
        "import ctypes, sys\n"
        "k = ctypes.WinDLL('kernel32', use_last_error=True)\n"
        "h = k.OpenProcess(0x0001, False, int(sys.argv[1]))\n"
        "if h:\n"
        "    k.TerminateProcess(h, 1)\n"
        "    k.CloseHandle(h)\n"
    )
    res = subprocess.run(
        [*win_python, "-c", code, str(pid)],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=15,
    )
    if res.returncode != 0:
        raise AssertionError(f"_win_kill_pid probe failed rc={res.returncode}: {res.stderr}")


class WindowsCaptureUnitTests(unittest.TestCase):
    def test_timeout_and_path_validation(self):
        for bad in (0, -1, -0.1, float("nan"), float("inf"), float("-inf"), True, False, "5"):
            with self.assertRaises(ValueError):
                windows_capture.run_windows_capture("dummy.exe", timeout=bad)
            with self.assertRaises(ValueError):
                windows_capture.run_tree(["true"], timeout=bad)
        for bad_path in ("", "   ", "foo\x00bar"):
            with self.assertRaises(ValueError):
                windows_capture.to_windows_path(bad_path)
        with self.assertRaises(ValueError):
            windows_capture.run_tree([])

    def test_to_windows_path_passthrough_and_wsl_conversion(self):
        self.assertEqual(windows_capture.to_windows_path(r"C:\Temp\out dir"), r"C:\Temp\out dir")
        self.assertEqual(windows_capture.to_windows_path(r"\\server\share\out"), r"\\server\share\out")
        if windows_capture.is_wsl():
            with windows_capture.capture_temp_dir(prefix="im-wc-path-") as tmp:
                spaced = tmp / "sub dir with spaces"
                spaced.mkdir()
                nonexistent_leaf = spaced / "not yet created" / "frame.png"
                win_existing = windows_capture.to_windows_path(spaced)
                win_leaf = windows_capture.to_windows_path(nonexistent_leaf)
                self.assertTrue(windows_capture.is_windows_path(win_existing), win_existing)
                self.assertFalse(win_existing.startswith("\\\\wsl"), f"expected local drive path, got {win_existing}")
                self.assertTrue(win_leaf.endswith(r"\not yet created\frame.png"), win_leaf)
                self.assertTrue(win_leaf.startswith(win_existing), f"{win_leaf} vs {win_existing}")

    def test_find_windows_python_precedence_and_missing_error(self):
        # Explicit WINDOWS_PYTHON with spaces takes highest precedence.
        res = windows_capture.find_windows_python({"WINDOWS_PYTHON": "/mnt/c/Program Files/Python312/python.exe"})
        self.assertEqual(res, ["/mnt/c/Program Files/Python312/python.exe"])
        if os.name != "nt":
            with mock.patch.object(shutil, "which", side_effect=lambda name: "/mnt/c/Windows/py.exe" if name == "py.exe" else None):
                self.assertEqual(windows_capture.find_windows_python({}), ["/mnt/c/Windows/py.exe", "-3"])
            with mock.patch.object(shutil, "which", return_value=None), \
                 mock.patch.object(Path, "is_file", return_value=False):
                with self.assertRaises(FileNotFoundError):
                    windows_capture.find_windows_python({})


@unittest.skipIf(os.name == "nt", "POSIX run_tree process-group tests run on Linux/WSL")
class PosixRunTreeTests(unittest.TestCase):
    def test_normal_exit_and_timeout_kill_grandchildren_and_mutation_catches_leak(self):
        with tempfile.TemporaryDirectory(prefix="im-rt-") as td:
            pid_file = Path(td) / "grandchild.pid"
            # Child spawns a sleeping grandchild and exits 0 immediately.
            spawn_script = (
                "import subprocess, sys, time\n"
                "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
                "open(sys.argv[1], 'w').write(str(p.pid))\n"
            )
            res = windows_capture.run_tree(
                [sys.executable, "-c", spawn_script, str(pid_file)],
                timeout=10.0,
                capture_output=True,
                text=True,
            )
            self.assertEqual(res.returncode, 0)
            gc_pid = int(pid_file.read_text(encoding="utf-8").strip())
            self.assertTrue(_wait_pid_dead_posix(gc_pid), f"grandchild {gc_pid} survived normal exit")

            # Timeout must kill both child and grandchild.
            pid_file2 = Path(td) / "grandchild_to.pid"
            timeout_script = (
                "import subprocess, sys, time\n"
                "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
                "open(sys.argv[1], 'w').write(str(p.pid))\n"
                "time.sleep(60)\n"
            )
            with self.assertRaises(subprocess.TimeoutExpired):
                windows_capture.run_tree([sys.executable, "-c", timeout_script, str(pid_file2)], timeout=0.6)
            gc_pid2 = int(pid_file2.read_text(encoding="utf-8").strip())
            self.assertTrue(_wait_pid_dead_posix(gc_pid2), f"grandchild {gc_pid2} survived timeout")

            # Planted-fault mutation: disabling os.killpg lets the grandchild survive normal exit, proving the test catches leaks.
            pid_file3 = Path(td) / "grandchild_mut.pid"
            with mock.patch.object(private_desktop.os, "killpg", side_effect=lambda *a, **kw: None):
                windows_capture.run_tree([sys.executable, "-c", spawn_script, str(pid_file3)], timeout=10.0)
            gc_pid3 = int(pid_file3.read_text(encoding="utf-8").strip())
            try:
                self.assertTrue(_pid_alive_posix(gc_pid3), "planted mutation should leave grandchild alive")
            finally:
                try:
                    os.kill(gc_pid3, signal.SIGKILL)
                except ProcessLookupError:
                    pass

    def test_abrupt_parent_sigkill_kills_descendant_via_pdeathsig(self):
        with tempfile.TemporaryDirectory(prefix="im-rt-sigkill-") as td:
            child_pid_file = Path(td) / "child.pid"
            child_code = f"import os, time; open({str(child_pid_file)!r}, 'w').write(str(os.getpid())); time.sleep(60)"
            runner_code = (
                f"import sys; sys.path.insert(0, {str(TOOLS)!r}); import windows_capture\n"
                f"windows_capture.run_tree([sys.executable, '-c', {child_code!r}], timeout=30.0)\n"
            )
            parent = subprocess.Popen([sys.executable, "-c", runner_code], stdin=subprocess.DEVNULL)
            try:
                deadline = time.monotonic() + 5.0
                while time.monotonic() < deadline and (not child_pid_file.is_file() or not child_pid_file.read_text().strip()):
                    time.sleep(0.05)
                self.assertTrue(child_pid_file.is_file(), "child never wrote pid")
                child_pid = int(child_pid_file.read_text(encoding="utf-8").strip())
                self.assertTrue(_pid_alive_posix(child_pid))
                os.kill(parent.pid, signal.SIGKILL)
                parent.wait(timeout=5)
                self.assertTrue(_wait_pid_dead_posix(child_pid), f"child {child_pid} survived parent SIGKILL")
            finally:
                try:
                    os.kill(parent.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass

    def test_bounded_stderr_flood_capped_cleanly(self):
        flood_script = "import sys; chunk = b'E' * 65536\nfor _ in range(32): sys.stderr.buffer.write(chunk)\nsys.stderr.buffer.flush()\n"
        res = windows_capture.run_tree(
            [sys.executable, "-c", flood_script],
            timeout=10.0,
            capture_output=True,
            text=False,
            max_output_bytes=4096,
        )
        self.assertEqual(res.returncode, 0)
        self.assertEqual(len(res.stderr), 4096)
        self.assertEqual(res.stderr, b"E" * 4096)


@unittest.skipUnless(os.name == "nt" or windows_capture.is_wsl(), "Windows execution tests run on Windows and WSL")
class WindowsCaptureExecutionTests(unittest.TestCase):
    def test_exact_exit_codes_private_desktop_env_isolation_and_output_capture(self):
        win_py = windows_capture.find_windows_python()
        prog = win_py[0]
        prefix_args = win_py[1:]

        # 1. Exact exit codes 0, 124 (not TimeoutExpired!), 125, and 256 (no WSL 256->0 truncation!).
        for expected_rc in (0, 124, 125, 256):
            res = windows_capture.run_windows_capture(
                prog,
                [*prefix_args, "-c", f"import sys; sys.exit({expected_rc})"],
                timeout=20.0,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, expected_rc, f"expected exact exit code {expected_rc}, got {res.returncode}")

        # 2. Private desktop identity + explicit env override isolation + real output file in capture_temp_dir().
        with windows_capture.capture_temp_dir(prefix="im-wc-exec-") as out_dir:
            extra_file = out_dir / "nested" / "extra.txt"
            probe_code = (
                "import ctypes, json, os, pathlib, sys\n"
                "u = ctypes.WinDLL('user32', use_last_error=True)\n"
                "k = ctypes.WinDLL('kernel32', use_last_error=True)\n"
                "hd = u.GetThreadDesktop(k.GetCurrentThreadId())\n"
                "buf = ctypes.create_unicode_buffer(256)\n"
                "need = ctypes.c_ulong(0)\n"
                "u.GetUserObjectInformationW(hd, 2, buf, ctypes.sizeof(buf), ctypes.byref(need))\n"
                "out = pathlib.Path(sys.argv[sys.argv.index('--out') + 1])\n"
                "ext = pathlib.Path(sys.argv[sys.argv.index('--extra') + 1])\n"
                "ext.parent.mkdir(parents=True, exist_ok=True)\n"
                "ext.write_text('extra-ok', encoding='utf-8')\n"
                "(out / 'layout.json').write_text(json.dumps({\n"
                "  'desktop': buf.value,\n"
                "  'token': os.environ.get('IM_CAPTURE_TEST_TOKEN', ''),\n"
                "  'secret': os.environ.get('IM_CAPTURE_HOST_ONLY_SECRET', ''),\n"
                "}), encoding='utf-8')\n"
            )
            with mock.patch.dict(os.environ, {"IM_CAPTURE_HOST_ONLY_SECRET": "do-not-leak"}):
                env = dict(os.environ)
                env["IM_CAPTURE_TEST_TOKEN"] = "hello-capture"
                res = windows_capture.run_windows_capture(
                    prog,
                    [*prefix_args, "-c", probe_code, "--extra", extra_file],
                    out_dir=out_dir,
                    path_flags=("--extra",),
                    env=env,
                    timeout=30.0,
                    force_private=True,
                    capture_output=True,
                    text=True,
                )
            self.assertEqual(res.returncode, 0, res.stderr)
            payload = json.loads((out_dir / "layout.json").read_text(encoding="utf-8"))
            self.assertTrue(payload["desktop"].startswith("im-test-"), payload)
            self.assertEqual(payload["token"], "hello-capture")
            if windows_capture.is_wsl():
                self.assertEqual(payload["secret"], "", "unrelated host env var leaked across WSL")
            self.assertEqual(extra_file.read_text(encoding="utf-8"), "extra-ok")

    def test_windows_timeout_kills_grandchild_and_uncontained_mutation_detects_survivor(self):
        win_py = windows_capture.find_windows_python()
        prog = win_py[0]
        prefix_args = win_py[1:]
        with windows_capture.capture_temp_dir(prefix="im-wc-gc-") as out_dir:
            pid_file = out_dir / "win_gc.pid"
            spawn_code = (
                "import pathlib, subprocess, sys, time\n"
                "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], creationflags=0x08000000)\n"
                "pathlib.Path(sys.argv[1]).write_text(str(p.pid), encoding='utf-8')\n"
                "time.sleep(60)\n"
            )
            win_pid_file = windows_capture.to_windows_path(pid_file)
            with self.assertRaises(subprocess.TimeoutExpired):
                windows_capture.run_windows_capture(
                    prog,
                    [*prefix_args, "-c", spawn_code, win_pid_file],
                    timeout=1.5,
                    capture_output=True,
                    text=True,
                )
            self.assertTrue(pid_file.is_file(), "Windows child did not spawn grandchild before timeout")
            gc_pid = int(pid_file.read_text(encoding="utf-8").strip())
            deadline = time.monotonic() + 4.0
            alive = True
            while time.monotonic() < deadline:
                alive = _win_pid_alive(win_py, gc_pid)
                if not alive:
                    break
                time.sleep(0.1)
            self.assertFalse(alive, f"Windows grandchild {gc_pid} survived timeout teardown")

            # Planted-fault mutation: inside Windows without a Job Object, killing only the direct child leaves grandchild alive.
            mut_check_code = (
                "import ctypes, pathlib, subprocess, sys, time\n"
                "pid_file = pathlib.Path(sys.argv[1])\n"
                "spawn = (\n"
                "  'import pathlib, subprocess, sys, time; '\n"
                "  'p = subprocess.Popen([sys.executable, \"-c\", \"import time; time.sleep(60)\"], creationflags=0x08000000); '\n"
                "  'pathlib.Path(sys.argv[1]).write_text(str(p.pid), encoding=\"utf-8\"); '\n"
                "  'time.sleep(60)'\n"
                ")\n"
                "k = ctypes.WinDLL('kernel32', use_last_error=True)\n"
                "parent = subprocess.Popen([sys.executable, '-c', spawn, str(pid_file)], creationflags=0x08000000)\n"
                "gc_pid = 0\n"
                "try:\n"
                "  deadline = time.monotonic() + 5.0\n"
                "  while time.monotonic() < deadline and (not pid_file.is_file() or not pid_file.read_text().strip()):\n"
                "    time.sleep(0.05)\n"
                "  gc_pid = int(pid_file.read_text(encoding='utf-8').strip())\n"
                "  parent.kill()\n"
                "  parent.wait(timeout=5)\n"
                "  h = k.OpenProcess(0x1000, False, gc_pid)\n"
                "  ec = ctypes.c_ulong(0)\n"
                "  alive = bool(h and k.GetExitCodeProcess(h, ctypes.byref(ec)) and ec.value == 259)\n"
                "  if h: k.CloseHandle(h)\n"
                "  sys.exit(0 if alive else 3)\n"
                "finally:\n"
                "  if gc_pid:\n"
                "    hk = k.OpenProcess(0x0001, False, gc_pid)\n"
                "    if hk: k.TerminateProcess(hk, 1); k.CloseHandle(hk)\n"
            )
            mut_pid_file = out_dir / "win_gc_mut.pid"
            res_mut = subprocess.run(
                [*win_py, "-c", mut_check_code, windows_capture.to_windows_path(mut_pid_file)],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=20,
            )
            self.assertEqual(res_mut.returncode, 0, f"uncontained direct kill should leave grandchild alive: rc={res_mut.returncode} {res_mut.stderr}")


if __name__ == "__main__":
    unittest.main()
