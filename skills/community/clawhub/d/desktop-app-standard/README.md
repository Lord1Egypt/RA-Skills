# desktop-app-standard

用于新建、维护和发布 Tauri/Electron 应用，也可做桌面整体验收（含 WPF）与 .NET 运行时/SDK 静态审计。按 [任务入口](SKILL.md#任务入口) 选择维护、升级、只读评估或发布流程。

## 安装

解压后把整个 `desktop-app-standard/` 目录放进代理宿主的 Skill 目录，保留 scripts、references 和 templates。

## 常用提示词

```text
用 $desktop-app-standard 对当前仓库做桌面整体验收。
```

这条入口自动识别 WPF、Electron 或 Tauri，全面对比依赖、构建、发布、性能及交互，默认实施兼容更新和有证据的修复。界面与系统行为共享已有运行记录，按改动或覆盖缺口补验。可指定应用路径。只需要结果时加“只报告”，只允许静态检查时加“只读”。[桌面整体验收](SKILL.md#桌面整体验收)

```text
用 desktop-app-standard 检查并维护 /path/to/app。
```
```text
用 desktop-app-standard 巡检 /path/to/app：最新稳定版、支持窗口、配对、上游变更是否影响本应用，以及 GitHub Actions 发布链路。只读，不改代码。
```
```text
用 desktop-app-standard 给新的 Tauri 应用搭发布骨架：多平台、自动更新、发布校验。
```
```text
用 desktop-app-standard 升级 /path/to/app，包括前端、桌面框架、测试和构建依赖。
```
```text
用 desktop-app-standard 审计 /path/to/wpf-app 的 .NET 运行时/SDK：TFM 支持期、EOL，以及 global.json 的 SDK pin/rollForward。只读，不改代码。
```

## 直接运行

需要 Node.js 22+，无需安装第三方依赖。在线模式从包源和上游 API 取证，GitHub 查询可使用已有的 `GH_TOKEN`。

```bash
node scripts/audit.mjs /path/to/app
node scripts/audit.mjs /path/to/app --ci-only        # 查 CI / 发布，读取本地依赖和打包配置辅助判断
node scripts/audit.mjs /path/to/app --dotnet         # .NET TFM/SDK/支持期 + CI 检查
node scripts/audit.mjs /path/to/app --offline --json # 禁用网络，退出 2 并保留本地结果
node --test tests/*.test.mjs
```

- 读取 npm / Yarn classic / Yarn berry / pnpm / bun 锁文件与 Cargo.lock，按各应用生效的锁文件报告实际解析版本。离线也可核对 Tauri 核心 API 和官方插件的 JS／Rust 配对。
- 在线：npm/crates 最新版、Electron 支持窗口（releases.json）、Node 工具链（nodejs/Release schedule，CI pin 是否仍为 LTS；`.nvmrc` 过期只作提示）、Tauri 插件 CHANGELOG 段落、electron-builder/updater release notes、Action 最新 release 与沿用项目锁定方式的 `suggestedPin`、.NET release metadata（TFM 支持期/EOL、latest SDK/runtime）。
- `--dotnet`：扫 `.csproj/.fsproj/.vbproj` 与 `Directory.Build.props`，解析 `TargetFramework(s)`（含旧式 `TargetFrameworkVersion`）和最近的 `global.json`；按官方 `rollForward` 语义判断 pin 能否到最新。报告 `dotnet`（projects/globalJson/channels）与 `dotnet-*` 发现；不执行 `dotnet`/MSBuild。
- CI 检查项见 [CI 排查](references/ci-traps.md)。多应用路径、采集范围、报告保存与基线兼容性见 [报告指南](references/report-and-baseline.md)。

## 工作流模板

按 [发布入口](references/bootstrap.md#发布入口) 选择分发方案，再按 [复制清单](references/bootstrap.md#6-复制-ci-文件) 复制工作流与配套文件。项目默认值及偏离见 [house style](references/house-style.md)。

## 从旧版升级

替换整个技能目录。0.3.x 使用的名称为 `desktop-version-watch`。迁移已有工作流时，按 [适配步骤](references/bootstrap.md#适配已有应用的-workflow) 核对项目实际入口。
