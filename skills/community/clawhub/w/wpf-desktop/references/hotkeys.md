# 热键录制与选择

将 [HotkeyCapture.cs](../templates/HotkeyCapture.cs)、[HotkeyPickerWindow.xaml](../templates/HotkeyPickerWindow.xaml) 和 [HotkeyPickerWindow.xaml.cs](../templates/HotkeyPickerWindow.xaml.cs) 一起复制到启用 UseWPF 的项目。XAML 使用 Page 构建项，修改 DesktopInput 命名空间时同步 x:Class 和 xmlns:local。模板只处理键盘输入、候选键和组合校验，不注册系统热键。普通组合用 WPF 事件即可。系统截走组合、键盘缺键或希望选 Tab、Esc 时，提供「选择按键」作为并列入口。

在窗口事件里打开选择器。默认要求修饰键，隐藏前缀。执行端支持按住前缀时，allowPrefix: true 提供 CapsLock 和 F1–F24 预设。直接使用 HotkeySession 时，布尔参数 prefixes 同样控制该预设，CanHold 判断按键是否属于预设。用 prefixKeys 自定义或覆盖选择器预设，例如 prefixKeys: [Key.Space]。Tab 和 Esc 留给导航与取消。允许裸键时传入 allowBare: true。可选 supported 按 Key 筛选候选，validate 接收完整 HotkeyBinding，返回错误文字或 null。已有绑定无法回填时构造器抛出 ArgumentException，调用方应保留原值并提示原因。

```csharp
var picker = new DesktopInput.HotkeyPickerWindow(current) { Owner = this };
if (picker.ShowDialog() == true && picker.Result is { } draft)
    ApplyDraft(draft);
```

只有执行端能识别时才开放裸键、左右修饰键或按住前缀。前缀按住与先松开语义不同。保存稳定键名，显示按当前布局本地化。选择窗与录制框共用草稿，避免同一次按键进入两个处理器。

全局注册存在时传入 suspend，离开录制后恢复原绑定并报告冲突。取消或失焦放弃未完成输入。系统截走组合时可选[前台钩子](../templates/HotkeyPickerWindow.Hook.cs)，只在选择窗有效时启用，保护普通输入。

在目标项目用 `node "{SKILL_DIR}/scripts/test-source.mjs" ./src/HotkeyCapture.cs` 检查兼容源码，按实际位置替换路径。需要真实钩子生命周期证据时，在 Windows 上显式运行 `node "{SKILL_DIR}/scripts/test-picker-desktop.mjs"`。独立桌面的模拟前台不能替代真实发键和[常驻接收](hotkey-runtime.md)。
