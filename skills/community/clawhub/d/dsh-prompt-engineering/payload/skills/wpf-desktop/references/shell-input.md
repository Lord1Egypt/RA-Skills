# Shell 集成、输入与登录启动

## 要启动的应用没有 exe 路径，也没有快捷方式

打包 / Store 应用可能没有可直接选择的 exe 或快捷方式。应用选择器还需考虑 AUMID。

通过 Shell 命名空间枚举显示名称和启动目标。

```csharp
dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("Shell.Application"));
foreach (dynamic item in shell.NameSpace("shell:AppsFolder").Items())
{
    string name = item.Name;      // 显示名
    string target = item.Path;   // 打包应用可返回 Family!AppId，其他条目按实际目标处理
}
```

先保存快捷方式的启动目标、参数和工作目录，再用 AppsFolder 补充应用。只有能确认两条记录指向同一启动行为时才合并，优先保留带图标和启动参数的快捷方式。同名或同一 EXE 可以有不同的参数或工作目录。等价性不明时保留两项，用来源或路径区分，列表选择和命令都使用条目标识。

按条目实际类型打开目标。已识别的打包应用使用 `shell:AppsFolder\<AUMID>`，网址使用原 URI，快捷方式交给 Shell 打开以保留参数和工作目录。文档按系统关联打开；产品提供“运行脚本”命令时，再按该命令选择脚本宿主。

## 整个桌面点不动，只有杀掉桌面窗口管理器才恢复

全屏置顶覆盖窗所属的 UI 线程挂起时，系统 ghost window 可能改变点击穿透行为。先用窗口枚举确认输入被哪一层拦截，不把关闭 `dwm.exe` 当作常规排障步骤。

优先避免阻塞覆盖窗线程。确需 `DisableProcessWindowsGhosting()` 时，了解它对整个进程且不可逆的影响，并在生产和自检的覆盖窗创建前统一初始化。验证真实执行顺序，不要求调用必须写在同一个文件；公共初始化函数同样有效。自检侧隔离见 `dev-switches.md`「harness 初始化与副作用」，全局输入钩子测试见同页对应小节。

## 右键菜单和外壳扩展项显示 Windows 默认白纸图标

Explorer 读取 EXE 的 Win32 PE 图标，XAML 窗口 Icon 不会补上该资源。核对[应用原生图标](project-setup.md#应用原生图标)、[Inno 图标配置](project-setup.md#inno-setup-6-最佳实践配置要点)以及 Shell 注册的实际图标路径；任务栏、快捷方式与 `AppUserModelID` 排查见[Windows 安装版图标](https://github.com/rockbenben/aishort-skills/blob/main/skills/desktop-app-standard/references/verification-performance.md#windows-安装版图标)。

## 提取文件原生图标卡死 UI 线程并泄漏 GDI 句柄

列表只需显示按扩展名关联的小图标时，复制 [ShellFileTypeIcons.cs](../templates/ShellFileTypeIcons.cs)。在应用已初始化 COM 的后台 Shell 线程创建并复用实例，传入 `Path.GetExtension(path)`。模板按扩展名查询合成路径，成功后冻结位图、释放 `HICON` 并缓存。查询无结果时返回 `null`，下一次仍可重试。系统关联需要刷新时换用新的缓存实例。[SHGetFileInfoW](https://learn.microsoft.com/en-us/windows/win32/api/shellapi/nf-shellapi-shgetfileinfow)

UI 在绑定仍有效时应用结果，回退图留在显示层。更换数据源或主动刷新时，按[异步结果回写](https://github.com/rockbenben/aishort-skills/blob/main/skills/desktop-app-style/references/content.md#异步结果回写)处理迟到的成功与失败。显示 EXE 内嵌图标、快捷方式自定义图标或缩略图时，应按实际条目及所需尺寸查询和缓存。

## 在资源管理器中定位文件总是重复弹出新窗口

直接启动 `explorer.exe /select,"..."` 即使父目录已在资源管理器打开，也会重复弹出新窗口。可在后台 STA 线程（COM 已初始化，避免在 MTA 线程池直接调用或阻塞 UI 线程导致网络盘卡顿）依次调用 `SHParseDisplayName` 与 `SHOpenFolderAndSelectItems(pidl, 0, IntPtr.Zero, 0)`，并在 `finally` 中调用 `ILFree(pidl)` 释放 PIDL，以复用已打开的资源管理器窗口并高亮选中目标条目；目标不存在或原生调用失败时再回退到 `explorer.exe /select,`。[SHOpenFolderAndSelectItems](https://learn.microsoft.com/en-us/windows/win32/api/shlobj_core/nf-shlobj_core-shopenfolderandselectitems)

## 全局热键与快捷键录制

Win32 `RegisterHotKey` 默认在按住不放时持续投递 `WM_HOTKEY`，且普通 `TextBox` 容易因别名或键名拼写导致注册失败：

1. 注册 Win32 全局热键时加入 `MOD_NOREPEAT = 0x4000`，由系统抑制长按连发：

```csharp
const uint MOD_NOREPEAT = 0x4000;
RegisterHotKey(hwnd, id, modifiers | MOD_NOREPEAT, vk);
```

2. 专用录制控件 `HotkeyBox : Control` 通过 `PreviewKeyDown` 拦截原始 `KeyEventArgs` 并设 `e.Handled = true`；提取 `Keyboard.Modifiers` 并在 `e.Key == Key.System` 时读取 `e.SystemKey`，标准化序列化（如 `Win+Alt+S`）。
3. 沿用应用现有的键名解析器，用同一份有效绑定驱动录制控件、命令与 Win32 注册；按键录制（忽略单独修饰键、录制中按 `Esc` 取消不关闭外层窗口、显式清除／解绑）、作用域冲突、注册失败回退和升级迁移统一遵循[自定义快捷键与录制](https://github.com/rockbenben/aishort-skills/blob/main/skills/desktop-app-style/references/commands.md#应用菜单与右键菜单)。改了 Win32 注册时从正常入口确认改绑后只有目标命令收到热键。

## 启用全局监听后，前台程序收到的普通输入改变
在另一个接收窗口分别关闭、开启监听，输入同一组未绑定按键，比较最终生成的字符。例如捷克键盘的死键组合应得到相同的 Š。涉及鼠标事件补发时，让用户在补发期间按右键或中键，核对接收窗口仍收到该次点击。明确绑定并应被消费的组合，另外验其约定行为。

## 读取外部窗口标题卡死线程或锁定键查询触发杀软误报

- **非阻塞读取外部窗口标题。** 枚举顶层窗口或在钩子／后台路径读取其它进程窗口标题时，`GetWindowTextW` 跨进程会同步发送 `WM_GETTEXT`，遇到无响应窗口会阻塞调用线程。改用 `SendMessageTimeoutW(hwnd, WM_GETTEXT, ..., SMTO_ABORTIFHUNG | SMTO_BLOCK, timeoutMs, out _)`（如 `100`–`200 ms` 超时），超时或失败返回空串而不挂起线程。
- **锁键状态优先托管 API。** 仅需读取 `CapsLock`、`NumLock` 或 `ScrollLock` 开关状态时，若项目已启用 WinForms 互操作，优先调用 `System.Windows.Forms.Control.IsKeyLocked(Keys.CapsLock)`，减少不必要的原始 Win32 按键状态轮询（如 `GetKeyState` 等 user32 P/Invoke），降低被安全软件启发式规则误报的风险。

## 切换开机启动方式后，设置和系统实际状态不一致

本应用普通／管理员自启切换，统一按 [注册交互式管理员任务](startup.md#注册交互式管理员任务) 检查事务、系统回读、取消与回滚；模板结果映射见 [接入步骤](startup-template.md#接入步骤)。

接管外部启动项到自己的启动清单时，先确认清单真正保存成功，再禁用原项；`void Save()` 返回并不能证明落盘成功。禁用失败时撤销本次新增或启用变更，保存回滚结果；回滚保存也失败时如实报告。启动项的合并沿用[应用选择器的身份判断](#要启动的应用没有-exe-路径也没有快捷方式)，并区分启动类型。

## 提权重试进程在跑，却没有可操作的确认框

先用阶段日志区分：是否取得管理员令牌、是否读到待确认范围、是否显示确认框、是否取消或完成。进程存活和 `RunAs` 启动成功都不能证明确认框可操作。

- **独立确认框的启动时序**：没有主窗口的 helper 若在早期 `OnStartup` 里直接进入异步／模态流程而卡住，可把这段工作排到 Dispatcher 消息循环启动后执行；例如使用 `BeginInvoke` / `ApplicationIdle` 调度。核对应用的 ShutdownMode，完成或取消后显式结束 helper；不要为了单条分支改掉整个应用的窗口生命周期。
- **没有 owner，也没有任务栏入口**：检查 ownerless 对话框的 `ShowInTaskbar`，以及另一个置顶窗口是否盖住了按钮。独立提权确认框可以显示任务栏入口；不要因此让所有普通工具窗都进任务栏。窗口可被枚举或截图，不代表当前自动化进程有能力向高权限窗口发送输入；点击无响应时交由用户操作，再核对结果。
- **提权后读到另一个数据库**：不要假设 RunAs 子进程会沿用父进程的数据目录环境。需要共享隔离数据目录时，由启动器明确传递必要参数，子进程在创建路径、设置和服务之前验证并应用。使用 `ArgumentList`，兼容旧变量名时统一处理空白值；限制专用参数只在相应 helper 模式生效。不要把父进程的全部命令行或环境不加区分地转发。

文件写回类提权重试还有一个授权边界：确认窗口显示的目标路径、动作、内容摘要应来自冻结的条目集合；批准后再核对历史记录没有改变，并校验实际写入字节。不要只凭一个操作 ID，在用户确认后重新查询并执行扩大了的失败列表。按产品权限边界决定读取和备份目标内容的时机。取消时不执行重试业务写入。实际验证方法见 `dev-switches.md`「人工交互验收」。

## 普通权限主进程中检测管理员身份永远返回 False（UAC 分割令牌）

设置页在弹出 UAC 前就认定本地管理员是标准用户：先区分账户资格与当前进程权限。令牌判断及模板复用入口见 [账户资格与当前权限](startup.md#账户资格与当前权限)。

## 开机提权自启错误拦截非 Program Files 路径（将推荐部署误当成平台硬性要求）

便携／自定义目录被 `StartsWith(ProgramFiles)` 或 ACL 前置校验拒绝，且尚未调用任务 API：按 [路径策略](startup.md#选择权限与部署方式) 核对产品约束与提示文案。
