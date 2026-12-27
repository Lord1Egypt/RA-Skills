---
name: ship-check
description: >-
  Use when a tool or app has just been built, rebuilt, or changed significantly and needs pre-release quality verification: hunting reproducible code bugs, dogfooding as a first-time user to fix UX friction, or producing prioritized product and UX proposals.
  新建或翻新工具后的发版前体检：对抗性查真 bug、以普通新用户视角真实走查并修复体验卡点，或输出带点菜菜单的功能与交互改进建议。
metadata:
  version: "1.0.17"
  author: rockbenben
  dated: "2026-12-26"
  openclaw:
    homepage: https://github.com/rockbenben/aishort-skills/tree/main/skills/ship-check
    files:
      - check-report.mjs
      - collect.mjs
      - tests/**
      - references/report.md
      - references/code-audit.md
      - references/new-user-walkthrough.md
      - references/proposal-menu.md
---

# 发版前体检

本地 AI 应用的全面体检同时核对随包入口、模型来源、实际设备与可解码输出。可用 local-ai-app 时按其验收路径取证，复用到 code 和 ux。仅打开首页时将推理标为未测。只查模型或 Python 整合包时直接走该专项。

已知单点故障直接定位。指定模式只做该项，全面体检按顺序独立汇报。

1. [code](references/code-audit.md) 验证缺陷是否可达，尝试证伪。
2. [ux](references/new-user-walkthrough.md) 实际走查，修复确认的局部问题。
3. [product](references/proposal-menu.md) 提供方案，等用户选择。

只读或仅建议时保持原状。优先隔离副本和测试账号。真实数据、线上或系统改动先获明确同意并备份，清理本轮痕迹。

先运行 `node "{SKILL_DIR}/collect.mjs" --inventory`。按[报告指南](references/report.md)核对证据。各模式连续两轮无新增才结束，整轮未验证中断计数。code 和 ux 计确认问题，product 计所有裁决，包括 ❌。证伪另列。
