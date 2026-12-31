# Xuanbai Slide Skill（玄白工坊 · AI Agent 商业提案技能）

> **开源工作流骨架 + 云端高定渲染引擎**：面向 Claude Code / Cursor / Antigravity / Codex 等主流 AI Agent。
> 本地免费完成简报梳理与大纲打磨；真正生成 **20 套展览级画册版式**、解析参考文档/参考图视觉 DNA 并导出 **100% 原生可编辑 PowerPoint (`.pptx`)** 时，自动跳转 **Xuanbai Slide（玄白工坊）独立网站** 登录授权并共享积分钱包。

---

## 核心特性（Core Features）

- **本地基础免费层（零积分消耗）**：内置结构化简报梳理、结论型标题（Action Title）校验与去 AI 官腔规则，安装即可在本地 Agent 先理清叙事骨架。
- **云端高定出稿（跳转玄白工坊网站）**：
  - 支持 **4–60 页自定义页数**，以及 **参考文档（PDF/DOCX/PPTX/TXT/MD）与参考图（PNG/JPG/WEBP）** 上传分析，自动抽取文档硬数据与参考图视觉基因（主色板、明暗气质与光影调性）。
  - 20 种博物馆画册级版式（含 `editorial` / `sparkline` / `hero-stat` / `bento` / 空间动线平面 `flow-map` / 情绪节奏曲线 `curve` / 三层架构 `architecture` / 多维矩阵 `matrix-compare`）。
  - 屏幕商业书面语 + 演讲者自然口播备注（Speaker Notes）双轨直出，配套三层定制视觉底图。
  - 编译 **100% 原生可编辑 `.pptx`**（文字、矢量、配色、备注全部可二次编辑）。
- **透明积分体系**：网页端与本 Skill 共用同一个玄白工坊账号与积分钱包；新用户注册赠送体验积分，支持兑换码秒充，积分长期有效、按实际用量透明扣除。
- **自动获取最新更新与共创社区**：每次云端运行结束后自动拉取玄白工坊最新功能公告与活跃微信交流群入口，不错过新模板与版本迭代。

---

## 方式一：远程 MCP 一键直连（推荐 · 零下载支持 WorkBuddy / Cherry Studio / Trae / Cursor / 豆包扣子）

无需克隆仓库或安装 Node.js！前往 **https://xuanbaislide.com** 注册/登录（新用户赠体验积分），在「积分钱包 → Skill 密钥」创建一个 `xb_live_...` 密钥后直接挂载：

```bash
# WorkBuddy（腾讯 CodeBuddy）一行接入
codebuddy mcp add --transport http xuanbai-slide https://xuanbaislide.com/mcp --header "Authorization: Bearer <你的xb_live_密钥>"
```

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

- **扣子（Coze.cn → 发布至豆包）/ Dify / 阿里百炼 / 腾讯元器**：直接导入 OpenAPI 3.1 地址 `https://xuanbaislide.com/openapi.json` 即可自动识别 5 个云端工具并支持 72 小时直链下载可编辑 `.pptx`。

---

## 方式二：安装 Agent Skill（Quick Start）

### 1. 克隆到你的 Agent 技能目录

```bash
# Antigravity / 通用 Agent
git clone https://github.com/liyong1994221-collab/xuanbai-slide-skill.git ~/.agents/skills/xuanbai-slide

# Claude Code
git clone https://github.com/liyong1994221-collab/xuanbai-slide-skill.git ~/.claude/skills/xuanbai-slide
```

### 2. 登录关联玄白工坊网站（首次使用）

```bash
# 默认直连玄白工坊独立站 https://xuanbaislide.com
node scripts/xuanbai-slide.mjs login --site https://xuanbaislide.com
```

运行后会生成一个一次性授权链接，在浏览器中打开玄白工坊网站登录（或注册领取体验积分）并点击「确认授权」，终端即可自动保存专属 API Key 至 `~/.xuanbai/credentials.json`。

### 3. 一键发起云端提案生成并下载可编辑 `.pptx`

```bash
# 查看当前账号与剩余积分
node scripts/xuanbai-slide.mjs whoami

# 仅生成策略定调与色板大纲（支持自定义 4-60 页，可选附带参考文档/参考图）
node scripts/xuanbai-slide.mjs direction --brief "为新能源汽车品牌制作14页新品发布会提案，含空间动线与情绪曲线" --pages 14 --doc ./brief.pdf --ref ./style.jpg

# 端到端生成全套画册 HTML + 原生可编辑 .pptx 并下载到当前目录
node scripts/xuanbai-slide.mjs generate --brief "为高端消费品牌制作10页年度峰会全案提案" --pages 10 --out ./output
```

---

## 仓库结构

```text
xuanbai-slide-skill/
├── SKILL.md                        # AI Agent 自动识别与调用的核心技能说明
├── scripts/
│   └── xuanbai-slide.mjs           # 零依赖 Node.js 云端桥接 CLI（登录授权 / 素材上传 / 云端出稿 / 下载PPTX / 更新提醒）
├── references/
│   └── design-principles.md        # 公开版商业提案设计方法论
├── LICENSE                         # MIT License
└── README.md
```

---

## 官方微信与创作者交流群（问题反馈 / 版本更新）

扫码添加 **玄白工坊官方微信**（永久有效），备注 **「玄白工坊」** 即刻拉你进创作者交流群，获取最新画册版式、使用答疑与内测体验积分：

<p>
  <img src="assets/wechat-qr.png" width="210" alt="扫码添加玄白工坊官方微信" />
</p>

- **微信号**：`xuanbai_slide`（支持微信直接搜索或扫码添加，备注「玄白工坊」拉进交流群）
- **实时微信名片与最新公告**：https://xuanbaislide.com/community
- **在线提交改进建议**：登录玄白工坊工作台（https://xuanbaislide.com）点击底部「问题与建议反馈」，被采纳的改进建议将自动获赠积分奖励。
