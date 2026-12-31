---
name: wpf-desktop
description: >-
  Use when building, debugging, upgrading or packaging Windows WPF/XAML apps.
  用于 WPF 原生实现与排障，包括窗口生命周期、多屏 DPI、热键录制与选择、常驻应用热键失效、后台执行、架构重构与框架替换评估、剪贴板、UI Automation 与断点恢复、可选键盘钩子、登录自启、NuGet、.NET 10 LTS 发布与 .NET 11 STS 升级。

metadata:
  version: "1.3.135"
  openclaw:
    homepage: https://github.com/rockbenben/aishort-skills/tree/main/skills/wpf-desktop
    emoji: "🪟"
    os: ["win32"]
    files:
      - references/**
      - scripts/**
      - tests/**
      - templates/HotkeyCapture.cs
      - templates/HotkeyPickerWindow.xaml
      - templates/HotkeyPickerWindow.xaml.cs
      - templates/HotkeyPickerWindow.Hook.cs
      - templates/SmokeStartup.cs
      - templates/SettingsFile.cs
      - templates/app.manifest.xml
      - templates/DialogWorkArea.cs
      - templates/WindowBounds.cs
      - templates/ShellFileTypeIcons.cs
      - templates/ci.yml
      - templates/ci-release.yml
      - templates/global.json
      - templates/setup-x64.isi
      - templates/busy-files.isi
      - templates/per-user-uninstall.isi
      - templates/test-installed-release.ps1.txt
      - templates/test-release-smoke.ps1.txt
      - templates/read-release-plan.ps1.txt
      - templates/package-release.ps1.txt
      - templates/publish-release.ps1.txt
      - templates/UpdatePackage.cs
      - templates/ElevatedStartup.cs
      - templates/ElevatedStartup.Tests/ElevatedStartup.Tests.csproj.txt
      - templates/ElevatedStartup.Tests/Program.cs
      - templates/test-startup.ps1.txt
---

# WPF 桌面应用

确认应用入口、目标平台与实际发布配置。只读仅查看已有文件、产物、日志和允许查询的来源，跳过构建、启动、安装和系统写入。仅要求报告时，可在获准环境复验并注明影响范围。可写时处理[依赖](references/upgrade-dependencies.md)及必要迁移，局部修复不自动扩大为框架替换。

## 按任务选择

- 新建、组件选择、框架替换查[项目配置](references/project-setup.md)。分离后台任务与界面、移除 WPF 依赖查[架构边界](references/architecture-boundaries.md)。
- 白闪、托盘、重复启动、失焦和唤出慢查[窗口生命周期](references/window-lifecycle.md)。多屏、贴靠、主题与长文本查[布局](references/window-layout.md)。
- [Shell 与输入](references/shell-input.md)、[热键录制](references/hotkeys.md)、[热键绑定与派发](references/hotkey-runtime.md)按故障阶段选择。剪贴板和 UI Automation查[自动化](references/windows-automation.md)。
- [数据与设置](references/data-settings.md)、[登录自启](references/startup.md)保留旧版身份、路径和迁移逻辑。管理员模式见[模板](references/startup-template.md)。
- 更新包选择、版本校验与缓存隔离查[打包故障](references/packaging-issues.md)，用[采集脚本](references/collection.md)核对架构、文件名与摘要。
- [打包故障](references/packaging-issues.md)与[基础 CI 与完整发布预设](references/github-actions.md)按承诺的包型与架构验收。公开发布和 winget 提交须获授权。

## 验证与交付

先对照代码、SDK、依赖、目标架构和场景复用已有记录。按需选[文件和窗口采集](references/collection.md)、[部署核验](references/deployment-checks.md)、[探针](references/dev-switches.md)或[截图](references/screenshots.md)。基础界面检查采用 desktop-app-style。布局与输入故障在受影响的 Windows 环境复验。交付说明操作路径、实际证据和待验条件。
