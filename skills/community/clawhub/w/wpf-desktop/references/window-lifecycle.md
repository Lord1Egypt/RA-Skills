# 启动、窗口与托盘

## 白闪

先用像素采样和首帧时间判断是背景擦除还是合成。确认合成问题才用 cloak。隐藏后复用需重新设置，未解除会导致隐形窗口。检查首次显示、隐藏、再次唤出和快速隐藏。

```csharp
[DllImport("dwmapi.dll")]
static extern int DwmSetWindowAttribute(IntPtr hwnd, int attr, ref int value, int size);
const int DWMWA_CLOAK = 13, DWMWA_CLOAKED = 14;   // 值见官方 DWMWINDOWATTRIBUTE 枚举

// 每个要防白闪的窗口调一次；同时覆盖首次开窗与 Hide() 复用。
static void EnableAntiFlash(Window window)
{
    void SetCloak(int on)
    {
        var hwnd = new WindowInteropHelper(window).Handle;
        if (hwnd != IntPtr.Zero) DwmSetWindowAttribute(hwnd, DWMWA_CLOAK, ref on, sizeof(int));
    }
    window.SourceInitialized += (_, _) => SetCloak(1);
    window.ContentRendered += (_, _) => { if (window.IsVisible) SetCloak(0); };
    window.IsVisibleChanged += (_, e) =>
    {
        if (e.NewValue is false) { SetCloak(1); return; } // 隐藏态不参与合成，为下次显示重设 cloak
        // 兜底：若复用显示未再触发 ContentRendered，在 ContextIdle 摘掉 cloak；期间再次隐藏则保持 cloak。
        window.Dispatcher.BeginInvoke(() => { if (window.IsVisible) SetCloak(0); }, DispatcherPriority.ContextIdle);
    };
}
```

用以下查询核对真实状态。

```csharp
[DllImport("dwmapi.dll")]
static extern int DwmGetWindowAttribute(IntPtr hwnd, int attr, out int value, int size);
DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, out int cloaked, sizeof(int));
```

## 失焦时自动隐藏的浮窗刚显示就消失

按时间记录 Show()、IsVisibleChanged、Deactivated、Hide() 和内容 Opacity。可见但透明时查动画是否在显示后重置起点。确实隐藏时查失焦回调，显示前启用必要保护，处理排队通知和结束保护时以 GetForegroundWindow() 核对前台。验证浮窗可输入且切换到其他应用时仍能收起。

## 托盘和性能

保持托盘图标身份稳定。若支持多份安装并存，可按规范化安装路径分配独立标识，验证同路径升级后身份不变、并行副本互不覆盖。单独测注册时用隔离 ID，退出后核对常驻图标。普通烟测不足以证明注册成功。

区分新进程、常驻首开和重复唤出。固定查询与窗口，对比不同列表规模的查询、重绑和布局耗时。核对重复刷新、虚拟化及索引初始化。预布局只处理实际首屏内容，避免提前创建窗口句柄。

```csharp
static void PrelayoutInitialContent(Window window, Size viewport)
{
    if (window.IsVisible || window.Content is not FrameworkElement view ||
        view.Visibility == Visibility.Collapsed ||
        !double.IsFinite(viewport.Width) || viewport.Width <= 0 ||
        !double.IsFinite(viewport.Height) || viewport.Height <= 0) return;

    view.Measure(viewport);
    view.Arrange(new Rect(viewport));
}
```

## 单实例与重开

重复启动通常转发后退出。仅明确重启交接时限时等待。互斥锁由持有线程释放，转发未确认时不能假定成功。

```csharp
private Mutex? _instanceMutex;
private bool _ownsInstance;

private bool TryOwnInstance(TimeSpan wait)
{
    _instanceMutex = new Mutex(false, @"Local\Xxx.App");
    try { _ownsInstance = _instanceMutex.WaitOne(wait); }
    catch (AbandonedMutexException) { _ownsInstance = true; }
    return _ownsInstance;
}

protected override void OnExit(ExitEventArgs e)
{
    try { base.OnExit(e); }
    finally
    {
        if (_ownsInstance) _instanceMutex!.ReleaseMutex();
        _instanceMutex?.Dispose();
    }
}
```

关闭后的窗口重新创建，隐藏的实例可以复用。区分系统拒绝激活与托盘菜单的前台移交。非模态取消显式关闭。意外退出时记录 Dispatcher、AppDomain 和未观察任务异常，追查 Shutdown 发起路径。

```csharp
private static void ShowRequestedWindow(Window window)
{
    if (!window.IsVisible) window.Show();
    if (window.WindowState == WindowState.Minimized)
        SystemCommands.RestoreWindow(window);
    else if (!window.IsActive)
        window.Activate();
}
```
