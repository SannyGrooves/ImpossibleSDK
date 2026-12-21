using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading.Tasks;
using Microsoft.UI.Xaml;
using Microsoft.UI.Windowing;
using WinRT.Interop;

namespace Reference;

public partial class App
{
    [StructLayout(LayoutKind.Sequential)]
    private struct CaptionRect { public int Left, Top, Right, Bottom; }

    [StructLayout(LayoutKind.Sequential)]
    private struct BitmapInfo
    {
        public uint Size;
        public int Width, Height;
        public ushort Planes, Bits;
        public uint Compression, ImageBytes;
        public int XResolution, YResolution;
        public uint Used, Important;
    }

    [DllImport("user32.dll")] private static extern bool GetWindowRect(IntPtr hwnd, out CaptionRect rect);
    [DllImport("user32.dll")] private static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] private static extern IntPtr GetDC(IntPtr hwnd);
    [DllImport("user32.dll")] private static extern int ReleaseDC(IntPtr hwnd, IntPtr dc);
    [DllImport("gdi32.dll")] private static extern bool BitBlt(IntPtr target, int x, int y, int width, int height,
                                                               IntPtr source, int sx, int sy, uint mode);
    [DllImport("dwmapi.dll")] private static extern int DwmGetWindowAttribute(IntPtr hwnd, uint attr, out CaptionRect value, int size);
    [DllImport("gdi32.dll")] private static extern IntPtr CreateCompatibleDC(IntPtr dc);
    [DllImport("gdi32.dll")] private static extern bool DeleteDC(IntPtr dc);
    [DllImport("gdi32.dll")] private static extern IntPtr CreateDIBSection(IntPtr dc, ref BitmapInfo info, uint usage, out IntPtr bits, IntPtr section, uint offset);
    [DllImport("gdi32.dll")] private static extern IntPtr SelectObject(IntPtr dc, IntPtr obj);
    [DllImport("gdi32.dll")] private static extern bool DeleteObject(IntPtr obj);
    [DllImport("gdi32.dll")] private static extern bool GdiFlush();

    private static async Task<object> CaptureCaptionAsync(Window window, string folder, string id)
    {
        var hwnd = WindowNative.GetWindowHandle(window);
        if (!GetWindowRect(hwnd, out var r) ||
            DwmGetWindowAttribute(hwnd, 5, out var buttons, Marshal.SizeOf<CaptionRect>()) < 0 ||
            buttons.Left >= buttons.Right || buttons.Top >= buttons.Bottom)
            throw new InvalidOperationException("Native caption geometry unavailable");
        var origin = new WinPoint();
        if (!ClientToScreen(hwnd, ref origin)) throw new InvalidOperationException("Missing caption client origin");
        int width = r.Right - r.Left, height = r.Bottom - r.Top;
        int count = checked(width * height * 4);
        var pixels = new byte[count];
        var info = new BitmapInfo { Size = (uint)Marshal.SizeOf<BitmapInfo>(), Width = width,
                                    Height = -height, Planes = 1, Bits = 32 };
        IntPtr dc = CreateCompatibleDC(IntPtr.Zero);
        if (dc == IntPtr.Zero) throw new InvalidOperationException("Caption DC allocation failed");
        IntPtr bitmap = IntPtr.Zero, previous = IntPtr.Zero;
        try
        {
            bitmap = CreateDIBSection(dc, ref info, 0, out var bits, IntPtr.Zero, 0);
            if (bitmap == IntPtr.Zero || bits == IntPtr.Zero) throw new InvalidOperationException("Caption bitmap unavailable");
            previous = SelectObject(dc, bitmap);
            // Capture the composed window. PrintWindow omits the system glyphs
            // when the client extends into the non-client area.
            if (previous == IntPtr.Zero || GetForegroundWindow() != hwnd ||
                DwmGetWindowAttribute(hwnd, 9, out var visible, Marshal.SizeOf<CaptionRect>()) < 0)
                throw new InvalidOperationException("Caption window unavailable");
            var screen = GetDC(IntPtr.Zero);
            if (screen == IntPtr.Zero) throw new InvalidOperationException("Missing display DC");
            try
            {
                if (!BitBlt(dc, visible.Left - r.Left, visible.Top - r.Top, visible.Right - visible.Left,
                            visible.Bottom - visible.Top, screen, visible.Left, visible.Top, 0xCC0020) ||
                    !GdiFlush() || GetForegroundWindow() != hwnd)
                    throw new InvalidOperationException("Whole-window capture failed");
            }
            finally { ReleaseDC(IntPtr.Zero, screen); }
            Marshal.Copy(bits, pixels, 0, count);
        }
        finally
        {
            if (previous != IntPtr.Zero) SelectObject(dc, previous);
            if (bitmap != IntPtr.Zero) DeleteObject(bitmap);
            DeleteDC(dc);
        }
        File.WriteAllBytes(Path.Combine(folder, id + ".window.bgra"), pixels);
        var presenter = (OverlappedPresenter)window.AppWindow.Presenter;
        var inset = window.AppWindow.TitleBar.RightInset;
        presenter.Maximize();
        await Task.Delay(300);
        bool maximized = presenter.State == OverlappedPresenterState.Maximized;
        presenter.Restore();
        await Task.Delay(300);
        if (!maximized || presenter.State != OverlappedPresenterState.Restored)
            throw new InvalidOperationException("Caption maximize and restore failed");
        return new { width, height, inset, x = origin.X - r.Left, y = origin.Y - r.Top, buttons = new[] { buttons.Left, buttons.Top, buttons.Right, buttons.Bottom },
                     maximized, restored = true };
    }
}
