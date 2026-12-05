---
name: desktop-app-standard
description: >-
  Scaffold, maintain or audit Tauri/Electron apps, packaging, updaters and release CI.
  支持 WPF、Electron、Tauri 的“桌面整体验收”，以及 .NET SDK/TFM 静态审计。

metadata:
  version: "0.9.39"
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
      - scripts/delivery-checks.mjs
      - scripts/dotnet.mjs
      - scripts/review-baseline.mjs
      - scripts/checksums.mjs
      - scripts/release-version.mjs
      - scripts/release-state.mjs
      - scripts/release-assets.mjs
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

Next.js 静态导出首次接入桌面壳用 `nextjs-to-tauri` 或 `nextjs-to-electron`。WPF 实现、排障与发布用 `wpf-desktop`。

设计、修改或评审桌面界面时，使用已安装的 `desktop-app-style` 选择验收项。窗口接线查本技能的框架指南，样式和交互在实际 Electron 或 Tauri 窗口中验收。[共享桌面样式指南](https://github.com/rockbenben/aishort-skills/blob/main/skills/desktop-app-style/SKILL.md)

只读任务使用静态证据，禁止改动项目文件或执行会改变项目状态的安装、构建和测试。推送 tag、触发会公开 Release 的工作流、手动公开 Release、配置 secrets 和提交 winget 均按用户明确授权执行。

实施时按 [默认策略与优先级](references/house-style.md#优先级) 处理用户要求、兼容性与项目偏离。Tauri/Electron 的可写任务，包括局部和 CI 修复，按 [建议依赖升级规则](references/upgrade-dependencies.md#已采用的建议依赖必须升级) 处理已采用的组件。

先从应用所属 workspace、锁文件和构建入口确认框架与实际解析版本，再选择本次任务的入口。

| 任务 | 执行入口 |
| --- | --- |
| 桌面整体验收 | 自动识别应用框架，按[整体验收流程](#桌面整体验收)完成对比、更新和应用及界面复验。 |
| 通用维护 / 仅给仓库 | 运行在线审计，按 [Tauri](references/tauri.md) 或 [Electron](references/electron.md) 指南核查版本、安全、启动、打包和更新，并对照 [PR 检查模板](templates/workflows/ci.yml) 修复有证据的差距。 |
| 新建 / 整体升级 | 新项目走 [骨架搭建](references/bootstrap.md)，整体升级走 [依赖升级](references/upgrade-dependencies.md)，版本迁移时查 [升级采用清单](references/adopt-checklist.md)。 |
| 局部功能或故障 | 验证受影响的用户路径。Windows 安装版图标异常查 [Tauri 图标](references/tauri.md#windows-应用图标与任务栏) 或 [Electron 图标](references/electron.md#windows-图标排查与验收)。 |
| 只读评估 / 计划 | 从文件、已有产物和上游资料取证，交付差距、影响和验证方案。 |
| CI / 发布 / 清单 / winget | 取证用 `--ci-only` 和 [CI 排查](references/ci-traps.md)。实施用 [模板适配步骤](references/bootstrap.md#适配已有应用的-workflow) 与 [发布流程](references/release-flow.md)。 |
| .NET SDK / TFM / CI 审计 | 运行 `--dotnet`，按 [报告解读](references/report-and-baseline.md#事实与推断) 判断 SDK pin、TFM 和 CI 证据。 |
| 性能评估 / 优化 | 按 [性能测量约定](references/verification-performance.md#性能测量约定) 在同一环境建立基线并复测。 |

## 桌面整体验收

用户说“桌面整体验收”时，从指定路径或当前仓库进入。默认全面对比、实施兼容的更新与有证据的修复，并复验。“只报告”完成同样的对比和允许的本地验证，源码和依赖保持原样。“只读”使用静态审计和已有运行证据。“全面检查”等泛指按用户给出的范围走任务表。

1. 从实际应用入口识别框架。用应用 `.csproj` 的 `UseWPF` 确认 WPF，用 Tauri 配置和配套的 Cargo 清单确认 Tauri，用 Electron 依赖和主进程入口确认 Electron。多应用仓库按实际应用分别判断，区分共享前端与各自的桌面宿主。
2. 逐项对比实际解析版和可用目标。Electron 和 Tauri 以[审计脚本](#审计与证据)取框架和 CI 证据，再按[整体依赖升级](references/upgrade-dependencies.md)核对生产、开发、构建与测试的全部直接依赖和工具链。WPF 加载本机 `wpf-desktop`，按其依赖升级指南核对 SDK、TFM、运行时、NuGet 和 CI，可用 `--dotnet` 补充静态证据。用适用的公告源检查锁定的传递依赖，追到受影响的直接依赖和平台。
3. 按[验证矩阵](references/verification-performance.md#最小验证矩阵)检查应用的构建、测试、运行、打包、更新与系统集成。三种框架都加载本机 `desktop-app-style`，在可隔离配置和数据时启动目标桌面宿主，按实际界面选取验收项。Electron 和 Tauri 的 Web 渲染层按该技能查 `modern-web-guidance`。按[性能测量约定](references/verification-performance.md#性能测量约定)使用同条件基线判断优化机会。[共享桌面样式指南](https://github.com/rockbenben/aishort-skills/blob/main/skills/desktop-app-style/SKILL.md)
4. 默认先建立原版本的验证基线，再按兼容组合更新依赖、锁文件和相关 CI。实施可复现的缺陷修复和有测量依据的优化，并复测受影响路径。较大的架构或产品行为调整列为建议。遇到缺工具链、缺目标平台或兼容性阻碍，记下当前版、候选版和复查条件，继续独立可做的更新。涉及发布等外部操作按任务入口的授权范围执行。
5. 每个项目分别交付依赖与安全、构建与测试、打包与更新、系统集成、界面与交互、性能六方面的结论。列出关键依赖的原版本、候选版本和实际采用版本，以及问题证据、已实施改动、验证结果和待验原因。性能建议注明测量结果或待建立的基线。

## 审计与证据

`{SKILL_DIR}` 为技能根目录。审计需要 Node.js 22+，直接读取文件和上游元数据，无需执行目标项目脚本。

```sh
node "{SKILL_DIR}/scripts/audit.mjs" "<repo>"
node "{SKILL_DIR}/scripts/audit.mjs" "<repo>" --ci-only
node "{SKILL_DIR}/scripts/audit.mjs" "<repo>" --dotnet
node "{SKILL_DIR}/scripts/audit.mjs" "<repo>" --offline --json
```

默认输出终端。需要保存报告或供下次复查时，按 [基线策略](references/report-and-baseline.md#基线策略) 使用 `--out` 和审阅基线。

退出 0 表示已完成当前模式的采集，仍需审阅报告中的发现。退出 2 时读取已有报告的 `warnings` 和 `errors`，注明未核验的范围。`--offline` 跳过上游查询，预期返回 2，可继续使用本地证据。其他非零退出按错误信息排查。

多应用仓库先从仓库根目录采集共享 workflow，再到归属不清的应用目录核对其锁文件和入口。限流时可使用已有的 `GH_TOKEN` 或 `GITHUB_TOKEN`。修改前用锁文件、源码和[上游文档](references/sources.md)复核静态线索。

## 验证与交付

按 [验证矩阵](references/verification-performance.md#最小验证矩阵) 执行范围内检查。已获授权的发布按 [发布验收](references/release-flow.md#下载说明与发布验收) 跟踪到实际送达。按 [报告指南](references/report-and-baseline.md#按任务交付) 记录验证证据、改动和待验条件。
