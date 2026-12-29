using DesktopInput;
using System.Windows;
using System.Windows.Input;
using System.Windows.Controls;
using System.Windows.Interop;
using System.Windows.Threading;
using System.Runtime.InteropServices;
using System.ComponentModel;
using System.IO;

// Private, non-input desktop only. Never use SendInput here.
internal static class Probe
{
    [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] static extern short GetKeyState(int vk);
    [DllImport("user32.dll", SetLastError=true)] static extern bool GetGUIThreadInfo(uint tid, ref Info info);
    [StructLayout(LayoutKind.Sequential)]
    struct Info
    {
        internal int Size, Flags;
        internal nint Active, Focus, Capture, Menu, Move, Caret;
        internal int L,T,R,B;
    }

    internal sealed class Adapter(string desktop, uint uiThread) : PickerHook.INative
    {
        private readonly PickerHook.Windows windows = new();
        private Dispatcher? worker;
        private readonly List<Thread> threads = [];
        internal bool AllStopped => threads.TrueForAll(t => !t.IsAlive);
        private PickerHook.Callback? callback;
        internal int Installs, Removes;
        internal nint Handle;

        public nint Foreground()
        {
            var info = new Info { Size=Marshal.SizeOf<Info>() };
            if(!GetGUIThreadInfo(uiThread, ref info)) throw new Win32Exception();
            return info.Active;
        }

        public nint Install(PickerHook.Callback proc)
        {
            PrivateDesktop.Check(desktop);
            Check(Handle == 0, "overlapping install");
            worker = Dispatcher.CurrentDispatcher;
            threads.Add(Thread.CurrentThread);
            callback = proc;
            Handle = windows.Install(proc);
            Installs++;
            return Handle;
        }

        public void Remove(nint hook)
        {
            Check(hook == Handle && worker!.CheckAccess(), "wrong hook or thread");
            windows.Remove(hook);
            Handle = 0;
            Interlocked.Increment(ref Removes);
            callback = null;
        }

        public IEnumerable<Key> Held() => windows.Held();
        public nint Next(int code, nint message, nint data) => windows.Next(code,message,data);

        // Feed only the registered callback. Windows delivers no physical events on this desktop.
        internal void Edge(int vk, bool down)
        {
            var dispatcher = worker ?? throw new Exception("no worker");
            dispatcher.Invoke(() =>
            {
                nint data=Marshal.AllocHGlobal(24);
                try
                {
                    Marshal.Copy(new int[]{vk,0,down ? 16 : 144,0,0,0},0,data,6);
                    Check(callback!(0, down ? 0x100 : 0x101, data)==1, $"edge passed {vk} {down}");
                }
                finally { Marshal.FreeHGlobal(data); }
            });
        }
    }

    internal static Adapter Native = null!;
    static void Log(string message) => File.AppendAllText("probe.log",message+Environment.NewLine);
    static void Check(bool ok,string what)
    {
        if (!ok) throw new Exception(what);
    }
    static async Task Until(Func<bool> test,string what)
    {
        var end=Environment.TickCount64+2500;
        do
        {
            await Task.Delay(20);
            if(test()) return;
        } while(Environment.TickCount64<end);
        throw new TimeoutException(what);
    }
    sealed class Lease(Action resume) : IDisposable { public void Dispose() => resume(); }

    static async Task Test(HotkeyPickerWindow ui, Func<int> pauses)
    {
        var other = new Window { Width=240, Height=120, Content=new TextBox(), ShowInTaskbar=false };
        var hwnd = new WindowInteropHelper(ui).Handle;
        bool Clean() => Native.Handle==0 && Native.Installs==Native.Removes && pauses()==0 && Native.AllStopped;
        async Task Begin()
        {
            ui.Activate();
            ui.Capture.Focus();
            await Until(()=>Native.Foreground()==hwnd && ui.Capture.IsKeyboardFocused && Native.Handle!=0 && pauses()==1,
                "capture failed " + ui.Error.Text);
        }
        try
        {
            ui.Full.IsChecked=true;
            await Begin();
            int caps=GetKeyState(0x14)&1;
            Native.Edge(0x14,true);
            Native.Edge(0x14,true);
            Native.Edge(65,true);
            Native.Edge(65,true);
            await Until(()=>ui.Capture.Text=="CapsLock+A","preview");
            Native.Edge(0x14,false);
            Check(!Clean() && ui.Main.SelectedIndex<0,"committed before last release");
            Native.Edge(65,false);
            await Until(()=>Clean() && ui.Main.IsKeyboardFocusWithin,"completion");
            Check(ui.ReadDraft()?.ToString()=="CapsLock+A" && (GetKeyState(0x14)&1)==caps,"CapsLock");
            Log("PASS CapsLock+A synthetic callback, repeat, prefix released first, native unhook");
            await Begin();
            Native.Edge(0x14,true);
            Native.Edge(66,true);
            Native.Edge(66,false);
            Check(Native.Handle!=0 && pauses()==1, "early unhook before CapsLock release");
            Native.Edge(0x14,false);
            await Until(()=>Clean() && ui.ReadDraft()?.ToString()=="CapsLock+B","CapsLock released last");
            Check((GetKeyState(0x14)&1)==caps,"lock state changed");
            Log("PASS CapsLock released last");
            await Begin();
            Native.Edge(16,true);
            Native.Edge(9,true);
            Native.Edge(9,false);
            Check(!Clean(),"early Shift release");
            Native.Edge(16,false);
            await Until(()=>Clean() && ui.Full.IsKeyboardFocused,"Shift+Tab focus is " + Keyboard.FocusedElement);
            Log("PASS Shift+Tab actual WPF focus moved back to Full");
            await Begin();
            Native.Edge(0x14,true);
            Native.Edge(68,true);
            other.Show();
            other.Activate();
            ((TextBox)other.Content).Focus();
            await Until(()=>Clean() && other.IsActive && Native.Foreground()==new WindowInteropHelper(other).Handle,"deactivation");
            Check(ui.ReadDraft()?.ToString()=="CapsLock+B","stale commit");
            Log("PASS switch to second HWND while holding keys, abandoned draft, released pause");
            await Begin();
            Native.Edge(0x71,true);
            ui.Main.Focus();
            await Until(()=>Clean() && ui.Main.IsKeyboardFocusWithin,"lost focus");
            Check(ui.ReadDraft()?.ToString()=="CapsLock+B","stale preview");
            Log("PASS control focus loss");
            await Begin();
            Native.Edge(0x71,true);
            Native.Edge(69,true);
            Native.Edge(69,false);
            Native.Edge(0x71,false);
            // Keep the UI dispatcher busy until the worker removes its hook.
            Check(SpinWait.SpinUntil(()=>Volatile.Read(ref Native.Removes)==Native.Installs,2000), "hook did not exit");
            other.Activate();
            await Until(()=>Clean() && other.IsActive,"switch after release");
            Check(ui.ReadDraft()?.ToString()=="CapsLock+B","late callback overwrote draft");
            Log("PASS second HWND activated before queued result was applied");
            await Begin();
            Native.Edge(17,true);
            Native.Edge(67,true);
            Native.Edge(67,false);
            Native.Edge(17,false);
            await Until(()=>Clean() && ui.ReadDraft()?.ToString()=="Ctrl+C","next session");
            Log("PASS subsequent Ctrl+C, no previous prefix");
            await Begin();
            Native.Edge(0x14,true);
            ui.Close();
            Check(Clean(), "close cleanup");
            Log($"PASS close, native installations={Native.Installs} removals={Native.Removes} pending pauses={pauses()} all workers stopped={Native.AllStopped}");
        }
        finally { other.Close(); }
    }

    [STAThread] static int Main(string[] args)
    {
        try
        {
            if(args.Length==0) return PrivateDesktop.Run();
            PrivateDesktop.Check(args.Single());
            Log("Private desktop verified. Real native hook and WPF windows. Simulated callback input.");
            Native = new Adapter(args.Single(),GetCurrentThreadId());
            var app = new Application {ShutdownMode=ShutdownMode.OnExplicitShutdown};
            int pauses=0;
            var ui = new HotkeyPickerWindow(prefixKeys:[Key.F2, Key.CapsLock], suspend:()=>{pauses++; return new Lease(()=>pauses--);})
                {UseSystemHook=true};
            async void Ready(object? sender,EventArgs args)
            {
                ui.ContentRendered -= Ready;
                try { await Test(ui,()=>pauses); app.Shutdown(0); }
                catch(Exception ex){Log(ex.ToString());app.Shutdown(1);}
            }
            ui.ContentRendered += Ready;
            return app.Run(ui);
        }
        catch(Exception ex){Log(ex.ToString());return 1;}
    }
}
