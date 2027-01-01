---
name: xuanbai-workspace-triage
display_name: "玄白工坊 · 任务色标分诊工作台"
display_name_en: "Xuanbai Workspace Color Triage"
version: "2.1.0"
author: "Xuanbai Studio（玄白工坊）"
description: "离线开箱即用！由玄白工坊出品的任务色标与批量分诊工作台技能：内置 6 套高定图标视觉体系（宝石棱面/极简星曜/现代微徽章/瑞士棱晶等）、信息熵降噪留白法、每日 3 分钟任务收口 SOP 及零依赖本地 HTML 交互看板生成脚本；在 Google Antigravity 中还可无缝联动原生侧边栏色标 MCP App。"
description_zh: "离线开箱即用！玄白工坊出品的任务色标与批量分诊技能：内置 6 套高定图标视觉体系、每日 3 分钟收口 SOP 及本地交互 HTML 看板生成脚本，支持无损还原与 Antigravity 原生侧边栏联动。"
description_en: "Standalone-first task color-tagging & batch triage skill by Xuanbai Studio: 6 curated icon taxonomies, low-entropy focus rules, 3-minute daily triage SOP, zero-dependency local HTML board generator, plus optional Antigravity native sidebar MCP App companion."
examples_zh:
  - "用宝石棱面图标体系帮我把这份 Markdown 任务清单按今日重点/常驻/跟进/已完成分类并生成本地交互看板"
  - "用极简星曜风格对我的 40 条待办做低熵降噪整理，输出每日 3 分钟收口清单"
  - "查看 6 套任务色标视觉风格对比，并给出在 Antigravity 中挂载原生侧边栏色标插件的步骤"
examples_en:
  - "Classify my Markdown task list with the Faceted Jewels icon pack and generate a local interactive HTML triage board"
  - "Organize my 40 workspace tasks using Editorial Stars low-entropy rules and output a 3-minute daily review plan"
  - "Compare all 6 curated color-tag icon styles and show how to install the companion Antigravity Sidebar Colors MCP App"
---

# 玄白工坊 · 任务色标分诊工作台（Xuanbai Workspace Color Triage）

本技能由 **玄白工坊（Xuanbai Studio）** 出品，遵循 **「离线即用第一原则（Standalone-First）」**：无需登录、无需 API Key、零外部网络依赖，在任意 AI 客户端（WorkBuddy / Claude Code / Cursor / Codex / 百宝箱 / Antigravity）中均可直接完成任务视觉分级、批量分诊、无损前缀管理与本地交互 HTML 看板生成；在 Google Antigravity 环境中还可无缝搭配原生 MCP App **Sidebar Colors** 实现侧边栏一键同步。

---

## 一、离线核心方法论与参考规范（动工前先加载）

在为用户梳理任务清单、重构会话命名体系或生成交互式色标看板前，请先查阅内置的 3 份实操文档：
- **6 套高定图标与色标视觉分类法**：[references/color-taxonomy.md](references/color-taxonomy.md)
- **批量任务分诊与每日 3 分钟收口 SOP**：[references/triage-workflow.md](references/triage-workflow.md)
- **Antigravity 原生侧边栏 MCP App 进阶联动指南**：[references/antigravity-companion.md](references/antigravity-companion.md)

---

## 二、离线完整工作流（默认直接执行，零门槛）

### 第 1 步：选定低熵视觉图标包（默认「常规留白」原则）
对照 [references/color-taxonomy.md](references/color-taxonomy.md) 为用户匹配 6 套高定图标体系之一（默认推荐 **宝石棱面** 或 **极简星曜**，核心原则是**常规普通任务不加图标留白**，仅给重点/常驻/跟进/完成/系统任务着标，消除满屏视觉噪音）：
1. **宝石棱面（推荐）**：`♦️` 今日重点 · `💎` 置顶常驻 · `🔸` 进行中 · `❇️` 已完成 · `▫️` 系统自动
2. **极简星曜（瑞士极简）**：`✦` 今日重点 · `◈` 置顶常驻 · `◐` 进行中 · `✓` 已完成 · `◦` 系统自动
3. **现代微徽章（语义直觉）**：`🔥` 今日重点 · `🧭` 置顶常驻 · `⚡` 进行中 · `✅` 已完成 · `⚙️` 系统自动
4. **瑞士棱晶**：`🔺` 今日重点 · `💠` 置顶常驻 · `🔶` 进行中 · `🔹` 已完成 · `▫️` 系统自动
5. **经典圆点**：`🔴` `🟣` `🟡` `🟢` `⚪`
6. **建筑方块**：`🟥` `🟪` `🟨` `🟩` `⬜`

### 第 2 步：按确定性优先级规则执行分诊
严格按 [references/triage-workflow.md](references/triage-workflow.md) 的 5 级优先级分类，绝不误覆盖用户手工改名：
`人工覆写（含显式无色） ＞ 启用关键词子串规则 ＞ 置顶常驻 ＞ 系统自动会话 ＞ 常规留白`

### 第 3 步：一键生成本地离线交互 HTML 分诊看板（零依赖）
当用户提供本地 Markdown 清单（`- [ ] 任务名`）或 JSON 任务数组时，可直接调用内置零联网脚本生成可浏览器打开的单文件交互看板：

```bash
node scripts/triage-board.mjs --input tasks.md --preset faceted_jewels --out triage-board.html
# 或直接生成内置演示看板体验：
node scripts/triage-board.mjs --demo --preset faceted_jewels --out triage-board.html
```

生成的 HTML 看板支持暗/亮双主题、6 套图标风格一键切换、关键词搜索、分类筛选、单选/批量调色与导出已整理 Markdown。

---

## 三、进阶联动：Google Antigravity 原生侧边栏插件

如果用户正在使用 Google Antigravity 并希望直接用鼠标一键控制软件侧边栏会话颜色、置顶、星标、标签与安全还原，请按 [references/antigravity-companion.md](references/antigravity-companion.md) 指引安装同名开源 MCP App 插件 `antigravity-sidebar-colors`。

---

出品方：玄白工坊（Xuanbai Studio） · 官方主页与文档：https://xuanbaislide.com
