# Xuanbai Slide Skill（玄白工坊 · 画册级商业 PPT 技能 v2.0.3）

> **离线即用第一原则（Standalone-First）+ 可选云端原生可编辑 PPTX 导出**：面向 WorkBuddy / Claude Code / Cursor / Antigravity / Codex / OpenClaw 等主流 AI Agent。
> **无需注册或配置密钥**，安装即可在本地完成商业提案诊断、去 AI 味洗稿、6 大高定视觉美学精确色板配型、9 大零白卡页型逐页分镜及单文件可放映 16:9 HTML 画册；进阶需要 AI 定制视觉底图、PDF/参考图深度解析与 **100% 原生可编辑 PowerPoint (`.pptx`)** 时，可按需连接云端引擎。

---

## 核心特性（Core Features）

### 1. 离线开箱完整可用（零门槛 · 零 API 依赖）
- **零白卡画册与 9 大页型蓝图**（`references/design-principles.md`）：5 条画册审美铁律、留白 ≥35% 与字阶跳跃率 ≥2.2× 量化标准、9 大经典页面结构与本地 16:9 可放映 HTML 交付规范。
- **6 大高定视觉美学色板 Token 库**（`references/aesthetic-palettes.md`）：内置 `optical-glass`、`neo-guofeng`、`cny-luxury`、`xhs-trendy`、`art-museum`、`obsidian-sculpture` 的精确 Hex 色值、60/30/10 配比及免费可商用字体栈。
- **商业提案去 AI 味质检清单**（`references/de-ai-copy-checklist.md`）：20 组禁用官腔黑话直译改写对照、屏幕书面语 vs 讲者口播备注双轨模板及交付前 5 步急救自检。

### 2. 可选云端进阶渲染（https://xuanbaislide.com）
- 支持 **4–60 页任意自定义页数**，以及 **参考文档（PDF/DOCX/PPTX/TXT/MD）与参考图（PNG/JPG/WEBP）** 深度分析；
- 屏幕商业书面语 + 演讲者自然口播备注双轨直出，配套定制视觉底图；
- 编译导出 **100% 原生可编辑 `.pptx`**（文字、矢量、配色、备注全部可二次编辑）。

---

## 方式一：远程 MCP 一键直连（推荐 · WorkBuddy / Cherry Studio / Trae / Cursor）

前往 **https://xuanbaislide.com** 登录后在「积分钱包 → Skill 密钥」创建 `xb_live_...` 密钥后直接挂载（`xuanbai_list_styles` 支持免鉴权直接调用）：

```json
{
  "mcpServers": {
    "xuanbai-slide": {
      "type": "streamable-http",
      "url": "https://xuanbaislide.com/mcp",
      "headers": { "Authorization": "Bearer <你的xb_live_密钥>" }
    }
  }
}
```

- **Official MCP Registry 官方总源**：`io.github.liyong1994221-collab/xuanbai-slide`
- **OpenAPI 3.1 地址**（扣子 Coze / Dify / 百炼）：`https://xuanbaislide.com/openapi.json`

---

## 方式二：安装 Agent Skill（Quick Start）

```bash
# Antigravity / 通用 Agent
git clone https://github.com/liyong1994221-collab/xuanbai-slide-skill.git ~/.agents/skills/xuanbai-slide

# Claude Code
git clone https://github.com/liyong1994221-collab/xuanbai-slide-skill.git ~/.claude/skills/xuanbai-slide
```

如需调用云端原生 `.pptx` 导出 CLI（可选）：

```bash
node scripts/xuanbai-slide.mjs login --site https://xuanbaislide.com
node scripts/xuanbai-slide.mjs whoami
node scripts/xuanbai-slide.mjs generate --brief "12页品牌发布会商业提案" --pages 12 --out ./output
```

---

## 仓库结构

```text
xuanbai-slide-skill/
├── SKILL.md                             # 离线即用 + 云端进阶核心技能说明
├── mcp.json                             # Streamable HTTP 远程 MCP 配置模板
├── connector-meta.json                  # 连接器元数据
├── references/
│   ├── design-principles.md             # 零白卡画册铁律与 9 大页型蓝图
│   ├── aesthetic-palettes.md            # 6 大高定视觉美学精确 Hex 色板与字体栈
│   └── de-ai-copy-checklist.md          # 去 AI 味文案质检清单与双轨标准
├── scripts/
│   └── xuanbai-slide.mjs                # 零依赖 Node.js 可选云端桥接 CLI
├── LICENSE                              # MIT License
└── README.md
```

---

## 产品主页与技术支持

- **在线创作台与文档**：https://xuanbaislide.com
- **问题反馈**：通过 GitHub Issues 或登录 https://xuanbaislide.com 提交产品建议与技术支持请求。
