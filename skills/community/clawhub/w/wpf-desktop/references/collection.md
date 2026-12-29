# 项目和窗口采集

从应用根用 Node 22+、PowerShell 7.4+。仅针对可信项目选择命令，替换路径和独立确定的期望值。packages 会运行 MSBuild 并联网，自启检查需还原 .NET 依赖。只读时优先已有导出。

```powershell
$dir = '{SKILL_DIR}'
pwsh -NoProfile -File "$dir/scripts/collect.ps1" pill MainWindow.xaml -Name StatusTag
pwsh -NoProfile -File "$dir/scripts/collect.ps1" comparison before.trx -After after.trx
pwsh -NoProfile -File "$dir/scripts/collect.ps1" packages src/App.csproj
pwsh -NoProfile -File "$dir/scripts/collect.ps1" runtime publish/App.runtimeconfig.json -Release releases.json
pwsh -NoProfile -File "$dir/scripts/collect.ps1" archive installed/App.deps.json -Release release.json -Asset App-v1.2.0-win-arm64.zip
pwsh -NoProfile -File "$dir/scripts/collect.ps1" archive installed/App.deps.json -Release release.json -Plan plan.json -Asset Client-preview.zip
pwsh -NoProfile -File "$dir/scripts/check-startup.ps1" -Executable publish/App.exe -AppId Example.App -Mode plain
```

archive 默认按应用名、GitHub 标签和已安装架构核对 ZIP 名及下载摘要。自定义命名时用 -Plan 传入[发布清单](release-plan.json)。指定了包型时传入 -Variant。数字版本逐段比较，末尾缺位按零处理，忽略可选的 v 前缀与构建元数据。预发布或自定义版本在 versionOrder 中按从旧到新列出本地版本和目标版本。

## 文件与交互

```powershell
pwsh -NoProfile -File "{SKILL_DIR}/scripts/check-files.ps1" resx Resources/Strings.resx -Expected fr,fr-CA,de -Fallback fr-CA -Banned retired.txt
pwsh -NoProfile -File "{SKILL_DIR}/scripts/check-files.ps1" trx results/run-123 -Expected net10.0,net10.0-windows -Minimum 1
pwsh -NoProfile -File "{SKILL_DIR}/scripts/check-files.ps1" xaml App.xaml -SmokeApp
pwsh -NoProfile -File "{SKILL_DIR}/scripts/check-files.ps1" xaml MainWindow.xaml -Expected StatusBadge
pwsh -NoProfile -File "{SKILL_DIR}/scripts/check-files.ps1" shots output -Expected main-de.png,settings-zh.png
```

```powershell
node "{SKILL_DIR}/scripts/test-source.mjs" ./src/SettingsFile.cs
node "{SKILL_DIR}/scripts/test-source.mjs" ./src/MySettings.cs SettingsFile.cs
```

```powershell
node "{SKILL_DIR}/scripts/check-observations.mjs" run.json --require smoke,layout
```

用 `check-observations.mjs --list-kinds` 查支持项，只对符合项目行为的检查项使用 --require。先核对各项的预期，例如 hotkey 假定禁止长按重复触发，panel 假定切换窗口后自动隐藏。[记录样例](observations.json)仅示范字段。只有同一环境、用例和数据才适合比较前后 TRX。源码探针在 Windows 临时编译执行受信任的模板兼容文件。部署另见[专项检查](deployment-checks.md)。

## 原生窗口

同权限交互桌面用 Windows PowerShell 5.1。按进程和 UIA 标识选择，多个窗口加 -Hwnd。默认直接校验，-Json 只采集。

```powershell
powershell.exe -NoProfile -Sta -File "{SKILL_DIR}/scripts/collect-window.ps1" -ProcessId 4321 -ActionId Save
```

-TitleId Heading 需在采样时用键盘移到主操作。标准贴靠用 -Half Left 或 Right。-Anchor BottomRight 配合 -Verbose，等待 Ready 后在同屏移动再改变内容尺寸。统一使用物理像素。可见矩形与单点焦点不能证明无遮挡或完整键盘路径。
