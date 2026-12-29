---
name: desktop-app-standard
description: >-
  Scaffold, maintain and audit Tauri and Electron apps, packaging, updaters and CI. Includes optional online dependency checks and GitHub release workflows for verified drafts. 桌面整体验收（含 WPF）和 .NET SDK／TFM 静态审计。

permissions:
  - filesystem
  - network
  - env
  - shell

metadata:
  version: "0.9.102"
  openclaw:
    homepage: https://github.com/rockbenben/aishort-skills/tree/main/skills/desktop-app-standard
    emoji: "📐"
    requires:
      bins: ["node"]
    files:
      - scripts/audit.mjs
      - scripts/check-workflow.mjs
      - scripts/check-evidence.mjs
      - scripts/collect.mjs
      - scripts/observe-electron.mjs
      - references/collection.md
      - templates/evidence.example.json
      - templates/tauri-uninstall.nsh
      - templates/nsis-busy.nsh
      - templates/electron-machine.nsh
      - tests/**
      - scripts/core.mjs
      - scripts/app-context.mjs
      - scripts/ci-traps.mjs
      - scripts/winget-bash.mjs
      - scripts/vendor/unbash.mjs
      - scripts/vendor/unbash-LICENSE.txt
      - scripts/winget-commands.mjs
      - scripts/winget-order.mjs
      - scripts/vendor/js-yaml.mjs
      - scripts/vendor/js-yaml/LICENSE.txt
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
      - references/ci-traps.md
      - references/tauri.md
      - references/electron.md
      - references/adopt-checklist.md
      - references/report-and-baseline.md
      - references/verification-performance.md
      - templates/workflows/ci.yml
      - templates/workflows/release-tauri.yml
      - templates/workflows/release-electron.yml
      - templates/desktop-policy.example.json
      - templates/winget-readiness.example.json
      - templates/performance-record.md
---

# Desktop App Standard

## 任务入口

以浏览器为界面的本地 Python 推理工具，模型与整合包验收优先用 local-ai-app。若同时包含桌面壳，这里负责安装、更新和进程退出，另查随包推理和模型缓存。纯本地 Web 服务无需引入桌面壳。

定位应用、锁文件和工作流。首次封装 Next.js 用 nextjs-to-electron 或 nextjs-to-tauri，WPF 原生问题用 wpf-desktop，界面用 desktop-app-style。新建查[搭建](references/bootstrap.md)，维护查 [Electron](references/electron.md) 或 [Tauri](references/tauri.md)。

只读保持项目原状。可写时按[项目约束](references/house-style.md)与[升级范围](references/upgrade-dependencies.md)处理兼容更新和有证据的修复。标签、凭据、公开发布及 winget 需相应授权。

## 审计与证据

从应用根用 Node 22+ 运行 `node "{SKILL_DIR}/scripts/audit.mjs" . --offline --json`。仅查 .NET 加 `--dotnet`，混合仓库分别运行。离线或不完整返回 2，仍需审阅结果。在线去掉 --offline 会向上游发送依赖名和版本，即使只查 CI 也可能联网。仅获准时用 --use-github-token 读取 GitHub 令牌。

按[采集指南](references/collection.md)检查目标，发布问题查 [CI](references/ci-traps.md)。按[跨框架验收](references/desktop-acceptance.md)和[验证矩阵](references/verification-performance.md)选择实测路径。按[报告与基线](references/report-and-baseline.md)说明已确认影响、证据和待验条件。
