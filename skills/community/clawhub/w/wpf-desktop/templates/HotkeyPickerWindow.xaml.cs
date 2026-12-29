#nullable enable
using System;
using System.Linq;
using System.Windows;
using System.Windows.Input;
using KeyEventArgs = System.Windows.Input.KeyEventArgs;

namespace DesktopInput;

public sealed class KeyLabel : System.Windows.Data.IValueConverter
{
    public object Convert(object value, Type type, object parameter, System.Globalization.CultureInfo culture) =>
        value is Key key ? HotkeyCapture.Label(key) : "";
    public object ConvertBack(object value, Type type, object parameter, System.Globalization.CultureInfo culture) =>
        throw new NotSupportedException();
}

internal partial class HotkeyPickerWindow : Window
{
    private readonly bool allowBare;
    private readonly Key[] prefixes;
    private readonly Func<IDisposable>? suspend;
    private HotkeySession? session;
    private long generation;
    private IDisposable? inputSource = null;
    partial void StartOptionalInput(HotkeySession active);
    private Sides side;
    private bool loading = true;
    private string? resumeError;
    private readonly Func<HotkeyBinding, string?>? validate;
    internal HotkeyBinding? Result { get; private set; }

    internal HotkeyPickerWindow(HotkeyBinding? current = null, bool allowPrefix = false,
        bool allowBare = false, Func<Key, bool>? supported = null,
        Func<HotkeyBinding, string?>? validate = null, Func<IDisposable>? suspend = null,
        bool allowSides = false, Key[]? prefixKeys = null)
    {
        if (allowPrefix) prefixKeys ??= HotkeyCapture.DefaultPrefixes();
        InitializeComponent();
        this.allowBare = allowBare;
        this.validate = validate;
        this.suspend = suspend;
        Separate.Visibility = allowSides ? Visibility.Visible : Visibility.Collapsed;
        if (current is {Side: not Sides.None} && !allowSides)
            throw new ArgumentException("Enable side-specific modifiers to edit this binding.", nameof(current));
        Separate.IsChecked = current is {Side: not Sides.None};
        Full.IsChecked = Separate.IsChecked;
        Deactivated += (_, _) => Stop();
        Closed += (_, _) => Stop();
        Capture.Unloaded += (_, _) => Stop();
        Capture.IsVisibleChanged += (_, _) => { if (!Capture.IsVisible) Stop(); };
        Activated += (_, _) => { if (Capture.IsKeyboardFocused) Start(); };
        var keys = HotkeyCapture.Choices(supported ?? (_ => true)).ToArray();
        Main.ItemsSource = keys;
        prefixes = keys.Where(k => prefixKeys?.Contains(k) == true && HotkeyCapture.IsPrefixCandidate(k)).ToArray();
        PrefixRow.Visibility = prefixes.Length > 0 ? Visibility.Visible : Visibility.Collapsed;
        Prefix.ItemsSource = prefixes.Prepend(Key.None).ToArray();
        Prefix.SelectedItem = current?.Prefix ?? Key.None;
        Main.SelectedItem = current?.Main;
        SetModifiers(current ?? default);
        if (current != null && (Main.SelectedIndex < 0 || Prefix.SelectedIndex < 0))
            throw new ArgumentException("Current binding cannot be represented by this picker.", nameof(current));
        loading = false;
        foreach (var box in new[] { Ctrl, Alt, Shift, Win })
            box.Click += (_, _) => {
                foreach (var g in HotkeyCapture.Groups)
                    if (!Modifiers.HasFlag(g.Mod)) side &= ~(g.L | g.R);
                RefreshKey();
            };
        Separate.Unchecked += (_, _) => { side = Sides.None; RefreshKey(); };
        Prefix.SelectionChanged += (_, _) => RefreshKey();
        RefreshKey();
    }

    private ModifierKeys Modifiers => (Ctrl.IsChecked == true ? ModifierKeys.Control : 0)
        | (Alt.IsChecked == true ? ModifierKeys.Alt : 0)
        | (Shift.IsChecked == true ? ModifierKeys.Shift : 0)
        | (Win.IsChecked == true ? ModifierKeys.Windows : 0);

    private void SetModifiers(HotkeyBinding binding)
    {
        Ctrl.IsChecked = binding.Mods.HasFlag(ModifierKeys.Control);
        Alt.IsChecked = binding.Mods.HasFlag(ModifierKeys.Alt);
        Shift.IsChecked = binding.Mods.HasFlag(ModifierKeys.Shift);
        Win.IsChecked = binding.Mods.HasFlag(ModifierKeys.Windows);
        side = binding.Side;
    }

    private HotkeyBinding Draft(Key key) => new(Modifiers, key, Prefix.SelectedItem is Key p ? p : Key.None, side);

    private void RefreshKey()
    {
        if (loading) return;
        Error.Text = resumeError ?? "";
        Capture.Text = Main.SelectedItem is Key key ? HotkeyCapture.Label(key) : "按下主键";
        Summary.Text = Main.SelectedItem is Key main ? Draft(main).ToString() : "";
    }

    private void Start()
    {
        if (session != null || resumeError != null || (IsLoaded && !IsActive)) return;
        long ticket = ++generation;
        try
        {
            var initial = HotkeyCapture.Choices(_ => true)
                .Concat(HotkeyCapture.Groups.SelectMany(g => new[] {g.Left, g.Right}))
                .Where(Keyboard.IsKeyDown);
            // Pausing host registrations can pump messages and move focus before it returns.
            var active = new HotkeySession(initial, Full.IsChecked == true, prefixes, Separate.IsChecked == true, allowBare, suspend);
            if (ticket != generation)
            {
                Resume(active);
                return;
            }
            session = active;
            StartOptionalInput(active);
            if (session != active) return;
            Capture.Text = Full.IsChecked == true ? "按下组合键" : "按下主键";
        }
        catch (Exception ex)
        {
            if (ticket != generation) return;
            Stop();
            Main.Focus();
            Error.Text = resumeError ?? ("录制不可用，请从列表选择。" + ex.Message);
        }
    }

    private void Stop()
    {
        generation++;
        var old = session;
        if (old == null) return;
        old.Detach();
        session = null;
        var source = inputSource;
        inputSource = null;
        try { source?.Dispose(); }
        catch (Exception ex)
        {
            Error.Text = resumeError = "停止录制失败。" + ex.Message;
            Capture.IsEnabled = false;
        }
        Resume(old);
        if (session == null) RefreshKey();
    }

    private void Resume(HotkeySession old)
    {
        try { old.Dispose(); }
        catch (Exception ex)
        {
            Error.Text = resumeError = "恢复原热键失败。" + ex.Message;
            Capture.IsEnabled = false;
        }
    }

    private void BeginCapture(object sender, KeyboardFocusChangedEventArgs e) => Start();
    private void EndCapture(object sender, KeyboardFocusChangedEventArgs e) => Stop();
    private void SelectionChangedMain(object sender, System.Windows.Controls.SelectionChangedEventArgs e) => RefreshKey();

    private void Record(object sender, KeyEventArgs e)
    {
        var active = session;
        if (active == null || inputSource != null) return;
        var key = HotkeyCapture.Resolve(e.Key, e.SystemKey, e.ImeProcessedKey, e.DeadCharProcessedKey);
        e.Handled = active.Receive(key, e.RoutedEvent == Keyboard.PreviewKeyDownEvent);
        UpdateCapture(active);
    }

    private void UpdateCapture(HotkeySession active)
    {
        if (active != session) return;
        if (!active.Finished)
        {
            Capture.Text = active.Result?.ToString() ?? (active.Prefix == Key.None
                ? Full.IsChecked == true ? "按下组合键" : "按下主键"
                : HotkeyCapture.Token(active.Prefix) + "+…");
            return;
        }
        var expected = generation + 1;
        Stop();
        if (generation != expected || resumeError != null) return;
        Main.Focus();
        if (session != null || resumeError != null) return;
        if (active.Rejected) Error.Text = "请检查修饰键、前缀和系统保留组合。";
        if (active.Result is not { } binding) return;
        if (!Main.Items.Contains(binding.Main) || !Prefix.Items.Contains(binding.Prefix))
        {
            Error.Text = "此按键不可用。";
            return;
        }
        if (Full.IsChecked == true)
        {
            Prefix.SelectedItem = binding.Prefix;
            SetModifiers(binding);
        }
        Main.SelectedItem = binding.Main;
        RefreshKey();
    }

    internal HotkeyBinding? ReadDraft()
    {
        if (resumeError != null) return null;
        if (Main.SelectedItem is not Key key) { Error.Text = "请选择主键。"; return null; }
        var draft = Draft(key);
        Error.Text = HotkeyCapture.ValidGlobal(draft, allowBare, prefixes)
            ? validate?.Invoke(draft) ?? ""
            : "请检查修饰键、前缀和系统保留组合。";
        return Error.Text.Length == 0 ? draft : null;
    }

    private void Accept(object sender, RoutedEventArgs e)
    {
        if (ReadDraft() is not { } draft) return;
        Result = draft;
        DialogResult = true;
    }
}
