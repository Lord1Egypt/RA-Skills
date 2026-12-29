#nullable enable
using System;
using System.Collections.Generic;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text;
using System.Windows.Input;
using KeyEventArgs = System.Windows.Input.KeyEventArgs;

namespace DesktopInput;

internal enum CaptureMode { Global, AllowBare, Send, MainKey }
internal enum Decision { Pass, Wait, Cancel, Clear, Select, Reject }
[Flags]
internal enum Sides : byte { None=0, LCtrl=1, RCtrl=2, LAlt=4, RAlt=8, LShift=16, RShift=32, LWin=64, RWin=128 }

internal readonly record struct HotkeyBinding(ModifierKeys Mods, Key Main, Key Prefix = Key.None, Sides Side = Sides.None)
{
    public int Vk => KeyInterop.VirtualKeyFromKey(Main);
    public override string ToString()
    {
        var parts = new List<string>();
        if (Prefix != Key.None) parts.Add(HotkeyCapture.Token(Prefix));
        parts.AddRange(HotkeyCapture.ModifierTokens(Mods, Side));
        parts.Add(HotkeyCapture.Token(Main));
        return string.Join("+", parts);
    }
}

internal static class HotkeyCapture
{
    internal static readonly (ModifierKeys Mod, Key Left, Key Right, Sides L, Sides R, string Name)[] Groups =
    [
        (ModifierKeys.Control, Key.LeftCtrl, Key.RightCtrl, Sides.LCtrl, Sides.RCtrl, "Ctrl"),
        (ModifierKeys.Alt, Key.LeftAlt, Key.RightAlt, Sides.LAlt, Sides.RAlt, "Alt"),
        (ModifierKeys.Shift, Key.LeftShift, Key.RightShift, Sides.LShift, Sides.RShift, "Shift"),
        (ModifierKeys.Windows, Key.LWin, Key.RWin, Sides.LWin, Sides.RWin, "Win")
    ];

    internal static IEnumerable<string> ModifierTokens(ModifierKeys mods, Sides side)
    {
        foreach (var g in Groups)
        {
            if (!mods.HasFlag(g.Mod)) continue;
            if ((side & (g.L | g.R)) == 0) yield return g.Name;
            if (side.HasFlag(g.L)) yield return "L" + g.Name;
            if (side.HasFlag(g.R)) yield return "R" + g.Name;
        }
    }

    public static string? ReadWheel(MouseWheelEventArgs e, Func<string, bool> accept)
    {
        string? token = Wheel(CurrentModifiers(), e.Delta, false, accept);
        if (token != null) e.Handled = true;
        return token;
    }

    public static string? Wheel(ModifierKeys mods, int delta, bool horizontal, Func<string, bool> accept)
    {
        if (delta == 0) return null;
        string direction = horizontal ? (delta > 0 ? "Right" : "Left") : (delta > 0 ? "Up" : "Down");
        string token = string.Join("+", ModifierTokens(mods, Sides.None).Append("Wheel" + direction));
        return accept(token) ? token : null;
    }

    [DllImport("user32.dll", EntryPoint="MapVirtualKeyW")]
    private static extern uint MapVirtualKey(uint key, uint mode);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)]
    private static extern int GetKeyNameText(int code, StringBuilder text, int capacity);

    internal static string Label(Key key)
    {
        if (key == Key.None) return "无";
        string token = Token(key);
        int vk = KeyInterop.VirtualKeyFromKey(key);
        if (vk is not (>= 0xBA and <= 0xC0 or >= 0xDB and <= 0xDF or 0xE2)) return token;
        int scan = (int)MapVirtualKey((uint)vk, 0);
        var text = new StringBuilder(32);
        return scan != 0 && GetKeyNameText(scan << 16, text, text.Capacity) == 1
            ? $"{text} ({token})" : token;
    }

    public static Key Resolve(Key reported, Key system, Key ime, Key dead) => reported switch
    {
        Key.System => system, Key.ImeProcessed => ime, Key.DeadCharProcessed => dead, _ => reported
    };

    private static ModifierKeys CurrentModifiers()
    {
        var mods = Keyboard.Modifiers;
        if (Keyboard.IsKeyDown(Key.LWin) || Keyboard.IsKeyDown(Key.RWin)) mods |= ModifierKeys.Windows;
        return mods;
    }

    public static Decision Read(KeyEventArgs e, CaptureMode mode, out HotkeyBinding value, Func<string, bool>? accept = null)
    {
        var result = Decide(Resolve(e.Key, e.SystemKey, e.ImeProcessedKey, e.DeadCharProcessedKey),
                            CurrentModifiers(), mode, out value, accept);
        if (result != Decision.Pass) e.Handled = true;
        return result;
    }

    internal static string Token(Key key) => key switch
    {
        >= Key.D0 and <= Key.D9 => ((int)key - (int)Key.D0).ToString(),
        Key.Return => "Enter", Key.Capital => "CapsLock", Key.Snapshot => "PrintScreen",
        Key.Next => "PageDown", Key.Prior => "PageUp", _ => key.ToString()
    };

    public static bool CanHold(Key key) => key is Key.CapsLock or >= Key.F1 and <= Key.F24;

    internal static bool IsPrefixCandidate(Key key) => IsMain(key) && key is not (Key.Tab or Key.Escape);

    private static bool IsMain(Key key) =>
        Enum.IsDefined(key) && key is not (Key.None or Key.System or Key.ImeProcessed or Key.DeadCharProcessed
            or Key.LeftCtrl or Key.RightCtrl or Key.LeftShift or Key.RightShift
            or Key.LeftAlt or Key.RightAlt or Key.LWin or Key.RWin)
        && KeyInterop.VirtualKeyFromKey(key) is > 0 and < 255
        && KeyInterop.KeyFromVirtualKey(KeyInterop.VirtualKeyFromKey(key)) == key;

    // Bind SelectedItem to Key. Filter by the application's parser and execution backend.
    public static IEnumerable<Key> Choices(Func<Key, bool> supported) =>
        Enumerable.Range('0', 10).Concat(Enumerable.Range('A', 26)).Concat(Enumerable.Range(1, 254))
            .Select(KeyInterop.KeyFromVirtualKey).Distinct().Where(IsMain).Where(supported);

    // Compatibility preset for callers that used allowPrefix before explicit key lists.
    internal static Key[] DefaultPrefixes() =>
        [Key.CapsLock, .. Enumerable.Range((int)Key.F1, 24).Select(code => (Key)code)];

    public static bool ValidGlobal(HotkeyBinding b, bool allowBare, bool allowPrefix) =>
        ValidGlobal(b, allowBare, allowPrefix ? DefaultPrefixes() : null);

    // Apply to the assembled picker value and imported bindings too. Prefix requires a separate backend.
    public static bool ValidGlobal(HotkeyBinding b, bool allowBare = false, Key[]? prefixKeys = null, bool allowPrefix = false)
    {
        if (allowPrefix) prefixKeys ??= DefaultPrefixes();
        if (!IsMain(b.Main) || !Enum.IsDefined(b.Prefix) || (uint)b.Mods > 15) return false;
        if (Groups.Any(g => (b.Side & (g.L | g.R)) != 0 && !b.Mods.HasFlag(g.Mod))) return false;
        if (b.Prefix != Key.None && (prefixKeys?.Contains(b.Prefix) != true || !IsPrefixCandidate(b.Prefix) || b.Main == b.Prefix)) return false;
        if (b.Prefix == Key.None && b.Mods == ModifierKeys.None && !allowBare) return false;
        return (b.Mods, b.Main) switch
        {
            (ModifierKeys.Alt, Key.F4 or Key.Tab or Key.Escape or Key.Space) => false,
            (var mods, Key.Escape) when mods == ModifierKeys.Control || mods == (ModifierKeys.Control | ModifierKeys.Shift) => false,
            _ => true
        };
    }

    public static Decision Decide(Key key, ModifierKeys mods, CaptureMode mode, out HotkeyBinding value, Func<string, bool>? accept = null)
    {
        value = default;
        if (key == Key.Tab && (mode == CaptureMode.MainKey || (mods & ~ModifierKeys.Shift) == 0))
            return Decision.Pass;
        if (key == Key.Escape) return Decision.Cancel;
        if (!IsMain(key)) return Decision.Wait;
        var candidate = new HotkeyBinding(mode == CaptureMode.MainKey ? ModifierKeys.None : mods, key);
        if (mode is CaptureMode.Global or CaptureMode.AllowBare)
        {
            if (mods == ModifierKeys.None && key == Key.Enter) return Decision.Pass;
            if (mods == ModifierKeys.None && key is Key.Back or Key.Delete) return Decision.Clear;
            if (!ValidGlobal(candidate, mode == CaptureMode.AllowBare)) return Decision.Reject;
        }
        if (mode == CaptureMode.Send && accept != null && !accept(candidate.ToString())) return Decision.Reject;
        value = candidate;
        return Decision.Select;
    }
}

// One foreground capture. The host owns registrations and supplies a reversible pause lease.
internal sealed class HotkeySession : IDisposable
{
    private readonly HashSet<Key> held, swallowed = [];
    private readonly bool full, sides, bare;
    private readonly Key[] prefixes;
    private IDisposable? pause;
    private bool disposed, finishing;
    private volatile bool detached;
    internal bool Detached => detached;
    internal void Detach() => detached = true;
    internal bool NavigateBack { get; private set; }
    internal Key Prefix { get; private set; }
    internal HotkeyBinding? Result { get; private set; }
    internal bool Rejected { get; private set; }
    internal bool Finished => finishing && swallowed.Count == 0 && !disposed;

    internal HotkeySession(IEnumerable<Key> initial, bool full, bool prefixes, bool sides, bool bare,
        Func<IDisposable>? suspend)
        : this(initial, full, prefixes ? HotkeyCapture.DefaultPrefixes() : Array.Empty<Key>(), sides, bare, suspend) { }

    internal HotkeySession(IEnumerable<Key> initial, bool full, Key[] prefixes, bool sides, bool bare,
        Func<IDisposable>? suspend)
    {
        held = new(initial);
        this.full = full;
        this.prefixes = prefixes.ToArray();
        this.sides = sides;
        this.bare = bare;
        pause = suspend?.Invoke();
    }

    // Called once by the optional hook before its message loop starts.
    internal void Seed(IEnumerable<Key> keys)
    {
        held.Clear();
        held.UnionWith(keys);
    }

    internal bool Receive(Key key, bool down, bool native = false)
    {
        if (detached || Finished) return false;
        if (!down)
        {
            held.Remove(key);
            if (key == Prefix && !finishing) Prefix = Key.None;
            return swallowed.Remove(key);
        }
        if (!held.Add(key)) return swallowed.Contains(key);
        if (finishing) return swallowed.Add(key);
        var mods = ModifierKeys.None;
        var mask = Sides.None;
        foreach (var g in HotkeyCapture.Groups)
        {
            if (held.Contains(g.Left)) { mods |= g.Mod; mask |= g.L; }
            if (held.Contains(g.Right)) { mods |= g.Mod; mask |= g.R; }
        }
        if (key == Key.Tab && Prefix == Key.None && (!full || (mods & ~ModifierKeys.Shift) == 0))
        {
            // Only a fresh Tab can start navigation. Repeats retain the original decision above.
            if (!native || mods != ModifierKeys.Shift ||
                !(swallowed.Contains(Key.LeftShift) || swallowed.Contains(Key.RightShift))) return false;
            NavigateBack = finishing = true;
            swallowed.Add(key);
            return true;
        }
        swallowed.Add(key);
        if (key == Key.Escape) finishing = true;
        else if (full && Prefix == Key.None && mods == 0 && prefixes.Contains(key) && HotkeyCapture.IsPrefixCandidate(key))
            Prefix = key;
        else if (HotkeyCapture.Decide(key, mods, CaptureMode.MainKey, out var main) == Decision.Select
                 || key == Key.Tab && full)
        {
            var draft = full ? new HotkeyBinding(mods, key, Prefix, sides ? mask : Sides.None) : main;
            Rejected = full && !HotkeyCapture.ValidGlobal(draft, bare, prefixes);
            if (!Rejected) Result = draft;
            finishing = true;
        }
        return true;
    }

    public void Dispose()
    {
        Detach();
        disposed = true;
        var lease = pause;
        pause = null;
        lease?.Dispose();
    }
}
