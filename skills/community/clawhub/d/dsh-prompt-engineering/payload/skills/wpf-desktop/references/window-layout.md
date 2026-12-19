# 窗口布局、DPI 与主题

## 副屏上窗口位置算错

按[项目接入说明](project-setup.md#按边界组织工程与测试)采用 PerMonitorV2 清单。跨屏位置异常时，先核对实际 EXE 嵌入的清单和 DPI 声明的命名空间，再沿坐标来源检查物理像素与窗口所在屏幕的 DIP 换算。[Windows DPI 清单说明](https://learn.microsoft.com/en-us/windows/win32/hidpi/setting-the-default-dpi-awareness-for-a-process)

WPF 与 WinForms 混用时，先确定谁拥有应用入口。WPF 入口沿用已有 DPI 清单；仅在 WinForms 分析器因此报告 `WFO0003` 且已确认清单在实际 EXE 生效时，为该项目有针对性地抑制该诊断。

需要核实 PerMonitorV2 时，从实际 HWND 调用 `GetWindowDpiAwarenessContext`，再用 `AreDpiAwarenessContextsEqual` 与 `DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2` 比较。`GetAwarenessFromDpiAwarenessContext` 只返回较粗的感知级别。

## 对话框在小屏上，确定按钮跑到任务栏底下

内容定高的对话框可直接采用下面的布局。窗口用 `SizeToContent="Height"`，正文占剩余空间并在需要时滚动，按钮行按实际内容取高。短正文随内容收拢。长译文、较大字号和透明窗口沿用同一结构。

```xml
<Grid xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation">
    <Grid.RowDefinitions>
        <RowDefinition Height="*"/>
        <RowDefinition Height="Auto"/>
    </Grid.RowDefinitions>
    <ScrollViewer Name="Body" VerticalScrollBarVisibility="Auto" HorizontalScrollBarVisibility="Disabled">
        <TextBlock Text="{Binding Message}" TextWrapping="Wrap"/>
    </ScrollViewer>
    <WrapPanel Grid.Row="1" HorizontalAlignment="Right">
        <Button Name="Confirm" Content="{Binding ConfirmText}" Command="{Binding ConfirmCommand}"/>
    </WrapPanel>
</Grid>
```

复制 [DialogWorkArea.cs](../templates/DialogWorkArea.cs)，在 `Show` 或 `ShowDialog` 前调用一次 `DesktopLayout.DialogWorkArea.Attach(dialog, fallbackHeight)`。`fallbackHeight` 是按产品最小支持工作区选定的可用高度（DIP）。设置 `Owner` 的对话框可用 `CenterOwner` 定位；恢复历史位置的窗口还需让标题栏和操作区落在工作区内。

模板用于按显示器感知 DPI 的 WPF 对话框。在取得 HWND 后用所在显示器的 `rcWork` 高度和窗口 DPI 换算 DIP，移动、载入或 DPI 变化时重新计算。目标工作区较小时同时收紧设计最小高度，移回较大工作区时恢复原有范围；产品已有的高度上限始终生效。已有动态尺寸绑定或显示设置通知的项目，可直接复用 `GetHeightInDips` 合入原尺寸计算。读取失败返回 `null`，由调用方采用兜底高度。[MonitorFromWindow](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-monitorfromwindow) · [GetDpiForWindow](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getdpiforwindow)

### 窗口封顶了，正文和按钮仍可能在屏外

检查实际控件树中正文是否处于有限高度的行内，以及按钮是否被放进同一个滚动容器。现有模板有额外标题、错误提示或多行按钮时，将这些固定区域按实际内容留位。如果受支持的最小工作区连固定区域都容纳不下，先重排操作区。改动后用长正文滚到末尾，核对同一窗口的按钮仍可操作。[布局验收](dev-switches.md#布局与交互验证)

## 窗口位置保存与多形态恢复

直接复用 [WindowBounds.cs](../templates/WindowBounds.cs) 的 `WindowBounds.Track` 与 `WindowBounds.Clamp`：在同一个坐标系单位（WPF DIP）下传入活跃显示器的工作区矩形，保留副屏可能为负数的桌面坐标，并在原显示器断开时落回距离最近的有效工作区；`Maximized` 窗口在 `SourceInitialized` 还原，保证 `RestoreBounds` 保留普通边界，且最小化时保留上一次正常边界与最大化标记。

恢复窗口时，工作区小于设计最小尺寸的轴会临时降低 `MinWidth` 或 `MinHeight`。移到较大工作区后恢复该轴的设计值，关闭时保存实际显示的普通窗口尺寸。

迷你面板与工作台等双形态窗口各自保存独立的 `SavedWindowBounds`，切换形态时先确定目标显示器，再按该形态尺寸与工作区约束位置。

## 系统贴靠与窗口尺寸

- **最大化后留缝或贴靠后填不满。** 检查给可调整窗口设置的 `MaxWidth` / `MaxHeight` 和自定义 `WM_GETMINMAXINFO`。如果上限只用于首开或恢复时给工作区留边距，等依赖该上限的布局及位置恢复结束后，撤掉临时上限，让系统接管后续最大化和贴靠。按内容定高的对话框仍应保留工作区与滚动正文的上限，工作区探测失败时保留 XAML 兜底。复验时把 DWM 可见窗口边界与目标屏幕的工作区或贴靠分区统一成物理像素后比较。[WM_GETMINMAXINFO](https://learn.microsoft.com/en-us/windows/win32/winmsg/wm-getminmaxinfo)
- **分区比窗口最小尺寸窄。** 用窄窗重排后仍能完成主要任务的范围校准 `MinWidth` / `MinHeight`，并在目标屏幕缩放下检查能否进入预期分区。[布局检查](dev-switches.md#布局与交互验证)
- **自绘最大化按钮悬停时没有贴靠布局。** 确认系统开启悬停入口后，优先检查能否沿用系统标题栏按钮。保留自绘时，检查最大化和还原按钮区域的 `WM_NCHITTEST` 是否返回 `HTMAXBUTTON`，并复验按钮外的标题栏拖动、按钮的单次点击和键盘操作。普通 WPF 控件的鼠标命中设置只覆盖客户区交互。[Windows 11 贴靠布局](https://learn.microsoft.com/zh-cn/windows/apps/desktop/modernize/ui/apply-snap-layout-menu)

## WindowChrome 自定义标题栏上的按钮点不动（命中测试被吃掉）

沿用系统标题栏时由系统处理按钮与拖动。使用 `WindowChrome` 时，在标题栏内的交互控件或只包住这些控件的容器上设置 `WindowChrome.IsHitTestVisibleInChrome="True"`。该属性由子元素继承。拖动空白留在此范围之外；包含整条标题栏的父容器一并标记会让空白也接收客户区输入。[WPF WindowChrome 实现](https://github.com/dotnet/wpf/blob/main/src/Microsoft.DotNet.Wpf/src/PresentationFramework/System/Windows/Shell/WindowChrome.cs)

```xml
<Button WindowChrome.IsHitTestVisibleInChrome="True" Command="{Binding CloseCommand}"
        Content="{Binding CloseText}"/>
```

独立的最大化按钮若还承载 Windows 11 悬停贴靠入口，按[系统贴靠与窗口尺寸](#系统贴靠与窗口尺寸)处理非客户区命中。

## 深色应用配了个白色标题栏

优先使用现有主题服务对原生标题栏的支持。需要自行接入时，取得 HWND 后按当前有效主题设置 `DWMWA_USE_IMMERSIVE_DARK_MODE`（20），检查 `DwmSetWindowAttribute` 的 HRESULT。微软将该属性列为 Windows 11 build 22000 起支持。较老系统沿用系统外观；产品已有针对特定旧版本验证过的适配时，保留其适用范围。[DWM 窗口属性](https://learn.microsoft.com/en-us/windows/win32/api/dwmapi/ne-dwmapi-dwmwindowattribute)

### 跟随系统主题只在重启后生效

沿用[主题与控件库](project-setup.md#界面主题与控件库)选定的主题来源。自建主题服务需要监听 Windows 外观变化时，可订阅 `SystemEvents.UserPreferenceChanged`，退出时取消订阅。在 UI Dispatcher 上按当前用户选择计算有效主题，再同步已打开窗口的资源与标题栏；新窗口在取得 HWND 时读取同一结果。普通系统浅深色变化只更新跟随系统的配色；高对比度沿用系统画刷，保留用户的主题选择。仅在改了这段接入时，才分别走查手动主题和跟随系统的切换。

## 德语界面上控件被挤没

同一个界面，中文标签短，德语和俄语能长出一倍，容器选错就会有控件被挤没。

| 容器                    | 给子元素的可用宽度 | 宽度不够时                         |
| ----------------------- | ------------------ | ---------------------------------- |
| StackPanel（水平）      | 无限               | 文本未受其他宽度约束时可能溢出 |
| DockPanel               | 按声明顺序递减     | 最后停靠的元素可能一点宽度都拿不到 |
| Grid 的 `*` 列          | 按剩余空间分配     | 上层宽度有限时可换行或截断   |
| Grid 同一格放多个子元素 | 各自拿满整格       | 并列元素互相重叠                   |
| WrapPanel               | 放不下就换行       | 单项仍需适合可用行宽                 |

给必须可操作的按钮单独留位，让正文所在的 `*` 列得到有限宽度。多操作一行放不下时换行或重排。检查 `TextWrapping` 时看文本的有效宽度：水平 `StackPanel` 沿排列方向无限测量，文本自身的 `Width`、`MaxWidth`、样式下发的宽度仍能让它换行。星号列也需要上层提供有限宽度。静态扫描命中这个结构时，把它作为排查线索，再用受影响的长文本和实际布局确认。

例如，文件路径末尾的“浏览…”按钮在德语下可能被裁掉。若上下文足以说明“…”会打开选择器，可为按钮设置 `Content="…"`，并把本地化的操作名称同时绑定到 `ToolTip` 和 `AutomationProperties.Name`。

按钮使用具名样式时，通过 `BasedOn` 显式复用项目已有的按钮基样式。若主题在 `{x:Type Button}` 键下提供了隐式按钮样式，可直接引用该键。

若换行文字紧贴滚动条，在 `ScrollViewer` 上设置 `Padding`。默认模板将其传给内容承载器的 `Margin`，滚动条位于单独的网格列。自定义模板需确认这条绑定仍然生效。

还有一个反直觉的组合要避开。给带 `TextTrimming` 的 `TextBlock` 加 `MinWidth`，会让它的测量宽度超过所在单元格，负责截断的主体就从 TextBlock 变成父容器的裁剪。TextBlock 自己截断是从文本末尾切并补省略号，父容器裁剪只按流向切掉超出部分。左到右布局下切的是尾巴看不出问题，阿拉伯语这种右到左布局下切掉的是字符串开头，而且没有省略号。

## 胶囊标签或圆角边框被拉成椭圆

WPF 的 `Border.CornerRadius` 不会像 CSS 的 `border-radius: 999px` 那样按短边统一封顶。当圆角值超过宽高的一半时，WPF 会按 `Width / 2` 与 `Height / 2` 各自独立缩放水平和垂直圆角半径，把矩形标签或徽章拉成没有上下平直边的椭圆，首尾字符也会被圆弧挤压。

- 做胶囊标签（pill / chip / badge）时，按单行控件实际高度的一半设置具体半径（例如约 `20 DIP` 高用 `CornerRadius="10"`，`30 DIP` 高用 `CornerRadius="15"`），并留足水平 `Padding` 让文字落在平直边内，保持 `2 × CornerRadius <= ActualHeight` 且 `ActualWidth > 2 × CornerRadius`；不要沿用 CSS 习惯写 `CornerRadius="999"` 等超大值。
- 徽章与更高字号的标题并排放在 `WrapPanel` 或横向行内时，为 `Border` 及其内部 `TextBlock` 显式设置 `VerticalAlignment="Center"`（必要时加 `SnapsToDevicePixels="True"`），避免容器按同行最高元素拉高边框或让文字贴顶。
- 可在 XAML 样式测试中同时断言源码不使用超大 `CornerRadius`（如 `>= 100`），并核对渲染后 `ActualWidth` / `ActualHeight` 与 `CornerRadius` 的比例及垂直居中，防止后续样式调整回退。

## 切了语言，日期还是英文格式

先确认日期和数字应跟随界面语言还是系统区域。绑定未指定 `ConverterCulture` 时，WPF 按目标元素的 `Language` 转换，默认是 `en-US`。在窗口或页面根元素设置 `Language = XmlLanguage.GetLanguage(formatCulture.IetfLanguageTag)`，其中 `formatCulture` 取产品选定的区域。切换语言时按这项约定更新已打开与新开的窗口。用界面语言和系统区域不同的组合检查一项真实日期或数字。[WPF 绑定的转换区域](https://learn.microsoft.com/dotnet/api/system.windows.data.binding.converterculture)

布局方向按界面语言在各窗口根设置 `FlowDirection`。子元素通常继承方向并随容器镜像，直接扫描 `Left` 或单边 `Margin` 无法断定错位。将 LTR 和 RTL 下的控件边界变换到同一外层坐标系，分别核对图文顺序、边距、方向图标的含义及点击位置，仅对实际表现错误的局部补偿。独立弹出窗口需要单独观察。[WPF 双向布局](https://learn.microsoft.com/dotnet/desktop/wpf/advanced/bidirectional-features-in-wpf-overview)

## 托盘右键菜单压住任务栏或跨线程主题不同步

- **工作区落位与零闪跳。** WinForms `NotifyIcon` 挂载 `ContextMenuStrip` 时默认按 `Screen.Bounds` 定位，且在 `Opening` 中动态重建菜单项会导致首帧沿用旧尺寸，容易压住任务栏或贴死屏幕边缘。需要保留 `NotifyIcon.ContextMenuStrip`（以维持 `Win+B` 键盘呼出和点击外部自动收起），通过轻量子类在 `Opening` 重建条目、按目标显示器工作区设置 `MaximumSize` 并用 `GetPreferredSize(Size.Empty)` + `PerformLayout()` 取得当帧尺寸；再结合 `Screen.FromPoint(anchor).WorkingArea`、DPI 边距、四边任务栏方向、Windows 11 折叠托盘区（锚点已位于工作区内时优先贴靠锚点）、负坐标副屏与 `RightToLeft` 镜像计算目标矩形，并重写 `SetBoundsCore` 在首帧一次落位（避免 `Opened` 之后改 `Location` 产生闪跳）。
- **独立托盘线程的不可变主题快照。** 托盘若运行在独立 WinForms STA 线程并自绘菜单，不要在 `OnPaint` 或渲染器回调里跨线程直接调用 `Application.Current.TryFindResource`。应在 `Opening` 阶段切回 WPF `Dispatcher` 一次性读取当前有效语义画刷，生成不可变调色板快照传回托盘线程，并同步更新菜单的 `BackColor`、渲染器颜色表以及子菜单的 `RightToLeft`。
- **`Dispatcher.Invoke` 带超时的 C# 重载陷阱。** 托盘线程向 WPF `Dispatcher` 同步拉取快照时必须设置超时，防止主线程忙碌或退出时死锁；但 `dispatcher.Invoke(() => BuildTraySnapshot(), TimeSpan.FromSeconds(2))` 在 C# 中会命中非泛型 `Invoke(Delegate, TimeSpan)` 重载并返回 `object`。需要显式传入 `DispatcherPriority` 与 `CancellationToken` 才能命中泛型 `Invoke<T>`：

```csharp
var snapshot = dispatcher.Invoke(
    BuildTraySnapshot,
    DispatcherPriority.Send,
    CancellationToken.None,
    TimeSpan.FromSeconds(2));
```

超时或 `Dispatcher` 已关闭时降级使用最近一次缓存快照或默认配色。校验时用单元测试覆盖四边任务栏、Windows 11 折叠区、负坐标副屏、高 DPI 与 RTL，并在实机切换浅深色主题后确认右键无闪跳且配色即时同步。
