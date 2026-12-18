#!/usr/bin/env python3
"""Run a Windows program or test suite on a private, invisible Windows desktop.

Desktop visibility isolation keeps local test windows off the operator's screen
and prevents them from stealing keyboard focus (it is NOT a security sandbox).

Usage (CLI, from Windows or WSL):
    python3 tools/private_desktop.py [--timeout SEC] [--cwd DIR] [--force-private] -- <cmd> [args...]

Importable API:
    run(cmd, *, cwd=None, env=None, timeout=180, stdin=subprocess.DEVNULL,
        capture_output=False, text=False, check=False, startupinfo=None,
        force_private=False) -> subprocess.CompletedProcess
    should_use_private_desktop(env=None, *, force_private=False) -> bool
    current_desktop_name() -> str | None
    current_window_station_name() -> str | None
"""
from __future__ import annotations

import argparse
import ctypes
import errno
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid
from ctypes import wintypes
from pathlib import Path

SDK = Path(__file__).resolve().parents[1]
SCRIPT_PATH = Path(__file__).resolve()

# Win32 constants
_UOI_NAME = 2
_DESKTOP_READOBJECTS = 0x0001
_DESKTOP_CREATEWINDOW = 0x0002
_DESKTOP_CREATEMENU = 0x0004
_DESKTOP_HOOKCONTROL = 0x0008
_DESKTOP_JOURNALRECORD = 0x0010
_DESKTOP_JOURNALPLAYBACK = 0x0020
_DESKTOP_ENUMERATE = 0x0040
_DESKTOP_WRITEOBJECTS = 0x0080
_DESKTOP_SWITCHDESKTOP = 0x0100
_STANDARD_RIGHTS_REQUIRED = 0x000F0000
_DESKTOP_ACCESS = (
    _DESKTOP_READOBJECTS
    | _DESKTOP_CREATEWINDOW
    | _DESKTOP_CREATEMENU
    | _DESKTOP_HOOKCONTROL
    | _DESKTOP_ENUMERATE
    | _DESKTOP_WRITEOBJECTS
    | _DESKTOP_SWITCHDESKTOP
    | _STANDARD_RIGHTS_REQUIRED
)

_HANDLE_FLAG_INHERIT = 0x00000001
_STARTF_USESHOWWINDOW = 0x00000001
_STARTF_USESTDHANDLES = 0x00000100
_EXTENDED_STARTUPINFO_PRESENT = 0x00080000
_CREATE_SUSPENDED = 0x00000004
_CREATE_UNICODE_ENVIRONMENT = 0x00000400
_CREATE_NO_WINDOW = 0x08000000
_CREATE_NEW_PROCESS_GROUP = 0x00000200

_PROC_THREAD_ATTRIBUTE_HANDLE_LIST = 0x00020002
_PROC_THREAD_ATTRIBUTE_JOB_LIST = 0x0002000D
_JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9
_JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000

_WAIT_OBJECT_0 = 0x00000000
_WAIT_TIMEOUT = 0x00000102
_INFINITE = 0xFFFFFFFF
_INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
_GENERIC_READ = 0x80000000
_FILE_SHARE_READ = 0x00000001
_FILE_SHARE_WRITE = 0x00000002
_OPEN_EXISTING = 3
_FILE_ATTRIBUTE_NORMAL = 0x00000080

_TRUTHY = {"1", "true", "yes", "on"}


def _is_truthy(val: str | None) -> bool:
    return bool(val and val.strip().lower() in _TRUTHY)


def _is_windows_path(raw: str) -> bool:
    s = str(raw)
    return (len(s) >= 2 and s[1] == ":" and s[0].isalpha()) or s.startswith("\\\\")


def _wsl_to_win(path: str | Path) -> str:
    s = str(path)
    if os.name == "nt" or _is_windows_path(s):
        return s
    done = subprocess.run(
        ["wslpath", "-w", s],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    return done.stdout.strip()


def _is_windows_exe(cmd0: str | Path) -> bool:
    s = str(cmd0).strip().lower()
    return s.endswith(".exe") or s.endswith(".cmd") or s.endswith(".bat")


def _merge_wslenv(existing: str | None, keys: list[str]) -> str:
    parts = [p for p in (existing or "").split(":") if p]
    present = {p.split("/")[0] for p in parts}
    for k in keys:
        base = k.split("/")[0]
        if base not in present:
            parts.append(k)
            present.add(base)
    return ":".join(parts)


if os.name == "nt":
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _user32 = ctypes.WinDLL("user32", use_last_error=True)

    class _SECURITY_ATTRIBUTES(ctypes.Structure):
        _fields_ = [
            ("nLength", wintypes.DWORD),
            ("lpSecurityDescriptor", ctypes.c_void_p),
            ("bInheritHandle", wintypes.BOOL),
        ]

    class _STARTUPINFOW(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("lpReserved", wintypes.LPWSTR),
            ("lpDesktop", wintypes.LPWSTR),
            ("lpTitle", wintypes.LPWSTR),
            ("dwX", wintypes.DWORD),
            ("dwY", wintypes.DWORD),
            ("dwXSize", wintypes.DWORD),
            ("dwYSize", wintypes.DWORD),
            ("dwXCountChars", wintypes.DWORD),
            ("dwYCountChars", wintypes.DWORD),
            ("dwFillAttribute", wintypes.DWORD),
            ("dwFlags", wintypes.DWORD),
            ("wShowWindow", wintypes.WORD),
            ("cbReserved2", wintypes.WORD),
            ("lpReserved2", ctypes.c_void_p),
            ("hStdInput", wintypes.HANDLE),
            ("hStdOutput", wintypes.HANDLE),
            ("hStdError", wintypes.HANDLE),
        ]

    class _STARTUPINFOEXW(ctypes.Structure):
        _fields_ = [
            ("StartupInfo", _STARTUPINFOW),
            ("lpAttributeList", ctypes.c_void_p),
        ]

    class _PROCESS_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("hProcess", wintypes.HANDLE),
            ("hThread", wintypes.HANDLE),
            ("dwProcessId", wintypes.DWORD),
            ("dwThreadId", wintypes.DWORD),
        ]

    class _JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_int64),
            ("PerJobUserTimeLimit", ctypes.c_int64),
            ("LimitFlags", wintypes.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD),
        ]

    class _IO_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("ReadOperationCount", ctypes.c_uint64),
            ("WriteOperationCount", ctypes.c_uint64),
            ("OtherOperationCount", ctypes.c_uint64),
            ("ReadTransferCount", ctypes.c_uint64),
            ("WriteTransferCount", ctypes.c_uint64),
            ("OtherTransferCount", ctypes.c_uint64),
        ]

    class _JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", _JOBOBJECT_BASIC_LIMIT_INFORMATION),
            ("IoInfo", _IO_COUNTERS),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t),
        ]

    _user32.GetProcessWindowStation.argtypes = []
    _user32.GetProcessWindowStation.restype = wintypes.HANDLE
    _user32.GetThreadDesktop.argtypes = [wintypes.DWORD]
    _user32.GetThreadDesktop.restype = wintypes.HANDLE
    _user32.GetUserObjectInformationW.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
    ]
    _user32.GetUserObjectInformationW.restype = wintypes.BOOL
    _user32.CreateDesktopW.argtypes = [
        wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
    ]
    _user32.CreateDesktopW.restype = wintypes.HANDLE
    _user32.CloseDesktop.argtypes = [wintypes.HANDLE]
    _user32.CloseDesktop.restype = wintypes.BOOL
    _user32.OpenInputDesktop.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _user32.OpenInputDesktop.restype = wintypes.HANDLE

    _kernel32.GetCurrentThreadId.argtypes = []
    _kernel32.GetCurrentThreadId.restype = wintypes.DWORD
    _kernel32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    _kernel32.CreateJobObjectW.restype = wintypes.HANDLE
    _kernel32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    _kernel32.SetInformationJobObject.restype = wintypes.BOOL
    _kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    _kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
    _kernel32.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    _kernel32.TerminateJobObject.restype = wintypes.BOOL
    _kernel32.CreatePipe.argtypes = [
        ctypes.POINTER(wintypes.HANDLE), ctypes.POINTER(wintypes.HANDLE), ctypes.c_void_p, wintypes.DWORD,
    ]
    _kernel32.CreatePipe.restype = wintypes.BOOL
    _kernel32.SetHandleInformation.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD]
    _kernel32.SetHandleInformation.restype = wintypes.BOOL
    _kernel32.CreateFileW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
    ]
    _kernel32.CreateFileW.restype = wintypes.HANDLE
    _kernel32.ReadFile.argtypes = [
        wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p,
    ]
    _kernel32.ReadFile.restype = wintypes.BOOL
    _kernel32.InitializeProcThreadAttributeList.argtypes = [
        ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(ctypes.c_size_t),
    ]
    _kernel32.InitializeProcThreadAttributeList.restype = wintypes.BOOL
    _kernel32.UpdateProcThreadAttribute.argtypes = [
        ctypes.c_void_p, wintypes.DWORD, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p,
    ]
    _kernel32.UpdateProcThreadAttribute.restype = wintypes.BOOL
    _kernel32.DeleteProcThreadAttributeList.argtypes = [ctypes.c_void_p]
    _kernel32.DeleteProcThreadAttributeList.restype = None
    _kernel32.CreateProcessW.argtypes = [
        wintypes.LPCWSTR, wintypes.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, wintypes.BOOL,
        wintypes.DWORD, ctypes.c_void_p, wintypes.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(_PROCESS_INFORMATION),
    ]
    _kernel32.CreateProcessW.restype = wintypes.BOOL
    _kernel32.ResumeThread.argtypes = [wintypes.HANDLE]
    _kernel32.ResumeThread.restype = wintypes.DWORD
    _kernel32.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
    _kernel32.TerminateProcess.restype = wintypes.BOOL
    _kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    _kernel32.WaitForSingleObject.restype = wintypes.DWORD
    _kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    _kernel32.GetExitCodeProcess.restype = wintypes.BOOL
    _kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    _kernel32.CloseHandle.restype = wintypes.BOOL


def _user_object_name(handle) -> str | None:
    if os.name != "nt" or not handle:
        return None
    needed = wintypes.DWORD(0)
    _user32.GetUserObjectInformationW(handle, _UOI_NAME, None, 0, ctypes.byref(needed))
    if needed.value == 0:
        return None
    buf = ctypes.create_unicode_buffer(needed.value // 2 + 1)
    if not _user32.GetUserObjectInformationW(handle, _UOI_NAME, buf, needed.value, ctypes.byref(needed)):
        return None
    return buf.value


def current_desktop_name() -> str | None:
    """Return the calling thread's Win32 desktop name on Windows, else None."""
    if os.name != "nt":
        return None
    hdesk = _user32.GetThreadDesktop(_kernel32.GetCurrentThreadId())
    return _user_object_name(hdesk)


def current_window_station_name() -> str | None:
    """Return the calling process's Win32 window station name on Windows, else None."""
    if os.name != "nt":
        return None
    hwinsta = _user32.GetProcessWindowStation()
    return _user_object_name(hwinsta)


def input_desktop_name() -> str | None:
    """Return the current interactive input desktop's name on Windows, or None if unavailable."""
    if os.name != "nt":
        return None
    hdesk = _user32.OpenInputDesktop(0, False, _DESKTOP_READOBJECTS)
    if not hdesk:
        return None
    try:
        return _user_object_name(hdesk)
    finally:
        _user32.CloseDesktop(hdesk)


def should_use_private_desktop(env: dict[str, str] | None = None, *, force_private: bool = False) -> bool:
    """Decide whether a Windows launch should create a fresh private desktop.

    Precedence:
      1. force_private=True -> True (fails closed if CreateDesktopW fails)
      2. IMPOSSIBLE_DISPLAY strictly in ("desktop", "vm") -> False (authorized live display)
      3. IMPOSSIBLE_VISIBLE_DESKTOP=1 -> False (explicit visible opt-out)
      4. CI / GITHUB_ACTIONS truthy -> False (native CI session)
      5. IMPOSSIBLE_PRIVATE_DESKTOP_ACTIVE=1 -> on Windows, trust only when current_desktop_name()
         is validated non-empty and differs from input_desktop_name() (or != "Default" if input
         desktop cannot be queried); on WSL, trust inherited private outer runner.
      6. Default local Windows / WSL launch -> True.
    """
    if force_private:
        return True
    src = os.environ if env is None else env
    if (src.get("IMPOSSIBLE_DISPLAY") or "").strip().lower() in ("desktop", "vm"):
        return False
    if _is_truthy(src.get("IMPOSSIBLE_VISIBLE_DESKTOP")):
        return False
    if _is_truthy(src.get("CI")) or _is_truthy(src.get("GITHUB_ACTIONS")):
        return False
    if _is_truthy(src.get("IMPOSSIBLE_PRIVATE_DESKTOP_ACTIVE")):
        if os.name == "nt":
            desk = current_desktop_name()
            inp = input_desktop_name()
            if desk:
                if inp is not None:
                    if desk.lower() != inp.lower():
                        return False
                elif desk.lower() != "default":
                    return False
        else:
            return False
    return True


def _build_env_block(env: dict[str, str]) -> ctypes.Array:
    """Build a NUL-terminated UTF-16LE environment block for CreateProcessW."""
    items = sorted(env.items(), key=lambda kv: kv[0].upper())
    joined = "\0".join(f"{k}={v}" for k, v in items) + "\0\0"
    return ctypes.create_unicode_buffer(joined)


def _resolve_application_windows(exe: str) -> str:
    p = Path(exe)
    if p.is_file():
        return str(p.resolve())
    found = shutil.which(exe)
    if found:
        return str(Path(found).resolve())
    return exe


def _read_pipe_all(handle, chunks: list[bytes], live_stream=None) -> None:
    buf = ctypes.create_string_buffer(8192)
    got = wintypes.DWORD(0)
    while True:
        ok = _kernel32.ReadFile(handle, buf, 8192, ctypes.byref(got), None)
        if not ok or got.value == 0:
            break
        data = buf.raw[: got.value]
        if live_stream is not None:
            try:
                live_stream.write(data)
                live_stream.flush()
            except BrokenPipeError:
                live_stream = None
        else:
            chunks.append(data)


def _run_windows_private(
    cmd: list[str],
    *,
    cwd: str | Path | None = None,
    env: dict[str, str] | None = None,
    timeout: float | None = 180,
    capture_output: bool = False,
    text: bool = False,
    check: bool = False,
    startupinfo=None,
    watch_stdin_eof: bool = False,
) -> subprocess.CompletedProcess:
    """Execute cmd on a brand-new private Windows desktop inside a kill-on-close Job Object."""
    if os.name != "nt":
        raise RuntimeError("_run_windows_private requires Windows")
    if not cmd:
        raise ValueError("cmd must not be empty")

    winsta = current_window_station_name() or "WinSta0"
    desk_short = f"im-test-{os.getpid()}-{threading.get_ident()}-{uuid.uuid4().hex[:12]}"
    lp_desktop = f"{winsta}\\{desk_short}"

    hdesk = _user32.CreateDesktopW(desk_short, None, None, 0, _DESKTOP_ACCESS, None)
    if not hdesk:
        err = ctypes.get_last_error()
        raise OSError(err, f"CreateDesktopW({desk_short!r}) failed (winerror={err})")

    hjob = None
    h_in = None
    h_out_r = h_out_w = None
    h_err_r = h_err_w = None
    attr_buf = None
    attr_init = False
    pi = _PROCESS_INFORMATION()
    child_created = False
    child_assigned = False
    owner_lost = threading.Event()
    stop_watcher = threading.Event()

    try:
        hjob = _kernel32.CreateJobObjectW(None, None)
        if not hjob:
            err = ctypes.get_last_error()
            raise OSError(err, f"CreateJobObjectW failed (winerror={err})")
        info = _JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
        info.BasicLimitInformation.LimitFlags = _JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not _kernel32.SetInformationJobObject(
            hjob, _JOB_OBJECT_EXTENDED_LIMIT_INFORMATION, ctypes.byref(info), ctypes.sizeof(info)
        ):
            err = ctypes.get_last_error()
            raise OSError(err, f"SetInformationJobObject(KILL_ON_JOB_CLOSE) failed (winerror={err})")

        sa_inherit = _SECURITY_ATTRIBUTES()
        sa_inherit.nLength = ctypes.sizeof(_SECURITY_ATTRIBUTES)
        sa_inherit.bInheritHandle = True

        h_in = _kernel32.CreateFileW(
            "NUL", _GENERIC_READ, _FILE_SHARE_READ | _FILE_SHARE_WRITE,
            ctypes.byref(sa_inherit), _OPEN_EXISTING, _FILE_ATTRIBUTE_NORMAL, None,
        )
        if not h_in or h_in == _INVALID_HANDLE_VALUE:
            err = ctypes.get_last_error()
            h_in = None
            raise OSError(err, f"CreateFileW(NUL) failed (winerror={err})")

        r_out, w_out = wintypes.HANDLE(), wintypes.HANDLE()
        if not _kernel32.CreatePipe(ctypes.byref(r_out), ctypes.byref(w_out), ctypes.byref(sa_inherit), 0):
            err = ctypes.get_last_error()
            raise OSError(err, f"CreatePipe(stdout) failed (winerror={err})")
        h_out_r, h_out_w = r_out.value, w_out.value
        _kernel32.SetHandleInformation(h_out_r, _HANDLE_FLAG_INHERIT, 0)

        r_err, w_err = wintypes.HANDLE(), wintypes.HANDLE()
        if not _kernel32.CreatePipe(ctypes.byref(r_err), ctypes.byref(w_err), ctypes.byref(sa_inherit), 0):
            err = ctypes.get_last_error()
            raise OSError(err, f"CreatePipe(stderr) failed (winerror={err})")
        h_err_r, h_err_w = r_err.value, w_err.value
        _kernel32.SetHandleInformation(h_err_r, _HANDLE_FLAG_INHERIT, 0)

        # Restrict handle inheritance strictly to the three std handles AND assign the child to
        # hjob atomically at CreateProcessW creation time (PROC_THREAD_ATTRIBUTE_JOB_LIST) so
        # abrupt launcher death between CreateProcessW and ResumeThread cannot orphan the child.
        handle_list = (wintypes.HANDLE * 3)(h_in, h_out_w, h_err_w)
        job_list = (wintypes.HANDLE * 1)(hjob)
        attr_size = ctypes.c_size_t(0)
        _kernel32.InitializeProcThreadAttributeList(None, 2, 0, ctypes.byref(attr_size))
        attr_buf = ctypes.create_string_buffer(attr_size.value)
        if not _kernel32.InitializeProcThreadAttributeList(attr_buf, 2, 0, ctypes.byref(attr_size)):
            err = ctypes.get_last_error()
            raise OSError(err, f"InitializeProcThreadAttributeList failed (winerror={err})")
        attr_init = True
        if not _kernel32.UpdateProcThreadAttribute(
            attr_buf, 0, _PROC_THREAD_ATTRIBUTE_HANDLE_LIST,
            ctypes.byref(handle_list), ctypes.sizeof(handle_list), None, None,
        ):
            err = ctypes.get_last_error()
            raise OSError(err, f"UpdateProcThreadAttribute(HANDLE_LIST) failed (winerror={err})")
        if not _kernel32.UpdateProcThreadAttribute(
            attr_buf, 0, _PROC_THREAD_ATTRIBUTE_JOB_LIST,
            ctypes.byref(job_list), ctypes.sizeof(job_list), None, None,
        ):
            err = ctypes.get_last_error()
            raise OSError(err, f"UpdateProcThreadAttribute(JOB_LIST) failed (winerror={err})")

        siex = _STARTUPINFOEXW()
        siex.StartupInfo.cb = ctypes.sizeof(_STARTUPINFOEXW)
        siex.StartupInfo.lpDesktop = lp_desktop
        siex.StartupInfo.dwFlags = _STARTF_USESTDHANDLES
        siex.StartupInfo.hStdInput = h_in
        siex.StartupInfo.hStdOutput = h_out_w
        siex.StartupInfo.hStdError = h_err_w
        if startupinfo is not None:
            if getattr(startupinfo, "dwFlags", 0) & _STARTF_USESHOWWINDOW:
                siex.StartupInfo.dwFlags |= _STARTF_USESHOWWINDOW
                siex.StartupInfo.wShowWindow = int(getattr(startupinfo, "wShowWindow", 0))
        siex.lpAttributeList = ctypes.cast(attr_buf, ctypes.c_void_p)

        child_env = dict(os.environ if env is None else env)
        child_env["IMPOSSIBLE_PRIVATE_DESKTOP_ACTIVE"] = "1"
        child_env["IMPOSSIBLE_PRIVATE_DESKTOP_NAME"] = desk_short
        env_block = _build_env_block(child_env)

        app_name = _resolve_application_windows(str(cmd[0]))
        cmdline_str = subprocess.list2cmdline([str(a) for a in cmd])
        cmdline_buf = ctypes.create_unicode_buffer(cmdline_str)
        cwd_str = str(cwd) if cwd is not None else None

        flags = (
            _EXTENDED_STARTUPINFO_PRESENT
            | _CREATE_SUSPENDED
            | _CREATE_UNICODE_ENVIRONMENT
            | _CREATE_NO_WINDOW
            | _CREATE_NEW_PROCESS_GROUP
        )
        ok = _kernel32.CreateProcessW(
            app_name,
            cmdline_buf,
            None,
            None,
            True,
            flags,
            env_block,
            cwd_str,
            ctypes.byref(siex),
            ctypes.byref(pi),
        )
        if not ok:
            err = ctypes.get_last_error()
            raise OSError(err, f"CreateProcessW({app_name!r}) failed (winerror={err})")
        child_created = True
        child_assigned = True  # Assigned atomically at creation via PROC_THREAD_ATTRIBUTE_JOB_LIST.

        # Close parent copies of child std endpoints immediately so EOF is observed cleanly.
        _kernel32.CloseHandle(h_in); h_in = None
        _kernel32.CloseHandle(h_out_w); h_out_w = None
        _kernel32.CloseHandle(h_err_w); h_err_w = None

        if _kernel32.ResumeThread(pi.hThread) == 0xFFFFFFFF:
            err = ctypes.get_last_error()
            _kernel32.TerminateJobObject(hjob, 1)
            _kernel32.WaitForSingleObject(pi.hProcess, 5000)
            raise OSError(err, f"ResumeThread failed (winerror={err})")

        out_chunks: list[bytes] = []
        err_chunks: list[bytes] = []
        live_out = None if capture_output else sys.stdout.buffer
        live_err = None if capture_output else sys.stderr.buffer
        t_out = threading.Thread(target=_read_pipe_all, args=(h_out_r, out_chunks, live_out), daemon=True)
        t_err = threading.Thread(target=_read_pipe_all, args=(h_err_r, err_chunks, live_err), daemon=True)
        t_out.start()
        t_err.start()

        if watch_stdin_eof:
            def _watch_parent():
                try:
                    while not stop_watcher.is_set():
                        chunk = os.read(0, 64)
                        if not chunk:
                            owner_lost.set()
                            _kernel32.TerminateJobObject(hjob, 137)
                            break
                except OSError:
                    owner_lost.set()
                    _kernel32.TerminateJobObject(hjob, 137)

            threading.Thread(target=_watch_parent, daemon=True).start()

        deadline = None if timeout is None else (time.monotonic() + float(timeout))
        timed_out = False
        while True:
            if owner_lost.is_set():
                break
            if deadline is not None:
                rem_ms = int((deadline - time.monotonic()) * 1000)
                if rem_ms <= 0:
                    timed_out = True
                    break
                slice_ms = min(200, rem_ms)
            else:
                slice_ms = 200
            w = _kernel32.WaitForSingleObject(pi.hProcess, slice_ms)
            if w == _WAIT_OBJECT_0:
                break
            if w != _WAIT_TIMEOUT:
                err = ctypes.get_last_error()
                raise OSError(err, f"WaitForSingleObject failed (winerror={err})")

        stop_watcher.set()
        if timed_out:
            _kernel32.TerminateJobObject(hjob, 124)
            _kernel32.WaitForSingleObject(pi.hProcess, 5000)
            t_out.join(timeout=5)
            t_err.join(timeout=5)
            out_b = b"".join(out_chunks)
            err_b = b"".join(err_chunks)
            raise subprocess.TimeoutExpired(
                cmd, timeout,
                output=out_b.decode("utf-8", errors="replace") if text else out_b,
                stderr=err_b.decode("utf-8", errors="replace") if text else err_b,
            )

        exit_code = wintypes.DWORD(1)
        _kernel32.GetExitCodeProcess(pi.hProcess, ctypes.byref(exit_code))
        rc = int(ctypes.c_int32(exit_code.value).value)

        # Terminate any surviving grandchildren in the job BEFORE waiting for pipe EOF so
        # inherited stdout/stderr writers can never hang the launcher.
        _kernel32.TerminateJobObject(hjob, exit_code.value)
        t_out.join(timeout=10)
        t_err.join(timeout=10)

        out_b = b"".join(out_chunks)
        err_b = b"".join(err_chunks)
        if not capture_output:
            out_val = None
            err_val = None
        elif text:
            out_val = out_b.decode("utf-8", errors="replace")
            err_val = err_b.decode("utf-8", errors="replace")
        else:
            out_val = out_b
            err_val = err_b

        if check and rc != 0:
            raise subprocess.CalledProcessError(rc, cmd, output=out_val, stderr=err_val)
        return subprocess.CompletedProcess(cmd, rc, out_val, err_val)

    except BaseException:
        stop_watcher.set()
        if hjob and child_assigned:
            _kernel32.TerminateJobObject(hjob, 1)
        elif child_created and pi.hProcess:
            _kernel32.TerminateProcess(pi.hProcess, 1)
        if child_created and pi.hProcess:
            _kernel32.WaitForSingleObject(pi.hProcess, 5000)
        raise
    finally:
        stop_watcher.set()
        if attr_init and attr_buf is not None:
            _kernel32.DeleteProcThreadAttributeList(attr_buf)
        for h in (h_in, h_out_w, h_err_w, h_out_r, h_err_r, pi.hThread, pi.hProcess, hjob):
            if h:
                _kernel32.CloseHandle(h)
        if hdesk:
            _user32.CloseDesktop(hdesk)


def _run_direct_kill_tree(
    cmd: list[str],
    *,
    cwd: str | Path | None = None,
    env: dict[str, str] | None = None,
    timeout: float | None = 180,
    stdin=subprocess.DEVNULL,
    capture_output: bool = False,
    text: bool = False,
    check: bool = False,
    startupinfo=None,
) -> subprocess.CompletedProcess:
    """Run cmd directly without creating a new desktop, killing its entire tree on timeout/cancel."""
    kw: dict = {
        "cwd": cwd,
        "env": env,
        "stdin": stdin,
        "text": text,
    }
    if capture_output:
        kw["stdout"] = subprocess.PIPE
        kw["stderr"] = subprocess.PIPE
    if os.name == "nt":
        kw["creationflags"] = _CREATE_NO_WINDOW | _CREATE_NEW_PROCESS_GROUP
        if startupinfo is not None:
            kw["startupinfo"] = startupinfo
    else:
        kw["start_new_session"] = True
        pgid_fd_str = os.environ.get("IMPOSSIBLE_TREE_PGID_FD")
        pgid_fd = None
        if pgid_fd_str:
            try:
                cand = int(pgid_fd_str)
                if cand > 2:
                    pgid_fd = cand
            except ValueError:
                pgid_fd = None
        if pgid_fd is not None:
            kw["pass_fds"] = (pgid_fd,)
            parent_pid = os.getpid()

            def _preexec():
                os.setsid()
                try:
                    os.write(pgid_fd, f"{os.getpid()}\n".encode("ascii"))
                except OSError:
                    pass
                try:
                    os.close(pgid_fd)
                except OSError:
                    pass
                try:
                    libc = ctypes.CDLL("libc.so.6")
                    libc.prctl(1, signal.SIGKILL, 0, 0, 0)
                    if os.getppid() != parent_pid:
                        os._exit(128 + signal.SIGKILL)
                except OSError:
                    pass

            kw.pop("start_new_session", None)
            kw["preexec_fn"] = _preexec

    proc = subprocess.Popen(cmd, **kw)
    try:
        out, err = proc.communicate(timeout=timeout)
        if check and proc.returncode != 0:
            raise subprocess.CalledProcessError(proc.returncode, cmd, output=out, stderr=err)
        return subprocess.CompletedProcess(cmd, proc.returncode, out, err)
    except BaseException:
        try:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=_CREATE_NO_WINDOW,
                    timeout=15,
                )
            else:
                os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            proc.wait(timeout=10)
        except Exception:
            pass
        raise


def _run_wsl_private(
    cmd: list[str],
    *,
    cwd: str | Path | None = None,
    env: dict[str, str] | None = None,
    timeout: float | None = 180,
    capture_output: bool = False,
    text: bool = False,
    check: bool = False,
    startupinfo=None,
    force_private: bool = False,
) -> subprocess.CompletedProcess:
    """From WSL, launch a Windows executable on a private Windows desktop via Windows python.exe."""
    win_script = _wsl_to_win(SCRIPT_PATH)
    exe_str = str(cmd[0])
    win_exe = _wsl_to_win(exe_str) if ("/" in exe_str and not _is_windows_path(exe_str)) else exe_str
    win_args = [win_exe, *[str(a) for a in cmd[1:]]]

    wrapper_cmd = ["python.exe", "-B", win_script, "--watch-stdin-eof"]
    if force_private:
        wrapper_cmd.append("--force-private")
    if timeout is not None:
        wrapper_cmd.extend(["--timeout", str(float(timeout))])
    if cwd is not None:
        wrapper_cmd.extend(["--cwd", _wsl_to_win(cwd)])
    if startupinfo is not None and (getattr(startupinfo, "dwFlags", 0) & _STARTF_USESHOWWINDOW):
        wrapper_cmd.extend(["--show-window", str(int(getattr(startupinfo, "wShowWindow", 0)))])
    wrapper_cmd.append("--")
    wrapper_cmd.extend(win_args)

    child_env = dict(os.environ if env is None else env)
    bridge_keys = [
        k for k in (
            "IMPOSSIBLE_BUILD",
            "IMPOSSIBLE_SDK_DIR",
            "IMPOSSIBLE_DISPLAY",
            "IMPOSSIBLE_VISIBLE_DESKTOP",
            "IMPOSSIBLE_PRIVATE_DESKTOP_ACTIVE",
            "IMPOSSIBLE_VISUAL_DUMP",
            "IMPOSSIBLE_VISUAL_DUMP_RUN_ID",
            "PYTHONDONTWRITEBYTECODE",
        )
        if k in child_env
    ]
    if bridge_keys:
        child_env["WSLENV"] = _merge_wslenv(child_env.get("WSLENV"), bridge_keys)

    # Keep a dedicated stdin pipe open so closing it (or abrupt WSL death) signals EOF to Windows immediately.
    kw: dict = {
        "cwd": "/mnt/c/Windows/Temp" if Path("/mnt/c/Windows/Temp").is_dir() else None,
        "env": child_env,
        "stdin": subprocess.PIPE,
        "text": text,
    }
    if capture_output:
        kw["stdout"] = subprocess.PIPE
        kw["stderr"] = subprocess.PIPE
    pgid_fd_str = os.environ.get("IMPOSSIBLE_TREE_PGID_FD")
    pgid_fd = None
    if pgid_fd_str:
        try:
            cand = int(pgid_fd_str)
            if cand > 2:
                pgid_fd = cand
        except ValueError:
            pgid_fd = None
    if pgid_fd is not None:
        kw["pass_fds"] = (pgid_fd,)
        parent_pid = os.getpid()

        def _preexec():
            os.setsid()
            try:
                os.write(pgid_fd, f"{os.getpid()}\n".encode("ascii"))
            except OSError:
                pass
            try:
                os.close(pgid_fd)
            except OSError:
                pass
            try:
                libc = ctypes.CDLL("libc.so.6")
                libc.prctl(1, signal.SIGKILL, 0, 0, 0)
                if os.getppid() != parent_pid:
                    os._exit(128 + signal.SIGKILL)
            except OSError:
                pass

        kw["preexec_fn"] = _preexec
    else:
        kw["start_new_session"] = True

    proc = subprocess.Popen(wrapper_cmd, **kw)
    try:
        # Do NOT close proc.stdin before the child exits; closing it signals owner-loss to Windows.
        out_chunks: list[bytes] = []
        err_chunks: list[bytes] = []
        threads = []
        if capture_output:
            def _drain(stream, dest):
                try:
                    data = stream.read()
                    if data:
                        dest.append(data)
                finally:
                    stream.close()

            t1 = threading.Thread(target=_drain, args=(proc.stdout, out_chunks), daemon=True)
            t2 = threading.Thread(target=_drain, args=(proc.stderr, err_chunks), daemon=True)
            t1.start(); t2.start()
            threads = [t1, t2]

        proc.wait(timeout=None if timeout is None else float(timeout) + 10.0)
        if proc.stdin is not None:
            try:
                proc.stdin.close()
            except OSError:
                pass
        for t in threads:
            t.join(timeout=10)
        out_val = ("".join(out_chunks) if text else b"".join(out_chunks)) if capture_output else None
        err_val = ("".join(err_chunks) if text else b"".join(err_chunks)) if capture_output else None
        if check and proc.returncode != 0:
            raise subprocess.CalledProcessError(proc.returncode, cmd, output=out_val, stderr=err_val)
        return subprocess.CompletedProcess(cmd, proc.returncode, out_val, err_val)
    except BaseException:
        # Close stdin first so Windows' owner-loss watcher calls TerminateJobObject immediately.
        if proc.stdin is not None:
            try:
                proc.stdin.close()
            except OSError:
                pass
        try:
            proc.wait(timeout=3)
        except Exception:
            pass
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError as exc:
            if exc.errno != errno.ESRCH:
                raise
        try:
            proc.wait(timeout=10)
        except Exception:
            pass
        raise


def run(
    cmd: list[str | Path],
    *,
    cwd: str | Path | None = None,
    env: dict[str, str] | None = None,
    timeout: float | None = 180,
    stdin=subprocess.DEVNULL,
    capture_output: bool = False,
    text: bool = False,
    check: bool = False,
    startupinfo=None,
    force_private: bool = False,
) -> subprocess.CompletedProcess:
    """Run cmd, isolating Windows executables on a private desktop when appropriate."""
    str_cmd = [str(a) for a in cmd]
    if not str_cmd:
        raise ValueError("cmd must not be empty")
    use_private = should_use_private_desktop(env, force_private=force_private)
    if os.name == "nt":
        if use_private:
            return _run_windows_private(
                str_cmd,
                cwd=cwd,
                env=env,
                timeout=timeout,
                capture_output=capture_output,
                text=text,
                check=check,
                startupinfo=startupinfo,
            )
        return _run_direct_kill_tree(
            str_cmd,
            cwd=cwd,
            env=env,
            timeout=timeout,
            stdin=stdin,
            capture_output=capture_output,
            text=text,
            check=check,
            startupinfo=startupinfo,
        )
    # WSL / Linux host: wrap Windows executables only; run native Linux binaries directly.
    if use_private and _is_windows_exe(str_cmd[0]):
        return _run_wsl_private(
            str_cmd,
            cwd=cwd,
            env=env,
            timeout=timeout,
            capture_output=capture_output,
            text=text,
            check=check,
            startupinfo=startupinfo,
            force_private=force_private,
        )
    return _run_direct_kill_tree(
        str_cmd,
        cwd=cwd,
        env=env,
        timeout=timeout,
        stdin=stdin,
        capture_output=capture_output,
        text=text,
        check=check,
        startupinfo=startupinfo,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--timeout", type=float, default=None, help="timeout in seconds")
    parser.add_argument("--cwd", type=str, default=None, help="working directory")
    parser.add_argument("--force-private", action="store_true", help="always create a private desktop (even in CI)")
    parser.add_argument("--watch-stdin-eof", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--show-window", type=int, default=None, help=argparse.SUPPRESS)
    parser.add_argument("cmd", nargs=argparse.REMAINDER, help="command after --")
    args = parser.parse_args(argv)

    cmd = list(args.cmd)
    if cmd and cmd[0] == "--":
        cmd = cmd[1:]
    if not cmd:
        parser.error("command is required after --")

    si = None
    if args.show_window is not None:
        class _SI:
            dwFlags = _STARTF_USESHOWWINDOW
            wShowWindow = args.show_window
        si = _SI()

    try:
        if os.name == "nt" and should_use_private_desktop(force_private=args.force_private):
            res = _run_windows_private(
                cmd,
                cwd=args.cwd,
                timeout=args.timeout,
                capture_output=False,
                startupinfo=si,
                watch_stdin_eof=args.watch_stdin_eof,
            )
            return res.returncode
        res = run(
            cmd,
            cwd=args.cwd,
            timeout=args.timeout,
            capture_output=False,
            startupinfo=si,
            force_private=args.force_private,
        )
        return res.returncode
    except subprocess.TimeoutExpired:
        return 124
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
