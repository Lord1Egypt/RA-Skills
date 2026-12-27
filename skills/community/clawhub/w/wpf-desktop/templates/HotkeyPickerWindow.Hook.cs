#nullable enable
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Input;
using System.Windows.Interop;
using System.Windows.Threading;

namespace DesktopInput;

// Optional fourth file. No installation until the visible picker has keyboard focus.
internal partial class HotkeyPickerWindow
{
    internal bool UseSystemHook { get; init; }

    partial void StartOptionalInput(HotkeySession active)
    {
        if (!UseSystemHook) return;
        if (!IsActive || !Capture.IsKeyboardFocused)
            throw new InvalidOperationException("录制框尚未获得焦点。");
        var handle = new WindowInteropHelper(this).Handle;
        var native = new PickerHook.Windows();
        var hook = new PickerHook(handle, active, native, update =>
        {
            Dispatcher.BeginInvoke(DispatcherPriority.Input, new Action(() =>
            {
                if (session != active) return;
                if (!IsActive || !Capture.IsKeyboardFocused || native.Foreground() != handle)
                {
                    Stop();
                    return;
                }
                if (update.Error != null)
                {
                    Stop();
                    Main.Focus();
                    Error.Text = resumeError ?? ("录制失败，请从列表选择。" + update.Error.Message);
                }
                else if (update.Back)
                {
                    Stop();
                    Capture.MoveFocus(new TraversalRequest(FocusNavigationDirection.Previous));
                }
                else if (update.Done) UpdateCapture(active);
                else Capture.Text = update.Preview?.ToString() ??
                    (update.Prefix == Key.None ? "按下组合键" : HotkeyCapture.Token(update.Prefix) + "+…");
            }));
        });
        inputSource = hook;
        hook.Start();
    }
}

// Active for one shortcut only. The hook thread never waits for the UI or invokes application commands.
internal sealed class PickerHook : IDisposable
{
    internal readonly record struct Update(Key Prefix = Key.None, bool Done = false,
        bool Back = false, Exception? Error = null, HotkeyBinding? Preview = null);
    internal delegate nint Callback(int code, nint message, nint data);
    internal interface INative
    {
        nint Foreground();
        nint Install(Callback callback);
        void Remove(nint hook);
        IEnumerable<Key> Held();
        nint Next(int code, nint message, nint data);
    }

    private readonly nint owner;
    private readonly HotkeySession session;
    private readonly INative native;
    private readonly Action<Update> post;
    private readonly ManualResetEventSlim ready = new();
    private readonly Thread worker;
    private Dispatcher? pump;
    private Exception? failure, cleanupFailure;
    private volatile bool stopping;
    private bool started, disposed, done;

    internal PickerHook(nint owner, HotkeySession session, INative native, Action<Update> post)
    {
        this.owner = owner;
        this.session = session;
        this.native = native;
        this.post = post;
        worker = new Thread(Run) { IsBackground = true, Name = "WPF shortcut picker" };
    }

    internal void Start()
    {
        ObjectDisposedException.ThrowIf(disposed, this);
        if (started || owner == 0) throw new InvalidOperationException("Invalid shortcut capture session.");
        worker.Start();
        started = true;
        ready.Wait();
        if (failure != null) throw failure;
    }

    private void Run()
    {
        Callback callback = Receive;
        nint hook = 0;
        try
        {
            if (native.Foreground() != owner) throw new InvalidOperationException("选择窗口不在前台。");
            hook = native.Install(callback);
            if (hook == 0) throw new InvalidOperationException("无法安装键盘钩子。");
            if (native.Foreground() != owner) throw new InvalidOperationException("选择窗口已失去前台焦点。");
            session.Seed(native.Held());
            if (session.Detached || native.Foreground() != owner)
                throw new InvalidOperationException("初始化期间录制窗口失去焦点。");
            pump = Dispatcher.CurrentDispatcher;
            ready.Set();
            Dispatcher.Run();
            if (!stopping && !done && failure == null)
                throw new InvalidOperationException("键盘消息循环已退出。");
        }
        catch (Exception ex) { failure = ex; }
        finally
        {
            bool installed = ready.IsSet;
            try { if (hook != 0) native.Remove(hook); }
            catch (Exception ex)
            {
                cleanupFailure = ex;
                failure = failure == null ? ex : new AggregateException(failure, ex);
            }
            GC.KeepAlive(callback);
            ready.Set();
            if (installed && !stopping && !session.Detached)
                post(new Update(Done: done, Back: session.NavigateBack, Error: failure));
        }
    }

    internal static Key Translate(int vk, int scan, int flags) => vk switch
    {
        16 => scan == 0x36 ? Key.RightShift : Key.LeftShift,
        17 => (flags & 1) != 0 ? Key.RightCtrl : Key.LeftCtrl,
        18 => (flags & 1) != 0 ? Key.RightAlt : Key.LeftAlt,
        _ => KeyInterop.KeyFromVirtualKey(vk)
    };

    private nint Receive(int code, nint message, nint data)
    {
        if (!stopping && !session.Detached && !done && failure == null && pump != null &&
            code == 0 && data != 0 && message is 0x100 or 0x101 or 0x104 or 0x105)
        {
            try
            {
                // A focus transition can race either native query. Never suppress a late edge.
                if (native.Foreground() != owner || stopping || session.Detached)
                    return LoseFocus(code, message, data);
                var key = Translate(Marshal.ReadInt32(data), Marshal.ReadInt32(data, 4), Marshal.ReadInt32(data, 8));
                if (key != Key.None)
                {
                    var prefix = session.Prefix;
                    var previous = session.Result;
                    bool swallow = session.Receive(key, message is 0x100 or 0x104, native: true);
                    if (native.Foreground() != owner || stopping || session.Detached)
                        return LoseFocus(code, message, data);
                    if (session.Finished)
                    {
                        done = true;
                        pump.BeginInvokeShutdown(DispatcherPriority.Send);
                    }
                    else if (prefix != session.Prefix || previous != session.Result)
                        post(new Update(session.Prefix, Preview: session.Result));
                    if (swallow && !stopping && !session.Detached) return 1;
                }
            }
            catch (Exception ex)
            {
                failure = ex;
                pump.BeginInvokeShutdown(DispatcherPriority.Send);
            }
        }
        return native.Next(code, message, data);
    }

    private nint LoseFocus(int code, nint message, nint data)
    {
        failure = new InvalidOperationException("选择窗口已失去前台焦点。");
        pump!.BeginInvokeShutdown(DispatcherPriority.Send);
        return native.Next(code, message, data);
    }

    public void Dispose()
    {
        if (disposed) return;
        disposed = true;
        stopping = true;
        if (started)
        {
            if (pump is { HasShutdownStarted: false } dispatcher)
                dispatcher.BeginInvokeShutdown(DispatcherPriority.Send);
            worker.Join();
        }
        ready.Dispose();
        if (cleanupFailure != null) throw cleanupFailure;
    }

    internal sealed class Windows : INative
    {
        [DllImport("user32.dll")] private static extern nint GetForegroundWindow();
        [DllImport("user32.dll", SetLastError=true)] private static extern nint SetWindowsHookExW(int id, Callback proc, nint module, uint thread);
        [DllImport("user32.dll", SetLastError=true)] private static extern bool UnhookWindowsHookEx(nint hook);
        [DllImport("user32.dll")] private static extern nint CallNextHookEx(nint hook, int code, nint message, nint data);
        [DllImport("user32.dll")] private static extern short GetAsyncKeyState(int vk);
        [DllImport("kernel32.dll", SetLastError=true)] private static extern nint GetModuleHandleW(nint name);
        public nint Foreground() => GetForegroundWindow();
        public nint Install(Callback callback)
        {
            nint module = GetModuleHandleW(0);
            if (module == 0) throw new Win32Exception(Marshal.GetLastWin32Error());
            nint hook = SetWindowsHookExW(13, callback, module, 0);
            return hook != 0 ? hook : throw new Win32Exception(Marshal.GetLastWin32Error());
        }
        public void Remove(nint hook)
        {
            if (!UnhookWindowsHookEx(hook)) throw new Win32Exception(Marshal.GetLastWin32Error());
        }
        public IEnumerable<Key> Held()
        {
            for (int vk = 8; vk < 255; vk++)
            {
                if (vk is 16 or 17 or 18 || (GetAsyncKeyState(vk) & 0x8000) == 0) continue;
                var key = KeyInterop.KeyFromVirtualKey(vk);
                if (key != Key.None) yield return key;
            }
        }
        public nint Next(int code, nint message, nint data) => CallNextHookEx(0, code, message, data);
    }
}
