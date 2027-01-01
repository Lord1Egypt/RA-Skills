# 玄白工坊 · 任务色标分诊工作台（Xuanbai Workspace Color Triage）

> 离线开箱即用的跨平台 AI 任务色标分诊 Skill，由 **玄白工坊（Xuanbai Studio）** 出品。

## 核心能力

- **6 套高定图标视觉体系**：宝石棱面（`♦️ 💎 🔸 ❇️ ▫️`）、极简星曜（`✦ ◈ ◐ ✓ ◦`）、现代微徽章（`🔥 🧭 ⚡ ✅ ⚙️`）、瑞士棱晶（`🔺 💠 🔶 🔹 ▫️`）、经典圆点与建筑方块，默认「常规任务留白降噪」；
- **零联网本地 HTML 交互看板**：内置零依赖脚本 `scripts/triage-board.mjs`，一键把任意 Markdown / JSON 清单编译为暗/亮双主题交互分诊看板；
- **确定性 5 级分类优先级 + 每日 3 分钟收口 SOP**：详见 `references/color-taxonomy.md` 与 `references/triage-workflow.md`；
- **Google Antigravity 进阶联动**：配套开源原生侧边栏 MCP App [antigravity-sidebar-colors](https://github.com/liyong1994221-collab/antigravity-sidebar-colors)，直接在 Antigravity 侧边栏实现鼠标点选变色、Shift 批量整理、50 步撤销与安全条件还原。

## 快速体验

```bash
node scripts/triage-board.mjs --demo --preset faceted_jewels --out triage-board.html
```

## 关于玄白工坊

- 官方主页与工具生态：https://xuanbaislide.com
- 开源协议：MIT
