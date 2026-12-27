#Requires -Version 5.1
[CmdletBinding()]
param(
    [Parameter(Mandatory)][int]$ProcessId,
    [long]$Hwnd,
    [Parameter(Mandatory)][ValidateNotNullOrEmpty()][string]$ActionId,
    [string]$TitleId,
    [ValidateSet('Left','Right')][string]$Half,
    [ValidateSet('TopLeft','TopRight','BottomLeft','BottomRight')][string]$Anchor,
    [ValidateRange(1,120)][int]$Seconds=10,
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
    if ($TitleId) {
        $wait = [Diagnostics.Stopwatch]::StartNew()
        while (!$action.Current.HasKeyboardFocus -and $wait.Elapsed.TotalSeconds -lt $Seconds) {
            Start-Sleep -Milliseconds 80
        }
    }
    $bounds = Get-ControlRect $action
    $key = "$ProcessId-$handle-$ActionId"
    $current = $action.Current
    $records = @(@{kind='probe';id=$key;pid=$ProcessId;observedPid=$current.ProcessId;control=$ActionId
        observedControl=$current.AutomationId;visible=!$current.IsOffscreen;boundsApi='DWMWA_EXTENDED_FRAME_BOUNDS'})
    if ($TitleId) {
        $title = Get-ControlRect (Find-Control $TitleId)
        if (!$current.HasKeyboardFocus) { throw 'Focus the action via keyboard before sampling layout' }
        $records += @{kind='layout';id=$key;area=$area;title=$title;action=$bounds;dpi=[WindowMeasurement]::GetDpiForWindow($handle)
            actionId=$ActionId;keyboardStops=@($current.AutomationId)}
    }
    if ($Half) {
        $zone = $area.Clone()
        $mid = [Math]::Floor(($area[0]+$area[2])/2)
        if ($Half -eq 'Left') { $zone[2]=$mid } else { $zone[0]=$mid }
        $records += @{kind='snap';id=$key;zone=$zone;dwm=$frame}
    }
    if ($root.Current.ProcessId -ne $ProcessId -or ($frame -join ',') -ne ([WindowMeasurement]::Bounds($handle,$false) -join ',')) {
        throw 'Window changed during sampling'
    }
    if ($Anchor) {
        Write-Verbose 'Ready for move and resize'
        $wait = [Diagnostics.Stopwatch]::StartNew()
        $moved = $null
        $settled = $null
        $width = $frame[2]-$frame[0]
        $height = $frame[3]-$frame[1]
        while ($wait.Elapsed.TotalSeconds -lt $Seconds) {
            Start-Sleep -Milliseconds 100
            $box = [WindowMeasurement]::Bounds($handle,$false)
            $dw = $box[2]-$box[0]-$width
            $dh = $box[3]-$box[1]-$height
            if (!$dw -and !$dh) {
                if (($box -join ',') -ne ($frame -join ',')) { $moved = $box }
            } elseif ($moved) {
                Start-Sleep -Milliseconds 250
                if (($box -join ',') -eq ([WindowMeasurement]::Bounds($handle,$false) -join ',')) {
                    $settled = $box
                    break
                }
            }
        }
        if (!$settled -or $root.Current.ProcessId -ne $ProcessId) { throw 'Expected same-window move then resize' }
        $target = $frame.Clone()
        if ($Anchor -like '*Left') { $target[2]+=$dw } else { $target[0]-=$dw }
        if ($Anchor -like 'Top*') { $target[3]+=$dh } else { $target[1]-=$dh }
        $records += @{kind='anchor';id=$key;area=$area;initial=$frame;moved=$moved;resized=$settled;expected=$target}
    }
} finally {
    [void][WindowMeasurement]::SetThreadDpiAwarenessContext($prior)
}
$data = ConvertTo-Json -InputObject $records -Depth 6 -Compress
if ($Json) { $data; return }
$temp = [IO.Path]::GetTempFileName()
try {
    [IO.File]::WriteAllText($temp,$data)
    & node (Join-Path $PSScriptRoot 'check-observations.mjs') $temp
    if ($LASTEXITCODE) { throw "Window check failed ($LASTEXITCODE)" }
} finally { Remove-Item -LiteralPath $temp }
