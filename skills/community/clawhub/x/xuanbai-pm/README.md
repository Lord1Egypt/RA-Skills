# Xuanbai PM Skill（玄白工坊 · 活动项目经理全链路技能 v2.0.3）

> **离线即用第一原则（Standalone-First）+ 可选云端报价引擎**：面向公关活动、新品发布会、巡展与会展项目经理的 AI Agent 技能（支持 WorkBuddy / Claude Code / Cursor / Antigravity / Codex / OpenClaw）。
> **无需注册或配置密钥**，安装即可在本地完成 **P0 七问防漏项审计**、**单层计税/场馆透传/押金隔离合规报价结构表生成**、**已有报价单 9 组排雷体检**、**总价封顶科学压价反推** 及 **活动执行 12 件套落地文档**。

---

## 核心能力分层（离线即用 vs 可选云端进阶）

| 分层 | 运行位置 | 包含能力 |
| :--- | :--- | :--- |
| **离线完整可用层（默认）** | 本地 AI Agent（0 门槛 · 无需登录） | P0 七问防漏项校验脚本与规范、5 条一线财务合规铁律（单层计税/不可预见费/场馆透传/押金隔离/总价封顶反推公式）、已有报价单 A–I 九组排雷体检、活动执行 12 件套完整模板 |
| **可选云端进阶层** | 玄白工坊云端引擎（https://xuanbaislide.com） | 云端结构化合规报价包生成与多端协同管理 |

---

## 快速安装（Quick Start）

```bash
# Antigravity / 通用 Agent
git clone https://github.com/liyong1994221-collab/xuanbai-pm-skill.git ~/.agents/skills/xuanbai-pm

# Claude Code
git clone https://github.com/liyong1994221-collab/xuanbai-pm-skill.git ~/.claude/skills/xuanbai-pm
```

### 本地零联网运行 P0 七问校验

```bash
node scripts/xuanbai-pm.mjs validate-p0 --event-type "新品发布会" --city "南京" --headcount 300 --days 1 --stage "12m x 4m" --led "10m x 4m"
```

### 可选：连接云端引擎 / 远程 MCP

- **远程 MCP（Streamable HTTP）**：`https://xuanbaislide.com/mcp`（含 `xuanbai_pm_quote` 工具）
- **OpenAPI 3.1**：`https://xuanbaislide.com/openapi.json`
- **可选 CLI**：`node scripts/xuanbai-pm.mjs login --site https://xuanbaislide.com` → `cloud-quote`

---

## 仓库结构

```text
xuanbai-pm-skill/
├── SKILL.md                                # 离线即用 + 云端进阶核心技能说明
├── references/
│   ├── p0-seven-questions.md               # P0 七问前提核对门槛
│   ├── budget-compliance-rules.md          # 5 条活动报价财务合规铁律与 A-I 九组体检表
│   └── exec-pack-checklist.md              # 活动执行 12 件套交付清单
├── scripts/
│   └── xuanbai-pm.mjs                      # 零依赖 Node.js 本地 P0 校验与可选云端桥接 CLI
├── LICENSE                                 # MIT License
└── README.md
```

---

## 产品主页与技术支持

- **官网与在线工具**：https://xuanbaislide.com
- **问题反馈**：通过 GitHub Issues 或登录 https://xuanbaislide.com 提交建议。
