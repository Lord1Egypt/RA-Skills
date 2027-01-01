---
name: xuanbai-slide
display_name: "玄白工坊 · 画册级 PPT 生成器"
version: "2.0.3"
description: "画册级商业提案 PPT 技能（离线开箱即用 + 可选云端导出原生 PPTX）：无需登录即可在本地完成商业简报诊断、去 AI 味洗稿、6 大高定视觉色板匹配、9 大零白卡页型逐页蓝图及可放映 16:9 HTML 画册；需要 AI 定制底图、PDF/参考图解析与 100% 原生可编辑 PowerPoint (.pptx) 导出时，可按需连接云端引擎。"
---

# Xuanbai Slide（玄白工坊）画册级商业 PPT 技能

本技能遵循 **「离线即用第一原则（Standalone-First）+ 可选云端进阶导出」** 双层架构：
- **离线开箱完整可用（0 门槛、无需注册、无需 API Key）**：用户安装后即可直接在当前客户端内完成商业提案策略梳理、去 AI 味文案洗稿、6 大高定美学精准色板配型、9 大零白卡页型逐页分镜与讲者口播备注，并可直接生成单文件可浏览器放映的 16:9 高定 HTML 演示文稿。
- **可选云端进阶导出（按需升级）**：当用户需要将方案升级为「定制视觉底图 + 上传 PDF/Word/参考图深度提取视觉 DNA + 一键导出 100% 原生可编辑 `.pptx`」时，可通过远程 MCP 或 `scripts/xuanbai-slide.mjs` 连接云端引擎完成。

---

## 离线完整工作流（默认直接执行，无需登录）

收到用户的 PPT / 商业提案 / 发布会 / 复盘 / 改稿需求后，先加载以下 3 份内置专业规范：
- 排版与 9 大零白卡页型规范：[references/design-principles.md](references/design-principles.md)
- 6 大高定视觉美学精确 Hex 色板与字体栈：[references/aesthetic-palettes.md](references/aesthetic-palettes.md)
- 去 AI 味文案洗稿清单与双轨标准：[references/de-ai-copy-checklist.md](references/de-ai-copy-checklist.md)

### 第 1 步：30 秒诊断简报与选定视觉世界
快速确认或合理补全 4 项前提：
1. **受众与决策目标**（高管汇报 / 客户比稿 / 发布会现场 / 品牌升级）；
2. **核心商业矛盾**（当前痛点与希望听众看完做出的唯一决定）；
3. **目标页数**（支持 4–60 页自由定制，默认推荐 10–14 页）；
4. **视觉世界选型**：依据 [references/aesthetic-palettes.md](references/aesthetic-palettes.md) 从 6 大高定风格（`optical-glass` 光学琉璃 / `neo-guofeng` 新中式国风 / `cny-luxury` 新春高定 / `xhs-trendy` 小红书潮流 / `art-museum` 当代艺术展 / `obsidian-sculpture` 暗黑雕塑）中推荐最契合 1 项并给出精确 Hex 色板。

### 第 2 步：输出去 AI 味逐页画册蓝图（屏幕 + 口播双轨）
严格遵循 [references/de-ai-copy-checklist.md](references/de-ai-copy-checklist.md) 与 [references/design-principles.md](references/design-principles.md) 输出逐页结构：
- 每页必须包含：**页码与页型（9 大页型轮换，相邻不重复）** + **结论型主标题（≤18 字）** + **精炼上屏要点（≤120 字，去白卡）** + **视觉与构图指令** + **讲者口播备注（60–110 字）**；
- 若用户直接丢来旧 PPT 文案或大段草稿，立即执行「去官腔瘦身 + 结论句重构 + 5 步急救自检」，当场给出改前/改后对比。

### 第 3 步：本地直接生成 16:9 可放映 HTML 画册（免登即可交付成品）
若用户要求直接出可视化演示稿且未配置云端密钥，直接按选定的高定色板（精准 Hex + 1px 细线去白卡 + `tabular-nums` + 键盘翻页）在本地生成完整单文件 `deck.html`，让用户立刻在浏览器全屏放映审阅。

---

## 可选进阶：云端导出 100% 原生可编辑 PowerPoint (`.pptx`)

仅当用户明确要求 **导出 100% 原生可编辑 `.pptx`、云端批量配图或解析 PDF/参考图** 时，再执行以下可选云端步骤：
1. 检查云端授权状态：`node scripts/xuanbai-slide.mjs whoami`（若未登录可运行 `node scripts/xuanbai-slide.mjs login` 前往 https://xuanbaislide.com 授权）；
2. 调用云端渲染并下载可编辑 `.pptx`：
```bash
node scripts/xuanbai-slide.mjs generate --brief "<整理后的完整简报>" --pages 12 --out ./xuanbai-output
```
3. 如客户端已挂载远程 MCP 连接器（`https://xuanbaislide.com/mcp`），亦可直接调用 `xuanbai_list_styles`、`xuanbai_create_direction`、`xuanbai_generate_deck`。

---

产品主页与文档：https://xuanbaislide.com
