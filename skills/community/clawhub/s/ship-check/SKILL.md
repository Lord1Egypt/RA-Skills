---
name: ship-check
description: >-
  Use when a tool or app has just been built, rebuilt, or changed significantly and needs pre-release quality verification: hunting reproducible code bugs, dogfooding as a first-time user to fix UX friction, or producing prioritized product and UX proposals.
  新建或翻新工具后的发版前体检：对抗性查真 bug、以普通新用户视角真实走查并修复体验卡点，或输出带点菜菜单的功能与交互改进建议。
metadata:
  version: "1.0.4"
  author: rockbenben
  dated: "2026-12-09"
  openclaw:
    homepage: https://github.com/rockbenben/aishort-skills/tree/main/skills/ship-check
    files:
      - references/code-audit.md
      - references/new-user-walkthrough.md
      - references/proposal-menu.md
---

# 发版前体检

单点故障直接定位，指定模式只做该项。全面体检按下列顺序进行，每阶段用用户语言分别汇报确认与证伪数量。只读或仅建议时不修改。

1. [code](references/code-audit.md) 逐文件检查，用正常路径、具体输入和可观察后果证伪猜想，最小修复并复验。
2. [ux](references/new-user-walkthrough.md) 从新用户入口实际操作，沿原设计修复文案、默认值、反馈与局部交互。
3. [product](references/proposal-menu.md) 复核修后仍存在的问题，按优先级提供选择菜单。增删功能、隐藏入口、改变习惯或增加步骤、弹窗与设置均待用户选择。

优先隔离副本和测试账号。真实数据、线上或系统改动先获明确同意并备份，结束清理本轮痕迹。排除偏好与不可达故障，连续两轮无值得处理的新问题即停。注明受阻与未验范围。
