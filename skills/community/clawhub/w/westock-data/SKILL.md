---
name: westock-data
description: "查股票、ETF、指数、板块、期货、外汇的 K 线、技术指标、筹码、财报、资金、公告和宏观数字。"
---

# WeStock Data

调用 `westock <子命令> [参数]` 返回结构化 Markdown，直接读取分析；不要用 `grep/head/tail/sed/awk/cut` 截断或改写输出，也不要用脚本二次解析、`web_search` 或模型记忆替代查询结果。

首次使用、或 `westock` 未安装 / 报 `command not found` / 版本落后时，按 [install.md](./references/install.md) 直接执行 `bash scripts/setup.sh`（幂等，已安装同版本会跳过下载）。

## 核心铁律

1. **代码与搜索**：沪深京 `sh600519`/`sz300750`/`bj430047`、港 `hk00700`、美 `usAAPL`（指数 `us.DJI`/`us.IXIC`）、板块 `pt*`。未知代码先 `westock search <词>`；非个股加 `--type etf,sector,index,bond,futures,forex`（可逗号多选）。`--market hs|bj|hk|us` 限定市场。空结果最多换 1 次 `--type`；证券名录用 `westock universe --market ... --type ...`（先 `--list`），不要用 `search` 硬凑。
2. **并发与批量**：无依赖命令同轮并行；多标的用逗号合一条命令，上限建议 ≤20。完整批量命令见 [batch-and-advanced-cmds.md](./references/batch-and-advanced-cmds.md)）。禁止 shell `for/while` 或 Python 循环（会限频卡死），仅 `search` 不支持批量；`kline` 查期货 `fu*` / 外汇 `fx*` 时仅单代码。参数用 CLI 短写法，不确定查 [commands.md](./references/commands.md)；不要自创长参数、复数或试探 `--help`。
3. **口径边界**：按市场标港元/美元/日元/韩元（禁混人民币符号）。美股无 `capital flow`，空头用 `capital short`。**K 线有延迟**（非实时行情），展示须标注 `date` 对应交易日，勿称「现价」「实时涨跌」；连续多日走势直接用 `kline`（支持 `--start`/`--end`）。比率直读 `finance`，勿手算。条件选股/排行不在本 Skill 范围（本渠道未提供筛选能力），如实说明。

## 命令选型速查

> 只列高频选型，帮助选对命令；未列出的场景按 `references/commands.md` 正常选命令，不受此表限制。

| 需求 | 用法 | 要点 |
| --- | --- | --- |
| 连续历史/均线交叉 | `westock kline sh600519 --period day --limit 80` + `westock technical sh600519` | `technical` 只是当前快照；判断交叉必须看历史序列 |
| 财报取值 | `westock finance sh600519`（默认 `--fields core`，全字段 `--fields all`） | 比率类（ROE/毛利率）直读返回值，勿自行拼算 |
| 资金数据 | `capital flow` 流向（美股无）/ `capital short` 卖空空头 / `capital south-holding` 南下持仓 / `capital lhb` 龙虎榜（仅沪深） | 勿用南下持仓替代卖空 |
| 分红/登记日 | `westock dividend sh600519 --years N` + `westock notice list sh600519 --limit 20` | 日期以实施公告为准，写公告名和日期 |
| 公司主营/业务变化 | `westock profile` + `westock notice list` + `westock report list` | `profile` 是静态简介，业务变化要查财报/公告/研报 |
| 指数行业占比 | `westock index constituent` + `westock sector` / `profile` | 说明权重口径和时点 |
| 宏观数据 | `westock macro list` → `westock macro indicator us_inflation`；海外预期用 `westock macro expect --area <iso3>` | `list` 只是目录，必须继续查指标；短名勿猜 |
| 组合诊断/持仓扫描 | 先列全持仓，再批量 `kline` / `capital flow` | 批量结果逐只核对，输出前检查数量 |

## 高频命令速查

```bash
westock search 宁德时代
westock search 半导体 --type sector,etf,index
westock kline sh600519,sz300750 --period day --limit 20 # 逗号批量(≤20只)；有延迟非实时；m1~m120/day/week/month/season/year；复权 --fq qfq|hfq|bfq（默认 bfq）
westock technical sh600519,sz300750                  # 逗号批量(截面≤20只，带区间≤10只)；MA / MACD / KDJ / RSI / BOLL
westock finance sh600519 --limit 4                   # 默认三大表核心列(批量≤10只)；全列 --fields all；单表 --type income|balance|cashflow
westock profile sh600519,sz300750                    # 逗号批量(≤50只)简况与所属行业；分红用 dividend + notice list
westock capital flow sh600519,sz300750                  # 无区间批量≤50只；带 --start/--end 时≤10只；美股用 capital short
westock report list sh600519 --limit 5               # 批量≤10只；详情 report detail <ID>；评级用 rating，一致预期用 consensus
westock notice list sh600519 --limit 10              # 批量≤10只；详情 notice detail <ID>
```

## 进阶与非个股参考卡（命中即先整文件 `read`，勿盲猜或连跑 `--help`）

- **板块(`sector`) / 指数成份 / 证券名录(`universe`) / 市场宽度总览·涨跌分布 / ETF(`etf`) / 可转债(`bond`) / 期货(`futures`) / 外汇(`forex`) / 日韩股** → [references/non-ashare-and-sector.md](./references/non-ashare-and-sector.md)
- **>10 只代码分批上限 / 业绩预告快报(`earnings`)与预约披露(`disclosure`) / 筹码(`chip`) / 两融大宗龙虎榜南北向 / 评级(`rating`)预期(`consensus`) / 风险(`risk`)事件(`event`)日历(`calendar`) / 股东(`shareholder`)回购(`buyback`)** → [references/batch-and-advanced-cmds.md](./references/batch-and-advanced-cmds.md)
- **宏观经济(`macro` list/indicator/expect)** → [references/macro-quick.md](./references/macro-quick.md)（全量短名表见 [macro-fields.md](./references/macro-fields.md)）
- 仍未覆盖的冷门参数或字段含义再查：[commands.md](./references/commands.md)、[ai_usage_guide.md](./references/ai_usage_guide.md)、[routing-guide.md](./references/routing-guide.md)、[scenarios-guide.md](./references/scenarios-guide.md)。空结果或不支持如实说明，严禁编造。

> **鉴权**：首次使用需完成专属 APIKey 鉴权。命令输出 `AUTH_REQUIRED:<url>` 时，向用户展示链接（提示用系统浏览器打开），再执行 `westock auth fetch --wait 300` 等待完成，勿反复重跑。详见 [references/auth.md](./references/auth.md)。
