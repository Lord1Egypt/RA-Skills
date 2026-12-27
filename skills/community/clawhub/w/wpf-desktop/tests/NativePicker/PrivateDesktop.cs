using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Text;

static class PrivateDesktop
{
    [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)]
    struct StartupInfo
    {
        public int Size;
        public string? Reserved, Desktop, Title;
        public int X,Y,Width,Height,Cols,Rows,Fill,Flags;
        public short Show,ReservedCount;
        public nint Reserved2,Input,Output,Error;
    }
    [StructLayout(LayoutKind.Sequential)]
    struct ProcessInfo { public nint Process, Thread; public int Pid,Tid; }
    [DllImport("user32.dll", CharSet=CharSet.Unicode, SetLastError=true)] static extern nint CreateDesktop(string name,nint device,nint mode,int flags,uint access,nint sa);
    [DllImport("user32.dll")] static extern bool CloseDesktop(nint desktop);
    [DllImport("user32.dll")] static extern nint GetThreadDesktop(uint tid);
    [DllImport("user32.dll")] static extern nint OpenInputDesktop(int flags,bool inherit,uint access);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern bool GetUserObjectInformation(nint obj,int index,StringBuilder value,int size,out int needed);
    [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId();
    [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)] static extern bool CreateProcess(string exe,StringBuilder command,nint pa,nint ta,bool inherit,int flags,nint env,string? cwd,ref StartupInfo info,out ProcessInfo process);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(nint handle);
    [DllImport("kernel32.dll")] static extern int WaitForSingleObject(nint handle,int timeout);
    [DllImport("kernel32.dll")] static extern bool GetExitCodeProcess(nint handle,out int exit);
    [DllImport("kernel32.dll")] static extern bool TerminateProcess(nint process,int code);

    static string Name(nint handle)
    {
        var value = new StringBuilder(256);
        if(handle==0 || !GetUserObjectInformation(handle,2,value,512,out _)) throw new Exception("Cannot identify desktop");
        return value.ToString();
    }
    internal static void Check(string expected)
    {
        var input = OpenInputDesktop(0,false,1);
        try
        {
            if (!expected.StartsWith("PickerProbe-") || Name(GetThreadDesktop(GetCurrentThreadId())) != expected ||
                Name(input) == expected) throw new Exception("Not on a private non-input desktop");
        }
        finally { if(input!=0) CloseDesktop(input); }
    }
    internal static int Run()
    {
        var name="PickerProbe-"+Guid.NewGuid().ToString("N");
        var desk=CreateDesktop(name,0,0,0,0x00CF /* no desktop switch access */,0);
        if(desk==0) throw new Win32Exception();
        try
        {
            var info=new StartupInfo {Size=Marshal.SizeOf<StartupInfo>(), Desktop=name};
            string exe=Environment.ProcessPath!;
            if(!CreateProcess(exe,new StringBuilder($"\"{exe}\" {name}"),0,0,false,0,0,null,ref info,out var pi))
                throw new Win32Exception();
            CloseHandle(pi.Thread);
            try
            {
                if(WaitForSingleObject(pi.Process,25000)!=0)
                {
                    TerminateProcess(pi.Process,124);
                    throw new TimeoutException("Private WPF process timed out");
                }
                if(!GetExitCodeProcess(pi.Process,out int exit)) throw new Win32Exception();
                return exit;
            }
            finally { CloseHandle(pi.Process); }
        }
        finally { CloseDesktop(desk); }
    }
}
