# Xuanbai PM Skill（玄白工坊 · 活动项目经理全链路技能）

> **开源基础骨架 + 云端合规报价引擎**：面向公关活动、发布会、巡展与展厅项目经理的 AI Agent 技能（支持 Claude Code / Cursor / Antigravity / Codex）。
> 本地免费完成 **P0 七问需求卡核验** 与 **执行 12 件套清单梳理**；真正生成 **合规单层计税对客报价架构、场馆透传/押金隔离、A–I 自检报告与执行包** 时，自动跳转 **Xuanbai Slide（玄白工坊）独立网站** 登录授权并共享积分钱包。

---

## 核心能力分层（免费本地 vs 云端专业版）

| 分层 | 运行位置 | 包含能力 |
| :--- | :--- | :--- |
| **免费基础层** | 本地 AI Agent（0 积分） | P0 七问需求卡核查、活动规模基础校验、执行 12 件套检查骨架与报馆注意事项 |
| **云端专业层** | 玄白工坊网站（按量透明计费，共享玄白工坊积分） | 单层计税报价结构推导、场馆固定费 0 加价透传隔离、施工押金单列不计总价、A–I 九组自检摘要与全套执行排期清单 |

---

## 快速安装（Quick Start）

### 1. 克隆到你的 Agent 技能目录

```bash
# Antigravity / 通用 Agent
git clone https://github.com/liyong1994221-collab/xuanbai-pm-skill.git ~/.agents/skills/xuanbai-pm

# Claude Code
git clone https://github.com/liyong1994221-collab/xuanbai-pm-skill.git ~/.claude/skills/xuanbai-pm
```

### 2. 登录绑定玄白工坊账号

```bash
node scripts/xuanbai-pm.mjs login --site https://xuanbaislide.com
```

> **也支持 0 安装远程 MCP / OpenAPI 接入**：
> - **WorkBuddy / Cherry Studio / Trae / Cursor / Cline / Claude Code**：直接添加远程 Streamable HTTP MCP `https://xuanbaislide.com/mcp`（Header 填 `Authorization: Bearer xb_live_...`），即可调用 `xuanbai_pm_quote`、`xuanbai_generate_deck` 等全部 5 个工具。
> - **扣子（Coze.cn → 豆包）/ Dify / 阿里百炼 / 腾讯元器**：直接导入 OpenAPI Schema `https://xuanbaislide.com/openapi.json`。

### 3. 本地校验 P0 七问 & 发起云端合规报价

```bash
# 本地免费校验 P0 七问完整性
node scripts/xuanbai-pm.mjs validate-p0 --event-type "新品发布会" --city "南京" --headcount 300 --days 1 --stage "12m x 4m" --led "10m x 4m"

# 跳转云端生成合规报价架构与执行包（共享玄白工坊积分）
node scripts/xuanbai-pm.mjs cloud-quote --event-type "新品发布会" --city "南京" --headcount 300 --days 1 --stage "12m x 4m" --led "10m x 4m" --out ./pm-output
```

---

## 仓库结构

```text
xuanbai-pm-skill/
├── SKILL.md                           # AI Agent 自动识别与调用的核心技能说明
├── scripts/
│   └── xuanbai-pm.mjs                 # 零依赖 Node.js 校验与云端桥接 CLI（含自动更新提醒）
├── references/
│   ├── p0-seven-questions.md          # P0 七问需求核对规范与合规红线
│   └── exec-pack-checklist.md         # 活动执行 12 件套公开框架清单
├── LICENSE                            # MIT License
└── README.md
```

---

## 官方微信与创作者交流群（问题反馈 / 版本更新）

扫码添加 **玄白工坊官方微信**（永久有效），备注 **「玄白工坊」** 即刻拉你进创作者交流群，同步最新报价基准、使用答疑与内测体验积分：

<p>
  <img src="assets/wechat-qr.png" width="210" alt="扫码添加玄白工坊官方微信" />
</p>

- **微信号**：`xuanbai_slide`（支持微信直接搜索或扫码添加，备注「玄白工坊」拉进交流群）
- **实时微信名片与最新公告**：https://xuanbaislide.com/community
- **在线提交改进建议**：登录玄白工坊工作台点击底部「问题与建议反馈」，被采纳的建议将自动获赠积分奖励。
