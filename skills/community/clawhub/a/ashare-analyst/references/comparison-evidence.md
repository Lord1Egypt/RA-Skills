# 五家 AI 投研服务的对比证据

[查看 28 项证据索引](#查证入口) · [返回产品对比](../README.md#产品对比) · [下载复算数据](checks.json)

**2026 年 12 月 13 日整理。** 读这份证据时，先分清三类结论。本文的复算可以用随包数据离线完成。历史实测摘自六份对比报告，保留当时的查询范围。接口说明只证明报告所列的取数方式，跨日匹配等步骤是分析建议。没有对五家做同账户、同时间、同权限的速度或准确率排名。

## 一、随包可复算的三项结果

### 1. 最高五板时，三进四有多少只成功？

12 月 11 日收盘，EchoPai 的 `limit_up_summary` 按前一交易日的板高返回四组样本。以证券代码去重后有 61 只。下面两列是把每条成员记录的 `outcome` 重新计数得到的。

| 昨日高度 | 晋级 / 样本 | 未晋级（含炸板） | 晋级率 |
|---|---:|---:|---:|
| 首板 | 11 / 48 | 37 | 22.92% |
| 二板 | 3 / 7 | 4 | 42.86% |
| 三板 | 0 / 4 | 4 | 0.00% |
| 四板 | 1 / 2 | 1 | 50.00% |

**看最高板会漏掉三进四全部失败这一点。** 这正是按昨日板高拆分的用途。四进五只有两个样本，不能把 50% 当作未来交易胜率。

### 2. 57 家和 61 家为什么会同时出现？

同日分别调用 `limit_up_pool`，传 `include=active` 和 `include=all`。从全量池减去剔除 ST 的池，得到 `SSE:603825`、`SSE:600818`、`SSE:600537`、`SZSE:300338`。四只均为当日 ST 或 *ST 股票。摘要梯队加总为 57，历史序列末点为 61。这里仅确认当天数量吻合，不能据此推断每个历史交易日的范围。上一节的 61 只来自昨日分组。

### 3. A 股选股目录与历史筛选

复查 `screener` 时，直接数目录得到 102 个字段、24 个预设。用下面的投影保留市场属性，筛选 `available_markets` 包含 CN 的字段和 `market` 等于 CN 的预设，结果为 **97 个字段、21 个预设**。仅传市场参数后数目录总行数会把港股专用条目算进去。

```json
[
  {"action":"fields","_jq":"items[].[name,available_markets]"},
  {"action":"presets","_jq":"items[].[preset_id,market]"}
]
```

市场标签来自本次接口复核。以下代码列出全部八个仅限港股的条目，方便用已保存的名称列表复算。重新查新版本时应按标签筛选。历史预设 `trend_pullback_basic_v1` 在 12 月 11 日收盘命中 51 只，另有 5 只未知。随包文件保留筛选计数，未包含 5,030 只股票的全部历史因子，因此只能复核分项加总。

### 离线校验

在解压后的技能目录用 Python 3 运行。校验数据文件 SHA-256 为 `22a0aa1c41e154e82bcecce3ea3f8b3f4b65c333f388d8242bb91664aed52946`。

```python
import json
from pathlib import Path

d = json.loads(Path("references/checks.json").read_text(encoding="utf-8"))
assert d["trade_date"] == "2026-12-11"
seen, winners = set(), set()
for g in sorted(d["groups"], key=lambda v: v["prev_height"]):
    codes = {code for code, outcome in g["members"]}
    promoted = {code for code, outcome in g["members"] if outcome == "promoted"}
    assert len(codes) == g["count"] == len(g["members"]) and not seen & codes
    assert len(promoted) == g["promoted"]
    rate = len(promoted) / len(codes)
    assert abs(rate - g["promotion_rate"]) < 1e-8
    seen.update(codes)
    winners.update(promoted)
    print(g["prev_height"], len(promoted), len(codes), f"{rate:.2%}")
active, all_codes = set(d["active"]), set(d["all"])
assert len(seen) == 61 and len(winners) == 15 and winners <= active
assert sum(t["count"] for t in d["ladder"]) == len(active) == 57
assert len(all_codes) == d["history"][-1]["limit_up_count"] == 61
assert all_codes - active == {"SSE:603825","SSE:600818","SSE:600537","SZSE:300338"}
hk_fields = {"ah_close_premium_pct","ah_close_percentile_1y_pct","ah_close_samples_1y",
             "ah_close_percentile_3y_pct","ah_close_samples_3y"}
hk_presets = {"hk_active_risers_v1","hk_near_high_v1","hk_pullback_v1"}
assert len(set(d["fields"])) == 102 and len(set(d["fields"]) - hk_fields) == 97
assert len(set(d["presets"])) == 24 and len(set(d["presets"]) - hk_presets) == 21
q = d["screen"]
assert [q[k + "_total"] for k in ("matched","excluded","unknown")] == [51,4974,5]
assert q["universe_total"] == 51 + 4974 + 5
print("校验通过")
```

## 二、四份竞品样例能证明什么

| 对照来源 | 关键记录 | 能支持的结论 |
|---|---|---|
| 同花顺 iFinD [O342](#o342)、[O379](#o379)、[O380](#o380) | 11 月 30 日午后，两边昨日涨停样本数同为 426。iFinD 筛出 13 只至少三连板的股票，也取得封单排名和开板次数 | 两家都有连板数据。样本数一致不能证明成员完全一致。EchoPai 的优势是直接给出分组统计和分子分母 |
| 东方财富妙想 [M352](#m352)、[M353](#m353)、[M354](#m354)、[M356](#m356) | 11 月 30 日查询东方财富 300059，妙想与 EchoPai 的 PE(TTM) 分别为 20.18 和 20.2048，PB 分别为 2.94 和 2.9389。资金流样例的采样时间却是 13:18 和 09:30 | 估值可交叉检查。按妙想数值作分母，PE 相差约 0.12%，PB 相差约 0.04%。资金流快照不同时，不据此评判准确性 |
| 通达信 MCP [D333](#d333)、[D336](#d336)、[D392](#d392) | 12 月 13 日报告列出 tdx_kline 的 14 个周期、3 种复权和 tdx_screener 的涨停、连板条件 | 这是接口说明。由名单分组计算晋级率是可采用的处理方法，文中没有计时对测 |
| NeoData [N571](#n571)、[N575](#n575) | 11 月 30 日贵州茅台样例，EchoPai 为 1,464.42 元，NeoData 为 1,464.43 元，均为 −0.54%。NeoData 还返回市场宽度与情绪分位 | 两个报价只差一分钱。单点报价不能证明长期误差，宽度快照也不能代替昨日涨停池的分钟溢价曲线 |

## 三、28 项指标的原始出处

#### 查证入口

点击编号即可阅读本文件末尾的原文，无需另找报告。编号首字母对应第四节的文件，数字是原 HTML 的起始行号。多条证据用斜线分隔。

| 指标 | EchoPai | iFinD | 妙想 | 通达信 | NeoData |
|---|---|---|---|---|---|
| 1 交易时段 | [D250](#d250) / [D251](#d251) | [I330](#i330) | [E362](#e362) | [D371](#d371) | [N362](#n362) |
| 2 集合竞价 | [D262](#d262) | [O383](#o383) | [E371](#e371) | [D380](#d380) | [N371](#n371) |
| 3 新闻检索 | [D286](#d286) | [I275](#i275) | [E413](#e413) | [D343](#d343) | [N340](#n340) |
| 4 研报阅读 | [D285](#d285) / [D259](#d259) | [O403](#o403) | [M404](#m404) | [D342](#d342) | [N404](#n404) |
| 5 公告核查 | [D288](#d288) / [I366](#i366) | [O404](#o404) | [M403](#m403) | [D341](#d341) | [N407](#n407) |
| 6 前瞻事件 | [I365](#i365) | [O401](#o401) | [E407](#e407) | [D410](#d410) | [N326](#n326) / [N337](#n337) |
| 7 市场广度 | [D269](#d269) | [O374](#o374) | [E380](#e380) | [D386](#d386) | [N377](#n377) |
| 8 分钟情绪 | [D270](#d270) | [O394](#o394) | [E374](#e374) / [E377](#e377) | [D333](#d333) | [N377](#n377) |
| 9 连板梯队 | [D274](#d274) | [O379](#o379) | [E386](#e386) | [D336](#d336) | [N383](#n383) |
| 10 一进二与二进三 | [D274](#d274) | [O381](#o381) | [E337](#e337) | [D392](#d392) | [N383](#n383) / [N572](#n572) |
| 11 昨日涨停溢价 | [D270](#d270) | [O378](#o378) / [O342](#o342) | [M384](#m384) | [D332](#d332) | [N374](#n374) |
| 12 炸板与回封 | [D273](#d273) / [I308](#i308) | [O380](#o380) | [E337](#e337) | [D332](#d332) | [N371](#n371) |
| 13 主线与板块 | [D276](#d276) / [D278](#d278) | [I310](#i310) / [O387](#o387) | [E389](#e389) | [D395](#d395) | [N386](#n386) |
| 14 资金承接 | [D291](#d291) / [D290](#d290) | [O385](#o385) | [M384](#m384) | [D332](#d332) | [N389](#n389) |
| 15 条件选股 | [D283](#d283) / [I352](#i352) / [I353](#i353) | [O410](#o410) | [E422](#e422) | [D336](#d336) | [N413](#n413) / [N322](#n322) |
| 16 历史选股 | [I354](#i354) / [D283](#d283) | [I305](#i305) | [E322](#e322) | [D407](#d407) | [N398](#n398) |
| 17 行情快照 | [D261](#d261) | [I302](#i302) | [E368](#e368) | [D332](#d332) / [D377](#d377) | [N368](#n368) |
| 18 K 线与复权 | [D264](#d264) / [I357](#i357) | [O394](#o394) / [I305](#i305) | [E374](#e374) | [D383](#d383) | [N374](#n374) |
| 19 技术分析 | [I356](#i356) / [M383](#m383) | [O395](#o395) | [E377](#e377) | [D336](#d336) | [N413](#n413) |
| 20 模型取数 | [N425](#n425) | [I269](#i269) | [E219](#e219) | [D338](#d338) | [N425](#n425) |
| 21 财务防前视 | [I361](#i361) | [O397](#o397) | [E401](#e401) | [D407](#d407) | [N398](#n398) |
| 22 估值与风险 | [I318](#i318) | [O399](#o399) / [O400](#o400) | [M393](#m393) | [D407](#d407) | [N320](#n320) |
| 23 股东与股本 | [I363](#i363) / [I319](#i319) | [O392](#o392) | [E404](#e404) | [D410](#d410) | [N401](#n401) |
| 24 两融 | [I362](#i362) / [D293](#d293) | [O388](#o388) | [E398](#e398) | [D404](#d404) | [N395](#n395) |
| 25 宏观数据 | [I351](#i351) / [D306](#d306) | [I274](#i274) | [E419](#e419) | [D344](#d344) | [N410](#n410) |
| 26 基金与 ETF | [D309](#d309) | [I270](#i270) | [E328](#e328) | [D339](#d339) / [D335](#d335) | [N333](#n333) |
| 27 境外股票 | [I367](#i367) / [I334](#i334) | [I273](#i273) | [M397](#m397) / [E325](#e325) | [D335](#d335) | [N368](#n368) |
| 28 债券与衍生品 | [I314](#i314) / [I315](#i315) | [I271](#i271) / [I276](#i276) | [M400](#m400) / [M402](#m402) | [D335](#d335) / [D332](#d332) | [N332](#n332) / [N336](#n336) |

## 四、报告原件与版本校验

六份 HTML 来自同一批本地对比资料。SHA-256 用于确认文件版本，不证明报告结论。通达信副本与原件逐字节相同，只统计一次。本文件已收录所引表格行，完整 HTML 和账户信息不随包分发。竞品条目依据报告当日的权限和产品范围，资料未展示某个返回字段时不推断整款产品缺失该能力。

- **I**  `echopai_14.19_vs_ifind_2026-12-13.html`  
  SHA-256 `9f5bdf955cea4c969cd6800b4f83c1870b2e2dc4bc331c3a77d04e8b6dc8f0e5`
- **O**  `echopai_vs_ifind_comparison.html`  
  SHA-256 `088554f6b3293a9716ffbb2c8dd22509d0c686d077c514a0c40bf15f95c3a802`
- **M**  `echopai_vs_eastmoney_comparison.html`  
  SHA-256 `74118732ef46dc15b26dde651319a6c7b25a062723e91dc71a2acc7dbc3506b4`
- **E**  `echopai_vs_eastmoney_full_comparison.html`  
  SHA-256 `5412e6046fba2d0dda3004b6256ec71fad1d3e646824d501de3d701d6c00cdd8`
- **D**  `echopai_vs_tdx_full_comparison.html`  
  SHA-256 `71164dda994249b7bd8af279299c4d2ce26fe3ad0a066b7d5fb363bb8a27b404`
- **N**  `echopai_vs_neodata_full_comparison.html`  
  SHA-256 `45d2b78d0969a5083150049b8b18e9fc59b56d3326a20595d495ee671355b247`

## 五、六份报告的原文摘录

以下按报告分组。保留被引用表格行的单元格原文和顺序，移除 HTML 样式、合并空白，用竖线分隔单元格。原报告中的判断仅代表其编写时点。

### echopai_14.19_vs_ifind_2026-12-13.html

#### I269

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 269 行起 · [返回出处表](#查证入口)

> stock 股票 ｜ 10 ｜ search_stocks get_stock_summary get_stock_info get_stock_performance get_stock_shareholders get_stock_financials get_risk_indicators get_stock_events get_esg_data stock_highfreq_quotes

#### I270

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 270 行起 · [返回出处表](#查证入口)

> fund 基金 ｜ 8 ｜ search_funds get_fund_profile get_fund_market_performance get_fund_ownership get_fund_portfolio get_fund_financials get_fund_company_info fund_highfreq_quotes

#### I271

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 271 行起 · [返回出处表](#查证入口)

> bond 债券 ｜ 5 ｜ bond_basic_info bond_market_data bond_financial_data bond_special_data bond_highfreq_quotes

#### I273

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 273 行起 · [返回出处表](#查证入口)

> global 港美股 ｜ 5 ｜ search_global_stocks global_stock_profile global_stock_quotes global_stock_financial global_stock_events

#### I274

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 274 行起 · [返回出处表](#查证入口)

> edb 宏观 ｜ 2 ｜ search_edb get_edb_data

#### I275

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 275 行起 · [返回出处表](#查证入口)

> news 资讯 ｜ 3 ｜ search_news search_notice search_trending_news

#### I276

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 276 行起 · [返回出处表](#查证入口)

> future 期货 ｜ 2 ｜ future_profile future_quotes

#### I302

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 302 行起 · [返回出处表](#查证入口)

> A 股实时快照 ｜ ● ｜ 批量 200 只，含 include_l2、主力/超大单净流入 ｜ 四类 L1 实时，单次 ≤10 只，无盘口档位

#### I305

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 305 行起 · [返回出处表](#查证入口)

> 日/周/月 K 线 ｜ ● ｜ 1d~1Y + 分钟族，qfq/hfq/none，事件复权因子，服务端算指标 ｜ 日频行情 + 技术指标，分时仅当日

#### I308

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 308 行起 · [返回出处表](#查证入口)

> 涨停池 / 归因 / 梯队 ｜ ● ｜ limit_up_pool + 归因 + 晋级率，含封单剩余比、首封分钟数 ｜ 能出涨停名单，无晋级率/炸板率/归因

#### I310

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 310 行起 · [返回出处表](#查证入口)

> 概念 / 行业 ｜ ● ｜ 等权指数、成员、kind=base 基础层、组内相对强度、标签 ｜ sector_data 板块指标 + 成分股

#### I314

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 314 行起 · [返回出处表](#查证入口)

> 债券 ｜ ● ｜ 无 ｜ 5 个工具：基本信息、行情估值、主体财务、特殊条款、高频

#### I315

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 315 行起 · [返回出处表](#查证入口)

> 期货期权 ｜ ● ｜ 无 ｜ 2 个工具：合约资料、行情与持仓

#### I318

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 318 行起 · [返回出处表](#查证入口)

> 估值 ｜ ● ｜ 14 项实时估值快照 + 指数 PE-TTM ｜ 估值指标齐全

#### I319

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 319 行起 · [返回出处表](#查证入口)

> 股本 / 股东 / 解禁 ｜ ● ｜ 增减持、回购、未来解禁雷达、港股权益披露 ｜ 股本结构与股东数据

#### I330

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 330 行起 · [返回出处表](#查证入口)

> 证券定位 / 语义 ｜ ● ｜ lookup + search（新闻与观点布尔检索） ｜ security_market_judge 标准代码匹配

#### I334

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 334 行起 · [返回出处表](#查证入口)

> 港股权益披露 ｜ ● ｜ Form 1/2/3A 结构化，多币种成交均价，仓位类型 ｜ global_stock_events 偏公告事件

#### I351

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 351 行起 · [返回出处表](#查证入口)

> macro_queryCPI/PPI/PMI ｜ 1 ｜ 2026-11：CPI 同比 100.6、PPI 同比 105.3、制造业 PMI 49.4；2026-12 为 null / not_published（不补零）。可用区间：CPI 1998-01 起、PPI 1993-01 起、PMI 2005-01 起。返回带 breaks[]、publish_seq、snapshot_id。116ms。

#### I352

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 352 行起 · [返回出处表](#查证入口)

> screeneraction=fields ｜ 0 ｜ 97 个字段、目录版本 1.1.0、历史可用日 2023-12-11 → 2026-12-11。字段含事件因子（unlock_30d_pct、shareholder_decrease_30d_pct、pledge_pct、news_count_7d、report_count_7d）、涨停池因子（seal_remaining_ratio_pct、first_limit_minute）、资金差分（main_net_in_delta_5m/15m/30m）、相对强度（industry_relative_pct_change）。

#### I353

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 353 行起 · [返回出处表](#查证入口)

> screeneraction=presets ｜ 0 ｜ 21 个预设，且完整 DSL 全部公开：气质三连、机构主线放量龙头、基础趋势回踩、首板早封、连板强封、分歧回封、缩量回踩、极致缩量、主力净入突破、超跌反转、过热量价背离、质量成长、两融净买加速、研报共振、绿盘净入等。

#### I354

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 354 行起 · [返回出处表](#查证入口)

> screenerpreset + as_of ｜ 2 ｜ 以 as_of=2026-12-11 跑「基础趋势回踩」：全市场 5030 只 → 命中 51 只，返回 Top5（600993 27.3 元、距 MA20 +3.50%、20 日涨 9.68%）。附完整漏斗：ma_bull_align 淘汰 4712 / 通过 306，逐条件 pass-fail-unknown。历史股池 name 字段只给代码。

#### I356

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 356 行起 · [返回出处表](#查证入口)

> chartindicators=all ｜ 0 ｜ 中际旭创 2026-12-11 日线，一根 bar 内直接带 6 组指标：MA5/10/20/60（412.28/450.72/434.83/604.65）、EMA12/26、MACD(DIF −32.96/DEA −36.57/柱 7.21)、KDJ(18.79/26.23/3.91)、RSI6/12/24、BOLL(上 519.71/中 434.83/下 349.95)。单股日线当前免费（0 credit）。

#### I357

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 357 行起 · [返回出处表](#查证入口)

> bars_batch2 只 × 4 日 ｜ 2 ｜ 茅台与小旭各 4 根日线，每只带 adjustment 块（method=event_based、covered_from、version 哈希、status）。茅台 status=partial 只给 qfq_\*，小旭 status=ready 额外给 adj_\* 与 adj_factor 6.4116；两只都带 today_status=not_requested。

#### I361

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 361 行起 · [返回出处表](#查证入口)

> financials_snapshot600519 PIT ｜ 1 ｜ as_of=2026-09-30 只能看到 2026-06-30 中报（announce_date=2026-08-15）：营收 907.03 亿、归母净利 445.17 亿、加权 ROE 16.75%、毛利率 89.56%、资产负债率 15.19%。三季报尚未披露，因此 PIT 视图里不存在——防未来函数生效。

#### I362

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 362 行起 · [返回出处表](#查证入口)

> margin全市场 ｜ 2 ｜ 12-10：沪市融资余额 1.1545 万亿、深市 1.0441 万亿、北交所 74.0 亿；structure（交易所不披露的口径）给全市场两融余额 2.2362 万亿、占流通市值 2.4474%、维持担保比例 2.551、资管/机构/个人投资者数。structure 比交易所汇总晚一天（12-10 vs 12-08）。

#### I363

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 363 行起 · [返回出处表](#查证入口)

> ownership600519 ｜ 1 ｜ 近 30 日：1 笔减持 40,200 股、均价 1542 元、净变动占总股本 −0.0032%；回购 0 笔、未来 30 日解禁 0 股。supported=true 明确区分「未覆盖」与「确实没有」。但 holder_name=机构专用 被标成 holder_category=individual。

#### I365

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 365 行起 · [返回出处表](#查证入口)

> eventsupcoming 7 天 ｜ 1 ｜ 7 天内 1589 条事件、14 类：产能投产 409、产品发布 413、行业事件 230、公司事件 199、监管 97、宏观数据发布 72、解禁 49、贸易措施 23。逐日分布 68/70/55/51/42/11/1。

#### I366

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 366 行起 · [返回出处表](#查证入口)

> announcements_list600519 近 7 天 ｜ 1 ｜ 1 条：2026 年中期权益分派实施公告，published_at=2026-12-11T09:07Z、disclosure_date=2026-12-12、带 cninfo PDF 直链。actual_window.covered_hours=0 / requested_hours=168——覆盖窗口要单独看。

#### I367

`echopai_14.19_vs_ifind_2026-12-13.html` · 第 367 行起 · [返回出处表](#查证入口)

> quoteHK:00700 ｜ 2 ｜ 腾讯 347.20 HKD、−0.63%、成交 64.72 亿港元、prev_close_date=2026-12-10、volume_cum 与 amount 同源。不接受 market 参数，市场由代码前缀推断。

### echopai_vs_ifind_comparison.html

#### O342

`echopai_vs_ifind_comparison.html` · 第 342 行起 · [返回出处表](#查证入口)

> 昨日涨停池规模 ｜ 426 只 ｜ pool_size 426 ｜ 完全一致，口径对得上

#### O374

`echopai_vs_ifind_comparison.html` · 第 374 行起 · [返回出处表](#查证入口)

> 中位涨幅 ｜ ● ｜ ◐ ｜ iFinD 返回 5224 只逐股 + 行业中值，全市场中位需自算

#### O378

`echopai_vs_ifind_comparison.html` · 第 378 行起 · [返回出处表](#查证入口)

> 昨日涨停池溢价 ｜ ● ｜ ◐ ｜ iFinD 给 426 只逐股涨幅，等权均值需自算

#### O379

`echopai_vs_ifind_comparison.html` · 第 379 行起 · [返回出处表](#查证入口)

> 涨停池 / 连板梯队 ｜ ● ｜ ● ｜ iFinD 实测 163 只 + 13 只≥3板带天数

#### O380

`echopai_vs_ifind_comparison.html` · 第 380 行起 · [返回出处表](#查证入口)

> 封单额 / 开板次数 ｜ ● ｜ ● ｜ iFinD 实测封单 33.70 亿/排名 1/160、开板 11 次

#### O381

`echopai_vs_ifind_comparison.html` · 第 381 行起 · [返回出处表](#查证入口)

> 曾开板率 / 晋级率 ｜ ● ｜ ◐ ｜ iFinD 有 126 只曾开板 + 163 涨停，比率需自算

#### O383

`echopai_vs_ifind_comparison.html` · 第 383 行起 · [返回出处表](#查证入口)

> 集合竞价 ｜ ● ｜ ○ ｜ 实测 1 分钟序列从 09:30 起，无 09:25

#### O385

`echopai_vs_ifind_comparison.html` · 第 385 行起 · [返回出处表](#查证入口)

> 主力资金流（当日累计） ｜ ● ｜ ● ｜ iFinD 实测中国平安 9.42 亿居首（基数 5578）

#### O387

`echopai_vs_ifind_comparison.html` · 第 387 行起 · [返回出处表](#查证入口)

> 板块资金净额 ｜ ● ｜ ● ｜ iFinD 实测申万半导体净主动买入 285.94 亿

#### O388

`echopai_vs_ifind_comparison.html` · 第 388 行起 · [返回出处表](#查证入口)

> 融资融券（个股） ｜ ● ｜ ● ｜ iFinD 实测海光融资 73.265 亿 / 融券 3696.78 万

#### O392

`echopai_vs_ifind_comparison.html` · 第 392 行起 · [返回出处表](#查证入口)

> 股东 / 股本 ｜ ● ｜ ● ｜ get_stock_shareholders

#### O394

`echopai_vs_ifind_comparison.html` · 第 394 行起 · [返回出处表](#查证入口)

> 分钟 K 线 ｜ ● ｜ ● ｜ 实测 15 分钟 9 根、1 分钟序列均可

#### O395

`echopai_vs_ifind_comparison.html` · 第 395 行起 · [返回出处表](#查证入口)

> 技术指标公式值 ｜ ◐ ｜ ● ｜ iFinD 实测 MACD 7.02→9.07、RSI 71.8→87.1（iFinD 反超）

#### O397

`echopai_vs_ifind_comparison.html` · 第 397 行起 · [返回出处表](#查证入口)

> 三大表 / 财务指标 ｜ ● ｜ ● ｜ iFinD 实测三家一次返回（寒武纪 ROE 27.56%、中际旭创 35.83%、海光 11.64%）

#### O399

`echopai_vs_ifind_comparison.html` · 第 399 行起 · [返回出处表](#查证入口)

> 风险指标（夏普） ｜ ○ ｜ ● ｜ iFinD 实测近一年夏普 0.0028（必须传区间）

#### O400

`echopai_vs_ifind_comparison.html` · 第 400 行起 · [返回出处表](#查证入口)

> ESG 评级 ｜ ○ ｜ ● ｜ get_esg_data

#### O401

`echopai_vs_ifind_comparison.html` · 第 401 行起 · [返回出处表](#查证入口)

> 事件 / 资本运作 ｜ ● ｜ ● ｜ iFinD 给结构化字段

#### O403

`echopai_vs_ifind_comparison.html` · 第 403 行起 · [返回出处表](#查证入口)

> 卖方评级 / 目标价 ｜ ● ｜ ◐ ｜ 只能语义检索研报文本

#### O404

`echopai_vs_ifind_comparison.html` · 第 404 行起 · [返回出处表](#查证入口)

> 公告全文 ｜ ● ｜ ◐ ｜ 实测只返回「正文内容节选」

#### O410

`echopai_vs_ifind_comparison.html` · 第 410 行起 · [返回出处表](#查证入口)

> 自然语言选股 ｜ ◐ ｜ ● ｜ iFinD 实测可点名任意指标列

### echopai_vs_eastmoney_comparison.html

#### M352

`echopai_vs_eastmoney_comparison.html` · 第 352 行起 · [返回出处表](#查证入口)

> 总市值 ｜ 3006 亿 ｜ 3009.4 亿 ｜ 0.11% ｜ 一致

#### M353

`echopai_vs_eastmoney_comparison.html` · 第 353 行起 · [返回出处表](#查证入口)

> PE(TTM) ｜ 20.18 ｜ 20.2048 ｜ 0.12% ｜ 一致

#### M354

`echopai_vs_eastmoney_comparison.html` · 第 354 行起 · [返回出处表](#查证入口)

> PB ｜ 2.94 ｜ 2.9389 ｜ 0.04% ｜ 一致

#### M356

`echopai_vs_eastmoney_comparison.html` · 第 356 行起 · [返回出处表](#查证入口)

> 主力净流入 ｜ -6.29 亿（13:18 实时） ｜ -0.99 亿（09:30 累计） ｜ — ｜ 口径不同，不可比

#### M383

`echopai_vs_eastmoney_comparison.html` · 第 383 行起 · [返回出处表](#查证入口)

> 统计型指标（52周分位/套牢盘/放量胜率） ｜ ✗ ｜ ✓ ｜ EchoPai 独有，且带样本量与置信区间

#### M384

`echopai_vs_eastmoney_comparison.html` · 第 384 行起 · [返回出处表](#查证入口)

> 资金流（日/实时） ｜ ✓ ｜ ✓ ｜ 妙想给单日与区间；EchoPai 由 scan 排序键取

#### M393

`echopai_vs_eastmoney_comparison.html` · 第 393 行起 · [返回出处表](#查证入口)

> 估值快照（PE/PB/PS/股息率） ｜ ✓ ｜ ✓ ｜ EchoPai 14 项含自由流通股与自由流通换手率

#### M397

`echopai_vs_eastmoney_comparison.html` · 第 397 行起 · [返回出处表](#查证入口)

> 港股财务 ｜ ✓ ｜ ✗ ｜ 妙想返回腾讯中报净利/营收多期

#### M400

`echopai_vs_eastmoney_comparison.html` · 第 400 行起 · [返回出处表](#查证入口)

> 债券 ｜ ✓ ｜ ✗ ｜ 妙想：久期凸性/评级/可转债条款

#### M402

`echopai_vs_eastmoney_comparison.html` · 第 402 行起 · [返回出处表](#查证入口)

> 期货期权 / 日韩台德股 / 非上市企业 ｜ ✓ ｜ ✗ ｜ 妙想 comprehensive 兜底全品类

#### M403

`echopai_vs_eastmoney_comparison.html` · 第 403 行起 · [返回出处表](#查证入口)

> 公告全文 ｜ ✓ ｜ △ ｜ 妙想返回 PDF 正文含表格；EchoPai 以列表+详情为主

#### M404

`echopai_vs_eastmoney_comparison.html` · 第 404 行起 · [返回出处表](#查证入口)

> 研报原文 / 权威度 ｜ ✓ ｜ △ ｜ 妙想附 L3/L2-1 权威度标签；EchoPai 按页计费分段精读

### echopai_vs_eastmoney_full_comparison.html

#### E219

`echopai_vs_eastmoney_full_comparison.html` · 第 219 行起 · [返回出处表](#查证入口)

> 参数形态 ｜ 结构化参数：每个工具 3~8 个具名参数（market / metric / sort / _fields） ｜ 单参数：只有 query 一个自然语言问句（检索类多 size / chunkType）

#### E322

`echopai_vs_eastmoney_full_comparison.html` · 第 322 行起 · [返回出处表](#查证入口)

> mx_ashare_finance_data ｜ query ｜ 基本资料、行情与技术指标、财务与估值、股本与股东结构、公司事件（IPO/增减持/股权激励/风险事件）、量化风险指标（alpha/beta/夏普）。单次 ≤500 只。实测 2 成功①贵州茅台 5 日收盘/涨跌幅/PE/MACD/KDJ/RSI/主力净流入 ②涨跌停家数与成交额

#### E325

`echopai_vs_eastmoney_full_comparison.html` · 第 325 行起 · [返回出处表](#查证入口)

> mx_us_finance_data ｜ query ｜ 美股同上同构：基本资料、股本股东、行情、三表 + 盈利预测、IPO/回购/分红

#### E328

`echopai_vs_eastmoney_full_comparison.html` · 第 328 行起 · [返回出处表](#查证入口)

> mx_fund_finance_data ｜ query ｜ 基金基本与发行、净值/收益/排名/alpha/beta、报告期财务与分红、份额与持有人结构、资产配置与持仓明细、基金公司维度

#### E337

`echopai_vs_eastmoney_full_comparison.html` · 第 337 行起 · [返回出处表](#查证入口)

> mx_stocks_screener ｜ query ｜ 多品种条件筛选：A 股/港股/美股/退市股/基金/ETF/基金公司/基金经理/可转债/期货/板块/指数。每个 query 只覆盖单一品种，禁止混筛。实测成功"股息率&gt;4% 且 ROE&gt;15%"返回 20 只 × 20 列，含实时价、涨跌幅、ROE 报告期、PE(TTM)、总市值、申万三级行业、40+ 概念标签

#### E362

`echopai_vs_eastmoney_full_comparison.html` · 第 362 行起 · [返回出处表](#查证入口)

> 1 交易时段/日历 ｜ ● market_status（0 credit，实测 17ms 返回 session/open + 前后交易日）+ market_calendar（半日市语义严谨） ｜ ○ 无专用工具。只能在问句里问"今天是否交易日"，且需耗积分 ｜ EchoPai

#### E368

`echopai_vs_eastmoney_full_comparison.html` · 第 368 行起 · [返回出处表](#查证入口)

> 3 实时行情 ｜ ● quote 批量 200 只，include_l2 可加五档；snapshot_at 纳秒级 ｜ ● 批量 500 只，盘中分钟级（13:28）；无五档 L2 字段 ｜ 平

#### E371

`echopai_vs_eastmoney_full_comparison.html` · 第 371 行起 · [返回出处表](#查证入口)

> 4 集合竞价 ｜ ● auction 榜单 + 时间线；sentiment_overview 内含 09:25 竞价红盘率 59.3% 与全市场 pct 分布 ｜ ◐ 数据里有竞价结果，但无竞价专用接口、无时间线 ｜ EchoPai

#### E374

`echopai_vs_eastmoney_full_comparison.html` · 第 374 行起 · [返回出处表](#查证入口)

> 5 K 线与复权 ｜ ◐ chart 仅日线 + 分钟线（≤7 日）；无周/月/季/年线，无复权参数 ｜ ● mx_stock_kline_chart 分时/日/周/月 + 直接出图；复权参数未在接口层暴露 ｜ 东财

#### E377

`echopai_vs_eastmoney_full_comparison.html` · 第 377 行起 · [返回出处表](#查证入口)

> 6 技术指标 ｜ ○ 只有 technicals 盘后统计（52 周分位/连涨/放量次日/套牢筹码），无 KDJ/MACD/RSI 序列 ｜ ● 原生指标序列：实测一次返回 MACD(DIFF/DEA/柱)、KDJ(K/D/J)、RSI 共 8 个指标 × 5 日 ｜ 东财

#### E380

`echopai_vs_eastmoney_full_comparison.html` · 第 380 行起 · [返回出处表](#查证入口)

> 7 市场宽度 ｜ ● 涨 4498 : 跌 763、中位涨幅 +2.14%、涨超 3% 共 1975 家、52 周新高 19 / 新低 0、均线宽度、背离度 -0.779、pct 分布 21 桶 ｜ ○ 问句点名要涨跌家数，返回中一个没有；只有指数级"涨停/跌停家数"（且口径异常，见 §7.3） ｜ EchoPai

#### E386

`echopai_vs_eastmoney_full_comparison.html` · 第 386 行起 · [返回出处表](#查证入口)

> 9 涨停生态 ｜ ● 146 家涨停、最高 5 板、梯队 54-79-10-1-2、炸板 69 / 曾开板 116、晋级率、涨停归因、昨日涨停溢价 +3.60% ｜ ◐ 只有"涨停家数/跌停家数"两个标量（439 / 1，口径不明）；无梯队、无晋级率、无炸板、无归因 ｜ EchoPai

#### E389

`echopai_vs_eastmoney_full_comparison.html` · 第 389 行起 · [返回出处表](#查证入口)

> 10 板块概念 ｜ ● 链式等权指数、6 种排序、异动告警、成分股资金流、概念新闻/观点、概念图谱检索 ｜ ● 板块行情 + 主力净流入 + 全成分股权重与贡献点 + F9 深度资料跳转；但无"异动告警"、无概念图谱 ｜ 平

#### E398

`echopai_vs_eastmoney_full_comparison.html` · 第 398 行起 · [返回出处表](#查证入口)

> 13 两融 ｜ ● 个股/全市场/异动榜/担保券/平均维持担保比例 2.4120 ｜ ◐ 融资融券字段可查（工具契约含），但无担保券口径、无维持担保比例；未实测 ｜ EchoPai

#### E401

`echopai_vs_eastmoney_full_comparison.html` · 第 401 行起 · [返回出处表](#查证入口)

> 14 财务与估值 ｜ ● 估值快照 14 项 + PIT 防未来函数 25 项 + 150 项指标时序 ｜ ● 三大报表 + 估值 + 盈利预测，且港/美股同构；缺 PIT 语义 ｜ 平

#### E404

`echopai_vs_eastmoney_full_comparison.html` · 第 404 行起 · [返回出处表](#查证入口)

> 15 股东与股本 ｜ ◐ 增减持/回购/解禁雷达（T+1）；无十大股东明细、无股本结构 ｜ ● 工具契约明确"股本与股东结构"，A/港/美股通用 ｜ 东财

#### E407

`echopai_vs_eastmoney_full_comparison.html` · 第 407 行起 · [返回出处表](#查证入口)

> 16 公司事件 ｜ ◐ events 前瞻日历（财报/解禁/回购/除权）+ earnings 预告 + ownership ｜ ● IPO/股权激励/增减持/回购/分红/风险事件，A/港/美三市场同构 ｜ 东财

#### E413

`echopai_vs_eastmoney_full_comparison.html` · 第 413 行起 · [返回出处表](#查证入口)

> 18 新闻资讯 ｜ ● 个股/概念/关键词/全市场流，hours 1~168，正文免费 ｜ ● 新闻检索，支持 doc 取正文，≤100 份 × 10000 字；单次上限更明确 ｜ 平

#### E419

`echopai_vs_eastmoney_full_comparison.html` · 第 419 行起 · [返回出处表](#查证入口)

> 20 宏观与行业景气 ｜ ○ 无宏观数据接口（events 里只有 macro.\* 日历占位） ｜ ● EDB 口径（标注"国家统计局"）+ 产业链量价（多晶硅/碳酸锂/开工率/库存）+ 区域经济 ｜ 东财

#### E422

`echopai_vs_eastmoney_full_comparison.html` · 第 422 行起 · [返回出处表](#查证入口)

> 21 条件选股 ｜ ◐ scan 只能排序 + 概念过滤 + 两融标记，无基本面/技术形态条件 ｜ ● 多条件组合 + 多品种（A/港/美/基金/ETF/可转债/期货/板块/指数），返回 20 列全息数据 ｜ 东财

### echopai_vs_tdx_full_comparison.html

#### D250

`echopai_vs_tdx_full_comparison.html` · 第 250 行起 · [返回出处表](#查证入口)

> market_status ｜ 时段 ｜ 交易阶段 + 下一阶段切换时间 next_transition_at / calendar_known（14.11.1）；免费

#### D251

`echopai_vs_tdx_full_comparison.html` · 第 251 行起 · [返回出处表](#查证入口)

> market_calendar ｜ 日历 ｜ 交易日历，含半日市、休市日，最多 366 天；CN/HK

#### D259

`echopai_vs_tdx_full_comparison.html` · 第 259 行起 · [返回出处表](#查证入口)

> hot ｜ 关注榜 ｜ 卖方研究提及榜 / 散户榜 + 覆盖日期

#### D261

`echopai_vs_tdx_full_comparison.html` · 第 261 行起 · [返回出处表](#查证入口)

> quote ｜ 实时行情 ｜ 批量 1~200 只同市场（CN/HK）；L2 五档需权限；港股新增 trading_status（停牌/暂停，14.17）

#### D262

`echopai_vs_tdx_full_comparison.html` · 第 262 行起 · [返回出处表](#查证入口)

> auction ｜ 竞价 ｜ 集合竞价快照与时间线；09:26 起展示全量竞价指标（11.0.9）

#### D264

`echopai_vs_tdx_full_comparison.html` · 第 264 行起 · [返回出处表](#查证入口)

> chartNEW ｜ K 线 ｜ 多周期：period 日线族 1d/1w/1M/1Q/1Y、分钟族 1m/5m/15m/30m/60m；复权 adjust=all/qfq/hfq/none；指标 MA/EMA/MACD/KDJ/RSI/BOLL（14.3）

#### D269

`echopai_vs_tdx_full_comparison.html` · 第 269 行起 · [返回出处表](#查证入口)

> sentiment_overview ｜ 情绪截面 ｜ 涨跌/涨跌停、中位涨幅、背离度、52 周宽度、竞价红盘率、pct 分布桶；at_minute 回看

#### D270

`echopai_vs_tdx_full_comparison.html` · 第 270 行起 · [返回出处表](#查证入口)

> sentiment_intraday ｜ 情绪过程 ｜ 240 分钟曲线：breadth/turnover/fundflow/premium；include_constituents 返回涨停溢价池成分（14.11）

#### D273

`echopai_vs_tdx_full_comparison.html` · 第 273 行起 · [返回出处表](#查证入口)

> limit_up_poolNEW ｜ 涨停池 ｜ 首/末封时间、封单额、峰值封单、broken_count（≥30s 去抖）、涨停归因；历史 screener 补核实涨停与连板高度、标记 limit_up_pool:partial（14.19.1）

#### D274

`echopai_vs_tdx_full_comparison.html` · 第 274 行起 · [返回出处表](#查证入口)

> limit_up_summary ｜ 涨停摘要 ｜ 梯队 + 晋级率 + 近 N 日趋势 + 归因分析；封板/炸板分别统计

#### D276

`echopai_vs_tdx_full_comparison.html` · 第 276 行起 · [返回出处表](#查证入口)

> concepts_list ｜ 板块榜 ｜ 链式等权指数，6 种排序；concept/base/industry 三维度

#### D278

`echopai_vs_tdx_full_comparison.html` · 第 278 行起 · [返回出处表](#查证入口)

> concepts_of ｜ 反查归属 ｜ 个股 → 所属概念/行业；concepts.tags 一次查双层标签（14.3.0）

#### D283

`echopai_vs_tdx_full_comparison.html` · 第 283 行起 · [返回出处表](#查证入口)

> screenerNEW ｜ 结构化选股 ｜ 强类型 AND/OR/NOT 三值逻辑、ref_field 同量纲比较、多概念交并集、snapshot_id 免费翻页改列；CN 支持 as_of 历史回测；CN/HK（14.15/14.16）

#### D285

`echopai_vs_tdx_full_comparison.html` · 第 285 行起 · [返回出处表](#查证入口)

> report ｜ 研报全文 ｜ 归档 PDF；quote（免费报价）→ outline → full 分段读，1 credit/页

#### D286

`echopai_vs_tdx_full_comparison.html` · 第 286 行起 · [返回出处表](#查证入口)

> news / news_get ｜ 资讯 ｜ 个股/概念/关键词/全市场流；单条正文免费；游标分页（11.0.10）

#### D288

`echopai_vs_tdx_full_comparison.html` · 第 288 行起 · [返回出处表](#查证入口)

> announcements_detail ｜ 公告正文 ｜ outline/search/table/full 四模式；精确到表序号/单位/页码/脚注

#### D290

`echopai_vs_tdx_full_comparison.html` · 第 290 行起 · [返回出处表](#查证入口)

> fundflowNEW ｜ 分时资金 ｜ 五档拆分；main_net_in 语义修复 + main_net_in_status（ok/stale/missing/unsupported/quote_invalid，14.15.1）

#### D291

`echopai_vs_tdx_full_comparison.html` · 第 291 行起 · [返回出处表](#查证入口)

> trades ｜ 逐笔/聚合 ｜ 1m~60m 聚合（主动买卖比、大单、真 VWAP）或 tick 逐笔

#### D293

`echopai_vs_tdx_full_comparison.html` · 第 293 行起 · [返回出处表](#查证入口)

> margin ｜ 两融 ｜ T+1；个股日序列 + 担保券；全市场平均维持担保比例

#### D306

`echopai_vs_tdx_full_comparison.html` · 第 306 行起 · [返回出处表](#查证入口)

> macro_digest / macro_search / macro_queryNEW ｜ 宏观库 ｜ 17 万+ 指标、22 个标准 code（CPI/GDP/PMI…）；diff/mom/yoy/ma3/ma12 服务端变换 + 口径断点处理；PIT 双时间轴回放（14.13）

#### D309

`echopai_vs_tdx_full_comparison.html` · 第 309 行起 · [返回出处表](#查证入口)

> etf_showNEW ｜ ETF 详情 ｜ 合入 snapshot/history；新增 IOPV 实时折溢价（14.8）、PCF 申赎清单（14.7）、QDII 额度（14.9）、跟踪指数 PE-TTM（14.10）

#### D332

`echopai_vs_tdx_full_comparison.html` · 第 332 行起 · [返回出处表](#查证入口)

> tdx_quotes ｜ 实时行情 ｜ 10 个开关：bspNum(1~10 档)、内外盘/委比委差、PE/PB/ROE/总市值；A股/港股/期货/指数/板块（880/881）。单只调用

#### D333

`echopai_vs_tdx_full_comparison.html` · 第 333 行起 · [返回出处表](#查证入口)

> tdx_kline ｜ K 线 ｜ 14 种周期（5秒~年）+ 3 种复权（tqFlag 0/1/2）+ wantNum 1~1000 + 翻页 + 发行价

#### D335

`echopai_vs_tdx_full_comparison.html` · 第 335 行起 · [返回出处表](#查证入口)

> tdx_lookup_stock ｜ 代码解析 ｜ 9 个 range（AG/HK-GP/HK-JJ/JJ/MG-GP/ZS/QH/QQ）；返回 setcode 可喂下游

#### D336

`echopai_vs_tdx_full_comparison.html` · 第 336 行起 · [返回出处表](#查证入口)

> tdx_screener ｜ 条件选股 ｜ 自然语言选股：技术面（涨停/连板/MACD 金叉/KDJ/布林）+ 资金面（主力净流入/北向）+ 基本面（高股息/低 PE/ROE&gt;15%）

#### D338

`echopai_vs_tdx_full_comparison.html` · 第 338 行起 · [返回出处表](#查证入口)

> tdx_api_data ｜ F10 ｜ 统一底层 API，按 entry+fixedTag 路由；自动路由/显式 mode/raw 兜底；返回中文摘要 + 结构化表格。财务 6 年、股东 8 类型、资金流 8 标签、龙虎榜 4 分支、分红融资 11 标签

#### D339

`echopai_vs_tdx_full_comparison.html` · 第 339 行起 · [返回出处表](#查证入口)

> tdx_indicator_select ｜ 指标速查 ｜ NLP 结构化指标查询（实体 + 目标），如"宁德时代 市盈率,市净率,ROE"；3 个 range：AG/ZS/JJ

#### D341

`echopai_vs_tdx_full_comparison.html` · 第 341 行起 · [返回出处表](#查证入口)

> wenda_notice_query ｜ 公告 ｜ 结构化筛选 name/symbol/bdate/edate/keywords/desc

#### D342

`echopai_vs_tdx_full_comparison.html` · 第 342 行起 · [返回出处表](#查证入口)

> wenda_report_query ｜ 研报 ｜ 券商研报、评级调整、目标价、观点摘要；可按行业查

#### D343

`echopai_vs_tdx_full_comparison.html` · 第 343 行起 · [返回出处表](#查证入口)

> wenda_news_query ｜ 新闻 ｜ 财经新闻/快讯/主题热点；全词 AND 按时间倒序

#### D344

`echopai_vs_tdx_full_comparison.html` · 第 344 行起 · [返回出处表](#查证入口)

> wenda_macro_query ｜ 宏观 ｜ GDP/CPI/PPI/社融/M2/利率/汇率等；唯一参数需 5 段管道格式，日期段不可留空

#### D371

`echopai_vs_tdx_full_comparison.html` · 第 371 行起 · [返回出处表](#查证入口)

> 1 交易时段/日历 ｜ ● market_status（免费）+ market_calendar（半日市/休市）+ HK ｜ ○ 无。只能从行情时间戳推断 ｜ EchoPai

#### D377

`echopai_vs_tdx_full_comparison.html` · 第 377 行起 · [返回出处表](#查证入口)

> 3 实时行情 ｜ ● quote 批量 200 只 + 港股 + L2 可选 + trading_status ｜ ● tdx_quotes 十档+内外盘+委比委差+PE/PB/ROE；单只调用、港股无行情 ｜ 平

#### D380

`echopai_vs_tdx_full_comparison.html` · 第 380 行起 · [返回出处表](#查证入口)

> 4 竞价 ｜ ● auction 榜单 + 时间线，三值状态语义严谨 ｜ ◐ 只有行情快照，无竞价专用接口 ｜ EchoPai

#### D383

`echopai_vs_tdx_full_comparison.html` · 第 383 行起 · [返回出处表](#查证入口)

> 5 K 线与复权 ｜ ● chart 8 种周期 + qfq/hfq + 技术指标内嵌；bars_batch 批量 ｜ ● tdx_kline 14 周期 + 3 复权 + 1000 根 + 翻页 ｜ 平

#### D386

`echopai_vs_tdx_full_comparison.html` · 第 386 行起 · [返回出处表](#查证入口)

> 6 市场宽度 ｜ ● 中位涨幅、涨超 3% 家数、52 周新低、背离度、pct 分布桶 ｜ ◐ 指数成分涨跌家数；中位/分布/背离需自算 ｜ EchoPai

#### D392

`echopai_vs_tdx_full_comparison.html` · 第 392 行起 · [返回出处表](#查证入口)

> 8 涨停生态 ｜ ● 涨停池 + 晋级率 + 曾开板率 + 峰值封单 + 归因 + 昨日涨停溢价 ｜ ◐ tdx_screener 有原始字段，需自己汇总 ｜ EchoPai

#### D395

`echopai_vs_tdx_full_comparison.html` · 第 395 行起 · [返回出处表](#查证入口)

> 9 板块概念 ｜ ● 链式等权指数、6 种排序、异动告警、成分资金流、双层标签 ｜ ◐ tdx_screener rang=ZS 板块涨幅榜；成分与资金需深挖 ｜ EchoPai

#### D404

`echopai_vs_tdx_full_comparison.html` · 第 404 行起 · [返回出处表](#查证入口)

> 12 两融 ｜ ● 个股/全市场/异动榜/担保券/平均维持担保比例 ｜ ◐ fixedTag=rzrq/zrq，无担保券与维持担保比例 ｜ EchoPai

#### D407

`echopai_vs_tdx_full_comparison.html` · 第 407 行起 · [返回出处表](#查证入口)

> 13 财务与估值 ｜ ● 估值快照 + PIT 防未来函数 + 150 项指标时序 ｜ ● F10 三大报表 6 年 + 估值历史 + 行业排名 + 主营构成 ｜ 平

#### D410

`echopai_vs_tdx_full_comparison.html` · 第 410 行起 · [返回出处表](#查证入口)

> 14 股东与股本 ｜ ◐ 增减持/回购/解禁 + 港股权益披露；无十大流通股东、股本结构 ｜ ● F10 8 种股东类型 + 股本结构 + 限售解禁 + 回购 ｜ TDX

### echopai_vs_neodata_full_comparison.html

#### N320

`echopai_vs_neodata_full_comparison.html` · 第 320 行起 · [返回出处表](#查证入口)

> 投研分析 ｜ 4 ｜ 估值与基本面、盈利能力行业对比、公司研报（2024 至今 T+1）、机构评级/目标价/盈利预测

#### N322

`echopai_vs_neodata_full_comparison.html` · 第 322 行起 · [返回出处表](#查证入口)

> 市场统计 ｜ 5 ｜ 大盘市场宽度统计（涨跌分布/成交/排行）、个股交易排行、互联互通统计、两融市场（2010 至今）、质押式回购

#### N326

`echopai_vs_neodata_full_comparison.html` · 第 326 行起 · [返回出处表](#查证入口)

> 公司事件/行动 ｜ 4 ｜ 重大事件、业绩会议纪要（2014 至今）、分红送配、公司回购

#### N332

`echopai_vs_neodata_full_comparison.html` · 第 332 行起 · [返回出处表](#查证入口)

> 债券 ｜ 10 ｜ 净价/全价/到期收益率/久期凸性、第三方估值、收益率曲线、现金流付息、发行承销、信用评级、可转债行情/转股溢价率/双低

#### N333

`echopai_vs_neodata_full_comparison.html` · 第 333 行起 · [返回出处表](#查证入口)

> 公募基金 ｜ 36 ｜ 场内行情、净值/区间回报、盈利概率、多周期同类排名、回撤、净申购、规模走势、持仓配置/重仓/经理持仓、基金三大报表、港股互认基金 / 美股 ETF·ETN·ETC

#### N336

`echopai_vs_neodata_full_comparison.html` · 第 336 行起 · [返回出处表](#查证入口)

> 期权 ｜ 6 ｜ 合约行情 + 希腊字母、交易持仓统计、合约信息、品种规则、业务/盘前参数

#### N337

`echopai_vs_neodata_full_comparison.html` · 第 337 行起 · [返回出处表](#查证入口)

> 宏观 ｜ 5 ｜ 全球宏观（1900 至今）、中国 GDP/CPI/PPI/PMI/社融/M2、利率（1951 至今）、经济事件日历、宏观研报

#### N340

`echopai_vs_neodata_full_comparison.html` · 第 340 行起 · [返回出处表](#查证入口)

> 资讯 / 公共 ｜ 3 ｜ 微信公众号/小红书/视频号 KOL 观点、财经新闻快讯、全球交易日历（含半日市）

#### N362

`echopai_vs_neodata_full_comparison.html` · 第 362 行起 · [返回出处表](#查证入口)

> 1 交易时段/日历 ｜ ● market_status（免费）+ market_calendar（半日市语义严谨） ｜ ● 统一交易日历（含半日市/节假日），但无"当前时段 phase"语义 ｜ EchoPai

#### N368

`echopai_vs_neodata_full_comparison.html` · 第 368 行起 · [返回出处表](#查证入口)

> 3 实时行情 ｜ ● quote 批量 200 只；五档需 L2 权限；含 main_net_in ｜ ● 实时快照/盘口/价格表现，覆盖 6 股票市场；非批量专用接口 ｜ 平

#### N371

`echopai_vs_neodata_full_comparison.html` · 第 371 行起 · [返回出处表](#查证入口)

> 4 竞价 ｜ ● auction 榜单 + 时间线，status 三值语义严谨 ｜ ◐ 实时行情含盘口，无竞价专用接口与时间线 ｜ EchoPai

#### N374

`echopai_vs_neodata_full_comparison.html` · 第 374 行起 · [返回出处表](#查证入口)

> 5 K 线与复权 ｜ ● 日线前后复权四价 + 分钟线；无周/月/季/年线 ｜ ● 历史 K 线覆盖广（A 股 1990 起），技术面指标随行情返回；无多周期切换参数 ｜ 平

#### N377

`echopai_vs_neodata_full_comparison.html` · 第 377 行起 · [返回出处表](#查证入口)

> 6 市场宽度/情绪 ｜ ● 中位涨幅、涨超 3% 家数、52 周新低、背离度、pct 分布桶、分钟回看 ｜ ● 大盘宽度统计：涨跌家数、涨跌幅分布桶、成交概览、较昨日、"情绪高过去一年 X% 交易日" ｜ 平

#### N383

`echopai_vs_neodata_full_comparison.html` · 第 383 行起 · [返回出处表](#查证入口)

> 8 涨停生态 ｜ ● 涨停池 + 晋级率 + 曾开板率 + 峰值封单 + 涨停归因 + 昨日溢价曲线 ｜ ◐ 宽度统计给涨停家数，连板异动/龙虎榜可查；无晋级率/溢价曲线加工 ｜ EchoPai

#### N386

`echopai_vs_neodata_full_comparison.html` · 第 386 行起 · [返回出处表](#查证入口)

> 9 板块概念 ｜ ● 链式等权指数、6 种排序、异动告警、成分资金流、概念新闻/观点 ｜ ● 板块行情/异动/估值/资金排行/涨跌排行/成分明细/热点原因（行业研报覆盖广） ｜ 平

#### N389

`echopai_vs_neodata_full_comparison.html` · 第 389 行起 · [返回出处表](#查证入口)

> 10 个股资金流 ｜ ● fundflow 五档拆分分时 + trades 逐笔与主动买卖比 ｜ ● 今日/历史资金流（个股/板块/指数）+ 历史累计净流入，实时/T+1 ｜ 平

#### N395

`echopai_vs_neodata_full_comparison.html` · 第 395 行起 · [返回出处表](#查证入口)

> 12 两融 ｜ ● 个股/全市场/异动榜/担保券/平均维持担保比例 ｜ ● 两融市场统计（2010 至今）+ 转融通全链条（标的/折算率/期限费率/交易汇总） ｜ NeoData

#### N398

`echopai_vs_neodata_full_comparison.html` · 第 398 行起 · [返回出处表](#查证入口)

> 13 财务与估值 ｜ ● 估值快照 14 项 + PIT 防未来函数 25 项 + 150 项指标时序 ｜ ● 三大报表 + 综合指标 + 经营指标 + 财报全文语义检索（H+1，A 股 1989 起，6 市场） ｜ 平

#### N401

`echopai_vs_neodata_full_comparison.html` · 第 401 行起 · [返回出处表](#查证入口)

> 14 股东与股本 ｜ ◐ 增减持/回购/解禁雷达；无十大流通股东明细、无股本结构 ｜ ● 市值股本 + 股东与机构持仓 + 供应链关系（供应商/客户/交易额） ｜ NeoData

#### N404

`echopai_vs_neodata_full_comparison.html` · 第 404 行起 · [返回出处表](#查证入口)

> 15 研报观点 ｜ ● 结构化观点流 + 全文归档分段读 + 研究提及榜 + AI 摘要 ｜ ◐ 公司研报（2024 至今）+ 评级/目标价/盈利预测 + 宏观/行业研报，文档召回为主 ｜ EchoPai

#### N407

`echopai_vs_neodata_full_comparison.html` · 第 407 行起 · [返回出处表](#查证入口)

> 16 新闻公告 ｜ ● 新闻流 + announcements_detail 检表模式（表序号/单位/页码/脚注） ｜ ● 财经新闻快讯 + KOL 社媒观点 + 公司事件/公告；无正文检表精度 ｜ EchoPai

#### N410

`echopai_vs_neodata_full_comparison.html` · 第 410 行起 · [返回出处表](#查证入口)

> 17 宏观 ｜ ○ 无宏观数据接口（仅 events 的 macro.\* 日历占位） ｜ ● 全球/中国 GDP/CPI/PPI/PMI/社融/M2/利率（1900/1951 起）+ 事件日历 + 宏观研报 ｜ NeoData

#### N413

`echopai_vs_neodata_full_comparison.html` · 第 413 行起 · [返回出处表](#查证入口)

> 18 技术指标/选股 ｜ ◐ technicals 盘后统计（52 周分位/连涨/套牢筹码）；scan 仅排序+概念过滤，无 NLP 条件选股 ｜ ◐ 技术面信息（MACD/布林/KDJ）随行情返回，无独立选股器、无自定义指标序列 ｜ 平

#### N425

`echopai_vs_neodata_full_comparison.html` · 第 425 行起 · [返回出处表](#查证入口)

> 22 交互/自检/计费 ｜ ● 字段契约查询、投影裁剪、字节预算、失败块标记；credit 显式计量 ｜ ● 一句话即问即答、API+文档双召回；计费对用户透明，无字段级契约查询 ｜ 平

#### N571

`echopai_vs_neodata_full_comparison.html` · 第 571 行起 · [返回出处表](#查证入口)

> 茅台现在什么价？ ｜ 1 次 quote，1464.42 / −0.54% ｜ 1 句问"茅台最新股价"，1464.43 / −0.54%（还附一条资讯）

#### N572

`echopai_vs_neodata_full_comparison.html` · 第 572 行起 · [返回出处表](#查证入口)

> 高位板脆不脆？ ｜ 1 次 limit_up_summary，读晋级率、曾开板率 107 ｜ 无法直接回答，需自己拉昨日涨停名单逐只算

#### N575

`echopai_vs_neodata_full_comparison.html` · 第 575 行起 · [返回出处表](#查证入口)

> 市场今天强不强？ ｜ 1 次 sentiment_overview，读中位涨幅/背离度/52 周新低 ｜ 1 句问"今日A股涨停"，直接出宽度统计 + 情绪分位
