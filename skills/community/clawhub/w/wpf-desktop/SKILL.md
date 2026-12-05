---
name: wpf-desktop
description: >-
  Build, maintain, debug or release Windows WPF/XAML apps, including upgrades to .NET 10 LTS.
  WPF 开发与升级、登录自启、窗口与托盘、多屏 DPI 排障、打包和 CI。

metadata:
  version: "1.3.46"
  openclaw:
    homepage: https://github.com/rockbenben/aishort-skills/tree/main/skills/wpf-desktop
    emoji: "🪟"
    os: ["win32"]
    files:
      - project-setup.md
      - startup.md
      - startup-template.md
      - upgrade-dependencies.md
      - pitfalls.md
      - dev-switches.md
      - github-actions.md
      - templates/ci.yml
      - templates/package-release.ps1.txt
      - templates/UpdatePackage.cs
      - templates/ElevatedStartup.cs
      - templates/ElevatedStartup.Tests/ElevatedStartup.Tests.csproj.txt
      - templates/ElevatedStartup.Tests/Program.cs
      - templates/test-startup.ps1.txt
---

# WPF 桌面应用

先确定本次要交付的行为、项目已有入口，以及用户对平台、组件和操作范围的约束。

| 任务 | 从哪里开始 |
| --- | --- |
| 界面设计、修改或评审 | 用本机 `desktop-app-style` 或[共享桌面样式指南](https://github.com/rockbenben/aishort-skills/blob/main/skills/desktop-app-style/SKILL.md)选择验收项。WPF 实现查[主题资源](project-setup.md#界面主题与控件库)、[滚动与分栏](project-setup.md#滚动控件与分栏)或[标题栏命中测试](pitfalls.md#windowchrome-自定义标题栏上的按钮点不动命中测试被吃掉)。 |
| 通用维护或只给出仓库 | 核对实际生效的 SDK、依赖、登录自启需求、窗口与托盘生命周期、DPI、发布配置和 CI。用现有测试或针对性复现确认差距，再修复。 |
| 新建或整体升级 | 对齐 `net10.0-windows` LTS、稳定 10.0.x SDK 与兼容运行时，选定组件、自启方式和分发包。见[项目与发布配置](project-setup.md)、[依赖升级](upgrade-dependencies.md)和[发布工作流](github-actions.md)。 |
| 专项功能或故障 | 从用户实际操作追到受影响的代码与可观察的结果。沿用项目的交互、保存入口和测试宿主。 |
| 只读评估 | 使用仓库文件、已有产物、日志和包源，报告发现与待验证项。只读范围排除还原、构建、测试、注册自启和发布。纯 SDK／TFM 静态审计可用 `desktop-app-standard` 的 `audit.mjs <repo> --dotnet`。 |

可写任务还需按[依赖升级规则](upgrade-dependencies.md#已采用的建议依赖必须升级)检查项目已采用的建议依赖，处理必要的配套变更。

## 按问题查阅

| 遇到的问题 | 对应指南 |
| --- | --- |
| 保存一项设置覆盖另一项，或异步回填覆盖编辑 | [设置回填与保存](dev-switches.md#设置回归回填与保存) |
| 登录自启阻塞界面、草稿丢失、误写启动项 | [设置页与状态回读](startup.md#设置页与状态回读) |
| 登录自启的权限、路径、注册、回滚或部署 | [自启部署与排查](startup.md)。采用或修改注册模板时再读[模板接入与隔离测试](startup-template.md)。 |
| 窗口跨屏后尺寸或点击位置异常，主操作只在截图中可见 | 按[截图的盲区](dev-switches.md#截图的盲区)从正常入口开窗，记录窗口所在屏幕的 DPI 与工作区，在出问题的缩放下操作控件。最大化或贴靠异常查[系统贴靠与窗口尺寸](pitfalls.md#系统贴靠与窗口尺寸)。 |
| 窗口、焦点、托盘、多语言布局、Shell 集成、配置或更新缓存异常 | 按具体现象查[故障排查](pitfalls.md)。 |
| XAML 冒烟、STA 测试、截图、启动计时或间歇性故障复现 | [开发与验证工具](dev-switches.md) |
| 项目结构、SDK、依赖、发布配置或安装器 | [项目配置](project-setup.md)和[依赖升级](upgrade-dependencies.md) |
| CI、签名、打包、winget、应用内更新或卸载 | [发布与产物验证](github-actions.md) |

## 验证与结束

用能观察到用户结果的现有测试验证本次改动，核对[实际执行用例数](dev-switches.md#测试运行与结果判定)。有对应 smoke 时用它检查 XAML 加载与资源。涉及样式或交互时，在实际 Windows 窗口操作并按任务入口的共享验收项判断结果。自启按[验证层级](startup.md#验证结果)说明证据，交付包按[产物验证](github-actions.md#产物验证)核对实际发行形态。

当前实现符合约定，且已有测试能在该行为出错时失败，就可以结束核对。只有出现可复现的缺陷或现有测试观察不到的结果时，才修改实现或补回归。控件名、测试数据和等待哪个回调由项目测试维护。新增经验会改变其他 WPF 项目的实现选择或验收结论时，再更新本技能。
