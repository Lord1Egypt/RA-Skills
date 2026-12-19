# 启动、窗口与托盘生命周期

## 窗口出现前白闪一下

先区分背景擦除和首帧合成：若白帧发生在 `WM_ERASEBKGND` 之前，修改背景刷无法解决。用像素采样和 `ContentRendered` 时间戳确认阶段。

检查窗口类的实际背景刷；如果已经是 `NULL_BRUSH`，不要继续用替换背景刷处理合成白帧。

若确认是首帧合成白闪，可在首帧就绪前 cloak；通过 `Hide()` 复用的窗口，`SourceInitialized` 只触发一次，需要在隐藏时重新 cloak，并在重新显示时同时覆盖 `ContentRendered` 与 `ContextIdle` 兜底（且在回调内确认 `IsVisible`，避免刚 `Show()` 又 `Hide()` 时把已隐藏窗口摘掉 cloak）：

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

cloak 的失败方向很不对称：没设上只是白闪照旧，设上没摘掉则会变成隐形窗口；`ContextIdle` 排在 `Render` 和 `Loaded` 之后，正常路径由 `ContentRendered` 先摘干净。验证要连着三态与快速隐藏一起看：首次显示 `cloaked=0` → 隐到托盘 `cloaked=1` → 再次显示 `cloaked=0`。读法用 `DWMWA_CLOAKED`（14），注意它的签名是 `out` 不是 `ref`：

```csharp
[DllImport("dwmapi.dll")]
static extern int DwmGetWindowAttribute(IntPtr hwnd, int attr, out int value, int size);
DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, out int cloaked, sizeof(int));
```

若已看见面板内容又看见底下的窗口，先查[透明度与失焦收起](#面板刚唤出就消失)。无边框透明窗口也可能发生这两种情况。

## 面板刚唤出就消失

在同一次唤出中按时间记录 `Show()`、`IsVisibleChanged`、`Deactivated` 和调用 `Hide()` 的位置，同时读取内容根元素的有效 `Opacity` 与当前前台 HWND。

- 窗口一直可见，但内容透明度从 1 回到 0 时，查入场动画是否在 `Show()` 后才设置起点。即时面板可直接显示最终状态。若需保留渐入，在显示前设置起点，分别复验首次和再次显示。
- 若记录到了 `Hide()`，沿触发它的失焦事件追查。已有前台切换保护的面板，应在 `Show()` 之前启用保护。处理排队的前台变更通知和结束保护时，用 `GetForegroundWindow()` 核对当前前台。复验面板能接收键盘输入，以及用户随即切换到其他应用时仍会按预期收起。

## 托盘图标不见了，快捷键仍能唤出窗口

1. **按可执行文件路径生成稳定的托盘 GUID。** Windows 会把托盘 GUID 绑定到注册它的 exe 路径。安装版、便携版和预览版共用写死的 GUID 时，换路径运行可能注册失败。使用 H.NotifyIcon 时，可保留 `TaskbarIcon` 默认按进程路径生成的 `Id`，同一路径重启仍可沿用通知区域设置。[微软文档](https://learn.microsoft.com/en-us/windows/win32/api/shellapi/ns-shellapi-notifyicondataw#troubleshooting)
2. **给 `--smoke` 的托盘图标独立 ID。** 自检绕过单实例检查后，仍可能和常驻实例使用同一个 exe。若自检确实要验证托盘注册，在创建图标前为它设置独立 ID，例如用 `TrayIcon.CreateUniqueGuidForProcessPath("smoke")`。从同一路径运行 `--smoke`，确认自检退出后常驻图标仍在且可操作。

## 第一次打开窗口要等一下，之后就很快

按[性能测量约定](https://github.com/rockbenben/aishort-skills/blob/main/skills/desktop-app-standard/references/verification-performance.md#性能测量约定)先确定瓶颈。若首次开窗主要耗在已经构造的正文视图布局上，可在用户打开前，用预计的客户区尺寸（DIP）预先布局这棵视图。初始 `Window.Visibility` 为 `Collapsed`，直接对窗口调用 `Measure` 和 `Arrange` 会跳过其子内容。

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

这个示例用于窗口直接持有且布局没有业务副作用的正文视图。若通过 Dispatcher 延后执行，回调只处理仍待首次显示的那一实例。`ApplicationIdle` 是调度优先级。比较时从实际唤出操作计到同一终点，并计入预布局对启动的影响。视图布局完成后仍有原生窗口创建和屏幕呈现的开销。[DispatcherPriority](https://learn.microsoft.com/en-us/dotnet/api/system.windows.threading.dispatcherpriority)

## 面板重复唤出时随条目数变慢

1. 固定窗口尺寸、行模板和查询，分别用小结果集和大结果集从正常入口反复打开同一窗口。首开单列，其余取中位数。记录查询完成、列表重新绑定、布局完成三个时刻，并统计一次唤出触发几次刷新。`UpdateLayout()` 后的时间戳只能说明布局已完成。报告按键到屏幕呈现的延迟还需要输入与呈现两端的观测。
2. 布局后，在计时区间外遍历索引，数出 `ItemContainerGenerator.ContainerFromIndex(i)` 非空的行容器。采样时保持滚动位置不动。若屏幕只容得下几行，容器数却随总条目同步增长，检查实际生效的 `ItemsPanel`、滚动模板和父容器是否给列表有限的视口高度。
3. 对数据绑定的 `ListBox` / `ListView`，用同一份数据单独对照虚拟化设置。典型配置是 `VirtualizingStackPanel`、`IsVirtualizing=True` 和 `ScrollViewer.CanContentScroll=True`。需要按像素滚动时用 `VirtualizingPanel.ScrollUnit=Pixel`。有效时，已创建的行数会接近可见行加缓存行。若耗时集中在查询或重复绑定，分别检查数据路径，以及程序选中分类后是否又显式调用了选择事件已触发的刷新。[WPF 控件性能指南](https://learn.microsoft.com/en-us/dotnet/desktop/wpf/advanced/optimizing-performance-controls)
4. 使用 `VirtualizationMode=Recycling` 时，滚到底再跳回开头，核对行内容、选中项、读屏名称和快捷键实际命中的条目。依赖结果顺序的快捷键编号应从当前结果映射取得。`AlternationIndex` 用于交替样式，容器回收后不能作为条目的绝对序号。

## 双击 exe 之后忙碌光标长时间旋转

普通重复启动时，将请求交给已有实例并退出。只有显式安排重启、需要接管正在退出的旧实例时，才按项目的交接时限等待。用于显示窗口的 `--show` 也可能来自普通快捷方式，应独立于接管信号。

应用已有单实例服务时沿用该入口。新接 WPF 具名互斥锁时，在 UI 线程启动期间调用下例一次，使所有权保持到正常退出和清理完成。名称沿用应用已有的标识和作用域，`Local\` 表示每个 Windows 登录会话各一份。正常启动及烟测分流见[启动示例](dev-switches.md)。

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

`WaitOne` 报告互斥锁被遗弃时，调用线程已经取得所有权。如果应用有中断写入的恢复流程，在继续使用相应数据前执行它。正常退出时由获得锁的线程释放。[.NET Mutex](https://learn.microsoft.com/en-us/dotnet/api/system.threading.mutex)

普通重复启动若早于首个实例的接收端就绪，沿用有时限的转发或重试，以接收结果判定是否送达。显式重启接管超时时报告交接失败。改动这两条路径时，分别核对重复打开只执行一次请求、旧实例退出后只有一个新实例进入初始化。

## 冷启动慢，耗时却不在磁盘

先按 [分段计时](dev-switches.md#分段计时探针定位启动耗时) 区分配置读取、第三方库首次初始化、索引构建、窗口构造和呈现。词典等库可能在第一次函数调用时加载大量内置数据，不能仅凭函数名将它算成磁盘或业务计算开销。

若测量支持后台初始化，保留三个契约：

- UI 与低级键鼠钩子回调不阻塞等待。低级钩子超时可能被系统静默移除，重活移到工作线程。[Windows 低级键盘钩子](https://learn.microsoft.com/windows/win32/winmsg/lowlevelkeyboardproc)
- 未完成的索引不返回“未找到”。使用异步就绪状态，或由可等待的后台调用方等待完整结果；UI 可显示加载态并在完成后重查。
- 后台异常传回既有错误提示与恢复流程，不能只吞异常并返回空库。

优化后重测用户实际感知的入口，例如热键呼出、重复启动和首次开窗。是否继续优化由收益决定，不把某台机器的耗时当成框架下限。

## 点了「设置」，窗口偶尔没到最前面

用 `GetForegroundWindow()` 和重复 A/B 试验区分托盘菜单关闭时的前台移交、系统拒绝激活与应用回归。先验证 `Show` / `Activate` / `Focus` 的实际路径；重试应有上限，并在用户切换应用或窗口关闭后停止。

若已有实现用短暂切换 topmost 提高 z 序，保留以下边界。它只能改变层叠位置，不能证明获得键盘焦点，也不应在缺少复现时默认添加：

```csharp
// 只在「彻底抢输」这条分支跑，正常抢到前台时完全不执行
static void RaiseAboveBlocker(Window w, IntPtr hwnd, IntPtr blocker)
{
    if (hwnd == IntPtr.Zero || w.Topmost) return;          // ① 置顶窗口一律跳过
    var fg = GetForegroundWindow();
    if (fg == hwnd || fg != blocker) return;               // ② 只压过一开始那个对手
    const uint f = SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE;
    SetWindowPos(hwnd, HWND_TOPMOST,   0, 0, 0, 0, f);
    SetWindowPos(hwnd, HWND_NOTOPMOST, 0, 0, 0, 0, f);
}
// ③ 调用点：gaveUp 要单独判，不能跟着整个退出分支走
if (gaveUp && stable == 0) RaiseAboveBlocker(w, live, blocker);
```

示例中的 `blocker` 是开始激活时的前台窗口，`stable` 是连续确认次数，`gaveUp` 表示真正超时。不要改变本来置顶的窗口，不盖住用户后来切入的第三个应用，也不把窗口关闭等退出原因当成超时。按 [间歇性问题验证](dev-switches.md#间歇性问题跑-n-轮记比分) 复测；无法稳定复现时保留不确定性。

## 应用突然消失，没留下任何日志

WPF 默认在 UI 线程抛出未捕获异常时直接退进程，用户只看到窗口凭空消失。三个入口都要挂：

```csharp
DispatcherUnhandledException                // UI 线程
AppDomain.CurrentDomain.UnhandledException  // 其他线程
TaskScheduler.UnobservedTaskException       // 没有 await 的 Task
```

仅对可恢复的 UI 异常设置 `e.Handled = true` 并提示；无法保证状态一致时不要强行继续运行。`AppDomain` 那个进来时进程已经在终止；`TaskScheduler` 那个默认不杀进程（.NET 4.5 起未观察的任务异常不再升级，.NET Core / 5+ 沿用这个默认），但异常已经发生、还要等 GC 回收任务时才浮出来——两个都只能把堆栈写进日志。日志可简单追加时间戳与异常，写到产品约定的可写数据目录；不要因便携形态就假定 exe 同级可写，也不为日志放宽受保护程序目录权限。

三个入口都挂了、日志还是空的，就要考虑第四种消失：**它不是异常，是某处代码正常地调了 `Shutdown()`**——异常处理器一个都不会响。临时给关闭事件挂个栈探针，让肇事者自报家门：

```csharp
Dispatcher.ShutdownStarted += (s, e) =>
    File.AppendAllText(log, "ShutdownStarted:\r\n" + Environment.StackTrace + "\r\n");
```

初始化赋值触发 `SelectionChanged` 等业务事件时，可能沿正常逻辑排队调用 `Shutdown()`。同时检查关闭调用点与 Dispatcher 操作；关闭开始后 `Window.Show()` 可能不抛异常却产生零尺寸窗口，smoke 需验证布局结果。

## 非模态窗口上的 IsCancel="True" 静默失效

由 `ShowDialog()` 打开的窗口可用 `IsCancel="True"` 关闭并返回取消结果。由 `Show()` 打开的非模态窗口，在取消按钮上显式绑定关闭处理或既有的取消命令。例如，下列一次性窗口将编辑保存在独立草稿中，关闭窗口即丢弃草稿。

```xml
<Button Content="取消" IsCancel="True" Click="OnCancel"/>
```

```csharp
private void OnCancel(object sender, RoutedEventArgs e) => Close();
```

窗口通过隐藏复用时，在同一取消入口丢弃本次草稿，再隐藏窗口。已即时生效的设置按产品约定保留。按 Esc 时优先让正在交互的输入法或子菜单处理本层操作。[WPF 关闭窗口](https://learn.microsoft.com/en-us/dotnet/desktop/wpf/windows/how-to-close-window-dialog-box) · [设置草稿](https://github.com/rockbenben/aishort-skills/blob/main/skills/desktop-app-style/references/forms.md#设置页)

## DI 容器里的窗口注册成单例，关闭后第二次打开必崩

症状：开机后首次打开「设置」或「历史」窗口一切正常，点击右上角 `X` 或「取消」关闭窗口后，再次从托盘菜单或快捷键打开该窗口时，程序直接抛出未捕获异常崩溃：
`InvalidOperationException: Cannot call Show on a window after it has closed.`

窗口关闭后，再次从 DI 容器解析 `AddSingleton<SettingsWindow>()` 仍会得到已关闭的实例。需要保留该实例时，拦截普通关闭操作并隐藏窗口，明确退出应用时再关闭。需要每次重新加载设置时，通过工厂或 transient 注册创建窗口。[WPF 窗口的关闭与隐藏](https://learn.microsoft.com/en-us/dotnet/desktop/wpf/windows/how-to-close-window-dialog-box)

全应用只打开一份的非模态工具窗，可从托盘、快捷键和重复启动共用下面的入口。若每个文档各有一份，按所属文档查找实例。首次创建沿用现有工厂或 DI 容器。

```csharp
private void OpenWindow<TWindow>() where TWindow : Window
{
    if (_host is null) return;
    var window = Application.Current.Windows.OfType<TWindow>().FirstOrDefault()
        ?? _host.Services.GetRequiredService<TWindow>();
    ShowRequestedWindow(window);
}
```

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

最小化窗口的 `IsVisible` 仍可为 true。系统还原命令沿用最小化前的普通或最大化状态。此入口用于用户主动唤出窗口。后台预加载沿用应用原有的非激活路径。若用户报告显示后无法输入，按[前台与焦点排查](#点了设置窗口偶尔没到最前面)核对实际键盘目标。[WPF 系统还原命令](https://learn.microsoft.com/en-us/dotnet/api/system.windows.systemcommands.restorewindow) · [WPF 激活请求](https://learn.microsoft.com/en-us/dotnet/api/system.windows.window.activate)

修改唤出入口时，按支持的状态检查隐藏后显示、最小化后还原或关闭后新建。
