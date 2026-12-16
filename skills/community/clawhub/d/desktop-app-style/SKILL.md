---
name: desktop-app-style
description: >-
  Design, implement or review desktop UI for Electron, Tauri and WPF.
  适用于窗口布局、主题与控件、键盘交互、截图评审和实机界面验收。
metadata:
  version: "0.1.60"
  openclaw:
    homepage: https://github.com/rockbenben/aishort-skills/tree/main/skills/desktop-app-style
    files:
      - references/appearance.md
      - references/shell.md
      - references/commands.md
      - references/forms.md
      - references/content.md
      - references/feedback.md
---

# 桌面应用样式

从目标系统、指定窗口和用户动作开始。设计给出布局与状态，实施沿用控件库，截图评审区分可见问题与待实测项。整体验收可交 desktop-app-standard 汇总。

## 通用交互方案

- [主题](references/appearance.md)沿用语义色、系统状态、键盘焦点和可访问名称。
- [窗口](references/shell.md)核对尺寸、缩放、恢复与导航，保留系统操作。
- [命令](references/commands.md)让菜单、快捷键和工具栏共用目标及可用状态。录制快捷键时提示冲突。
- [表单](references/forms.md)从已存值初始化草稿，异步回填保留编辑，分模式暂存，仅合并改动。
- [列表](references/content.md)用稳定标识，丢弃过期结果，拖拽提供键盘替代。
- [反馈](references/feedback.md)区分空库、无匹配和失败，重试前查实际完成状态。

公开 GitHub 项目提供带图标和可访问名称的仓库主页入口。Electron／Tauri 按最低 Chromium 或 WebView 复验窗口命令与拖动区。WPF 复用 XAML 资源，非客户区、DPI 和贴靠查 wpf-desktop。

## 验收与交付

默认按主语言、常用显示条件走查，专项按指定窗口。仅按要求截图，每个独立界面选代表图，跨技能复用。实机完成主操作再试高风险状态，如窄窗长译文、选择切换、异步乱序或设置重开。记录宿主、步骤、预期、观察和未验证条件。
