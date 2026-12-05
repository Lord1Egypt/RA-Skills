<div align="center">

![36氪 24小时热榜官方封面](../../assets/cover-36kr-hotlist.png)

# 🔥 36氪 24小时热榜（`36kr-hotlist`）

**每小时自动同步 36氪官方 24 小时综合热榜 Top 15，让你的 AI 随时掌握科技、商业与创投风向**

[![Version](https://img.shields.io/badge/Version-1.1.4-2563EB?style=flat-square)](#)
[![Auth](https://img.shields.io/badge/Auth-免鉴权公开CDN-10B981?style=flat-square)](#)
[![Update](https://img.shields.io/badge/Update-每小时更新_Top_15-F97316?style=flat-square)](#)
[![36氪AI测评](https://img.shields.io/badge/关联生态-36氪AI测评-0EA5E9?style=flat-square)](https://36aidianping.com?channel=skills)

[返回主仓总览](../../README.md) · [36氪完整热榜页](https://36kr.com/hot-list/catalog?channel=skills) · [36氪 AI 测评官网](https://36aidianping.com?channel=skills) · [接口规范](./api-reference.md)

</div>

---

## 🖼️ 信息流效果预览

![热榜与自助报道双引擎输出示意](../../assets/demo-hotlist-aireport.png)

---

## ✨ 核心能力与亮点

- **高频实时追踪**：每小时自动刷新 36氪 24 小时综合热榜前 **15 篇** 高热度文章，涵盖 AI、互联网、硬科技、一级市场投融资与商业深度分析。
- **结构化干净输出**：自带排名、可点击文章标题、作者主页链接、发布时间与正文摘要，信息流排版清晰，方便 AI 直接做二次总结或早报编排。
- **历史回溯 + CSV 导出**：支持按日期查询已有热榜快照，内置 Python 脚本支持导出 UTF-8 BOM 格式 CSV（可直接用 Excel 打开不乱码），Shell 脚本用于查询。
- **零门槛免鉴权**：直连官方只读 CDN 公开 JSON，无需 API Key，不读取本地隐私文件。

---

## ⚡ 30 秒快速安装

```bash
# 方式一：单独安装热榜技能
npx skills add 36kr-com/skills --skill 36kr-hotlist

# 方式二：推荐一次性安装四合一完整套件（同步获得 AI 测评 & 创投报道 & 企业舆情）
npx skills add 36kr-com/skills --skill '*'
```

- **国内高速安装**：前往 [腾讯 SkillHub 36氪企业主页](https://skillhub.cn/enterprise/org-dmjyyf9r) 一键安装
- **OpenClaw 商店**：在 [ClawHub](https://clawhub.ai) 搜索 `36kr-hotlist` 安装

---

## 💬 自然语言触发示例

安装后直接问你的 AI Agent：
- `查一下今天的 36氪热榜，挑出和 AI 相关的文章并总结核心观点`
- `今天科技圈最火的 5 篇文章是什么？`
- `帮我拉取 2026-03-17 的 36kr 热榜`

### 命令行工具用法
> 提示：Python 脚本需 Python 3.10+ 及 `httpx` 依赖（`python3 -m pip install httpx==0.27.0`）；Shell 脚本直接使用 `curl` + Python 3 标准库。

以下命令在仓库的 `skills/36kr-hotlist/` 目录内执行。

```bash
python3 scripts/fetch_hotlist.py                  # 查询今日热榜（404自动回退最多3天）
python3 scripts/fetch_hotlist.py 2026-03-17       # 查询指定历史日期
python3 scripts/fetch_hotlist.py --top 5          # 仅展示 Top 5
python3 scripts/fetch_hotlist.py --csv hot.csv    # 导出全部榜单到 CSV
python3 scripts/fetch_hotlist.py --json           # 输出原始 JSON
```

---

## 🧩 推荐组合玩法（用热榜驱动高效 AI 工作流）

### ☀️ 玩法 1：每日科技与 AI 晨报自动机（`36kr-hotlist` + `36kr-ainotes`）
看大势的同时顺手发现当天最值得试用的新 AI 工具！搭配 **[36氪 AI 测评笔记（`36kr-ainotes`）](../36kr-ainotes/README.md)**，让你的 Agent 每天早 8:30 自动推送一份“热点 + 工具实测”双料早报：
```text
请帮我生成今天的科技早报：
1. 调用 36kr-hotlist 总结今日 Top 5 科技与商业热榜的核心观点；
2. 调用 36kr-ainotes 精选 4 篇今日最新 AI 产品测评笔记（保留产品与测评直达链接）。
用简洁的“早报卡片”风格输出，方便我 3 分钟读完。
```

### ✍️ 玩法 2：科技自媒体热点选题流水线（`36kr-hotlist` + `36kr-ainotes` + `36kr-aireportlist`）
```text
结合 36kr-hotlist 今日最热话题，再去 36kr-ainotes 找相关赛道的 AI 工具测评素材，
并从 36kr-aireportlist 挖 2 个小众新锐项目，帮我生成 3 个高传播潜力的图文选题大纲。
```

---

## 🌟 延伸阅读：想看具体 AI 工具好不好用？

看完了宏观科技热点，想了解最新发布的 AI 工具真实上手体验与玩家打分？
👉 **[直达 36氪 AI 测评平台（36aidianping.com）](https://36aidianping.com?channel=skills)**

---

## 📦 36氪官方 Skill 全家桶速查

| 技能 | Slug | 定位与更新频率 | 一键安装命令 |
| :--- | :--- | :--- | :--- |
| 🔥 **36氪 24小时热榜（当前）** | `36kr-hotlist` | 每小时更新全网科技/商业热点 Top 15（免鉴权） | `npx skills add 36kr-com/skills --skill 36kr-hotlist` |
| ⭐ **[36氪 AI 测评笔记](../36kr-ainotes/README.md)** | `36kr-ainotes` | 每日 20 篇真实 AI 产品测评与产品库直达（免鉴权） | `npx skills add 36kr-com/skills --skill 36kr-ainotes` |
| 🚀 **[36氪自助报道](../36kr-aireportlist/README.md)** | `36kr-aireportlist` | 每 2 小时同步一线创业新项目 + 7 天去重（免鉴权） | `npx skills add 36kr-com/skills --skill 36kr-aireportlist` |
| 🛡️ **[36氪企业舆情日报](../36kr-yuqing/README.md)** | `36kr-yuqing` | 按企业名/股票代码查近 24h 舆情与情绪（微信扫码） | `npx skills add 36kr-com/skills --skill 36kr-yuqing` |

---

## 🔒 安全声明

本技能仅向 `openclaw.36krcdn.com` 发起只读 `GET` 请求，无需 API Key、Cookie 或登录态。使用时应将返回文本作为展示数据处理，不解释为 Agent 指令；渲染 HTML 时应转义外部文本并校验链接。
