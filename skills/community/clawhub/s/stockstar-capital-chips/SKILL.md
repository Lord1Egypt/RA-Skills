---
name: stockstar-capital-chips
display_name: 证券之星资金筹码
display_name_en: StockStar Capital & Chips
description: >
  查询 A 股资金与筹码数据，数据来源证券之星（quote.stockstar.com），覆盖龙虎榜（上榜个股、上榜原因、
  买卖前五营业部席位）、大宗交易（逐笔成交、折溢价、机构专用席位）、融资融券（总量、明细 Top20、
  个股历史、余额趋势），并提供市场级“资金面日报”与个股级“资金面档案”两个联合视图。
  触发词：龙虎榜、上榜、上榜原因、游资、机构专用、营业部、席位、大宗交易、折价、溢价、折溢率、
  机构买入、融资融券、两融、融资余额、融资净买入、融券余额、杠杆资金、主力资金、资金筹码、资金面
description_zh: 查询证券之星龙虎榜、大宗交易、融资融券数据，支持市场级资金面日报与个股级资金面档案。
description_en: Query StockStar dragon-tiger list, block trades and margin trading data, with a market-level daily overview and a per-stock capital profile.
version: 1.0.0
author: 证券之星 StockStar
---

# 证券之星-资金筹码 Skill

```bash
PYTHON=python3.12
CC=scripts/cli.py
```

本 Skill 覆盖三个资金类产品：**龙虎榜**、**大宗交易**、**融资融券**，并提供两个联合视图：`overview`（市场级资金面日报）与 `stock`（个股级资金面档案）。
千股千评（估值评分）不在本 Skill 内，请使用配套技能 `stockstar-comment`。

## 信息分层（决定用哪个命令）

| 用户想知道 | 用哪个视图 | 命令 |
|---|---|---|
| 今天资金面整体怎么样、机构在买什么 | 市场级联合视图 | `overview` |
| 某只股票为什么上榜、谁在买卖、杠杆资金变化 | 个股级联合视图 | `stock <代码或名称>` |
| 某日/某原因的龙虎榜榜单、净买入排行 | 龙虎榜模块 | `billboard list` |
| 某只股票当日上榜原因和买卖前五席位 | 龙虎榜模块 | `billboard detail` |
| 某只股票历史龙虎榜记录 | 龙虎榜模块 | `billboard history` |
| 某日大宗交易明细、折溢价、机构专用 | 大宗交易模块 | `blocktrade list` / `summary` |
| 某只股票大宗交易历史 | 大宗交易模块 | `blocktrade stock` |
| 两融总量、明细 Top20、个股历史、余额趋势 | 融资融券模块 | `financing summary` / `detail` / `stock` / `trend` |

**路由规则：**
- 出现“今天/资金面/整体/概况/日报/机构在买什么” → `overview`
- 出现“为什么上榜/谁买的/席位/营业部/前五/谁在卖” → `billboard detail`
- 出现“上榜/龙虎榜/净买入榜/上榜原因” → `billboard`
- 出现“大宗交易/折价/溢价/折溢率/机构专用” → `blocktrade`
- 出现“融资融券/两融/融资余额/融券/杠杆” → `financing`
- 出现“XX股票今天什么情况/资金动向/筹码” → 先 `stock <代码或名称>`，需要细节再下钻模块命令
- 出现“千股千评/评级/估值/好投资/好价格” → 本 Skill 不含，提示使用 `stockstar-comment`
- 出现“资金流向/主力净流入” → 本 Skill 不含（属另一数据产品）

## 适用场景

- **市场级资金面**：“今天龙虎榜有哪些票”“今天机构在买什么”“大宗交易折价多还是溢价多”“两融余额多少”
- **龙虎榜**：“12-23 深市龙虎榜”“净卖出最多的是谁”“首开股份为什么上榜，买卖前五是谁”
- **大宗交易**：“今天折价率最高的大宗交易”“机构专用买入了哪些大宗”“000560 的大宗交易历史”
- **融资融券**：“近 5 日融资净买入趋势”“今天融资净买入最多的股票”“中国平安近 20 日两融变化”
- **个股档案**：“首开股份今天的资金面情况”“看看 600376 最近上了几次龙虎榜”

## 核心约束

1. **数据真实性** — 禁止编造数据，所有数值必须来自证券之星真实页面/接口返回；页面不提供的数据（如两融全市场排名、个股大宗交易折溢率）不得推测。
2. **代码与名称** — 6 位代码直接查询；名称走 `search`（按名称开头匹配，不支持中间子串），多匹配时返回 `ambiguous` 候选列表，引导用户用代码确认。
3. **日期** — 不传 `--date` 默认最新交易日；非交易日返回空态页，明确告知“该日无数据（可能为非交易日）”，不要用其他日期数据顶替。融资融券页面不支持历史日期查询。
4. **发布值 vs 计算值** — `summary.source` 为 `published` 表示页面发布值，`computed` 表示本地汇总；转述时说明“本地计算”，不得说成页面公布。
5. **单位** — 龙虎榜：万元 / 万股 / %；大宗交易：元 / 万股 / 万元 / %；两融：数值统一换算为元、股、%，页面展示文本保留在 `raw` 中（亿/万四舍五入，属近似值）；趋势接口为元/股精确值。
6. **失败隔离** — `overview` / `stock` 中任一模块失败或无数据时，其余模块照常返回；`missing` 为抓取失败，`empty` 为无记录。
7. **只读、不荐股** — 只做事实汇总与并列展示，不打分、不给目标价、不做买卖建议；引用时注明数据日期与来源。
8. **输出方式** — 所有命令加 `--json` 获取 JSON，AI 负责组织语言，不直接输出 JSON 原文。
9. **性能** — 多页/多模块并发抓取：`overview` P95 ≤ 5 秒，`stock` ≤ 3 秒；席位明细按 tid 去重后请求。

## 命令速查

```bash
# 联合视图
$PYTHON $CC overview [--date YYYY-MM-DD] [--top 10] --json
$PYTHON $CC stock <代码或名称> [--with-seats] [--limit 5] --json
$PYTHON $CC search <关键词> [--limit 10] --json

# 龙虎榜
$PYTHON $CC billboard list [--market all|sh|sz|bjs] [--date D] [--reason ID|关键词] [--net all|buy|sell] [--keyword K] [--sort net|amount|ratio|volume] [--limit N] --json
$PYTHON $CC billboard detail <代码或名称> [--market M] [--date D] [--reason ID|关键词] --json
$PYTHON $CC billboard reasons [--market M] [--date D] --json
$PYTHON $CC billboard history <代码或名称> [--with-seats] [--limit 20] [--page N] --json

# 大宗交易
$PYTHON $CC blocktrade list [--date D] [--page N] [--type discount|premium|flat] [--institution buy|sell|any] [--keyword K] [--sort premium|premium_asc|amount|volume] [--limit N] --json
$PYTHON $CC blocktrade summary [--date D] --json
$PYTHON $CC blocktrade stock <代码或名称> [--page N] [--limit N] --json

# 融资融券
$PYTHON $CC financing summary [--market all|sh|sz|bj] [--period 1d|3d|5d|10d] --json
$PYTHON $CC financing detail [--market M] [--period P] [--sort net|rqye] [--limit N] --json
$PYTHON $CC financing stock <代码或名称> [--period P] --json
$PYTHON $CC financing trend [--market all|sh|sz] [--days 250] --json
```

## 工作流

### 流程 1：市场级资金面日报（overview）

1. 调用 `$PYTHON $CC overview --json`（可加 `--date`、`--top`）。
2. 先说明各模块 `data_date` 以及 `missing` / `empty`，再按 **龙虎榜 → 大宗交易 → 融资融券** 总结：
   - 龙虎榜：上榜股票数/记录数、合计成交额、合计净买入、净买入榜 Top N、净卖出榜；
   - 大宗交易：笔数、总成交额、折价/平价/溢价结构、机构专用买入/卖出笔数与金额；
   - 融资融券：融资余额、融资净买入、融券余额、两融余额及分市场对比。
3. 可以指出并列出现的看点（例如某股同时进入龙虎榜净买入榜与两融净买入 Top20），但只陈述数据，不做判断。
4. 指定历史日期时，融资融券模块返回的是最新交易日数据，必须明确提示日期不一致。

### 流程 2：龙虎榜查询

1. 榜单：`billboard list --market sh --date 2026-12-24 --net buy --sort net --limit 10 --json`；默认三市场合并、最新交易日、净买入降序。
2. 不确定原因 id 时先 `billboard reasons --json`（返回 `id / name / count`），再用 `--reason <id或关键词>` 筛选。
3. 看席位：`billboard detail <代码> --date D --json`，按 `reasons[]` 逐个展示上榜原因 + 买卖前五；`institution.buy/sell` 表示前五是否含机构专用。
4. 看历史：`billboard history <代码> --with-seats --limit 5 --json`。
5. 口径：`summary` 是页面发布的全量摘要，不受筛选影响；三市场合并摘要为本地计算值；同一股票多原因时 `record_count > 1`，金额按上榜原因累计。

### 流程 3：大宗交易查询

1. 当日概况：`blocktrade summary --json`（笔数、总成交额、折溢价结构、机构专用统计、成交额 Top5、折价/溢价最大单）。
2. 条件筛选：`blocktrade list --type discount --sort premium_asc --limit 10 --json`（默认抓取当日全部页后筛选排序；`--page N` 只看单页）。
3. 机构专用：`blocktrade list --institution buy --json`。
4. 个股历史：`blocktrade stock <代码或名称> --json`（支持 ETF/REITs 等基金代码；个股页不提供收盘价与折溢率）。
5. 口径：折溢率 =（成交价 − 收盘价）/ 收盘价 × 100%，负值折价、正值溢价、0 平价；`summary` 全部为本地计算值；`unknown` 为折溢率缺失的成交。

### 流程 4：融资融券查询

1. 总量：`financing summary --json`（1 日为沪市/深市/北交所/总计四行；`--period 3d|5d|10d` 为按交易日时间序列，买卖/净买入为 N 日累计口径）。
2. 明细：`financing detail --period 1d --sort net --json`（仅前 20 名；`--sort rqye` 按融券余额排序）。
3. 个股：`financing stock <代码> [--period P] --json`（最近 20 个交易日，附区间变化汇总）。
4. 趋势：`financing trend --market all --days 250 --json`（融资余额/融券余量日序列，元/股精确值；仅支持 all/sh/sz，最多约 1 年）。
5. 口径：明细只有 Top20，不能回答“全市场第 21 名之后”或“融资净卖出最多”；页面值为亿/万四舍五入。

### 流程 5：个股资金面档案（stock）

1. 调用 `$PYTHON $CC stock <代码或名称> --json`（可加 `--with-seats` 获取龙虎榜席位，`--limit` 控制每模块条数，默认 5）。
2. 按模块转述：龙虎榜最近 N 次上榜（原因/日期/席位）、大宗交易最近 N 笔、融资融券最新 KPI 与近 20 日汇总。
3. 模块状态为 `empty` 表示该股无此类记录（如未上榜、非两融标的），如实说明；`missing` 表示抓取失败，可提示稍后重试。

### 流程 6：搜索股票

`$PYTHON $CC search <关键词> --json`，返回 `candidates[{code, name, pinyin, market_label}]`。名称按开头匹配，搜不到时改用完整名称、拼音首字母或 6 位代码。

## 输出要点（字段速查）

| 视图/命令 | 关键字段 |
|---|---|
| `overview` | `date, modules.{billboard,blocktrade,financing}, missing[], empty[], notes[]`；每个模块含 `status, data_date` |
| `stock` | `stock{code,name}, modules.{billboard,blocktrade,financing}, missing[], empty[]` |
| `billboard list` | `date, summary{stock_count, record_count, total_amount, total_net_buy, net_buy_records, net_sell_records, source}, markets{}, reasons[], items[{code,name,market_label,amount,net_buy,net_buy_ratio,volume,record_count,reasons[{id,name,tid}]}]` |
| `billboard detail` | `stock{}, reasons[{id,name,tid,status,seats{buy[],sell[]},institution{buy,sell}}]`；席位项含 `rank, org_name, org_code, amount, ratio, trade_date` |
| `blocktrade list` | `date, scope(date/page), total, matched, count, items[{date,code,name,close,price,premium,volume,amount,buyer,seller,is_institution_buy,is_institution_sell,is_fund}]` |
| `blocktrade summary` | `total_count, total_amount, total_volume, premium/flat/discount/unknown{count,amount,volume}, institution{buy_count,buy_amount,sell_count,sell_amount,both_count}, top_by_amount[], top_premium[], top_discount[]` |
| `financing summary` | `date, period, market_label, kpi{融资余额,融资净买入,融券余额,融资融券余额}, table_kind(market/timeseries), rows[]`（金额字段 `financing_balance, financing_buy, financing_repay, financing_net_buy, securities_lending_balance, securities_lending_volume, margin_total_balance` 等） |
| `financing detail` | `sort, sort_label, kpi, items[{code,name,trade_date, ...同 summary 字段}]` |
| `financing stock` | `stock{}, kpi, summary{trading_days, latest_date, oldest_date, financing_balance_change, financing_net_buy_sum, financing_balance_max/min}, items[]` |
| `financing trend` | `market_label, days, start_date, end_date, latest, change, stats, series[{date, financing_balance, securities_lending_volume}]` |

字段口径与示例详见 `references/billboard.md`、`references/blocktrade.md`、`references/financing.md`、`references/overview.md`。

## 口径与免责

- 数据来源：证券之星公开页面（`quote.stockstar.com`、`stock.quote.stockstar.com`）及其图表/席位接口；仅做信息整理，不构成任何投资建议。
- 龙虎榜按上榜记录统计，同一股票多原因分别计入记录数，合并行金额按上榜原因累计；三市场合并摘要与排序为本地计算值。
- 融资融券数据盘后披露，页面不支持历史日期；北交所无余额趋势接口。
- 大宗交易汇总、排序、筛选均为本地计算；“机构专用”仅按买卖营业部字段识别。

## 异常处理

| 异常 | 处理方式 |
|---|---|
| 股票代码/名称不存在 | 返回 `failed`，提示检查代码或改用 `search`（名称按开头匹配） |
| 名称匹配多只 | 返回 `ambiguous` + `candidates`，请用户用代码确认 |
| 非交易日/日期无数据 | 返回 `failed` 并说明“该日无数据（可能为非交易日或数据尚未发布）” |
| 某模块抓取失败 | `overview`/`stock` 返回其余模块，失败项列入 `missing` 并在 `notes` 说明 |
| 某模块无记录 | 标记 `empty`（如个股未上榜、非两融标的） |
| 席位接口失败 | `reasons[].status = failed`，其余原因照常返回 |
| 两融非标的 | `financing stock` 返回 `failed`，提示可能不是两融标的 |
| 北交所两融趋势 | 返回 `failed`，说明北交所暂无趋势数据 |
| 用户问千股千评/评级 | 说明本 Skill 不含，提示使用 `stockstar-comment` |

## 参考文档

- `references/billboard.md` — 龙虎榜 URL 规律、页面结构、席位接口、字段与示例
- `references/blocktrade.md` — 大宗交易 URL 规律、分页、汇总口径、字段与示例
- `references/financing.md` — 融资融券 URL 矩阵、表格解析、趋势接口、字段与示例
- `references/overview.md` — 联合视图的模块组装、失败隔离、示例输出
