---
name: wpf-desktop
description: >-
  Build, debug, upgrade and package Windows WPF/XAML apps.
  用于 WPF 原生实现与排障，包括窗口生命周期、多屏 DPI、登录自启、NuGet 和 .NET 10 LTS 发布。

metadata:
  version: "1.3.78"
  openclaw:
    homepage: https://github.com/rockbenben/aishort-skills/tree/main/skills/wpf-desktop
    emoji: "🪟"
    os: ["win32"]
    files:
      - references/**
      - project-setup.md
      - pitfalls.md
      - github-actions.md
      - templates/app.manifest.xml
      - templates/DialogWorkArea.cs
      - templates/WindowBounds.cs
      - templates/ShellFileTypeIcons.cs
      - templates/ci.yml
      - templates/setup-x64.isi
      - templates/per-user-uninstall.isi
      - templates/test-installed-release.ps1.txt
      - templates/test-release-smoke.ps1.txt
      - templates/package-release.ps1.txt
      - templates/publish-release.ps1.txt
      - templates/UpdatePackage.cs
      - templates/ElevatedStartup.cs
      - templates/ElevatedStartup.Tests/ElevatedStartup.Tests.csproj.txt
      - templates/ElevatedStartup.Tests/Program.cs
      - templates/test-startup.ps1.txt
---

# WPF 桌面应用

从应用项目的 WPF 配置、启动入口和实际发布 profile 确定检查对象。新建或整体升级以 `net10.0-windows` LTS、稳定的 10.0.x SDK 和兼容 Desktop Runtime 为基线。对存量项目先核对用户的锁版要求、共享项目和已承诺的平台。

## 任务入口

| 用户目标 | 执行与验收依据 |
| --- | --- |
| 新建、升级或通用维护 | 按[项目配置](references/project-setup.md)和[依赖升级](references/upgrade-dependencies.md)核对实际 SDK、TFM 与 NuGet 解析值。通用维护还要检查所用的窗口、托盘、自启与分发路径。 |
| 修复具体故障 | 从下表选症状，复现用户操作，再验证受影响的正常入口。 |
| 修改 XAML 或评审窗口 | 视觉与键盘验收可用 `desktop-app-style`。原生实现见[主题与控件](references/project-setup.md#界面主题与控件库)和[窗口布局](references/window-layout.md)。 |
| 实现登录自启或修复自启设置 | 按[部署与状态回读](references/startup.md)选已承诺的模式，管理员自启复制[后端与隔离测试](references/startup-template.md)。 |
| 构建、签名、打包或发布 | 仅构建时核对目标配置与构建结果。签名、打包或发布时按[发布流程与产物验证](references/github-actions.md)选择对应产物，安装、升级及卸载按涉及的路径和渠道门禁验收。公开发布或提交 winget 按用户授权执行。 |
| 只读评估 | 使用仓库文件、已有产物、日志和包源。仅查 SDK／TFM 时可用 `desktop-app-standard` 的 `audit.mjs <repo> --dotnet`，也可对照[SDK 与支持期](references/upgrade-dependencies.md#对齐技能指定的大版本)手工核对。 |

用户指定只读时，保持项目、构建产物和系统状态原样。只报告时，可在允许的本地环境复验并说明发现。实施时可复用覆盖当前实现的构建或测试记录作为基线。可写任务按[建议依赖规则](references/upgrade-dependencies.md#已采用的建议依赖必须升级)处理已采用的组件和必要迁移。

## 通用方案优先

按任务采用下列做法。模板的隔离回归可直接引用。首次接入从本应用的正常入口确认参数、绑定及结果，后续复用覆盖该接入的运行记录。只读任务指出实现差异。发现模板本身需要通用修正时，在模板及其回归用例中修正后再同步应用。

### 窗口、设置与测试入口

| 场景 | 默认实现 | 何时需要专项验证 |
| --- | --- | --- |
| 单实例应用启动 | 先分流隔离烟测，再在正式初始化前取得[单实例锁](references/window-lifecycle.md#双击-exe-之后忙碌光标长时间旋转)。普通重复启动复用已有转发入口。 | 转发或重启交接发生变化时，分别核对请求送达和接管结果。 |
| 反复打开工具窗口 | 托盘、快捷键和重复启动共用 `ShowRequestedWindow` 入口：关闭后重开需新建实例，复用实例用 `Hide()`，最小化时按系统命令还原并激活；确认存在合成白帧时再接入 `EnableAntiFlash`。[窗口生命周期](references/window-lifecycle.md#di-容器里的窗口注册成单例关闭后第二次打开必崩) · [首帧与复用防白闪](references/window-lifecycle.md#窗口出现前白闪一下) | 改变关闭、隐藏、退出策略或防白闪时，走一次关闭／隐藏、最小化还原、快速隐藏与重开。 |
| 记住窗口位置 | 复用 [WindowBounds.cs](templates/WindowBounds.cs) 跨 `Minimized` 保留普通边界与最大化标记，恢复时按有效工作区约束并保留副屏负数坐标。[窗口位置与多形态恢复](references/window-layout.md#窗口位置保存与多形态恢复) | 改变窗口持久化、多形态切换或 DPI 坐标换算时，在多屏和缩放下复验。 |
| 全局热键与快捷键录制 | Win32 `RegisterHotKey` 传入 `MOD_NOREPEAT`；WPF 录制控件拦截 `PreviewKeyDown` 并处理 `Key.System`（取 `e.SystemKey`），由同一套已解析绑定驱动录制、命令与注册；冲突提示、取消和迁移沿用 `desktop-app-style`。[热键注册与录制](references/shell-input.md#全局热键与快捷键录制) | 改键或全局热键后端变化时，验证长按不连发、冲突提示、取消及重启保留。 |
| 主题与布局 | 运行时换色引用语义画刷并使用 `DynamicResource`。可变长正文用有限宽度的列承载，操作区单独留位。胶囊或徽章按单行高度一半设具体 `CornerRadius`（不用 `999` 等超大值），行内标签显式设 `VerticalAlignment="Center"`。[主题与控件](references/project-setup.md#界面主题与控件库) · [窗口布局](references/window-layout.md#德语界面上控件被挤没) · [胶囊圆角](references/window-layout.md#胶囊标签或圆角边框被拉成椭圆) | 自绘模板、胶囊样式、原生标题栏或最小窗口约束变化时，复验受影响的主题或尺寸。 |
| 多屏 DPI | 新项目复制 [DPI 清单](templates/app.manifest.xml) 为 `app.manifest`，已有清单合并 DPI 设置。内容定高的对话框可直接接入[工作区高度与滚动正文](references/window-layout.md#对话框在小屏上确定按钮跑到任务栏底下)，WinForms 托盘菜单按工作区落位与跨线程主题快照见[托盘右键菜单](references/window-layout.md#托盘右键菜单压住任务栏或跨线程主题不同步)。[项目接入](references/project-setup.md#按边界组织工程与测试) | 更改 DPI 感知模式、跨屏定位或像素与 DIP 换算时，在相应缩放组合复验。 |
| 配置与设置回填 | 初始化与用户编辑分开，异步回读只更新所属字段。读取已有配置失败时，在公共写入入口保护原文件。[配置保护](references/data-settings.md#配置损坏后自动保存把原文件覆盖成默认配置) · [回填与保存](references/dev-switches.md#设置回归回填与保存) | 改变绑定、迁移或保存路径时，用含非默认值的隔离配置保存并重读。 |
| 文件列表的类型图标 | 需要按扩展名显示小图标时，在后台 Shell 线程复用 [ShellFileTypeIcons.cs](templates/ShellFileTypeIcons.cs)。[接入与缓存范围](references/shell-input.md#提取文件原生图标卡死-ui-线程并泄漏-gdi-句柄) | 改行绑定或刷新行为时覆盖乱序返回。显示指定 EXE、快捷方式图标或缩略图时按实际条目查询。 |
| XAML 烟测 | 复用 [`--smoke` 入口](references/dev-switches.md#--smokeci-里防-xaml-错误带到发版)和[启动脚本](templates/test-release-smoke.ps1.txt)。应用提供窗口工厂、隔离数据路径和成功标记。 | 新增窗口时加入现有烟测。需要判断焦点、原生命中或实际上屏效果时，再走相应交互。 |

### 安装与分发

按已承诺的包型和权限模式，复制或同步相应模板、配置与测试。应用名、路径、包身份、启动参数和成功标记由项目提供。

| 场景 | 优先复用 | 应用接入时核对 |
| --- | --- | --- |
| 安装、原地升级与卸载 | [x64 安装与升级配置](templates/setup-x64.isi)、[安装范围](references/project-setup.md#inno-setup-6-最佳实践配置要点)、[确认后的卸载清理与隔离升级用例](references/github-actions.md#升级与卸载验收) | 保留已有 AppId、账户范围、旧版卸载记录及用户文件约定；用实际安装脚本和上一版安装布局验证有变化的路径。 |
| 登录自启与 UAC | [ElevatedStartup 与随附隔离测试](references/startup-template.md) | 按产品已有模式选择 Run、快捷方式或管理员任务；保留旧名称迁移、入口参数、SID、取消回读和保存行为。只有用户需要管理员自启的产品才接入提权部分。 |
| x64／ARM64 分发 | [打包脚本与 CI](references/github-actions.md#产物验证) | 发布前在原生 ARM64 runner 验证同一批自包含与框架依赖 ZIP，通过后才公开。应用提供实际 ZIP 名、烟测入口、成功标记及原生库探针。 |
| CI 与 GitHub Releases | [CI 模板与发布脚本](references/github-actions.md#github-release-发布门槛) | 复用 PR 验证、EXE 产品版本检查和草稿发布流程。锁定同一批产物，公开前核对草稿清单和摘要，发布后回读 Latest 和下载文件。 |
| 应用内下载自包含 ZIP | 按随附命名规则发布时复用 [UpdatePackage.cs](templates/UpdatePackage.cs)，按进程架构选包，按架构和版本隔离缓存。 | 应用提供资产名、可信摘要来源和解包入口。更改命名、包型或更新协议时，按[应用内更新](references/github-actions.md#应用内更新)从相应旧版验证。 |

改了安装身份、清理逻辑、自启事务、登录入口或原生依赖，就针对该变化补验。界面改动可复用未受影响的发布和自启记录。隔离测试、系统回读与真实登录各自说明已验证的行为；明确要求真实 UAC、登录或 ARM64 运行时，使用对应账户或设备的结果。

### 例外

| 触发条件 | 保留的差异 |
| --- | --- |
| 已发布的安装身份、历史任务名、Run 名或旧版文件布局涉及存量用户 | 保留原标识和迁移代码，在模板入口接入，沿用旧版到新版的隔离回归。 |
| 全用户安装、可切换安装范围，或卸载可能由另一账户提权 | 使用卸载器内置或受保护的清理组件；按账户与目标路径识别本次安装的条目。按用户安装的 helper 只适用于原账户的普通权限卸载器。 |
| 产品明确仅提供便携包、普通权限登录或特定架构 | 只复制承诺的包型和权限模式对应的部分。 |

## 原生故障排查

| 现象 | 从这里查 |
| --- | --- |
| 首开白闪、冷启动慢、窗口重开失效、托盘图标消失或焦点异常 | [启动、窗口与托盘生命周期](references/window-lifecycle.md) |
| 面板反复唤出时随条目数变慢，或显示后马上消失 | [检查列表布局](references/window-lifecycle.md#面板重复唤出时随条目数变慢) · [检查透明度与失焦收起](references/window-lifecycle.md#面板刚唤出就消失) |
| 跨屏坐标、小屏对话框、托盘菜单落位、标题栏命中、系统贴靠、主题、胶囊变椭圆或长译文错位 | [窗口布局、DPI 与主题](references/window-layout.md) |
| Shell 图标与定位、外部窗口/锁键查询、热键、登录自启或权限状态异常 | [Shell 集成与输入](references/shell-input.md) |
| 配置回写、扫描卡顿、临时文件或列表状态异常 | [配置、文件与视图状态](references/data-settings.md)。设置互相覆盖时查[回填与保存回归](references/dev-switches.md#设置回归回填与保存)。 |
| 测试引用失败、包大小或版本异常、XAML 漏检、更新缓存残缺 | [构建、发布与更新故障](references/packaging-issues.md) |

## 验证与交付

常规走查用项目主语言和一组常用显示条件，按 `desktop-app-style` 技能的桌面界面验收清单选取代表窗口。宿主已有截图覆盖本次界面状态和显示条件时可直接复用。需要一次截取多个 WPF 场景时，查[批量截图实现](references/screenshots.md)。

按[开发与验证工具](references/dev-switches.md)选择现有测试、XAML smoke、STA 测试或针对性探针，核对实际执行的用例数。实施布局与交互修复或进行实机验收时，在实际 Windows 窗口按出问题的屏幕、缩放和输入方式复验。自启按[验证层级](references/startup.md#验证结果)区分隔离测试、系统回读和真实登录。交付时注明修复的用户路径、实测结果与仍需目标环境验证的部分。
