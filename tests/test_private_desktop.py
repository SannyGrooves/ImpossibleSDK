"""Tests for tools/private_desktop.py: invisible private Windows desktop launcher,
atomic creation-time Job Object tree teardown, selection precedence, and capture parity."""
import concurrent.futures
import ctypes
import os
import platform
import subprocess
import sys
import tempfile
import time
import types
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

        # 2. Authorized IMPOSSIBLE_DISPLAY values (exact "desktop"/"vm") bypass; invalid/padded values do NOT.
        self.assertFalse(private_desktop.should_use_private_desktop({"IMPOSSIBLE_DISPLAY": "desktop"}))
        self.assertFalse(private_desktop.should_use_private_desktop({"IMPOSSIBLE_DISPLAY": "vm"}))
        for bad_disp in ("bogus", "1", " VM ", "DESKTOP", "vm "):
            self.assertTrue(
                private_desktop.should_use_private_desktop({"IMPOSSIBLE_DISPLAY": bad_disp}),
                f"unauthorized IMPOSSIBLE_DISPLAY={bad_disp!r} must NOT bypass",
            )

        # 3. Exact IMPOSSIBLE_VISIBLE_DESKTOP=="1" and CI bypass; "yes"/"true" do NOT bypass visible opt-out.
        self.assertFalse(private_desktop.should_use_private_desktop({"IMPOSSIBLE_VISIBLE_DESKTOP": "1"}))
        self.assertTrue(private_desktop.should_use_private_desktop({"IMPOSSIBLE_VISIBLE_DESKTOP": "yes"}))
        self.assertTrue(private_desktop.should_use_private_desktop({"IMPOSSIBLE_VISIBLE_DESKTOP": "true"}))
        self.assertFalse(private_desktop.should_use_private_desktop({"CI": "true"}))
        self.assertFalse(private_desktop.should_use_private_desktop({"GITHUB_ACTIONS": "true"}))

        # 4. Default local run enables private desktop; unvalidated active marker on WSL does NOT bypass.
        self.assertTrue(private_desktop.should_use_private_desktop({}))
        with mock.patch.object(private_desktop.os, "name", "posix"):
            self.assertTrue(
                private_desktop.should_use_private_desktop({"IMPOSSIBLE_PRIVATE_DESKTOP_ACTIVE": "1"}),
                "unvalidated active marker on WSL must NOT bypass Windows-side validation",
            )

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
             mock.patch.object(private_desktop, "input_desktop_name", return_value=None):
            self.assertTrue(
                private_desktop.should_use_private_desktop({"IMPOSSIBLE_PRIVATE_DESKTOP_ACTIVE": "1"}),
                "failed OpenInputDesktop validation must NOT trust active marker",
            )
        with mock.patch.object(private_desktop.os, "name", "nt"), \
             mock.patch.object(private_desktop, "current_desktop_name", return_value="im-test-123"), \
             mock.patch.object(private_desktop, "input_desktop_name", return_value="Default"):
            self.assertFalse(
                private_desktop.should_use_private_desktop({"IMPOSSIBLE_PRIVATE_DESKTOP_ACTIVE": "1"}),
                "validated non-input desktop with active marker must reuse existing private desktop",
            )

    def test_broken_streaming_consumer_retains_zero_bytes(self):
        class _BrokenSink:
            def __init__(self):
                self.writes = 0

            def write(self, _data):
                self.writes += 1
                raise BrokenPipeError()

            def flush(self):
                pass

        reads_left = [16]

        def _fake_readfile(_handle, buf, _size, got_ptr, _ov):
            if reads_left[0] <= 0:
                got_ptr._obj.value = 0
                return 0
            reads_left[0] -= 1
            ctypes.memmove(buf, b"X" * 4096, 4096)
            got_ptr._obj.value = 4096
            return 1

        fake_k32 = types.SimpleNamespace(ReadFile=_fake_readfile)
        chunks: list[bytes] = []
        sink = _BrokenSink()
        with mock.patch.object(private_desktop, "_kernel32", fake_k32, create=True):
            private_desktop._read_pipe_all(1, chunks, sink, capture_output=False)
        self.assertEqual(sink.writes, 1)
        self.assertEqual(chunks, [], "broken streaming consumer must retain zero bytes")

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

        # 1b. Dedicated child stdin round-trip and legitimate exit code 124 (not misclassified as TimeoutExpired).
        r_in = private_desktop.run(
            [self._win_py(), "-c", "import sys; data = sys.stdin.read(); sys.stdout.write('GOT:' + data); sys.exit(124)"],
            input="hello-private-stdin\n",
            capture_output=True,
            text=True,
            timeout=30,
            force_private=True,
        )
        self.assertEqual(r_in.returncode, 124, "legitimate exit 124 must not raise TimeoutExpired")
        self.assertEqual(r_in.stdout, "GOT:hello-private-stdin\n")

        # 1c. Parallel private desktop launches get distinct isolated desktop names without handle interference.
        def _launch_one(idx: int) -> str:
            r = private_desktop.run(
                [self._win_py(), "-c", "import os; print(os.environ.get('IMPOSSIBLE_PRIVATE_DESKTOP_NAME', ''))"],
                capture_output=True,
                text=True,
                timeout=30,
                force_private=True,
            )
            self.assertEqual(r.returncode, 0, f"parallel launch {idx}: {r.stderr}")
            return r.stdout.strip()

        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            names = list(pool.map(_launch_one, range(3)))
        self.assertEqual(len(set(names)), 3, f"parallel launches must get distinct desktops: {names}")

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

        # Timeout test with sleeping grandchild: must raise TimeoutExpired (even via WSL wrapper)
        # AND terminate the grandchild PID cleanly.
        t1 = time.monotonic()
        with self.assertRaises(subprocess.TimeoutExpired) as ctx:
            private_desktop.run(
                [self._win_py(), "-c",
                 "import subprocess, sys, time; "
                 "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); "
                 "print(p.pid, flush=True); time.sleep(60)"],
                capture_output=True,
                text=True,
                timeout=2,
                force_private=True,
            )
        self.assertLess(time.monotonic() - t1, 15.0, "timeout must terminate child tree promptly")
        if ctx.exception.output and ctx.exception.output.strip().isdigit():
            to_gc_pid = int(ctx.exception.output.strip())
            chk_to = subprocess.run(
                [self._win_py(), "-c",
                 f"import ctypes; h = ctypes.windll.kernel32.OpenProcess(0x1000, False, {to_gc_pid}); "
                 "ec = ctypes.c_ulong(0); "
                 "alive = bool(h) and bool(ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(ec))) and ec.value == 259; "
                 "h and ctypes.windll.kernel32.CloseHandle(h); "
                 "print('ALIVE' if alive else 'DEAD')"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=15,
            )
            self.assertEqual(chk_to.stdout.strip(), "DEAD", f"timeout grandchild PID {to_gc_pid} survived")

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
        # 1. Window-station discovery failure fails closed (no WinSta0 fallback).
        with mock.patch.object(private_desktop, "current_window_station_name", return_value=None) as m_ws:
            with self.assertRaises(OSError):
                private_desktop._run_windows_private([sys.executable, "-c", "pass"], capture_output=True)
            m_ws.assert_called()

        # 2. Each Win32 resource acquisition and ResumeThread boundary fails closed and is actually reached.
        for obj, attr, ret in (
            (private_desktop._user32, "CreateDesktopW", 0),
            (private_desktop._kernel32, "CreateJobObjectW", 0),
            (private_desktop._kernel32, "SetInformationJobObject", 0),
            (private_desktop._kernel32, "CreatePipe", 0),
            (private_desktop._kernel32, "UpdateProcThreadAttribute", 0),
            (private_desktop._kernel32, "CreateProcessW", 0),
            (private_desktop._kernel32, "ResumeThread", 0xFFFFFFFF),
        ):
            with mock.patch.object(obj, attr, return_value=ret) as m_fn:
                with self.assertRaises(OSError):
                    private_desktop._run_windows_private([sys.executable, "-c", "pass"], capture_output=True)
                self.assertGreaterEqual(m_fn.call_count, 1, f"injected failure {attr} was never reached")

        # 3. Verify atomic creation-time job membership BEFORE ResumeThread runs.
        orig_resume = private_desktop._kernel32.ResumeThread
        orig_create = private_desktop._kernel32.CreateProcessW
        captured_proc = []

        def _spy_create(*args):
            ok = orig_create(*args)
            if ok:
                pi_ptr = args[-1]
                captured_proc.append(pi_ptr._obj.hProcess)
            return ok

        saw_in_job = []

        def _spy_resume(h_thread):
            in_job = ctypes.wintypes.BOOL(0)
            ok = private_desktop._kernel32.IsProcessInJob(captured_proc[-1], None, ctypes.byref(in_job))
            saw_in_job.append(bool(ok and in_job.value))
            return orig_resume(h_thread)

        with mock.patch.object(private_desktop._kernel32, "CreateProcessW", side_effect=_spy_create), \
             mock.patch.object(private_desktop._kernel32, "ResumeThread", side_effect=_spy_resume):
            r = private_desktop._run_windows_private([sys.executable, "-c", "print('ok')"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0)
        self.assertEqual(saw_in_job, [True], "suspended child must already be inside a Job Object before ResumeThread")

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

        # 2. Real planted 1-pixel mismatch in test_dirty.c's actual presented-pixel comparator:
        # flipping 1 bit in asym_pixel(x, y) must cause the compiled comparator to fail on the private desktop.
        import bootstrap as _boot
        llvm = _boot.home(next(p for p in _boot.components() if p["name"] == "llvm-mingw"))
        cc = llvm / ("bin/x86_64-w64-mingw32-clang.exe" if os.name == "nt" else "bin/x86_64-w64-mingw32-clang")
        sdk_a = build / "libImpossibleSDK.a"
        ui_a = build / "libImpossibleUI.a"
        parts_a = build / "libImpossibleParts.a"
        win_a = build / "generated" / "libim_win.a"
        priv_h = build / "generated" / "im_private.h"
        if cc.is_file() and sdk_a.is_file() and ui_a.is_file() and parts_a.is_file() and win_a.is_file() and priv_h.is_file():
            orig_dirty = (ROOT / "tests/fixtures/test_dirty.c").read_text(encoding="utf-8")
            mut_dirty = (
                orig_dirty.replace('../../src/', '').replace('../../ui/', '').replace(
                    "if (scr[y * lw + x] != asym_pixel(x, y)) {",
                    "if (scr[y * lw + x] != (asym_pixel(x, y) ^ 1u)) {",
                    1,
                )
            )
            self.assertNotEqual(orig_dirty, mut_dirty)
            with tempfile.TemporaryDirectory(prefix="im_dirty_mut_") as td:
                mut_c = Path(td) / "test_dirty_mut.c"
                mut_exe = Path(td) / "test_dirty_mut.exe"
                mut_c.write_text(mut_dirty, encoding="utf-8")
                rc_c = subprocess.run(
                    [
                        str(cc), "-std=gnu23", "-O2", "-ffreestanding", "-fno-builtin", "-fno-stack-protector",
                        "-DWIN32_LEAN_AND_MEAN", "-D_WIN32_WINNT=0x0A00", "-DUNICODE", "-D_UNICODE",
                        "-include", str(priv_h),
                        f"-I{ROOT / 'include'}", f"-I{ROOT / 'src'}", f"-I{ROOT / 'ui'}",
                        str(mut_c), str(ui_a), str(parts_a), str(sdk_a), str(win_a),
                        "-lkernel32", "-luser32", "-lgdi32", "-ldwmapi",
                        "-nostdlib", "-Wl,--entry=impossible_start", "-Wl,--subsystem,windows",
                        "-o", str(mut_exe),
                    ],
                    capture_output=True, text=True, timeout=60,
                )
                self.assertEqual(rc_c.returncode, 0, rc_c.stderr + rc_c.stdout)
                r_mut = private_desktop.run([str(mut_exe)], capture_output=True, text=True, timeout=60, force_private=True)
                self.assertNotEqual(r_mut.returncode, 0, "planted 1-pixel mismatch must fail test-dirty comparator")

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
