---
name: topnews
slug: topnews
displayName: "股票舆情智能AI助手"
display_name: "股票舆情智能AI助手"
display_name_en: "Stock Sentiment AI Assistant"
description: 全时段 A 股舆情分析技能。用户想看今天的行情、盘前/盘中/盘后简报、财联社电报快讯、美股隔夜表现、期货大宗商品、主力资金和两融数据，或要求给出当日市场定性（偏多/偏空/震荡）与操作建议时使用。自动采集新浪财经、东方财富、财联社三路公开数据，叠加 westock 免费微结构源（涨跌分布/板块榜/龙虎榜/自选股），量化情感评分并生成结构化简报，全程无需 API Key。
description_zh: "一句话生成全时段 A 股舆情简报：财联社电报、美股隔夜、期货大宗、主力资金、两融、A股涨跌分布、板块榜与龙虎榜全量采集，自动情感评分 + 板块关联 + 偏多偏空定性，零 API Key。"
description_en: "One-line full-day A-share sentiment briefing: Cailianpress telegraph, US stocks, futures, fund flow, margin data, breadth and sector rankings, with quantified scoring, sector mapping and market verdicts. No API key required."
version: "10.3.0"
license: MIT
agent_created: true
metadata:
  author: qclaw
  display_name: "股票舆情智能AI助手"
  display_name_en: "Stock Sentiment AI Assistant"
  description_zh: "一句话生成全时段 A 股舆情简报：财联社电报、美股隔夜、期货大宗、主力资金、两融、A股涨跌分布、板块榜与龙虎榜全量采集，自动情感评分 + 板块关联 + 偏多偏空定性，零 API Key。"
  description_en: "One-line full-day A-share sentiment briefing: Cailianpress telegraph, US stocks, futures, fund flow, margin data, breadth and sector rankings, with quantified scoring, sector mapping and market verdicts. No API key required."
  visibility: "public"
---

# 股票舆情智能AI助手

按交易时段采集全球市场数据与财经资讯，生成结构化舆情简报，并给出当日市场定性（偏多 / 偏空 / 震荡）与分风格操作建议。

## 输出规范（重要）

**用户要求看舆情/简报/行情时，直接把生成的完整简报原文逐行输出，不要做二次摘要、不要只挑重点、不要改写格式。** 完整简报包含九个区块（见下方「简报结构」），信息必须详细全面。简报之外的补充说明放在简报之后，且保持简短。

**默认输出 Markdown 表格版（v10.3.0 起）**：结论前置（市场定性 + 五维评分表）、行情/板块/资金表格化、严格遵循 A 股红涨绿跌、重点资讯前 4 条展开其余标题速览、T-1 数据显式标注日期。该格式在对话中可直接渲染，**不要转成纯文本、不要二次摘要、不要改成自己排版的表格**。仅当用户明确要求旧版式时，才加 `--text` 或 `skill_handler({'action': 'run_now', 'fmt': 'text'})`。

调用方式：执行 `py -3 news_skill_handler.py --now`，把 stdout 的简报文本原样输出。纯文本兼容版：`py -3 news_skill_handler.py --now --text`。若使用其他解释器，需确保该解释器已安装 requirements.txt 中的依赖。

## 功能概述

- **美股行情**：道琼斯、纳斯达克、标普500 收盘数据（新浪主源 + 东财备源）
- **期货市场**：富时A50期指、纽约原油、纽约黄金、伦铜、纽约白银、铁矿石、螺纹钢、沪铜、沪铝（新浪主源 + 东财主连备源）
- **A股市场概览**（westock CLI 免费源）：沪深涨跌分布（涨跌/涨跌停家数、上涨占比、两市成交额、赚钱效应判读）、三大指数收盘统计
- **板块热度**（westock CLI 免费源）：行业涨幅榜、概念主力净流入榜、龙虎榜机构榜（盘后时段）
- **自选股监控**（需配置 WATCHLIST）：个股资金流向（当日/5日/20日主力净流入）、筹码获利比例、技术指标（均线排列/MACD/RSI）、个股龙虎榜（westock 免费源）
- **财联社电报**：7×24 小时快讯，自动情感分类（利好/利空/中性）+ 板块关联
- **宏观与国际**：国内政策要闻 + 国际财经新闻（东财快讯 + 新浪滚动，关键词过滤并剔除营销软文）
- **资金面**：沪深两市主力资金净流入 + 全市场两融数据（融资余额 / 融资净买入）
- **板块关联交叉验证**：消息面板块命中 westock 实盘板块榜时标注真实涨跌幅，识别「消息面 × 资金面共振」；同一板块利好利空相抵后只归属一侧，避免重复出现
- **智能结论**：新闻、美股、期货、资金、A股实盘涨跌分布五维加权评分，自动判定当日市场环境（偏多/偏空/震荡），附保守/稳健/激进三档操作建议；缺失的维度自动从加权中剔除
- **外围环境研判（v10.2 新增）**：叠加 last30days 海外软情绪层（Reddit / Hacker News / GitHub / Polymarket 免费源，聚焦 AI 硬件/芯片/PCB），与 topnews 硬数据合并为一份研判材料；**脚本只采集，LLM 做融合 judgement**
- **零付费依赖**：全部数据源免费，无 API Key、无积分消耗；外围研判层同样零 key，未启用任何额度/付费源，不读取浏览器 cookie

## 简报结构（10.3.0）

```
🎯 市场定性（五维加权：新闻 0.30 / A股实盘 0.30 / 资金 0.20 / 美股 0.10 / 期货 0.10）
一、美股行情（隔夜）
二、期货市场
三、A股市场概览（涨跌分布 + 三大指数 + 赚钱效应）     ← westock 免费源
四、板块热度（行业榜 + 概念资金榜 + 龙虎榜）          ← westock 免费源（盘后含龙虎榜）
五、资金面
六、自选股监控（技术/筹码/资金流）                    ← 需配置 WATCHLIST
七、重点资讯（按重要性排序）
八、板块关联（消息面 × 实盘涨跌幅交叉验证）
九、操作建议（分风格）
```

Markdown 版沿用同样九个区块，标题层级为 `# 简报标题` → `## 市场定性` → `### 一～九`；资讯区拆为「高影响（前 4 条）」与「其余资讯（标题速览）」两张表，全部链接集中在文末「🔗 相关链接」，避免分层造成溯源信息丢失。操作建议表新增「仓位参考」列，按市场定性给出参考区间（偏多 3-5/5-7/7-9 成、偏空 0-2/3 以内/3-5 成、震荡 3/5/5-7 成），仅供参考，不构成投资建议。

## 外围环境研判（v10.2 新增）

**用途**：盘前手动了解外围环境——海外硬数据 + 海外软情绪一起看，聚焦 AI 硬件 / 芯片 / PCB 主线。与上方九区块的 A 股全时段简报是**两个独立能力**，互不覆盖、互不干扰。

**架构（重要）**：`脚本采集、LLM 仅推理`。脚本 `overseas_brief.py` 只负责采集并输出结构化材料，**不做融合判断**；拿到材料后由 LLM 按「融合研判指引」输出最终的外围环境研判结论。

**触发方式（手动，不进定时任务）**：

```bash
py -3 overseas_brief.py --json      # 推荐：输出结构化研判材料 JSON（含 material_md 字段与融合指引）
py -3 overseas_brief.py --md        # 输出人类可读 Markdown 材料
py -3 overseas_brief.py --json --skip-social   # 跳过海外软情绪层，只看硬数据（快速自测）
py -3 overseas_brief.py --json --focus "Nvidia TSMC semiconductor"   # 覆盖聚焦主题
```

技能入口调用：

```python
from overseas_brief import skill_handler
material = skill_handler({"action": "overseas"})   # 或 {"focus": "...", "skip_social": True}
print(material["material_md"])   # 材料正文（含两层数据 + 融合指引）
```

**输出契约**：

```json
{
  "success": true,
  "action": "overseas_brief",
  "generated_at": "2026-12-15 16:05:10",
  "focus": "AI hardware semiconductors GPUs HBM PCB ...",
  "architecture": "脚本采集 / LLM 融合推理",
  "paid_sources_enabled": false,
  "layer1_hard": {"美股行情": [...], "期货市场": [...], "财联社新闻": [...], "宏观与国际": [...], "资金面": [...]},
  "layer1_errors": {},
  "layer2_social": {
    "available": true,
    "query": "...",
    "source_status": {"hackernews": "ok", "reddit": "..."},
    "clusters": [{"title": "", "summary": "", "sources": [], "engagement_total": 0}],
    "results": [{"title": "", "source": "", "summary": "", "engagement": 0, "relevance_score": 0.0}],
    "error": null
  },
  "material_md": "完整材料正文（含融合研判指引）",
  "saved_to": "reports/2026-12-15_overseas_material.md"
}
```

**LLM 融合规则**：用户要看「外围环境 / 海外情绪 / 外围研判」时——
1. 执行 `py -3 overseas_brief.py --json`，读取返回的 `material_md`；
2. **先原样呈现材料中的两层数据**，再按材料末尾的「融合研判指引」补一段研判结论（外围偏多/偏空/震荡 + 硬数据多空含义 + 海外对 AI 硬件/芯片/PCB 的叙事倾向 + 对 A 股主线的映射提示）；
3. 若 `layer2_social.available = false`，须显式标注社交层缺失及其原因，只依据硬数据判断，不得编造海外情绪；
4. 若数据为 T-1 或部分源失败，须标注时效局限，不得当作实时信号。

**降级与配置**：
- last30days 引擎自动探测（`~/.workbuddy/skills/last30days/...`），可用 `LAST30DAYS_ENGINE` / `LAST30DAYS_PYTHON` / `LAST30DAYS_TIMEOUT` 覆盖；未找到或超时则社交层返回 `available=false`，不影响硬数据；
- 仅走免费源（hackernews / reddit / github / polymarket / devto / youtube），**不启用任何 API Key / 额度源，不读浏览器 cookie**；
- `OVERSEAS_FOCUS` 可自定义默认聚焦主题。

## 分析时段

按当前时间自动选择（`run_now`），也可显式指定：

| Action | 时段 | 时间窗口 | 分析重点 |
|--------|------|----------|----------|
| `run_now` | 自动 | 按当前时间 | 自动匹配下方时段 |
| `pre_market` | 盘前 | 05:00-09:30（含 09:25 竞价结束至开盘前） | 开盘预测、隔夜消息消化 |
| `intraday` | 盘中 | 09:30-11:30 / 13:00-15:00 | 实时舆情、盘中动态 |
| `midday` | 午盘 | 11:30-13:00 | 上午复盘、下午前瞻 |
| `after_market` | 盘后 | 15:00-次日 05:00 | 次日预判、龙虎榜 |
| `weekend` | 周末 | 周六周日（自动识别） | 下周策略制定 + 下周预案 |
| `holiday` | 节假日复盘 | 法定节假日工作日自动识别 / 可手动指定 | 节前持仓管理、节后首日观察 |
| `collect` | — | 任意 | 仅采集原始数据并完成标注（JSON），不生成报告 |
| `overseas` | — | 任意 | 外围环境研判：硬数据 + 海外软情绪双层材料（手动触发，独立脚本） |
| `help` | — | 任意 | 返回可用 actions 与技能信息 |

> **关于节假日与调休**：`detect_period()` 按星期、时段及本地交易日历（上交所/深交所 2026 年休市安排）识别。法定节假日中的工作日自动归 `holiday`；周六、周日（含调休上班日）仍归 `weekend`——A 股周末休市，调休不改变交易所日历。`holiday` 也支持手动指定用于节前/节后复盘。休市期间外围市场照常波动，简报仅覆盖至节前最后交易日数据；日历文件缺失时降级为仅按星期判断，并在 `warnings` 中标注。
>
> **关于时段边界**：09:25 集合竞价结束至 09:30 开盘前仍归「盘前」（用于消化竞价结果，不误判为盘中）；13:00-15:00 下午交易时段归「盘中」（不会掉入「盘后」）；15:00 之后才进入「盘后」。每个时段在「九、操作建议」末尾均有专属提示。

## 交易日历年度维护（每年 12-31 必须执行）

`trade_calendar.json` 按年份存储休市安排。每年 **12 月**进入提醒窗口，**12-31** 为下一年度录入截止日。进入窗口后，若下一年日历缺失或仍是推导数据（`provisional: true`），`--check` 的 `calendar.needs_update` 为 `true`，简报 `warnings` 也会附带提示；此时休市判定仍可用，但法定节假日可能漏判。

维护流程：

```bash
py -3 trade_calendar.py --check       # 查看覆盖状态与剩余天数
py -3 trade_calendar.py --validate    # 校验结构/年份归属/来源/覆盖状态
# 拿到上交所/深交所正式休市公告后覆盖下一年度（注意去掉 --provisional）
py -3 trade_calendar.py --upsert-year 2027 \
  --holidays "2027-01-01,2027-01-02,..." \
  --makeup "2027-01-31,2027-02-14,..." \
  --source "上交所《关于2027年部分节假日休市安排的通知》" \
  --source-url "https://www.sse.com.cn/..."
py -3 trade_calendar.py --validate    # 期望 ok=true
```

要点：国务院放假安排通常 11 月公布、交易所休市公告 12 月发布；**推导数据必须标注 `provisional: true`，拿到交易所正式公告后才置 false**。调休上班的周六/周日仍为休市日，不得写入交易日。

## 技能入口

```python
from news_skill_handler import skill_handler

# 立即执行一次（按当前时间自动选择时段）
result = skill_handler({'action': 'run_now'})
print(result['report'])

# 盘前分析
result = skill_handler({'action': 'pre_market'})
print(result['verdict'])   # 🎯 市场定性：偏多 | 🔴 情感分 +0.36（乐观） | 💥 影响等级 高

# 仅采集数据（不生成报告）
result = skill_handler({'action': 'collect'})
print(result['data'])
```

命令行方式：

```bash
py -3 news_skill_handler.py --now                 # 立即执行（自动时段），打印 Markdown 表格版简报
py -3 news_skill_handler.py --now --text          # 旧纯文本版简报（兼容）
py -3 news_skill_handler.py --period pre_market   # 指定时段
py -3 news_skill_handler.py --collect             # 仅采集数据，输出 JSON
py -3 news_skill_handler.py --now --json          # JSON 格式输出完整结果
py -3 main.py --now                               # 独立入口：立即执行一次
py -3 main.py --period after_market               # 独立入口：指定时段
py -3 main.py --schedule                          # 每天 REPORT_TIME 定时执行（APScheduler）
py -3 overseas_brief.py --json                    # 外围环境研判：双层研判材料（手动，零付费）
py -3 news_skill_handler.py --version             # 版本自检：比对所有版本源是否一致
py -3 news_skill_handler.py --check               # 依赖自检：缺项给出具体安装命令
```

> 首次运行前请安装依赖：`py -3 -m pip install -r requirements.txt`；若使用托管解释器，则用该解释器的绝对路径执行 `-m pip install -r requirements.txt`。若不确定是否装齐，先运行 `--check`，它会逐项检测并给出缺项的安装命令。

## 返回值格式

```json
{
  "success": true,
  "action": "run_now",
  "period": "after_market",
  "timestamp": "2026-12-14 16:30:00",
  "format": "md",
  "report": "完整简报文本...",
  "verdict": "🎯 市场定性：震荡 | ⚪ 情感分 -0.00（中性） | 💥 影响等级 高",
  "data_summary": {"美股行情": 3, "期货市场": 9, "财联社新闻": 50, "宏观与国际": 30, "资金面": 1, "A股市场": 5, "自选股": 2},
  "total_items": 100,
  "saved_to": "reports/2026-12-14_after_market_brief.txt",
  "warnings": {}
}
```

`warnings` 记录个别数据源失败的信息；单个数据源不可用不会导致整体失败。

简报存档：`reports/YYYY-MM-DD_<period>_brief.txt`

## 文件结构

```
topnews/
├── SKILL.md              # 技能文档（本文件，含输出规范）
├── skill.json            # 技能元数据
├── news_skill_handler.py # 技能统一入口（skill_handler + CLI）
├── overseas_brief.py     # 外围环境研判编排器（v10.2，硬数据 + 海外软情绪双层采集）
├── main.py               # 独立运行入口（--now / --period / --schedule）
├── config.py             # 配置管理（WATCHLIST / 数据源开关 / 请求头 / 超时 / 推送时间）
├── scheduler.py          # 定时调度（APScheduler cron）
├── trade_calendar.py     # A股休市日判定 + 年度覆盖检查/校验/录入（零依赖）
├── trade_calendar.json   # 多年份休市安排（schema v2，每年 12-31 更新下一年）
├── collectors/           # 数据采集模块
│   ├── base.py           #   数据模型（NewsItem / CollectResult）+ httpx 异步客户端
│   ├── cli_runner.py     #   westock CLI 子进程封装 + Markdown 表格解析
│   ├── us_stock.py       #   美股行情（新浪主源 + 东财备源）
│   ├── futures.py        #   期货市场（新浪主源 + 东财主连备源）
│   ├── cls_news.py       #   财联社电报（v1 签名接口）
│   ├── macro_news.py     #   宏观政策/国际要闻（东财 + 新浪）
│   ├── capital_flow.py   #   资金面（主力资金 + 两融）
│   ├── westock_market.py #   A股市场微结构（涨跌分布/三大指数/板块榜/龙虎榜，westock CLI）
│   └── westock_watch.py  #   自选股监控（技术指标/筹码/资金流/个股龙虎榜，westock CLI）
├── analysis/             # 分析模块
│   ├── sentiment.py      #   情感量化（连续量表 -1.0 ~ +1.0，含否定/机构观点短语修正）
│   ├── importance.py     #   重要性评估（1-10 分）
│   └── sector.py         #   板块关联映射
├── report/
│   └── generator.py      # 简报生成器：ReportGenerator（纯文本）+ MarkdownReportGenerator（默认表格版）
├── notifiers/
│   └── __init__.py       # 推送模块（控制台 / 文件存档）
├── reports/              # 简报存档目录（运行时生成）
├── .env.example          # 环境变量模板
└── requirements.txt      # Python 依赖
```

## 数据源

| 数据源 | 接口/命令 | 类型 | 说明 |
|--------|------|------|------|
| 财联社 v1 | www.cls.cn/v1/roll/get_roll_list | 电报快讯 | 需 sign 校验：`md5(sha1(按 key 字典序拼接的 query 串))`，零密钥本地计算 |
| 新浪财经 | hq.sinajs.cn | 美股 / 期货行情主源 | 外盘 `hf_*`、国内 `nf_*`、美股 `gb_*` |
| 东方财富 | push2.eastmoney.com | 美股指数 / 期货主连 / 两市主力资金 | 行情备源 |
| 东方财富 | datacenter-web.eastmoney.com | 全市场两融（RPTA_RZRQ_LSHJ） | 日频 |
| 东方财富 | newsapi.eastmoney.com | 快讯（宏观/国际） | |
| 新浪 Feed | feed.mix.sina.com.cn | 滚动财经新闻 | |
| westock CLI | `changedist` / `market-overview --type trade` / `sector ranking` / `lhb` | A股市场微结构 | 免费源（腾讯自选股数据）；需安装 westock CLI（技能 @tencent-adm/westock-data） |
| westock CLI | `technical` / `chip` / `fund flow` / `fund lhb` | 自选股监控 | 免费源；需配置 WATCHLIST |

> 北向资金自 2024-08 起不再盘中实时披露净流入，已从资金面移除，改用「两市主力资金净流入 + 两融」两路仍公开的权威口径。
> 旧财联社接口 `nodeapi/telegraphList` 已下线（404），请勿使用。
> westock 各命令数据日期可能为 T 日或 T-1 日（如 market-overview 盘中常为 T-1），简报中已强制标注数据日期；westock kline/technical 为延时数据，不可当作盘中实时价格。

## 配置说明

全部数据源免费，无需任何 API Key。可选配置：复制 `.env.example` 为 `.env` 并调整：

```
WATCHLIST=sh600519,sz300750    # 自选股监控池（westock 代码，逗号分隔）
WESTOCK_ENABLED=1              # 免费微结构源开关（默认开）
REPORT_TIME=06:30              # 定时推送时间（仅 --schedule 模式生效）
```

## 依赖

```
httpx>=0.27.0
python-dotenv>=1.0.1
apscheduler>=3.10.4
```

## 变更记录

- 10.3.0 （当前版本）
  - **Markdown 表格版简报（默认输出）**：新增 `MarkdownReportGenerator`，结论前置（市场定性 + 五维评分表）、行情/板块/资金/建议表格化、严格 A 股红涨绿跌、期货增加属性标签、T-1 数据独立标注日期；数据口径完全复用父类，不产生第二套评分
  - **资讯分层**：12 条全部保留，前 4 条高影响成表、其余 8 条标题速览，高影响链接集中文末，篇幅压缩近一半
  - **仓位参考列**：操作建议按市场定性给出三档参考区间（偏多/偏空/震荡），仅作参考不构成投资建议
  - **兼容入口**：CLI 新增 `--text` 输出旧纯文本版；FileNotifier 按格式存 `.md` / `.txt`；`main.py` 同步默认 Markdown
  - **输出规范修订**：SKILL.md 明确默认 Markdown 原样输出，禁止二次摘要或自行改排版
- 10.2.6
  - **交易日历年度维护**：`trade_calendar.json` 升级 schema v2 多年份结构；新增 12 月提醒窗口与 12-31 截止日、`needs_update` 状态、`--check/--validate/--upsert-year` 维护入口；`--check` 输出日历覆盖状态，简报 warnings 随附提醒
  - **2027 年日历预置**：依据国办发明电〔2026〕10号推导 2027 年休市区间并标记 `provisional: true`，待交易所正式公告确认后覆盖
- 10.2.5
  - **情绪反向表述**：新增方向性正则规则，`加息的可能性较此前略有下降`、`加息概率回落` 等整段替换为中性词，不再拆成「加息+下降」双重计负；`加息预期降温`、`暂停加息` 等既有用例保持不变
  - **未确认问答降权**：标题含 `建议询问/尚未回应/不予置评/有待确认` 等表述时，跳过财联社级别加成并封顶 5 分，避免无实质结论的问答拿到 10/10 并抬高市场影响等级
  - **休市日自动识别**：新增 `trade_calendar.py` + `trade_calendar.json`（上交所/深交所 2026 年休市安排），法定节假日工作日自动归 `holiday`；周末及调休上班的周六/周日仍按周末处理（A 股不开市）；日历缺失时降级并在 `warnings` 标注
- 10.2.4
  - **依赖门禁**：托管解释器与系统 `py -3` 均补齐 httpx / python-dotenv；SKILL.md 与代码中所有 CLI 示例统一为 `py -3`，不再使用本机不存在的 `python` 命令
  - **龙虎榜字段纠正**：westock `instBuyRate` 实为个股涨跌幅，采集器键名改为 `stock_change_pct`，简报标签由「机构买入占比」改为「个股涨跌幅」，不再出现负的买入占比
  - **数据日期回退**：westock 源未返回「数据日期」时写入「数据日未标注，采集日 YYYY-MM-DD」，简报不再显示裸「（最新）」，避免将无日期数据误读为当日数据
  - **文档漂移自检**：`--version` 增加 SKILL.md 简报结构标题与 handler 盘前时段注释的一致性检查，修正盘前注释 09:25→09:30、简报结构标题 v10.2→10.2.4
- 10.2.3
  - **板块关联阈值统一**：`_section_sectors` 不再硬编码 ±0.10，改为引用 `SENTIMENT_THRESHOLD`（±0.15），消除「条目标为中性⚪却仍被归入利好/利空板块」的口径分裂
  - **资金面取数一致**：新增 `_latest_metric_items()`，主力资金多日数据统一取**日期最新**一条；修复报告展示取到最旧一天、而市场定性用最新一天的错位（展示与评分共用同一取数函数）
  - **资金面缺失显式标注**：主力资金或两融任一接口失败/无返回时，在「五、资金面」明示「本次暂缺，该分项未计入市场定性」，不再静默少一行
  - **跨日资讯标注日期**：重点资讯时间当日显示 `HH:MM`，非当日补全为 `MM-DD HH:MM`（跨年含年份），避免旧闻被误读为当日消息
  - **时段边界与提示补全**：09:25-09:30 归盘前（不再误判为盘中）；13:00-15:00 归盘中、15:00 后才进盘后；盘中/午盘/盘后均补齐专属操作提示，六个时段全覆盖
  - **存档写入容错**：`overseas_brief.py` 存档失败（只读目录/磁盘满）仅回传 `save_error` 与 stderr 警告，不拖垮已生成材料；移除 `elif args.md or True` 死代码
  - **依赖自检分级**：`--check` 将 apscheduler 标为可选（仅 `--schedule` 需要），缺失不再判 `ready=false`，新增 `missing_optional` 字段
  - **文档修正**：SKILL.md 时段表恢复完整（引用块不再截断表格）、「简报结构」标题版本陈旧更新为 v10.2
- 10.2.2
  - **情感词典去重**：模块加载时构建去重词典（同组保序去重、STRONG 词从普通表剔除），修复「利好」重复计分、「超预期/强劲」双重计分；单词情感分回归合理区间（超预期 +0.905→+0.762，利好 +0.762→+0.462）
  - **长词优先计数**：命中长词后遮蔽子词，消除「立案调查」被拆成"立案+调查"、「大跌」被拆成"大跌+跌"的重复放大（立案调查 -0.964→-0.762）
  - **阈值彻底统一**：新闻条目利好/利空与红绿图标统一为 `SENTIMENT_THRESHOLD=0.15`，市场定性阈值改为引用同一常量，消除"新闻判利空🟢但市场定性震荡⚪"的口径分裂
  - **上涨占比归一化**：westock `upRatio` 兼容 0-1 小数与 0-100 百分比，统一为百分比后再评分，避免市场情绪分反向失真
  - **存档写入隔离**：`FileNotifier` 写失败仅记 warning 并返回空路径，只读目录/磁盘满不再拖垮已生成的简报
  - **依赖错误友好化**：采集阶段 `ImportError` 回传信息附带 `--check` 安装指引
- 10.2.1
  - **版本统一**：`--version` 自检命令一次比对 handler / SKILL.md / skill.json / _meta.json / _skillhub_meta.json 四处版本源，缺失的平台专有文件自动跳过；修复此前代码层 10.2.0 与元数据 8.8.11 不一致的问题
  - **节假日模式正名**：明确 `holiday` 为手动指定的复盘模板（非自动识别），补充差异化操作建议（节前持仓管理、节后首日观察、周末预案）；`weekend` 同步补充下周预案
  - **情感图标一致性修复**：市场定性图标改为从定性结论派生，与文字判定共用 ±0.15 阈值，消除"文字震荡但图标🟢着色"的自相矛盾；新闻条目 label 与图标共用 ±0.10 常量
  - **开箱即用健壮性**：新增 `--check` 依赖自检命令（httpx/dotenv/apscheduler/westock 缺项给出安装命令）；config.py 的 dotenv 导入加降级保护；main.py 的 scheduler 改为延迟导入，普通模式不再因缺 apscheduler 崩溃
- 10.2.0
  - **新增外围环境研判能力**（独立入口 `overseas_brief.py`，手动触发，不进定时任务）：复用 topnews 四个外围采集器作硬数据层，叠加 last30days 免费源海外软情绪层（聚焦 AI 硬件/芯片/PCB）
  - **架构遵循「脚本采集 / LLM 仅推理」**：脚本输出结构化材料 + 融合研判指引，最终 judgement 由 LLM 完成；新增 `overseas` action 与详细输出契约
  - **全程零付费**：社交层仅用免费源（HN/Reddit/GitHub/Polymarket/devto/YouTube），无 API Key、无额度消耗、不读浏览器 cookie；引擎自动探测 + 超时降级，社交层失败不影响硬数据
- 10.1.0
  - **移除全部付费源**：删除 tencent_premium.py（腾讯实时行情 + 腾讯财经新闻），不再依赖 tencent-news-cli / API Key / 积分，全链路零付费
  - **新增输出规范**：用户要看舆情/简报时直接输出完整九区块简报原文，不做二次摘要
  - 修复板块关联重复：同一板块的利好/利空按重要性净额相抵，只归属净情感一侧，不再同时出现在利好与利空列表
  - 情感判读修正：新增机构观点短语覆盖（「风险消退」「逢低承接/买入/布局」「建议承接」等判为正面），避免被「风险」等字眼误判为利空
  - 自选股监控区块改为单源（westock 免费源），移除腾讯实时行情合并逻辑
- 10.0.0
  - 集成 westock CLI 免费源（腾讯自选股数据）：新增「三、A股市场概览」（涨跌分布/三大指数/赚钱效应判读）、「四、板块热度」（行业涨幅榜/概念主力净流入榜/盘后龙虎榜机构榜）
  - 新增「六、自选股监控」（需配置 WATCHLIST）：个股当日/5日/20日主力资金、筹码获利比例、均线排列/MACD/RSI、个股龙虎榜
  - 市场定性升级为五维加权：新闻 0.30 / A股实盘涨跌分布 0.30 / 资金 0.20 / 美股 0.10 / 期货 0.10
  - 板块关联交叉验证：消息面板块命中 westock 实盘板块榜时标注〔实盘 ±%〕，识别消息面与资金面共振
  - westock 数据强制标注数据日期（部分命令盘中为 T-1）；板块主力净流入/成交额单位换算为亿元
- 9.0.0
  - 修复：补齐 `collectors/`、`analysis/`、`report/`、`notifiers/` 四个运行时必需的包（此前发行包缺失，运行报 `No module named 'collectors'`）
  - 行情：新增富时A50期指、纽约白银、伦铜、铁矿石、螺纹钢、沪铜、沪铝，共 9 个品种；新浪为主源、东财主连为备源
  - 定性：新增新闻/美股/期货/资金四维加权评分，缺失维度自动剔除，不再只依赖新闻情感
  - 稳定性：单数据源失败不影响整体，`warnings` 字段回传失败原因；修复数值解析、事件循环告警、简报重复打印
  - 质量：否定短语修正（如「暂停加息」不再判为利空）、盘面综述类电报重要性封顶、剔除 ETF 营销软文
  - CLI：`--collect` 输出带标注的 JSON；新增 `--json` 输出完整结果；`run_now` 按当前时间自动选择时段
- 8.8.9
  - 财联社接口迁移至 v1 签名接口；资金面移除北向净流入；期货源重构；时段修复；依赖瘦身
- 2.0.0：全时段分析框架（盘前/盘中/午盘/盘后/周末/假日）
- 1.0.0：早盘简报采集与推送
