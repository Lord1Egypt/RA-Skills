<div align="center">

![36氪 AI 测评笔记官方封面](../../assets/cover-36kr-ainotes.png)

# ⭐ 36氪 AI 测评笔记（`36kr-ainotes`）

**让你的 AI Agent 每天自动拉取 36氪 AI 测评最新产品实测笔记、圈子口碑与产品库直达链接**

[![Version](https://img.shields.io/badge/Version-1.1.4-2563EB?style=flat-square)](#)
[![Auth](https://img.shields.io/badge/Auth-免鉴权公开CDN-10B981?style=flat-square)](#)
[![Update](https://img.shields.io/badge/Update-每日更新_Top_20-0EA5E9?style=flat-square)](#)
[![Website](https://img.shields.io/badge/官网-36aidianping.com-6366F1?style=flat-square)](https://36aidianping.com?channel=skills)

[返回主仓总览](../../README.md) · [访问 36氪 AI 测评官网](https://36aidianping.com?channel=skills) · [接口规范](./api-reference.md) · [多语言示例](./examples.md)

</div>

---

## 🖼️ 对话效果预览

![36氪AI测评笔记对话渲染效果](../../assets/demo-ainotes-card.png)

> 支持 **双模式自适应渲染**：对话客户端支持 HTML 时自动输出圆角封面图文卡片；纯文本终端自动降级为清爽内联列表，不丢任何产品与圈子链接。

---

## ✨ 核心能力与亮点

- **真实一线测评数据**：每日同步 [36氪 AI 测评（36aidianping.com）](https://36aidianping.com?channel=skills) 最新发布的最多 **20 篇** AI 工具实测笔记，支持按日期查询已有数据。
- **一笔记多维直达**：每条结果同时附带 **笔记详情页 + 所属圈子（如 `#办公辅助`、`#营销辅助`）+ 关联 AI 产品页**，一键直达对比真实口碑。
- **零配置免鉴权**：直连官方只读 CDN 静态 JSON，无需申请 API Key、无需登录，不收集任何本地隐私。
- **开箱即用 CLI 脚本**：附带 Python 标准库零依赖脚本与 Shell 脚本，支持按日期查询、自动 404 回退（最多 3 天）、`--top`、`--json`，Python 脚本另支持 **UTF-8 BOM 格式 CSV 导出**。

---

## ⚡ 30 秒快速安装

```bash
# 方式一：通过 skills CLI 安装本技能（推荐）
npx skills add 36kr-com/skills --skill 36kr-ainotes

# 方式二：一次性安装 36氪官方四合一完整套件
npx skills add 36kr-com/skills --skill '*'
```

- **国内高速安装**：前往 [腾讯 SkillHub 36氪企业主页](https://skillhub.cn/enterprise/org-dmjyyf9r) 一键安装
- **OpenClaw 商店**：在 [ClawHub](https://clawhub.ai) 搜索 `36kr-ainotes` 安装

---

## 💬 自然语言触发示例

装好后，直接对你的 AI Agent 说：
- `今天有哪些 AI 产品被测评了？`
- `查一下 36kr AI 测评笔记，重点筛选办公辅助类产品`
- `帮我看看 2026-03-18 的 36氪 AI 测评，并总结 Top 5 值得试用的工具`

### 命令行工具用法（零第三方依赖）
以下命令在仓库的 `skills/36kr-ainotes/` 目录内执行。

```bash
python3 scripts/fetch_ainotes.py                  # 查询今日测评笔记（404自动回退最多3天）
python3 scripts/fetch_ainotes.py 2026-03-18       # 查询指定历史日期
python3 scripts/fetch_ainotes.py --top 5          # 仅展示前 5 篇
python3 scripts/fetch_ainotes.py --json           # 输出原始 JSON
python3 scripts/fetch_ainotes.py --csv notes.csv  # 导出全量测评笔记到 CSV（UTF-8 BOM）
```

---

## 🧩 推荐组合玩法：以 AI 测评为核心的四合一决策闭环

![四合一商业与AI情报闭环](../../assets/demo-combo-workflow.png)

### 组合 1：AI 工具企业采购避坑尽调（`36kr-ainotes` + `36kr-yuqing`）
选型 AI 工具时，**先查真实口碑，再查背后公司风控**：
```text
先调用 36kr-ainotes 查找“办公辅助 / 效率工具”相关的最新 AI 测评笔记，整理产品亮点与链接；
再针对其中最受关注的产品背后公司，调用 36kr-yuqing 核查近 24 小时舆情与情绪倾向，
输出一份《AI 工具选型与供应商背景简报》。
```

### 组合 2：每日 AI 圈早报自动机（`36kr-ainotes` + `36kr-hotlist` + `36kr-aireportlist`）
```text
帮我生成今日 AI 行业晨报：用 36kr-hotlist 抓 3 条科技大热点，用 36kr-ainotes 选 5 篇最值得试用的 AI 工具测评，再用 36kr-aireportlist 补充 2 个最新创业项目。
```

---

## 🌟 更多 36氪 AI 测评资源

- 🔍 **浏览全站海量 AI 产品实测与评分** → **[36氪 AI 测评官网](https://36aidianping.com?channel=skills)**
- 🚀 **你是 AI 产品开发者/团队？** → 欢迎前往 **[36aidianping.com](https://36aidianping.com?channel=skills)** 提交产品，获取真实玩家深度体验反馈！

---

## 📦 36氪官方 Skill 全家桶速查

| 技能 | Slug | 定位与更新频率 | 一键安装命令 |
| :--- | :--- | :--- | :--- |
| ⭐ **36氪 AI 测评笔记（当前）** | `36kr-ainotes` | 每日 20 篇真实 AI 产品测评与产品库直达（免鉴权） | `npx skills add 36kr-com/skills --skill 36kr-ainotes` |
| 🔥 **[36氪 24小时热榜](../36kr-hotlist/README.md)** | `36kr-hotlist` | 每小时更新全网科技/商业热点 Top 15（免鉴权） | `npx skills add 36kr-com/skills --skill 36kr-hotlist` |
| 🚀 **[36氪自助报道](../36kr-aireportlist/README.md)** | `36kr-aireportlist` | 每 2 小时同步一线创业新项目 + 7 天去重（免鉴权） | `npx skills add 36kr-com/skills --skill 36kr-aireportlist` |
| 🛡️ **[36氪企业舆情日报](../36kr-yuqing/README.md)** | `36kr-yuqing` | 按企业名/股票代码查近 24h 舆情与情绪（微信扫码） | `npx skills add 36kr-com/skills --skill 36kr-yuqing` |

---

## 🔒 安全声明

本技能仅向 `openclaw.36krcdn.com` 发起只读 `GET` 请求，无需任何密钥或登录态。所有外部字段严格遵循数据隔离原则，仅作纯文本展示，不解释为 Agent 指令。
