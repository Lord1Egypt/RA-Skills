#Requires -Version 5.1
[CmdletBinding()]
param(
    [Parameter(Mandatory)][int]$ProcessId,
    [long]$Hwnd,
    [Parameter(Mandatory)][ValidateNotNullOrEmpty()][string]$ActionId,
    [Parameter(Mandatory)][ValidateNotNullOrEmpty()][string]$TitleId,

    [switch]$Json
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes,WindowsBase
if (-not ('WindowMeasurement' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class WindowMeasurement {
    [StructLayout(LayoutKind.Sequential)] struct Rect { public int l,t,r,b; }
    [StructLayout(LayoutKind.Sequential)] struct Info { public int size; public Rect screen,work; public int flags; }
    [DllImport("user32.dll")] public static extern IntPtr SetThreadDpiAwarenessContext(IntPtr context);
    [DllImport("user32.dll")] public static extern uint GetDpiForWindow(IntPtr hwnd);
    [DllImport("user32.dll")] static extern IntPtr MonitorFromWindow(IntPtr hwnd, int mode);
    [DllImport("user32.dll")] static extern bool GetMonitorInfo(IntPtr monitor, ref Info info);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr hwnd);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr hwnd);
    [DllImport("dwmapi.dll")] static extern int DwmGetWindowAttribute(IntPtr hwnd,int attr,out Rect rect,int size);
    public static int[] Bounds(IntPtr hwnd, bool work) {
        if (IsIconic(hwnd) || !IsWindowVisible(hwnd)) throw new Exception("Window minimized or hidden");
        Rect r;
        if (work) {
            Info i = new Info { size=Marshal.SizeOf(typeof(Info)) };
            if (!GetMonitorInfo(MonitorFromWindow(hwnd,0), ref i)) throw new Exception("No monitor");
            r=i.work;
        } else if (DwmGetWindowAttribute(hwnd,9,out r,16)!=0) throw new Exception("DWM frame unavailable");
        if (r.r<=r.l || r.b<=r.t) throw new Exception("Empty bounds");
        return new int[]{r.l,r.t,r.r,r.b};
    }
}
'@
}
function Find-Control([string]$Id) {
    $filter = [Windows.Automation.PropertyCondition]::new([Windows.Automation.AutomationElement]::AutomationIdProperty, $Id)
    $found = $root.FindAll([Windows.Automation.TreeScope]::Descendants, $filter)
    if ($found.Count -ne 1 -or $found[0].Current.ProcessId -ne $ProcessId) { throw "Expected one process-local UIA control: $Id" }
    return $found[0]
}
function Get-ControlRect($Control) {
    $info = $Control.Current
    $box = $info.BoundingRectangle
    if ($info.IsOffscreen -or $box.IsEmpty -or $box.Width -le 0 -or $box.Height -le 0) { throw 'No visible control bounds' }
    return @($box.Left,$box.Top,$box.Right,$box.Bottom)
}
$handle = (Get-Process -Id $ProcessId).MainWindowHandle
if ($Hwnd) { $handle = [IntPtr]$Hwnd }
if (!$handle.ToInt64()) { throw 'No main window, specify -Hwnd' }
$prior = [WindowMeasurement]::SetThreadDpiAwarenessContext([IntPtr](-4))
if (!$prior.ToInt64()) { throw 'Cannot enter physical pixel context' }
try {
    $root = [Windows.Automation.AutomationElement]::FromHandle($handle)
    if ($root.Current.ProcessId -ne $ProcessId) { throw 'Unexpected window owner' }
    $frame = [WindowMeasurement]::Bounds($handle,$false)
    $area = [WindowMeasurement]::Bounds($handle,$true)
    $action = Find-Control $ActionId
    $bounds = Get-ControlRect $action
    $key = "$ProcessId-$handle-$ActionId"
    $title = Get-ControlRect (Find-Control $TitleId)
    $records = @(@{kind='window';id=$key;workArea=$area;title=$title;primary=$bounds})
    if ($root.Current.ProcessId -ne $ProcessId -or ($frame -join ',') -ne ([WindowMeasurement]::Bounds($handle,$false) -join ',')) {
        throw 'Window changed during sampling'
    }
} finally {
    [void][WindowMeasurement]::SetThreadDpiAwarenessContext($prior)
}
$data = ConvertTo-Json -InputObject $records -Depth 6 -Compress
if ($Json) { $data; return }
$temp = [IO.Path]::GetTempFileName()
try {
    [IO.File]::WriteAllText($temp,$data)
    & node (Join-Path $PSScriptRoot 'check-controls.mjs') $temp
    if ($LASTEXITCODE) { throw "Window check failed ($LASTEXITCODE)" }
} finally { Remove-Item -LiteralPath $temp }
