# WPF 批量截图

按[界面验收范围](../SKILL.md#验证与交付)把已选场景传给截图入口。例如检查英文长文案裁切时，指定该窗口的英文窄窗状态。

已有 `--shots <目录>` 时，先核对它将生成的窗口和状态。输出范围超出任务需要时，缩小参数或改用定向截图。任务要求实现该开关时，沿用[烟测的隔离启动方式](dev-switches.md)，在截图分支等待布局就绪、写出图像并退出。一次打开多扇窗口时，沿用烟测分支的显式退出方式。常规 `--smoke` 的输出为运行结果标记。

用 `RenderTargetBitmap` 离屏渲染指定窗口，再由 `PngBitmapEncoder` 写出 PNG。常规截图向 `workAreaHeight` 传 `null`，保留窗口自身的布局。只有专门预览更小的布局空间时才传入 DIP 上限。每个窗口应用指定主题，并通过正常开窗入口应用当前语言和方向。[窗口区域与双向布局](window-layout.md#切了语言日期还是英文格式)

```csharp
void Shot(Func<Window> make, double? workAreaHeight, Stream output, Action<Window>? tweak = null)
{
    var window = make();
    window.WindowStartupLocation = WindowStartupLocation.Manual;
    window.Left = -32000;
    window.Top = -32000;
    window.ShowActivated = false;
    try
    {
        window.Show();
        window.Dispatcher.Invoke(() => { }, DispatcherPriority.ApplicationIdle);
        tweak?.Invoke(window);
        if (workAreaHeight is double cap)
        {
            if (!double.IsFinite(cap) || cap <= 0 || cap < window.MinHeight)
                throw new ArgumentOutOfRangeException(nameof(workAreaHeight));
            window.SetCurrentValue(FrameworkElement.MaxHeightProperty, Math.Min(window.MaxHeight, cap));
        }
        window.UpdateLayout();
        var bitmap = new RenderTargetBitmap((int)Math.Ceiling(window.ActualWidth),
                                            (int)Math.Ceiling(window.ActualHeight),
                                            96, 96, PixelFormats.Pbgra32);
        bitmap.Render(window);
        var encoder = new PngBitmapEncoder();
        encoder.Frames.Add(BitmapFrame.Create(bitmap));
        encoder.Save(output);
    }
    finally
    {
        window.Close();
    }
}
```

输出文件名标明窗口和测试条件。布局依赖列表内容时，用同一组已知记录做渲染和布局测量。离屏图像可包含工作区外的控件。要验证工作区计算本身或比当前窗口最小高度更小的屏幕时，从应用正常入口使用真实显示器，或将测试值传入原有的工作区计算。控件可达性走[实际窗口的布局验证](dev-switches.md#布局与交互验证)。
