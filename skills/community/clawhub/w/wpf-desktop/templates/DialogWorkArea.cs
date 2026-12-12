using System;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Interop;

namespace DesktopLayout;

// Attach once before Show/ShowDialog for a content-sized dialog with fixed design limits.
internal static class DialogWorkArea
{
    public static void Attach(Window dialog, double fallbackHeight)
    {
        if (!double.IsFinite(fallbackHeight) || fallbackHeight <= 0)
            throw new ArgumentOutOfRangeException(nameof(fallbackHeight));

        double designMin = dialog.MinHeight;
        double designMax = dialog.MaxHeight;
        void Refresh()
        {
            double cap = Math.Min(designMax, GetHeightInDips(dialog) ?? fallbackHeight);
            dialog.SetCurrentValue(FrameworkElement.MinHeightProperty, Math.Min(designMin, cap));
            dialog.SetCurrentValue(FrameworkElement.MaxHeightProperty, cap);
        }

        Refresh();
        dialog.SourceInitialized += (_, _) => Refresh();
        dialog.Loaded += (_, _) => Refresh();
        dialog.LocationChanged += (_, _) => Refresh();
        dialog.DpiChanged += (_, _) => dialog.Dispatcher.InvokeAsync(Refresh);
    }

    // A host that already manages size limits can call this in its own layout path.
    public static double? GetHeightInDips(Window dialog)
    {
        nint hwnd = new WindowInteropHelper(dialog).Handle;
        if (hwnd == 0) return null;
        const uint nearestMonitor = 2;
        nint monitor = MonitorFromWindow(hwnd, nearestMonitor);
        var info = new MonitorInfo { Size = Marshal.SizeOf<MonitorInfo>() };
        if (monitor == 0 || !GetMonitorInfoW(monitor, ref info)) return null;
        uint dpi = GetDpiForWindow(hwnd);
        int pixels = info.Work.Bottom - info.Work.Top;
        return pixels > 0 && dpi > 0 ? pixels * 96.0 / dpi : null;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct Rect
    {
        public int Left, Top, Right, Bottom;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct MonitorInfo
    {
        public int Size;
        public Rect Monitor, Work;
        public uint Flags;
    }

    [DllImport("user32.dll")]
    private static extern nint MonitorFromWindow(nint hwnd, uint flags);
    [DllImport("user32.dll", ExactSpelling = true)]
    private static extern bool GetMonitorInfoW(nint monitor, ref MonitorInfo info);
    [DllImport("user32.dll")]
    private static extern uint GetDpiForWindow(nint hwnd);
}
