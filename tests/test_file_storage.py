"""Per-user app-data storage, cross-process file lock, read OOM, and file fault hooks (D07 T01 §23).

Verifies:
- C23 and C++23 compile-time ABI compatibility and exact im_result enum values (0..9).
- Tier 0 import cleanliness for shipping consumers and link-time absence of test hooks in ImpossibleSDK.
- External CMake consumer building both a clean shipping binary and a --gc-sections test harness linked
  against ImpossibleFileTest that retains .imtest and is refused by check_imports.py and app_build.py.
- Native Windows single-process, multi-process RMW contention, bounded timeout, TerminateProcess crash
  release, NTFS junction/reparse-point refusal with untouched sentinels, concurrent app-data creation,
  im_read_input OOM contract preservation, and planted-fault mutations.
"""
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = Path(os.environ.get("IMPOSSIBLE_BUILD", ROOT / "build" / ("windows" if os.name == "nt" else "linux")))
sys.path.insert(0, str(ROOT / "tools"))
import app_build
import bootstrap
import check_imports

LLVM = bootstrap.home(next(p for p in bootstrap.components() if p["name"] == "llvm-mingw")) / "bin"
CMAKE = bootstrap.home(next(p for p in bootstrap.components() if p["name"] == "cmake")) / "bin"
NINJA = bootstrap.home(next(p for p in bootstrap.components() if p["name"] == "ninja"))
EXE = ".exe" if os.name == "nt" else ""
WATCHDOG_SECONDS = 90


def run_with_watchdog(cmd, timeout=WATCHDOG_SECONDS, cwd=None, env=None, input_text=None):
    """Runs `cmd` in its own process group and kills the whole tree on timeout."""
    kwargs = dict(stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=cwd, env=env)
    if input_text is not None:
        kwargs["stdin"] = subprocess.PIPE
    else:
        kwargs["stdin"] = subprocess.DEVNULL
    if os.name == "nt":
        proc = subprocess.Popen(cmd, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW, **kwargs)
    else:
        proc = subprocess.Popen(cmd, start_new_session=True, **kwargs)
    try:
        out, err = proc.communicate(input=input_text, timeout=timeout)
        return proc.returncode, out, err
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True, timeout=30, check=False)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
        out, err = proc.communicate()
        return None, out, err


def _find_fixture(name):
    for p in (BUILD / "test" / f"{name}.exe", BUILD / f"{name}.exe"):
        if p.is_file():
            return p
    return BUILD / "test" / f"{name}.exe"


class FileStorageHeaderAndShipping(unittest.TestCase):
    """Header ABI, shipping hook exclusion, external CMake consumer, and planted-fault checks."""

    def test_c23_and_cxx23_headers_and_enum_values(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            src = """
#include <impossible/file.h>
#include <impossible/file_test.h>
#ifdef __cplusplus
#define IM_SA static_assert
#else
#define IM_SA _Static_assert
#endif
IM_SA(IM_OK == 0, "IM_OK");
IM_SA(IM_EXISTS == 1, "IM_EXISTS");
IM_SA(IM_MISSING == 2, "IM_MISSING");
IM_SA(IM_TOO_LARGE == 3, "IM_TOO_LARGE");
IM_SA(IM_FAILED == 4, "IM_FAILED");
IM_SA(IM_SHARING_VIOLATION == 5, "IM_SHARING_VIOLATION");
IM_SA(IM_ACCESS_DENIED == 6, "IM_ACCESS_DENIED");
IM_SA(IM_NO_MEMORY == 7, "IM_NO_MEMORY");
IM_SA(IM_BUSY == 8, "IM_BUSY");
IM_SA(IM_INVALID == 9, "IM_INVALID");
int check_api(const char *app, char **dir, const char *p, im_file_lock **lk, size_t *rem) {
    im_result r = im_app_data_dir(app, dir);
    if (r == IM_OK) r = im_file_lock_acquire(p, 100u, lk);
    if (r == IM_OK) {
        const char *rp = im_file_lock_path(*lk);
        (void)rp;
        r = im_file_lock_write(*lk, "x", 1u, true);
        if (r == IM_OK) r = im_file_lock_clean_abandoned(*lk, rem);
        im_file_lock_release(*lk);
    }
    im_file_test_reset();
    im_file_test_fail_next(IM_FILE_FAULT_FLUSH, 0u);
    im_file_test_stats st = im_file_test_get_stats();
    return (int)r + (int)st.flush_calls;
}
"""
            cc = str(LLVM / f"x86_64-w64-mingw32-clang{EXE}")
            cxx = str(LLVM / f"x86_64-w64-mingw32-clang++{EXE}")
            c_file = tmp / "chk.c"
            cpp_file = tmp / "chk.cpp"
            c_file.write_text(src, encoding="utf-8")
            cpp_file.write_text(src, encoding="utf-8")
            for tool, std, f in ((cc, "-std=c23", c_file), (cxx, "-std=c++23", cpp_file)):
                rc, out, err = run_with_watchdog(
                    [tool, std, "-Wall", "-Wextra", "-Werror", "-fsyntax-only", "-I", str(ROOT / "include"), str(f)]
                )
                self.assertEqual(rc, 0, f"{tool} {std} failed:\n{out}\n{err}")

    def test_shipping_excludes_file_test_hooks_and_external_cmake_retains_imtest(self):
        cmake_exe = str(CMAKE / f"cmake{EXE}")
        ninja_exe = str(NINJA / f"ninja{EXE}")
        cc = str(LLVM / f"x86_64-w64-mingw32-clang{EXE}")
        with tempfile.TemporaryDirectory(prefix="ext_file_test_") as td:
            root = Path(td)
            src_dir = root / "app"
            build_dir = root / "build"
            src_dir.mkdir()
            (src_dir / "ship.c").write_text(
                '#include <impossible/file.h>\n'
                'int im_main(void) {\n'
                '    char *d = NULL;\n'
                '    im_result r = im_app_data_dir("ShipTestApp", &d);\n'
                '    im_free(d);\n'
                '    im_file_lock *lk = NULL;\n'
                '    if (im_file_lock_acquire("nonexistent_dir\\\\x.bin", 0u, &lk) == IM_OK) im_file_lock_release(lk);\n'
                '    return r == IM_OK ? 0 : 0;\n'
                '}\n',
                encoding="utf-8",
            )
            (src_dir / "harness.c").write_text(
                '#include <impossible/file.h>\n'
                '#include <impossible/file_test.h>\n'
                'int im_main(void) {\n'
                '    im_file_test_reset();\n'
                '    im_file_test_fail_next(IM_FILE_FAULT_READ_ALLOC, 0u);\n'
                '    char *d = NULL; size_t n = 0;\n'
                '    if (im_read("any_path.bin", 1024u, &d, &n) != IM_NO_MEMORY) return 1;\n'
                '    im_file_test_stats s = im_file_test_get_stats();\n'
                '    return s.read_alloc_calls >= 1u ? 0 : 2;\n'
                '}\n',
                encoding="utf-8",
            )
            (src_dir / "CMakeLists.txt").write_text(
                f'cmake_minimum_required(VERSION 4.0)\n'
                f'project(ExtFileConsumer LANGUAGES C)\n'
                f'include("{ROOT.as_posix()}/cmake/ImpossibleSDK.cmake")\n'
                f'impossible_add_program(ext-ship CONSOLE TIER 0 SOURCES ship.c)\n'
                f'add_executable(ext-harness harness.c)\n'
                f'target_compile_options(ext-harness PRIVATE -ffunction-sections -fdata-sections -nostdlib -fno-builtin)\n'
                f'target_link_options(ext-harness PRIVATE -nostdlib -Wl,--gc-sections -Wl,-u,impossible_start -Wl,-e,impossible_start -Wl,--subsystem,console)\n'
                f'target_link_libraries(ext-harness PRIVATE ImpossibleFileTest)\n',
                encoding="utf-8",
            )
            rc, out, err = run_with_watchdog([
                cmake_exe, "-S", str(src_dir), "-B", str(build_dir), "-G", "Ninja",
                f"-DCMAKE_MAKE_PROGRAM={ninja_exe}",
                f"-DCMAKE_TOOLCHAIN_FILE={ROOT / 'cmake' / 'toolchain.cmake'}",
                f"-DIMPOSSIBLE_LLVM={LLVM.parent}",
                "-DCMAKE_BUILD_TYPE=Release",
            ])
            self.assertEqual(rc, 0, f"cmake configure failed:\n{out}\n{err}")
            rc, out, err = run_with_watchdog([cmake_exe, "--build", str(build_dir), "--target", "ext-ship", "ext-harness"])
            self.assertEqual(rc, 0, f"cmake build failed:\n{out}\n{err}")

            ship_exe = build_dir / "ext-ship.exe"
            harness_exe = build_dir / "ext-harness.exe"
            self.assertTrue(ship_exe.is_file(), "ext-ship.exe built")
            self.assertTrue(harness_exe.is_file(), "ext-harness.exe built")

            # Shipping binary must NOT carry .imtest and must pass Tier 0 check_imports.
            ship_bytes = ship_exe.read_bytes()
            self.assertFalse(check_imports.is_test_build(ship_bytes), "shipping binary must not carry .imtest")

            # External test harness linked with --gc-sections MUST retain .imtest and be refused by BOTH check_imports and app_build.
            harness_bytes = harness_exe.read_bytes()
            self.assertTrue(check_imports.is_test_build(harness_bytes),
                            "external harness linked with ImpossibleFileTest + --gc-sections must retain .imtest")
            if os.name == "nt":
                rc_run, out_run, err_run = run_with_watchdog([str(harness_exe)])
                self.assertEqual(rc_run, 0, f"external harness execution failed:\n{out_run}\n{err_run}")
            rc_ci, out_ci, err_ci = run_with_watchdog([
                sys.executable, "-B", str(ROOT / "tools" / "check_imports.py"),
                str(harness_exe), "--tier", "0",
            ])
            self.assertNotEqual(rc_ci, 0, "check_imports.py must refuse ImpossibleFileTest external harness")
            self.assertIn(".imtest", out_ci + err_ci)

            # app_build.refuse_test_builds must also refuse the external harness build directory.
            with self.assertRaises(SystemExit) as ctx:
                app_build.refuse_test_builds(build_dir)
            self.assertIn(".imtest", str(ctx.exception))

            # Marker-removal mutation: removing .imtest flips check_imports.is_test_build from True to False.
            mutated = harness_bytes.replace(b".imtest\x00", b".xmtext\x00", 1)
            self.assertNotEqual(mutated, harness_bytes, "expected .imtest section header in external harness")
            self.assertFalse(check_imports.is_test_build(mutated), "removing .imtest must flip is_test_build")

            # A shipping consumer calling im_file_test_* against ImpossibleSDK must fail to link with exact symbol diagnostic.
            bad_ship = root / "bad_ship.exe"
            rc_link, out_link, err_link = run_with_watchdog([
                cc, "-std=c23", "-nostdlib", "-fno-builtin", "-Wl,-u,impossible_start", "-Wl,-e,impossible_start", "-Wl,--subsystem,console",
                "-I", str(ROOT / "include"), str(src_dir / "harness.c"),
                str(BUILD / "libImpossibleSDK.a"), str(BUILD / "generated" / "libim_win.a"),
                "-o", str(bad_ship),
            ])
            self.assertNotEqual(rc_link, 0, "shipping ImpossibleSDK must not export im_file_test_* symbols")
            self.assertIn("im_file_test_", out_link + err_link)


@unittest.skipUnless(os.name == "nt", "native Windows storage and multi-process tests require Windows")
class FileStorageWindows(unittest.TestCase):
    """Native Windows execution of single-process, multi-process, junction, and planted-fault tests."""

    def setUp(self):
        self.exe = _find_fixture("file-storage-test")
        self.assertTrue(self.exe.is_file(), f"missing built fixture {self.exe}")

    def test_self_test_and_read_input_oom(self):
        with tempfile.TemporaryDirectory(prefix="fst_self_") as td:
            rc, out, err = run_with_watchdog([str(self.exe), "self-test", td])
            self.assertEqual(rc, 0, f"self-test failed:\n{out}\n{err}")
            self.assertIn("file-storage-test: ok", out)

        rc, out, err = run_with_watchdog([str(self.exe), "read-input-oom"], input_text="hello stdin payload")
        self.assertEqual(rc, 0, f"read-input-oom failed:\n{out}\n{err}")
        self.assertIn("READ_INPUT_OOM_IM_FAILED_OK", out)

    def test_two_process_rmw_contention(self):
        with tempfile.TemporaryDirectory(prefix="fst_rmw_") as td:
            target = str(Path(td) / "counter.txt")
            flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
            procs = []
            try:
                for _ in range(2):
                    procs.append(subprocess.Popen(
                        [str(self.exe), "rmw-worker", target, "25", "10000"],
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                        text=True, creationflags=flags,
                    ))
                for idx, p in enumerate(procs, 1):
                    out, err = p.communicate(timeout=60)
                    self.assertEqual(p.returncode, 0, f"worker {idx} failed: {out}\n{err}")
            finally:
                for p in procs:
                    if p.poll() is None:
                        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True, timeout=30, check=False)
                        p.wait(timeout=10)
            self.assertEqual(Path(target).read_text(encoding="utf-8"), "50")

    def test_cross_process_bounded_wait_and_crash_release(self):
        with tempfile.TemporaryDirectory(prefix="fst_crash_") as td:
            target = str(Path(td) / "state.bin")
            ready = Path(td) / "ready.flag"
            flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
            holder = subprocess.Popen([str(self.exe), "hold-lock", target, str(ready), "0"],
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                                      text=True, creationflags=flags)
            try:
                deadline = time.monotonic() + 10.0
                while not ready.is_file() and time.monotonic() < deadline:
                    time.sleep(0.02)
                self.assertTrue(ready.is_file(), "holder did not signal ready")

                # Zero-timeout and bounded-timeout while held must return BUSY.
                rc0, out0, _ = run_with_watchdog([str(self.exe), "acquire-once", target, "0"])
                self.assertEqual(rc0, 10, f"expected BUSY (10), got {rc0}: {out0}")
                t0 = time.monotonic()
                rcb, outb, _ = run_with_watchdog([str(self.exe), "acquire-once", target, "80"])
                dt = time.monotonic() - t0
                self.assertEqual(rcb, 10, f"expected BUSY (10), got {rcb}: {outb}")
                self.assertGreaterEqual(dt, 0.05)

                # Hard-kill holder (TerminateProcess) and wait for confirmed exit.
                holder.kill()
                holder.wait(timeout=10)

                # Waiter must acquire immediately after holder death (crash-released by Windows kernel).
                rc_after, out_after, err_after = run_with_watchdog([str(self.exe), "acquire-once", target, "0"])
                self.assertEqual(rc_after, 0, f"expected OK after killed holder, got {rc_after}: {out_after}\n{err_after}")
            finally:
                if holder.poll() is None:
                    holder.kill()
                    holder.wait(timeout=5)

    def test_ntfs_junction_refusal_and_concurrent_app_data(self):
        with tempfile.TemporaryDirectory(prefix="fst_junc_") as td:
            root = Path(td)
            sentinel_dir = root / "external_sentinel"
            sentinel_dir.mkdir()
            sentinel_file = sentinel_dir / "untouched.txt"
            sentinel_file.write_text("do-not-touch", encoding="utf-8")

            # 1. Junction at <LOCALAPPDATA>\JuncApp -> IM_ACCESS_DENIED (6).
            appdata = root / "appdata"
            appdata.mkdir()
            junc_app = appdata / "JuncApp"
            rc_j, out_j, err_j = run_with_watchdog(["cmd", "/c", "mklink", "/J", str(junc_app), str(sentinel_dir)])
            self.assertEqual(rc_j, 0, f"mklink /J failed: {out_j}\n{err_j}")
            env = {**os.environ, "LOCALAPPDATA": str(appdata)}
            rc_a, out_a, _ = run_with_watchdog([str(self.exe), "app-data", "JuncApp"], env=env)
            self.assertNotEqual(rc_a, 0)
            self.assertIn("ERR 6", out_a)

            # 2. Nested junction ancestor in lock path -> IM_ACCESS_DENIED (11).
            sub_in_sentinel = sentinel_dir / "nested"
            sub_in_sentinel.mkdir()
            junc_anc = root / "junc_anc"
            rc_j2, out_j2, err_j2 = run_with_watchdog(["cmd", "/c", "mklink", "/J", str(junc_anc), str(sentinel_dir)])
            self.assertEqual(rc_j2, 0, f"mklink /J anc failed: {out_j2}\n{err_j2}")
            rc_l, out_l, _ = run_with_watchdog([str(self.exe), "acquire-once", str(junc_anc / "nested" / "save.bin"), "0"])
            self.assertEqual(rc_l, 11, f"expected ACCESS_DENIED (11) on junction ancestor, got {rc_l}: {out_l}")
            self.assertFalse((sub_in_sentinel / "save.bin.lock").exists(), "must not create .lock through junction")

            # 2b. Junction at intermediate USERPROFILE\AppData -> IM_ACCESS_DENIED (6).
            user_junc_root = root / "user_junc_root"
            user_junc_root.mkdir()
            rc_ju, out_ju, err_ju = run_with_watchdog(["cmd", "/c", "mklink", "/J", str(user_junc_root / "AppData"), str(sentinel_dir)])
            self.assertEqual(rc_ju, 0, f"mklink /J AppData failed: {out_ju}\n{err_ju}")
            env_fb = {k: v for k, v in os.environ.items() if k.upper() != "LOCALAPPDATA"}
            env_fb["USERPROFILE"] = str(user_junc_root)
            rc_au, out_au, _ = run_with_watchdog([str(self.exe), "app-data", "MidJuncApp"], env=env_fb)
            self.assertNotEqual(rc_au, 0)
            self.assertIn("ERR 6", out_au)

            # 2c. Junction at sidecar <work>\sidecar_junc.bin.lock -> IM_ACCESS_DENIED (11) immediately.
            sidecar_target = root / "sidecar_junc.bin"
            rc_js, out_js, err_js = run_with_watchdog(["cmd", "/c", "mklink", "/J", str(root / "sidecar_junc.bin.lock"), str(sentinel_dir)])
            self.assertEqual(rc_js, 0, f"mklink /J sidecar failed: {out_js}\n{err_js}")
            t0 = time.monotonic()
            rc_ls, out_ls, _ = run_with_watchdog([str(self.exe), "acquire-once", str(sidecar_target), "500"])
            self.assertEqual(rc_ls, 11, f"expected ACCESS_DENIED (11) on junction sidecar, got {rc_ls}: {out_ls}")
            self.assertLess(time.monotonic() - t0, 0.4, "permanent sidecar error must not spin for timeout_ms")

            # 2d. Directory at sidecar <work>\dir_sidecar.bin.lock -> IM_ACCESS_DENIED (11) immediately.
            (root / "dir_sidecar.bin.lock").mkdir()
            t0 = time.monotonic()
            rc_ld, out_ld, _ = run_with_watchdog([str(self.exe), "acquire-once", str(root / "dir_sidecar.bin"), "500"])
            self.assertEqual(rc_ld, 11, f"expected ACCESS_DENIED (11) on dir sidecar, got {rc_ld}: {out_ld}")
            self.assertLess(time.monotonic() - t0, 0.4, "directory sidecar error must not spin for timeout_ms")

            # 3. Concurrent app-data folder creation (4 processes) with whole-tree teardown.
            flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
            procs = []
            outs = []
            try:
                for _ in range(4):
                    procs.append(subprocess.Popen(
                        [str(self.exe), "app-data", "ConcurrentApp"],
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                        text=True, env=env, creationflags=flags,
                    ))
                for p in procs:
                    o, e = p.communicate(timeout=30)
                    self.assertEqual(p.returncode, 0, f"concurrent app-data failed: {o}\n{e}")
                    outs.append(o.strip())
            finally:
                for p in procs:
                    if p.poll() is None:
                        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True, timeout=30, check=False)
                        p.wait(timeout=10)
            self.assertEqual(len(set(outs)), 1, f"expected identical path from all 4 processes: {outs}")
            self.assertEqual(sentinel_file.read_text(encoding="utf-8"), "do-not-touch")

    def test_planted_faults_fail_verification(self):
        """Planted faults in src/file.c (OOM->IM_FAILED, bypassed write/flush/replace fault hooks) must fail self-test."""
        cc = str(LLVM / f"x86_64-w64-mingw32-clang{EXE}")
        src_orig = (ROOT / "src" / "file.c").read_text(encoding="utf-8")
        mutations = [
            ("oom_collapse", "return oom_is_no_memory ? IM_NO_MEMORY : IM_FAILED;", "return IM_FAILED;"),
            ("bypass_flush", "if (ft_take_fault(IM_FILE_FAULT_FLUSH)) {", "if (false && ft_take_fault(IM_FILE_FAULT_FLUSH)) {"),
            ("bypass_replace", "if (ft_take_fault(IM_FILE_FAULT_REPLACE)) {", "if (false && ft_take_fault(IM_FILE_FAULT_REPLACE)) {"),
            ("bypass_write", "if (ft_take_fault(IM_FILE_FAULT_WRITE)) {", "if (false && ft_take_fault(IM_FILE_FAULT_WRITE)) {"),
        ]
        with tempfile.TemporaryDirectory(prefix="fst_mut_") as td:
            tmp = Path(td)
            for name, old, new in mutations:
                self.assertIn(old, src_orig, f"mutation anchor missing: {name}")
                mut_c = tmp / f"file_{name}.c"
                mut_c.write_text(src_orig.replace(old, new, 1), encoding="utf-8")
                mut_exe = tmp / f"mut_{name}.exe"
                rc_c, out_c, err_c = run_with_watchdog([
                    cc, "-std=c23", "-O2", "-nostdlib", "-fno-builtin", "-DIM_FILE_TEST_HOOKS=1",
                    "-include", str(BUILD / "generated" / "im_private.h"),
                    "-I", str(ROOT / "include"),
                    "-Wl,-u,impossible_start", "-Wl,-e,impossible_start", "-Wl,--subsystem,console",
                    str(ROOT / "tests" / "fixtures" / "file_storage_test.c"),
                    str(mut_c), str(ROOT / "src" / "text.c"),
                    str(BUILD / "libImpossibleSDK.a"), str(BUILD / "generated" / "libim_win.a"),
                    "-lkernel32", "-o", str(mut_exe),
                ])
                self.assertEqual(rc_c, 0, f"mutation {name} failed to compile:\n{out_c}\n{err_c}")
                work = tmp / f"work_{name}"
                work.mkdir()
                rc_r, out_r, _ = run_with_watchdog([str(mut_exe), "self-test", str(work)])
                self.assertNotEqual(rc_r, 0, f"planted fault {name} unexpectedly passed self-test:\n{out_r}")


if __name__ == "__main__":
    unittest.main()
