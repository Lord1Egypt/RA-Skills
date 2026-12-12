---
name: desktop-app-standard
description: >-
  Scaffold, maintain or audit Tauri and Electron apps, packaging, updaters and CI.
  用于桌面整体验收（含 WPF）和 .NET SDK／TFM 静态审计。

metadata:
  version: "0.9.69"
  openclaw:
    homepage: https://github.com/rockbenben/aishort-skills/tree/main/skills/desktop-app-standard
    emoji: "📐"
    requires:
      bins: ["node"]
    files:
      - scripts/audit.mjs
      - scripts/core.mjs
      - scripts/app-context.mjs
      - scripts/ci-traps.mjs
      - scripts/winget-bash.mjs
      - scripts/vendor/unbash.mjs
      - scripts/vendor/unbash-LICENSE.txt
      - scripts/winget-commands.mjs
      - scripts/winget-order.mjs
      - scripts/vendor/js-yaml.mjs
      - scripts/vendor/js-yaml-LICENSE.txt
      - scripts/delivery-checks.mjs
      - scripts/dotnet.mjs
      - scripts/review-baseline.mjs
      - scripts/checksums.mjs
      - scripts/release-version.mjs
      - scripts/release-state.mjs
      - scripts/release-assets.mjs
      - references/desktop-acceptance.md
      - references/house-style.md
      - references/bootstrap.md
      - references/upgrade-dependencies.md
      - references/version-targets.json
      - references/release-flow.md
      - references/workflow-examples.md
      - references/ci-traps.md
      - references/tauri.md
      - references/electron.md
      - references/adopt-checklist.md
      - references/report-and-baseline.md
      - references/verification-performance.md
      - references/sources.md
      - templates/workflows/ci.yml
      - templates/workflows/release-tauri.yml
      - templates/workflows/release-electron.yml
      - templates/desktop-policy.example.json
      - templates/release-plan.md
      - templates/winget-readiness.example.json
      - templates/performance-record.md
---

# Desktop App Standard

## 任务入口

先定位应用入口、锁文件和构建工作流。Next.js 静态导出首次接入桌面壳时可选 `nextjs-to-tauri` 或 `nextjs-to-electron`。WPF 原生开发与排障用 `wpf-desktop`，跨框架界面设计与评审用 `desktop-app-style`。

| 用户目标 | 从哪里开始 |
| --- | --- |
| 新建 Tauri／Electron 应用 | 按[骨架搭建](references/bootstrap.md)选择宿主与工具链，再按实际渠道适配工作流。 |
| 通用维护、巡检或整体升级 | 从下方审计命令采集框架和共享 CI 证据。按 [Tauri](references/tauri.md) 或 [Electron](references/electron.md) 核对安全、启动、打包与更新。升级按[依赖流程](references/upgrade-dependencies.md)核对解析版与目标版，迁移查[采用清单](references/adopt-checklist.md)。 |
| 局部功能或故障 | 从受影响的用户路径取证，按宿主指南核对实现。例如处理安装版图标时，在相应的[打包产物](references/verification-performance.md#最小验证矩阵)验证。 |
| CI、发布、资产或 winget | 用 `--ci-only` 排查[具体 job 与发现 ID](references/ci-traps.md)。实施查[模板适配](references/bootstrap.md#适配已有应用的-workflow)和[发布流程](references/release-flow.md)。 |
| .NET SDK／TFM 静态审计 | 用 `--dotnet` 核对 TFM、SDK pin、支持期与 CI。按[报告解读](references/report-and-baseline.md#事实与推断)区分静态线索与实际构建环境。 |
| 性能评估或优化 | 用相同设备、数据和构建配置[对比改动前后的版本](references/verification-performance.md#性能测量约定)。 |

**操作范围。** 只读任务使用文件、上游元数据与已有运行证据。只报告或制定计划时，可在授权范围内做本地验证，保持源码与依赖原状。实施任务遵循[项目约束与默认策略](references/house-style.md#优先级)，包括局部修复在内的 Tauri／Electron 可写任务按[已采用的建议依赖](references/upgrade-dependencies.md#已采用的建议依赖必须升级)处理必要升级。推送 tag、触发公开 Release、配置 secrets 和提交 winget 按用户授权执行。

**实施默认。** 新接窗口、原生命令、用户配置读写、暂存文件清理、测试启动入口或分发流程时，直接采用对应的[通用方案](references/house-style.md#通用方案)，按应用的入口、路径和支持范围适配。已有等效实现沿用原接入。

## 桌面整体验收

收到“桌面整体验收”时，按[跨框架验收流程](references/desktop-acceptance.md)识别每个应用、对比依赖、实施兼容更新并复验。用户限定只报告或只读时沿用该范围。“全面检查”按用户点名的对象和目标选择入口。

## 审计与证据

在 Node.js 22+ 下运行。将 `{SKILL_DIR}` 替换为本技能根目录，`<repo>` 替换为目标仓库路径。默认读取本地文件并查询上游元数据，直接输出到终端。

```sh
node "{SKILL_DIR}/scripts/audit.mjs" "<repo>"
node "{SKILL_DIR}/scripts/audit.mjs" "<repo>" --ci-only
node "{SKILL_DIR}/scripts/audit.mjs" "<repo>" --dotnet
node "{SKILL_DIR}/scripts/audit.mjs" "<repo>" --offline --json
```

`--ci-only` 和 `--dotnet` 各自选择采集范围。混合仓库同时需要 Electron／Tauri 和 .NET 结论时，从仓库根目录分别运行默认模式与 `--dotnet`。归属不清的锁文件再到对应应用核对。

退出码 0 表示完成该模式的采集，2 表示离线或采集不完整。保留已有证据并阅读 `warnings`、`errors` 及跳过项。其他非零退出按错误信息排查。限流时可使用已有的 `GH_TOKEN` 或 `GITHUB_TOKEN`。修改前用锁文件、源码和[上游资料](references/sources.md)复核推断。需要保存报告或复查时再使用[基线与输出选项](references/report-and-baseline.md#基线策略)。

## 验证与交付

整体验收默认用项目主语言和一组常用显示条件走查主界面，专项任务优先检查指定窗口。截图按需留存，多技能共用同一组，取样范围见[桌面界面验收](https://github.com/rockbenben/aishort-skills/blob/main/skills/desktop-app-style/SKILL.md#验收与交付)。

从[验证矩阵](references/verification-performance.md#最小验证矩阵)选择此次改动会影响的层次。按[报告指南](references/report-and-baseline.md#按任务交付)给出发现、实际改动、验证证据和待验条件。已获授权的发布按[发布验收](references/release-flow.md#下载说明与发布验收)跟踪到实际送达。
