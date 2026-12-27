---
name: desktop-app-style
description: >-
  Design, implement or review desktop UI for Electron, Tauri and WPF.
  适用于窗口布局、主题与控件、键盘交互、截图评审和实机界面验收。
metadata:
  version: "0.1.78"
  openclaw:
    homepage: https://github.com/rockbenben/aishort-skills/tree/main/skills/desktop-app-style
    files:
      - contrast.mjs
      - check-controls.mjs
      - collect-dom.mjs
      - chromium.mjs
      - collect-window.ps1
      - references/dom.md
      - tests/**
      - references/controls.json
      - references/observations.json
      - references/appearance.md
      - references/shell.md
      - references/commands.md
      - references/feedback.md
---

# 桌面应用样式

按目标宿主和用户任务选择[外观](references/appearance.md)、[窗口](references/shell.md)、[命令、表单与列表](references/commands.md)与[反馈](references/feedback.md)。沿用现有控件库。公开 GitHub 项目提供带图标和可访问名称的仓库入口。

## 验收与交付

截图评审只判断可见问题。实机默认主语言和常用显示条件，专项按指定范围。走通核心任务，再选窄窗、长译文、异步乱序或设置重开等高风险场景。仅按需截图并复用。报告宿主、步骤、预期、观察和未验证条件。

## 在目标项目运行

Node 22.6+。按[采集指南](references/dom.md)或宿主事件生成 UTF-8 数组。按业务选择[控件](references/controls.json)和[其他实测样例](references/observations.json)，替换为实际值。样例不能作为实测证据。

```sh
node "{SKILL_DIR}/check-controls.mjs" --list-kinds
node "{SKILL_DIR}/check-controls.mjs" desktop-controls.json --require command,activation
node "{SKILL_DIR}/contrast.mjs" --file contrast.json
```

按承诺替换必测项。颜色单独记录 role、foreground 和 background，使用实际合成值。
