# 主题与视觉层次

WPF 使用内置 Fluent 时，在 App.xaml 的 Application 上设置 ThemeMode="System" 可跟随系统。按 [.NET 10 的控件覆盖](https://learn.microsoft.com/en-us/dotnet/desktop/wpf/whats-new/net100) 复查旧模板，先对比 DatePicker 弹层、GridSplitter 焦点和 TextBox 选区，再决定移除哪些覆盖。切换高对比度后用 Alt 访问键操作，RTL 下检查菜单箭头和展开方向。

[.NET 11](https://learn.microsoft.com/en-us/dotnet/desktop/wpf/whats-new/net110) 修复了 Windows 10 上的 Fluent 窗口背景问题。仍支持该系统时，在首开、切换主题和重开子窗后检查背景与文字，保留不支持背景材质时的实色回退。

从宿主语义色、系统字体和间距出发。检查浅色、深色、高对比度切换，特别是延迟创建的菜单、滚动条和独立窗口。选中、焦点与错误应能同时区分。用对齐和留白分组，嵌套按钮避免触发父操作。

长译文和放大字体优先换行。路径截断保留文件名及复制全文入口。图标统一光学尺寸，按方向语义决定镜像，保留可访问名称和键盘提示。

选择最不利的叠加背景，用 `node "{SKILL_DIR}/contrast.mjs" text "#222222" "#ffffff"` 检查。按实际字号和用途选 text、large 或 control。
