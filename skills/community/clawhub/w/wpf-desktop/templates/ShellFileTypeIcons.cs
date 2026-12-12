#nullable enable
using System;
using System.Collections.Concurrent;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Interop;
using System.Windows.Media.Imaging;

namespace DesktopShell;

// Call Get from a COM-initialized background Shell thread. Only frozen bitmaps enter the cache.
internal sealed class ShellFileTypeIcons(Func<string, BitmapSource?> readIcon)
{
    private readonly ConcurrentDictionary<string, BitmapSource> icons = new(StringComparer.OrdinalIgnoreCase);

    public ShellFileTypeIcons() : this(ReadSmallIcon) { }

    // Pass Path.GetExtension(path), including the empty string for an extensionless file.
    public BitmapSource? Get(string extension)
    {
        if (icons.TryGetValue(extension, out var cached)) return cached;

        var bitmap = readIcon(extension);
        if (bitmap is null) return null;
        bitmap.Freeze();
        return icons.GetOrAdd(extension, bitmap);
    }

    private static BitmapSource? ReadSmallIcon(string extension)
    {
        const uint normalFile = 0x80, getIcon = 0x100, smallIcon = 0x1, useFileAttributes = 0x10;
        nint result = SHGetFileInfoW("file" + extension, normalFile, out var info,
            (uint)Marshal.SizeOf<ShellFileInfo>(), getIcon | smallIcon | useFileAttributes);
        try
        {
            if (result == 0 || info.Icon == 0) return null;
            return Imaging.CreateBitmapSourceFromHIcon(info.Icon, Int32Rect.Empty, BitmapSizeOptions.FromEmptyOptions());
        }
        finally
        {
            if (info.Icon != 0) DestroyIcon(info.Icon);
        }
    }

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    private struct ShellFileInfo
    {
        public nint Icon;
        public int IconIndex;
        public uint Attributes;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 260)] public string DisplayName;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 80)] public string TypeName;
    }

    [DllImport("shell32.dll", ExactSpelling = true, CharSet = CharSet.Unicode)]
    private static extern nint SHGetFileInfoW(string path, uint attributes, out ShellFileInfo info, uint size, uint flags);

    [DllImport("user32.dll", ExactSpelling = true)]
    private static extern bool DestroyIcon(nint icon);
}
