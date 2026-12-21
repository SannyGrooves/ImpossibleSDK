"""Read the SDK gallery's own frame and drive only the window of the child we launched."""
import ctypes as c
from ctypes import wintypes as w
import os
import subprocess
import time


class ThreadInfo(c.Structure):
    _fields_ = [("size", w.DWORD), ("flags", w.DWORD)] + [
        (field, w.HWND) for field in ("active", "focus", "capture", "menu", "move", "caret")
    ] + [("rect", w.RECT)]


def wait_for(child, read, what, seconds=5):
    deadline = time.monotonic() + seconds
    while child.poll() is None and time.monotonic() < deadline:
        value = read()
        if value:
            return value
        time.sleep(0.04)
    raise AssertionError(f"SDK caption: {what} (child status {child.poll()})")


def capture_frame(hwnd, width, height):
    user, gdi = c.windll.user32, c.windll.gdi32
    gdi.CreateCompatibleDC.restype = gdi.CreateDIBSection.restype = gdi.SelectObject.restype = w.HANDLE
    dc = w.HDC(gdi.CreateCompatibleDC(None))
    if not dc:
        raise c.WinError()
    bitmap = previous = None
    try:
        # Top-down, uncompressed 32-bit BGRA.
        header = (c.c_int32 * 10)(40, width, -height, (32 << 16) | 1)
        bits = c.c_void_p()
        bitmap = w.HANDLE(gdi.CreateDIBSection(dc, header, 0, c.byref(bits), None, 0))
        if not bitmap or not bits:
            raise c.WinError()
        previous = w.HANDLE(gdi.SelectObject(dc, bitmap))
        if not previous or not user.PrintWindow(hwnd, dc, 2) or not gdi.GdiFlush():
            raise c.WinError()
        return c.string_at(bits, width * height * 4)
    finally:
        if previous:
            gdi.SelectObject(dc, previous)
        if bitmap:
            gdi.DeleteObject(bitmap)
        gdi.DeleteDC(dc)


def capture_gallery(program):
    if os.name != "nt":
        raise RuntimeError("the caption probe requires Windows")
    if os.environ.get("IMPOSSIBLE_DISPLAY") not in ("vm", "desktop"):
        import private_desktop
        current, active = private_desktop.current_desktop_name(), private_desktop.input_desktop_name()
        if not current or not active or current == active:
            raise RuntimeError("the SDK probe requires a private desktop or the Windows live job")
    child = subprocess.Popen([str(program), "--title-bar", "--caption-probe"], stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    user = c.windll.user32
    user.SetThreadDpiAwarenessContext.restype = w.HANDLE
    previous_dpi = user.SetThreadDpiAwarenessContext(c.c_void_p(-4))
    try:
        def find():
            matches = []

            @c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
            def visit(handle, _):
                pid = w.DWORD()
                hwnd = w.HWND(handle)
                thread = user.GetWindowThreadProcessId(hwnd, c.byref(pid))
                if pid.value == child.pid and user.IsWindowVisible(hwnd) and not user.GetWindow(hwnd, 4):
                    matches.append((hwnd, thread))
                return True

            user.EnumWindows(visit, 0)
            return matches[0] if matches else None

        hwnd, thread = wait_for(child, find, "no top-level window", 15)

        def post(message, key, param):
            pid = w.DWORD()
            user.GetWindowThreadProcessId(hwnd, c.byref(pid))
            if pid.value != child.pid or not user.PostMessageW(hwnd, message, w.WPARAM(key), w.LPARAM(param)):
                raise AssertionError("lost SDK window")

        def menu_active():
            info = ThreadInfo(c.sizeof(ThreadInfo))
            if not user.GetGUIThreadInfo(thread, c.byref(info)):
                raise c.WinError()
            return info.menu == hwnd.value and info.flags & 4

        def geometry():
            outer, client, buttons, origin = w.RECT(), w.RECT(), w.RECT(), w.POINT()
            if not (user.GetWindowRect(hwnd, c.byref(outer)) and user.GetClientRect(hwnd, c.byref(client))
                    and user.ClientToScreen(hwnd, c.byref(origin))):
                return None
            if c.windll.dwmapi.DwmGetWindowAttribute(hwnd, 5, c.byref(buttons), c.sizeof(buttons)):
                return None
            x, y = origin.x - outer.left, origin.y - outer.top
            if y > x + 2 or buttons.right <= buttons.left or not client.right:
                return None
            return outer.right - outer.left, outer.bottom - outer.top, origin, client.right, x, y, buttons

        width, height, origin, client_width, x, y, buttons = wait_for(child, geometry, "duplicate or missing frame")
        dpi = user.GetDpiForWindow(hwnd)
        def px(dip):
            return round(dip * dpi / 96)
        if not dpi or not 0 < width <= 4096 or not 48 <= height <= 4096:
            raise AssertionError(f"unexpected SDK frame {width}x{height} at {user.GetDpiForWindow(hwnd)} dpi")
        time.sleep(0.25)
        pixels = capture_frame(hwnd, width, height)

        # The probe uses the light theme. Fully transparent dark glyphs on
        # extended glass can leave a white silhouette with the correct shape.
        if not any(max(pixels[k:k+3]) < 160 for row in range(y, y + px(48))
                   for k in range(4*(row*width+x), 4*(row*width+x+px(200)), 4)):
            raise AssertionError("no dark Back, Pane or title ink on the light native frame")

        def hit(px, py):
            xy = ((origin.y + py) & 65535) << 16 | ((origin.x + px) & 65535)
            result = c.c_size_t()
            if not user.SendMessageTimeoutW(hwnd, 0x84, 0, w.LPARAM(xy), 2, 1000, c.byref(result)):
                raise AssertionError("caption hit test timed out")
            return result.value

        if hit(px(20), px(16)) != 1 or hit(px(210), px(22)) != 2:
            raise AssertionError("SDK Back and drag area must return HTCLIENT and HTCAPTION")
        native = {hit(column, row) for row in range(0, px(32), 5) for column in range(buttons.left - x, buttons.right - x, 6)}
        if not {8, 9, 20} <= native:
            raise AssertionError(f"missing native buttons {native}, rect {buttons.left} {buttons.right} origin {origin.x} {origin.y} offset {x} {y} width {width}")
        search = next(column for column in range(px(220), client_width - px(150), 4) if hit(column, px(20)) == 1)
        post(0x201, 1, (px(20) << 16) | (search + 8))
        post(0x202, 0, (px(20) << 16) | (search + 8))
        post(0x104, 0x25, 0x20000001)  # WM_SYSKEYDOWN, Alt+Left
        post(0x105, 0x25, 0xE0000001)
        drag = ((origin.y + px(22)) & 65535) << 16 | ((origin.x + px(210)) & 65535)
        for message, key, param in ((0xA5, 2, drag), (0x106, 0x20, 0x20000001)):
            # WM_NCRBUTTONUP on HTCAPTION and WM_SYSCHAR for Alt+Space.
            post(message, key, param)
            wait_for(child, menu_active, f"system menu missing after {message:#x}")
            for _ in range(2):
                if menu_active():
                    post(0x100, 0x1B, 1)
                    time.sleep(0.1)
            wait_for(child, lambda: not menu_active(), "system menu stayed open")
        for maximized in (True, False):
            post(0xA3, 2, drag)  # WM_NCLBUTTONDBLCLK, HTCAPTION
            wait_for(child, lambda: bool(user.IsZoomed(hwnd)) == maximized, "maximize/restore")
        # Pane closes this probe in its invocation callback. Returning to
        # dispatch must not use a destroyed window or invoke the action twice.
        pane = (px(16) << 16) | px(64)
        post(0x201, 1, pane)
        post(0x202, 0, pane)
        out, err = child.communicate(timeout=10)
        if child.returncode or not out.endswith(b"PaneRequested\n"):
            raise AssertionError((child.returncode, out, err))
        return dict(dpi=dpi, width=width, height=height, x=x, y=y, client_width=client_width, pixels=pixels,
                    buttons=(buttons.left, buttons.top, buttons.right, buttons.bottom),
                    events=out.decode("utf-8").splitlines())
    finally:
        if previous_dpi:
            user.SetThreadDpiAwarenessContext(w.HANDLE(previous_dpi))
        if child.poll() is None:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(child.pid)], capture_output=True, timeout=10)
            child.wait(timeout=10)
        child.stdout.close()
        child.stderr.close()
