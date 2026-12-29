# 窗口布局、DPI 与主题

先核对 EXE 嵌入的 PerMonitorV2 清单及实际 HWND 的 DPI 上下文。区分屏幕物理像素与窗口 DIP，允许副屏负坐标。用 [WindowBounds](../templates/WindowBounds.cs) 保存普通边界和最大化状态，按窗口形态分别恢复。首开限制不要永久覆盖最大化与贴靠尺寸。

## 小屏与长译文

用 [DialogWorkArea](../templates/DialogWorkArea.cs) 按当前工作区限制对话框。短正文随内容收拢，长正文独立滚动，底部按钮按实际内容留位。示例配合 SizeToContent=Height。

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

检查实际控件树的有限高度、额外提示和多行按钮。固定部分已超出最小工作区时改布局。用[实测](collection.md)确认按钮可达。胶囊圆角按实际短边一半设置，检查文本垂直对齐。

## 标题栏与主题

WindowChrome 中只让交互区域参与命中。核对空白拖动、双击、贴靠和还原。跟随系统主题时同步已有窗口、新窗口、原生标题栏和弹层。按产品约定分清界面语言与区域格式，核对绑定 Language 和 ConverterCulture。

托盘菜单按目标屏工作区定位，比较首帧和稳定帧。跨线程传递主题快照，避免持锁同步等待 UI。

浮窗测试先查截图模式或 ShowActivated=false 是否使 SourceInitialized 跳过定位。必要时先 EnsureHandle() 再禁止激活并透明展示。保留 SizeToContent，按[锚点采集](collection.md)在同屏移动后改变内容尺寸，复核 HWND 物理边界。移除 SizeChanged 重定位的对照应失败。

若后台线程需要同步读取 UI 状态，显式选泛型重载 `dispatcher.Invoke(ReadState, DispatcherPriority.Send, CancellationToken.None, timeout)`。仅传委托和超时可能返回 object。超时或 UI 退出时按需使用缓存或默认值。
