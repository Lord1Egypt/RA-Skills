# 开发期自查工具：常驻开关与临时探针

这里集中维护 smoke、布局与交互验收、临时探针和测试结果判定；按症状定位修复方法见[原生故障排查](../SKILL.md#原生故障排查)。

将读取正式配置、单实例转发和系统集成放到正常启动分支。若构造函数或 `Startup` 事件已有这些副作用，先移到分流之后。提权 helper 在构造 `Application` 前按[接入步骤](startup-template.md#接入步骤)分流。烟测进程先解析隔离的数据与备份位置，加载窗口所需资源，然后独立退出。日常 CI 和包内烟测使用同一入口。临时探针只在定位具体故障时使用。

使用 `StartupUri` 自动开主窗口的项目，将这一步移入正常启动分支，烟测分支只打开列入烟测的窗口。下例的 `InitializeSmokeServices` 代表应用已有的配置和备份服务初始化入口。将两个路径传到实际读写层，覆盖便携模式及自定义备份位置。随附的启动脚本为每次运行建立并清理独立临时目录。

将 [SmokeStartup.cs](../templates/SmokeStartup.cs) 中的 OnStartup 合入 App 类，替换服务初始化、单实例和转发入口。

普通启动示例采用[单实例锁](window-lifecycle.md#双击-exe-之后忙碌光标长时间旋转)。`ForwardToRunningInstance` 代表项目已有的唤起或参数转发入口。仅需拒绝重复打开的产品可直接退出第二个实例。需要接管旧实例时沿用项目的重启交接协议。

## `--smoke`：CI 里防 XAML 错误带到发版

构造并布局每一个窗口，然后退出。WPF 的 XAML 是懒加载的，某个窗口写错了，只要不打开它就不会报错。

```csharp
private void RunSmoke()
{
    string report = Path.Combine(Path.GetTempPath(), "xxx-smoke.txt");
    try
    {
        foreach (var make in new Func<Window>[] { () => new MainWindow(), () => new SettingsWindow(), /*…*/ })
        {
            var w = make();
            w.WindowStartupLocation = WindowStartupLocation.Manual;
            w.Left = -32000; w.Top = -32000; w.ShowActivated = false;
            w.Show();
            Dispatcher.Invoke(() => { }, DispatcherPriority.Loaded);   // 泵到 Loaded：Show 排队的收尾活当场做完
            w.UpdateLayout();
            // 不只「没抛」：必须断言真的布局出了尺寸。Window.Show() 在应用已开始关闭时会静默空转
            // （不抛、hwnd=0、ActualWidth=0），只判异常的 smoke 在那种状态下照样绿灯——
            // 初始化事件也可能触发 Shutdown，需同时核对实际尺寸。
            if (w.ActualWidth <= 0 || w.ActualHeight <= 0)
                throw new InvalidOperationException($"{w.GetType().Name}: laid out to zero size");
            w.Close();
        }
        File.WriteAllText(report, "OK");
        Shutdown(0);
    }
    catch (Exception ex) { File.WriteAllText(report, ex.ToString()); Shutdown(1); }
}
```

[烟测脚本](../templates/test-release-smoke.ps1.txt)检查超时、退出码和临时目录中的 `OK` 标记（大写，忽略首尾空白）。完成窗口布局、资源与原生依赖检查后再写标记并以 0 退出。

## 布局与交互验证

从[正常入口](../SKILL.md#验证与交付)核对目标行标识、文字、可见边界与操作。移除样例确认断言会失败。单选双击只接受左键命中当前列表的选中行，用 ItemsControl.ContainerFromElement 回溯 OriginalSource；空白、滚动条和表头不应提交。

验证定位成功与失败两条路径，对照目标屏 rcWork 检查标题栏和主按钮。用实际缩放测窄窗，记录 ActualWidth、ActualHeight、DPI 和可见行数。展开工具栏或条件字段后检查滚动与键盘可达性。参见[小屏对话框](window-layout.md#对话框在小屏上确定按钮跑到任务栏底下)。

### harness 初始化与副作用

按正常入口解析 locale 和主题，初始化回填禁止保存。隔离配置目录，跳过无关的全屏窗、热键和钩子。测试这些集成时保留实际初始化顺序并确保清理。

## 分段计时探针：定位启动耗时

在需要区分耗时的启动阶段之间临时打点：

```csharp
private static readonly Stopwatch _sw = Stopwatch.StartNew();
private static readonly List<string> _log = new();
private static void Mark(string what) => _log.Add($"{_sw.ElapsedMilliseconds,5}ms  {what}");
// 在所测阶段的最后一个 Mark 之后写出本次记录。
```

在同一线程的串行阶段前后打点，用相邻累计值之差计算该阶段耗时。示例的列表只由 UI 线程写入。并行阶段可各自用同一单调时钟取开始和结束时间，再合并记录。这个秒表从初始化时起算。从进程创建开始计时可使用启动器的时间戳。将记录统一写出，避免把逐项日志 I/O 算进下一阶段。

按耗时分布决定优化对象。首次库初始化的就绪与异常处理见[冷启动耗时排查](window-lifecycle.md#冷启动慢耗时却不在磁盘)。

## 像素采样探针：验证视觉问题

怀疑开窗时露出白色背景，可在后台线程定时用 `GetPixel` 从目标窗口内的固定屏幕坐标取色，记录颜色与时间戳。同一帧可能被采到多次，短于采样间隔的变化也可能漏掉。若面板内容出现后又消失，先记录[透明度与失焦收起](window-lifecycle.md#面板刚唤出就消失)。

```csharp
IntPtr dc = GetDC(IntPtr.Zero);
uint c = GetPixel(dc, x, y);      // 0x00BBGGRR
ReleaseDC(IntPtr.Zero, dc);
```

对照 `SHOW` 和 `ContentRendered` 时间戳，定位白帧发生的阶段。优先在应用进程内布置探针；外部屏幕采样需确认目标窗口确实可见，避免采到遮挡窗口。查询 GDI 对象时检查 `GetObject` 的返回值，跨进程查询失败不能把未写入的结构体当成有效结果。

## 键盘焦点探针

首次从窗口进入焦点链，后续从当前聚焦元素调用 `MoveFocus`。按到达顺序记录焦点，遇到循环、离开目标窗口或无法继续时停止。用已知包含多个 Tab 停靠点的窗口自检，确认探针能到达第二站及后续站点。离屏窗口未能取得键盘焦点时，标记顺序未测得，视觉树扫描只提供结构信息。

导出 TSV 时，让表头独占一行，并按列定义重新解析结果。检查首条数据未与表头粘连，且能读出实际遍历的停靠点顺序。

## 从外部驱动 UI 做验证

UIA 未列出可见模态窗口时，改用 `EnumWindows` 按进程 ID、可见性和标题定位：

```csharp
EnumWindows((h, _) => {
    GetWindowThreadProcessId(h, out uint pid);
    if (pid == target && IsWindowVisible(h)) { /* GetWindowText 判标题 */ }
    return true;
}, IntPtr.Zero);
```

配套两条：窗口没显示时 `Process.MainWindowHandle` 是 0（托盘应用常态如此），所以别拿它当入口；窗口矩形用 `DwmGetWindowAttribute(DWMWA_EXTENDED_FRAME_BOUNDS)` 而不是 `GetWindowRect`，后者在 DWM 下会多出一圈不可见的边框阴影。

窗口找到后，可用 UIA 的 `InvokePattern`／`SelectionItemPattern`／`ExpandCollapsePattern` 操作控件。按名字查询同时过滤 `ControlType`，避免将标签 TextBlock 当成 ComboBox；`AutomationId` 不会为没有默认 automation peer 的 Border 等元素创建 peer。

## 人工交互验收：确认框、Explorer 拖放与恢复

自动化工具无法操作高权限窗口或拒绝跨窗口释放鼠标时，保留真实交互这一验收项。准备独立数据目录和本次操作所需的测试窗口。隔离实例在启动时跳过无关的 Shell 注册及自启动写入，并确认夹具没有被单实例转发到用户正在使用的实例。给用户可辨认的窗口标题、路径特征、操作按钮和预期结果；交接后暂停输入，避免抢走焦点。

操作前按本次功能记录基线，例如源文件摘要、目标目录已有内容或相关业务记录。操作后核对对应结果。

- **应用确认框取消**：窗口关闭，日志记录取消及正常退出；目标内容与修改时间、相关业务行保持基线，没有执行成功记录。原始数据库文件摘要可能受 WAL 或连接收尾影响，应核对业务数据。
- **Explorer 拖放。** 从产品支持的复制或移动入口拖到测试目录，核对目标内容以及该操作约定的源文件状态。支持文件夹时检查层级。处理同名冲突时，用内容不同的同名文件核对重命名、替换或跳过结果。若成功后会移除暂存项，核对对应的业务记录。验收跨进程交付时使用真实接收方。列表内部重排使用[列表重排用例](https://github.com/rockbenben/aishort-skills/blob/main/skills/desktop-app-style/references/content.md#内容拖拽与列表重排)。
- **空架隐藏。** 产品支持此行为时，同时检查窗口已隐藏、进程仍在运行和架内数据已清空。辅助功能树可能滞后，证据冲突时重新枚举窗口并核对磁盘结果。

涉及提权时，分别记录实际管理员令牌、应用自身的批准／取消、Windows 系统 UAC 提示是否出现。系统策略可能使 RunAs 直接提升；此时只能验证实际提升及应用确认流程，不能声称系统同意／拒绝提示通过，也不要为补验随意更改全机安全策略。固定夹具自动批准 Core API 的专项测试，同样不能代替应用确认框的真实交互。

若应用本来就支持文件与数据库之间的中断恢复，用可停在提交边界的隔离 worker 覆盖提交前、提交后未记账、完成记账，以及相应撤销边界。终止真实进程后重启，重复恢复和撤销，检查最终文件内容、历史及未决标记。不要用正常抛异常或取消令牌代替进程强杀；强杀通过也不证明断电和硬件缓存丢失场景通过。只终止本次夹具进程，并保留不确定状态的证据。

## 间歇性问题：跑 N 轮记比分

间歇性问题用重复试验记录成功率与环境。A/B 尽量交错或相邻运行，减少桌面状态与缓存变化的干扰；次数按复现概率和验证成本选择。对照组也无法复现时，不据此宣布修复有效。

## 跑测试会真的接管你这台机器的鼠标

真实安装 `WH_MOUSE_LL` / `WH_KEYBOARD_LL` 的测试可能接收或抑制桌面输入；无头 CI 中未能安装钩子不能证明交互安全。

只验证泵线程、安装与拆卸的测试使用观察模式，关闭不相关的吞键、延迟闸门与输入注入。回调保持轻量，避免被 `LowLevelHooksTimeout` 静默移除。需要测试抑制或注入行为时，用明确的交互验收环境，并保证失败/超时后卸载。

验证实际行为与清理结果，不用“源码中出现某个构造参数”替代功能验证。

## 测试运行与结果判定

沿用项目测试框架和 runner，版本迁移按[依赖升级](upgrade-dependencies.md)适配。命令退出 0 不足以证明实际运行了测试：

| 模式 | 命令与配置 |
| --- | --- |
| .NET 10 MTP | 按[项目配置](project-setup.md#sdk-固定globaljson-一处说了算)选择 MTP，再运行 `dotnet test --project tests/Xxx.Core.Tests -c Release --minimum-expected-tests 1`；下限改为该项目实际预期数量。 |
| VSTest | 保留项目原调用，输出 TRX 并检查实际测试数；多目标项目各用独立结果路径并汇总全部目标。 |

VSTest 示例。把目标框架列表换成本项目本次需要测试的全部 TFM。每次运行写入新的结果目录，分别核对各目标的结果。

```powershell
$project = (Resolve-Path -LiteralPath 'tests/Xxx.Core.Tests').ProviderPath
$run = Join-Path $project "TestResults/$([guid]::NewGuid())"
foreach ($tfm in @('net10.0')) {
    $dir = Join-Path $run $tfm
    dotnet test $project -c Release -f $tfm --results-directory $dir --logger 'trx;LogFileName=results.trx'
    if ($LASTEXITCODE) { throw "VSTest failed for $tfm" }
    [xml]$result = Get-Content -LiteralPath (Join-Path $dir 'results.trx') -Raw -ErrorAction Stop
    $summary = $result.TestRun.ResultSummary
    if ($summary.outcome -notin 'Completed', 'Passed' -or [int]$summary.Counters.executed -lt 1) {
        throw "Incomplete test run for $tfm"
    }
}
```

检查运行是否完整结束及错误／跳过原因；宿主初始化失败可能使部分测试未执行，即使失败数为零也不能判绿。需要前台的真实发键测试抢不到前台时记为跳过，并注明接收端待验证。

## WPF 回归测试：STA、Application 与入口程序集资源

需要实例化窗口的测试不能只在任意测试线程上 `new Window()`。在 STA 线程上建立宿主，并保持 Dispatcher 消息循环存活；通过它调度构造、交互和关闭。多个测试类共享同一个 `Application` fixture，同一 AppDomain 内不要为每个测试类重建 Application。临时线程退出后仍留下的 `Application.Current` 会指向已失效的 Dispatcher。

若 XAML 在测试里报图标或字典资源找不到，而应用内正常，先检查相对 pack URI 的解析程序集。测试入口程序集与应用程序集不同；可使用明确的 `/Assembly;component/...` 引用，或在测试项目以相同资源路径链接已有资源。不要生成另一份图标掩盖路径问题，也不要为了加载资源启动完整生产 App 的自启、钩子与配置流程。

测试编辑器要走真实保存路径，再把结果写到隔离文件并重读。复制、嵌套排序等变更同时验证结构关系和执行轨迹，单纯断言列表长度看不出父引用错位。共享模型被另一个入口修改时，还要检查已经构造的行 ViewModel 是否更新。

### 切换操作时保留目标

编辑器显示动态解析出的目标时，切换到仍需要目标的操作，应沿用界面当前显示的目标标识。若当前目标对新操作无效，让用户明确选择有效目标。取消编辑时恢复原操作和原绑定。

用实际控件从「界面解析出的目标与保存的备用目标不同」的状态开始，只切换操作。由模拟执行宿主核对各路径实际收到的操作和目标。

- 确定后走正常保存流程，从隔离文件重读，确认新操作使用切换前界面显示的目标。
- 取消整个编辑器后直接重读原隔离文件，确认原操作和动态绑定仍在。
- 取消子对话框后先检查父草稿，确认原操作和动态绑定已恢复。按父窗口的正常流程决定是否保存，实际保存时再重读文件。

## 设置回归：回填与保存

改动设置绑定或保存路径时，在隔离配置中预置非默认值。通过实际设置页只改另一项，保存并从磁盘重读，确认改动已生效、原值仍保留。涉及系统自启的异步查询、修复或提交时，直接选用[自启回读用例](startup.md#异步回读的隔离回归)，同一次操作同时覆盖表单和系统调用。

## 多语言资源：检查承诺完整翻译的语种

从应用支持的语言列表取样本，逐一打开预期的 `.resx`。这样删掉整份翻译文件也会让测试失败。对承诺完整翻译的语言，用键集合的对称差同时检查缺键和多键。允许父级文化回退的地区变体按回退链验证。

```csharp
// resourceDir、supportedCultures 由项目提供；此处传入承诺独立完整翻译的 culture 名。
static HashSet<string> ReadKeys(string path) =>
    XDocument.Load(path).Root!.Elements("data")
        .Select(entry => (string)entry.Attribute("name")!)
        .ToHashSet(StringComparer.Ordinal);

var neutral = ReadKeys(Path.Combine(resourceDir, "Strings.resx"));
foreach (var culture in supportedCultures)
{
    var keys = ReadKeys(Path.Combine(resourceDir, $"Strings.{culture}.resx"));
    keys.SymmetricExceptWith(neutral);
    Assert.True(keys.Count == 0, $"{culture}: {string.Join(", ", keys)}");
}
```

项目有已废弃术语表时，用它检查翻译值；用户可见错误与内部诊断分别约定用语。
