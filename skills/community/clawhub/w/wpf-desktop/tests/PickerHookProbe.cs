using System.IO;
using DesktopInput;
using System.Runtime.InteropServices;
using System.Windows.Input;
using System.Windows.Threading;

// Test the real worker, dispatcher and callback, never the desktop hook.
internal static class PickerHookProbe
{
    private sealed class Fake : PickerHook.INative
    {
        internal nint Owner = 42;
        internal Action? DuringForeground;
        internal Action? DuringSeed;
        internal bool FailInstall, FailSeed, FailRemove, FailRead;
        internal int Installs, Removes, ThreadId;
        internal Key[] Initial = [];
        private PickerHook.Callback callback = null!;
        private Dispatcher dispatcher = null!;

        public nint Foreground()
        {
            var owner = Owner;
            DuringForeground?.Invoke();
            return FailRead ? throw new IOException("foreground") : owner;
        }

        public nint Install(PickerHook.Callback proc)
        {
            Installs++;
            if (FailInstall) throw new IOException("install");
            callback = proc;
            dispatcher = Dispatcher.CurrentDispatcher;
            ThreadId = Environment.CurrentManagedThreadId;
            return 91;
        }

        public void Remove(nint hook)
        {
            Check(hook == 91 && Environment.CurrentManagedThreadId == ThreadId);
            Removes++;
            if (FailRemove) throw new IOException("remove");
        }

        public IEnumerable<Key> Held()
        {
            DuringSeed?.Invoke();
            return FailSeed ? throw new IOException("seed") : Initial;
        }
        public nint Next(int code, nint message, nint data) => 73;

        internal nint KeyEvent(int vk, int message = 0x100, int code = 0, int scan = 0, int flags = 0)
        {
            return dispatcher.Invoke(() =>
            {
                var data = Marshal.AllocHGlobal(24);
                try
                {
                    Marshal.WriteInt32(data, vk);
                    Marshal.WriteInt32(data, 4, scan);
                    Marshal.WriteInt32(data, 8, flags);
                    return callback(code, message, data);
                }
                finally { Marshal.FreeHGlobal(data); }
            });
        }
    }

    private static void Check(bool ok, [System.Runtime.CompilerServices.CallerLineNumber] int line = 0)
    {
        if (!ok) throw new Exception("Hook test failed at " + line);
    }

    private static void ExpectFailure(Action run, string message)
    {
        try { run(); }
        catch (Exception ex) when (ex.Message == message) { return; }
        throw new Exception("Missing failure: " + message);
    }

    private sealed class Pause : IDisposable
    {
        internal bool Resumed;
        public void Dispose() => Resumed = true;
    }

    private static void CheckFocusLifetime()
    {
        var issues = new List<string>();
        void Focus(HotkeyPickerWindow picker, bool enter)
        {
            picker.Capture.RaiseEvent(new KeyboardFocusChangedEventArgs(Keyboard.PrimaryDevice, 0,
                enter ? null : picker.Capture, enter ? picker.Capture : null)
                { RoutedEvent = enter ? Keyboard.GotKeyboardFocusEvent : Keyboard.LostKeyboardFocusEvent });
        }
        var pause = new Pause();
        var ui = new HotkeyPickerWindow(suspend: () => pause);
        Focus(ui, true);
        ui.Capture.RaiseEvent(new System.Windows.RoutedEventArgs(System.Windows.FrameworkElement.UnloadedEvent));
        if (!pause.Resumed) issues.Add("unloaded control retained pause");
        ui.Close();

        var interrupted = new Pause();
        ui = new HotkeyPickerWindow(suspend: () => { Focus(ui, false); return interrupted; });
        Focus(ui, true);
        if (!interrupted.Resumed) issues.Add("focus lost during suspend left a session alive");
        ui.Close();

        var native = new Fake { Initial = [Key.Tab] };
        using (var session = new HotkeySession([], true, [Key.F2, Key.CapsLock], false, false, null))
        using (var hook = new PickerHook(42, session, native, _ => {}))
        {
            hook.Start();
            Check(native.KeyEvent(16) == 1);
            if (native.KeyEvent(9) != 73 || native.KeyEvent(9, 0x101) != 73)
                issues.Add("previously held Tab became swallowed");
        }
        native = new Fake();
        native.DuringSeed = () => native.Owner = 43;
        using (var session = new HotkeySession([], true, [Key.F2, Key.CapsLock], false, false, null))
        using (var hook = new PickerHook(42, session, native, _ => {}))
        {
            try { hook.Start(); issues.Add("foreground lost during seed"); }
            catch (InvalidOperationException) { Check(native.Removes == 1); }
        }
        native = new Fake();
        using (var session = new HotkeySession([], true, [Key.F2, Key.CapsLock], false, false, null))
        using (var hook = new PickerHook(42, session, native, _ => {}))
        {
            hook.Start();
            native.DuringForeground = () => native.Owner = 43;
            if (native.KeyEvent(0x14) != 73) issues.Add("foreground changed during callback");
        }
        if (issues.Count > 0) throw new Exception(string.Join(", ", issues));
    }

    internal static void Run()
    {
        CheckFocusLifetime();
        var defaultPicker = new HotkeyPickerWindow();
        Check(!defaultPicker.UseSystemHook);
        defaultPicker.Close();
        var lease = new Pause();
        var inactive = new HotkeyPickerWindow(suspend: () => lease) { UseSystemHook = true };
        inactive.Capture.RaiseEvent(new KeyboardFocusChangedEventArgs(Keyboard.PrimaryDevice, 0, null, inactive.Capture)
            { RoutedEvent = Keyboard.GotKeyboardFocusEvent });
        Check(lease.Resumed && inactive.Error.Text.Length > 0);
        inactive.Ctrl.IsChecked = true;
        inactive.Main.SelectedItem = Key.A;
        Check(inactive.ReadDraft()?.ToString() == "Ctrl+A");
        inactive.Close();
        Check(PickerHook.Translate(16, 0x36, 0) == Key.RightShift);
        Check(PickerHook.Translate(17, 0, 1) == Key.RightCtrl);
        Check(PickerHook.Translate(18, 0, 0) == Key.LeftAlt);
        Check(PickerHook.Translate(18, 0, 1) == Key.RightAlt);
        using var completed = new ManualResetEventSlim();
        PickerHook.Update final = default;
        var previews = new List<PickerHook.Update>();
        void Notify(PickerHook.Update update)
        {
            if (!update.Done && update.Error == null) { previews.Add(update); return; }
            final = update;
            completed.Set();
        }
        PickerHook.Update Wait()
        {
            Check(completed.Wait(3000));
            completed.Reset();
            return final;
        }
        HotkeySession Session() => new([], true, [Key.F2, Key.CapsLock], true, false, null);
        var native = new Fake { Owner = 43 };
        using (var session = Session())
        using (var hook = new PickerHook(42, session, native, Notify))
        {
            try { hook.Start(); throw new Exception("Expected foreground rejection"); }
            catch (InvalidOperationException) { Check(native.Installs == 0); }
        }
        native = new Fake();
        using (var session = Session())
        using (var hook = new PickerHook(42, session, native, Notify))
        {
            hook.Start();
            Check(native.ThreadId != Environment.CurrentManagedThreadId);
            Check(native.KeyEvent(65, code:-1) == 73 && native.KeyEvent(65, 0x200) == 73);
            Check(native.KeyEvent(0x14) == 1 && native.KeyEvent(0x14) == 1);
            Check(native.KeyEvent(17, 0x104, flags:1) == 1);
            Check(native.KeyEvent(65, flags:16) == 1);
            Check(native.KeyEvent(65, 0x101) == 1 && !completed.IsSet);
            Check(native.KeyEvent(17, 0x105, flags:1) == 1 && !completed.IsSet);
            Check(native.KeyEvent(0x14, 0x101) == 1);
            Check(Wait() is {Done:true, Error:null} && session.Result?.ToString() == "CapsLock+RCtrl+A");
        }
        Check(native.Removes == 1);
        // The candidate may be previewed, but completion waits for every suppressed release.
        previews.Clear();
        native = new Fake { Initial = [Key.RightCtrl] };
        using (var session = Session())
        using (var hook = new PickerHook(42, session, native, Notify))
        {
            hook.Start();
            Check(native.KeyEvent(65) == 1 && native.KeyEvent(65) == 1);
            Check(native.KeyEvent(17, 0x101, flags:1) == 73 && !completed.IsSet);
            Check(native.KeyEvent(66) == 1 && native.KeyEvent(65, 0x101) == 1 && !completed.IsSet);
            Check(native.KeyEvent(66, 0x101) == 1 && Wait().Done && session.Result?.ToString() == "RCtrl+A");
            Check(previews.Count == 1 && previews[0].Preview?.ToString() == "RCtrl+A");
        }
        previews.Clear();
        native = new Fake();
        using (var session = Session())
        using (var hook = new PickerHook(42, session, native, Notify))
        {
            hook.Start();
            Check(native.KeyEvent(0x71) == 1 && native.KeyEvent(65) == 1);
            Check(native.KeyEvent(0x71, 0x101) == 1 && !completed.IsSet);
            Check(native.KeyEvent(65, 0x101) == 1 && Wait().Done && session.Result?.ToString() == "F2+A");
            Check(previews.Count == 2 && previews[0].Prefix == Key.F2 && previews[1].Preview?.ToString() == "F2+A");
        }
        native = new Fake();
        using (var session = Session())
        using (var hook = new PickerHook(42, session, native, Notify))
        {
            hook.Start();
            Check(native.KeyEvent(0x14) == 1 && native.KeyEvent(65) == 1);
            native.Owner = 43;
            Check(native.KeyEvent(65, 0x101) == 73);
            Check(Wait() is { Done:false, Error:not null } && native.Removes == 1);
        }
        // A lost-focus notification can arrive before the native hook has been removed.
        native = new Fake();
        using (var session = Session())
        using (var hook = new PickerHook(42, session, native, Notify))
        {
            hook.Start();
            Check(native.KeyEvent(0x14) == 1);
            session.Detach();
            Check(native.KeyEvent(0x14, 0x101) == 73 && native.KeyEvent(65) == 73);
            Check(!completed.IsSet && session.Result == null);
        }
        native = new Fake { Initial = [Key.LeftCtrl] };
        using (var session = Session())
        using (var hook = new PickerHook(42, session, native, Notify))
        {
            hook.Start();
            Check(native.KeyEvent(17, 0x101) == 73);
            Check(native.KeyEvent(9) == 73 && native.KeyEvent(9, 0x101) == 73);
            Check(native.KeyEvent(16) == 1 && native.KeyEvent(9) == 1);
            Check(native.KeyEvent(16, 0x101) == 1 && !completed.IsSet);
            Check(native.KeyEvent(9, 0x101) == 1 && Wait().Back);
        }
        foreach (bool fail in new[] {false, true})
        {
            native = new Fake();
            using var session = Session();
            using var hook = new PickerHook(42, session, native, Notify);
            hook.Start();
            native.Owner = 43;
            native.FailRead = fail;
            Check(native.KeyEvent(65) == 73);
            Check(Wait().Error != null && session.Result == null && native.Removes == 1);
        }
        native = new Fake();
        using (var session = Session())
        using (var hook = new PickerHook(42, session, native, Notify))
        {
            hook.Start();
            Check(native.KeyEvent(27) == 1 && !completed.IsSet);
            Check(native.KeyEvent(27, 0x101) == 1 && Wait().Done && session.Result == null);
        }
        foreach (bool seed in new[] {false, true})
        {
            native = new Fake {FailInstall=!seed, FailSeed=seed};
            using var session = Session();
            using var hook = new PickerHook(42, session, native, Notify);
            ExpectFailure(hook.Start, seed ? "seed" : "install");
            Check(native.Removes == (seed ? 1 : 0));
        }
        foreach (bool fail in new[] {false, true})
        {
            native = new Fake {FailRemove=fail};
            using var session = Session();
            using var hook = new PickerHook(42, session, native, Notify);
            hook.Start();
            if (fail) ExpectFailure(hook.Dispose, "remove");
            else hook.Dispose();
            hook.Dispose();
            Check(native.Removes == 1 && !completed.IsSet);
        }
    }
}
