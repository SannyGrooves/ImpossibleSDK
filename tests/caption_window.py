"""Read the SDK gallery's own frame and drive only the window of the child we launched."""
import ctypes as c
from ctypes import wintypes as w
import os
import subprocess
import sys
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


def check_button_hits(hit, rect, x, y):
    left, top, right, bottom = rect
    for i, (name, code) in enumerate((("minimize", 8), ("maximize", 9), ("close", 20))):
        cx = left + (2*i + 1)*(right - left)//6 - x
        cy = (top + bottom)//2 - y
        actual = hit(cx, cy)
        if actual != code:
            raise AssertionError(f"{name} returned {actual} at {cx},{cy}, expected {code}")


def check_client(reference, actual, width, height, x, y, client_width, strip):
    """Both fixtures present an empty light client below the caption."""
    if len(actual) != width * height * 4 or len(reference) != len(actual):
        raise AssertionError("hosted window dimensions differ")
    if y + strip >= height - x or x < 0 or x + client_width > width:
        raise AssertionError("missing hosted client area")
    for row in range(y + strip, height - x):
        start = 4 * (row * width + x)
        end = start + client_width * 4
        for channel in range(3):
            if reference[start+channel:end:4] != actual[start+channel:end:4]:
                raise AssertionError(f"client differs below caption on row {row}")


def compare_buttons(reference, actual, stride, rect):
    """Compare the ink of each of the three Windows buttons on the light frame."""
    left, top, right, bottom = rect
    for i, name in enumerate(("minimize", "maximize", "close")):
        x0 = left + (right - left) * i // 3
        x1 = left + (right - left) * (i + 1) // 3
        def ink(frame):
            return {(x, y) for y in range(top + 2, bottom - 1)
                    for x in range(x0 + 4, x1 - 4)
                    for k in (4 * (y * stride + x),) if max(frame[k:k+3]) < 180}
        a, b = ink(reference), ink(actual)
        if min(len(a), len(b)) < 6 or len(a & b) < 0.7 * len(a | b):
            raise AssertionError(f"native button {name}: pixels {len(a)}, {len(b)}, overlap {len(a & b)}")


def capture_frame(hwnd, width, height, screen_rect=None):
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
        if not previous:
            raise c.WinError()
        if screen_rect is None:
            copied = user.PrintWindow(hwnd, dc, 2)
        else:
            # Only the foreground window on the dedicated live desktop. PrintWindow
            # draws the client over the system glyphs on an extended frame.
            user.GetForegroundWindow.restype = w.HWND
            if user.GetForegroundWindow() != hwnd.value:
                raise AssertionError("gallery lost foreground before capture")
            user.GetDC.restype = w.HDC
            source = w.HDC(user.GetDC(None))
            if not source:
                raise c.WinError()
            try:
                visible = w.RECT()
                if c.windll.dwmapi.DwmGetWindowAttribute(hwnd, 9, c.byref(visible), c.sizeof(visible)):
                    raise AssertionError("missing visible frame")
                copied = gdi.BitBlt(dc, visible.left - screen_rect.left, visible.top - screen_rect.top,
                                    visible.right - visible.left, visible.bottom - visible.top,
                                    source, visible.left, visible.top, 0xCC0020)
            finally:
                user.ReleaseDC(None, source)
            if user.GetForegroundWindow() != hwnd.value:
                raise AssertionError("gallery lost foreground during capture")
        if not copied or not gdi.GdiFlush():
            raise c.WinError()
        return c.string_at(bits, width * height * 4)
    finally:
        if previous:
            gdi.SelectObject(dc, previous)
        if bitmap:
            gdi.DeleteObject(bitmap)
        gdi.DeleteDC(dc)


def drag_caption(child, hwnd, origin, drag_x, search_x, y, max_x, max_y):
    """Exercise actual pointer capture on the live desktop, with focus and ownership checks."""
    user = c.windll.user32
    user.GetForegroundWindow.restype = user.WindowFromPoint.restype = w.HWND

    def position():
        pt, pid = w.POINT(), w.DWORD()
        user.GetWindowThreadProcessId(hwnd, c.byref(pid))
        if (pid.value != child.pid or user.GetForegroundWindow() != hwnd.value or
                not user.ClientToScreen(hwnd, c.byref(pt))):
            raise AssertionError("caption probe lost its foreground window")
        return pt.x, pt.y

    def move(x, y):
        position()
        if user.WindowFromPoint(w.POINT(x, y)) != hwnd.value or not user.SetCursorPos(x, y):
            raise AssertionError("caption pointer target obscured")

    def drag(x, delta):
        left, top = position()
        move(left + x, top + y)
        time.sleep(0.1)
        position()
        user.mouse_event(2, 0, 0, 0, 0)
        try:
            time.sleep(0.1)
            for step in range(1, 5):
                move(left + x + delta * step // 4, top + y)
                time.sleep(0.08)
        finally:
            user.mouse_event(4, 0, 0, 0, 0)
        time.sleep(0.15)
        return position()

    before = (origin.x, origin.y)
    if drag(drag_x, 32) != (origin.x + 32, origin.y) or drag(drag_x, -32) != before:
        raise AssertionError("dragging the native caption did not move the window out and back")
    if drag(search_x, 24) != before:
        raise AssertionError("Search moved its owner")

    def snap_windows():
        found = set()

        @c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
        def visit(handle, _):
            other, rect, name = w.HWND(handle), w.RECT(), c.create_unicode_buffer(128)
            if (handle != hwnd.value and user.IsWindowVisible(other) and user.GetWindowRect(other, c.byref(rect))
                    and user.GetClassNameW(other, name, len(name)) and
                    name.value in ("XamlExplorerHostIslandWindow", "Windows.UI.Core.CoreWindow") and
                    rect.left <= max_x <= rect.right and abs(rect.top - max_y) < 96 and
                    rect.right - rect.left >= 150 and rect.bottom - rect.top >= 64):
                found.add(handle)
            return True
        user.EnumWindows(visit, 0)
        return found

    old = snap_windows()
    move(max_x, max_y)
    try:
        version = sys.getwindowsversion()
        if version.product_type == 1 and version.build >= 22000:
            wait_for(child, lambda: snap_windows() - old, "native Snap Layouts flyout absent")
            print("caption: native Snap Layouts flyout observed")
        else:
            print("caption: native Maximize hit verified, Windows 11 shell observation outstanding")
    finally:
        move(origin.x + drag_x, origin.y + y)


def capture_gallery(program):
    if os.name != "nt":
        raise RuntimeError("the caption probe requires Windows")
    live = os.environ.get("IMPOSSIBLE_DISPLAY") in ("vm", "desktop")
    if not live:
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
            if (y > x + 2 or buttons.right <= buttons.left or not client.right or
                    client.bottom != round(452 * user.GetDpiForWindow(hwnd) / 96)):
                return None
            return outer.right - outer.left, outer.bottom - outer.top, origin, client.right, x, y, buttons

        width, height, origin, client_width, x, y, buttons = wait_for(child, geometry, "duplicate or missing frame")
        dpi = user.GetDpiForWindow(hwnd)
        def px(dip):
            return round(dip * dpi / 96)
        if not dpi or not 0 < width <= 4096 or not 48 <= height <= 4096:
            raise AssertionError(f"unexpected SDK frame {width}x{height} at {user.GetDpiForWindow(hwnd)} dpi")
        time.sleep(0.25)
        outer = w.RECT()
        if not user.GetWindowRect(hwnd, c.byref(outer)):
            raise c.WinError()
        pixels = capture_frame(hwnd, width, height, outer if live else None)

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
        check_button_hits(hit, (buttons.left, buttons.top, buttons.right, buttons.bottom), x, y)
        native = {hit(column, row) for row in range(0, px(32), 5) for column in range(buttons.left - x, buttons.right - x, 6)}
        if not {8, 9, 20} <= native:
            raise AssertionError(f"missing native buttons {native}, rect {buttons.left} {buttons.right} origin {origin.x} {origin.y} offset {x} {y} width {width}")
        search = next(column for column in range(px(220), client_width - px(150), 4) if hit(column, px(20)) == 1)
        if live:
            drag_caption(child, hwnd, origin, px(210), search + 8, px(20),
                         outer.left + (buttons.left + buttons.right) // 2,
                         outer.top + (buttons.top + buttons.bottom) // 2)
        else:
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
