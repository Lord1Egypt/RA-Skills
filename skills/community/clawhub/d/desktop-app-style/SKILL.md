---
name: desktop-app-style
description: >-
  Design, implement, or review Electron, Tauri, and WPF desktop UI.
  设计或评审桌面窗口、标题栏、主题、响应式布局、控件和键盘交互。
metadata:
  version: "0.1.36"
  openclaw:
    homepage: https://github.com/rockbenben/aishort-skills/tree/main/skills/desktop-app-style
    files:
      - references/appearance.md
      - references/shell.md
      - references/content.md
      - references/feedback.md
---

# 桌面应用样式

本技能覆盖界面呈现、交互和验收。按应用已有功能和本次设计需求选用相关指南。

从用户指定的窗口和操作入手，确认目标系统、窗口类型、现有主题和控件库。局部改造沿用项目现有样式资源和平台控件。

评审截图时，指出具体窗口状态、受影响的控件和可见问题。如果截图里保存按钮只露出一半，可以报告遮挡，再给出缩窄窗口、滚动或用键盘到达按钮的复验步骤。有可运行的宿主时，执行这些操作并记录结果。

有公开 GitHub 仓库的应用必须在界面中至少提供一处带 GitHub 图标的可点击入口，直接打开该项目的公开仓库主页。位置按现有布局决定，可只显示图标，并提供可访问名称。GitHub 仓库可以是唯一的支持入口。验收时确认入口可找到，并检查点击后打开的是该项目的公开仓库。

## 按任务查阅

| 任务 | 指南 |
| --- | --- |
| 系统主题、滚动条、对比度、排版、图标、卡片与面板 | [主题、排版与视觉样式](references/appearance.md) |
| 标题栏、分栏与窗口缩放、导航、菜单、托盘、命令面板、工具栏与状态栏 | [窗口布局与导航](references/shell.md) |
| 表单、设置页、选择控件、列表与表格、批量预览、搜索、拖拽 | [表单、数据与内容操作](references/content.md) |
| 加载、空状态、操作反馈、弹窗、提示与帮助、动效 | [反馈、浮层与动效](references/feedback.md) |

先读主要任务对应的参考，再沿链接查阅受影响的行为。例如把搜索框移进标题栏时，从窗口布局查拖动区和系统按钮避让，再查搜索控件的交互。

## 按宿主查实现

- **Electron 和 Tauri 的 Web 渲染层。** 修改或评审 HTML、CSS、DOM 时，按当前任务在已安装的 `modern-web-guidance` 中用 `search` 和 `retrieve` 查对应指南，例如表单、弹窗、滚动条或响应式布局。根据项目最低支持的 Chromium 或 WebView 核对能力和回退。技能不可用时，查现有控件库或目标宿主的文档。
- **WPF 原生界面。** 实现沿用现有的 XAML 资源、控件模板、命令和自动化语义，框架细节查 `wpf-desktop`。

## 验收

- 实施时，按相关参考的验收场景在目标桌面宿主验证受影响的交互，并按改动范围检查窗口缩放、长译文、较大字号和系统外观切换。只读评审依据已有证据，标明待实机验证的行为。
- 紧凑控件分别检查图形大小和可点击范围，给相邻控件留出各自的点击区域。支持触屏的应用按实际输入设备试用。[点击目标尺寸](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)
- 检查键盘操作时焦点可见，尤其是固定栏和浮层附近。截图用于核对对齐、间距与颜色，交付时说明实际验证过的窗口、宿主和操作，以及待验证的行为。[焦点遮挡](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html)
