---
name: stockstar-comment
display_name: 证券之星千股千评
display_name_en: StockStar Stock Commentary & Valuation
description: >
  查询证券之星“千股千评”个股估值评分数据（quote.stockstar.com/Comment/），覆盖沪深 A 股与港股：
  好投资评级（公司质量）、好价格评级（估值吸引力）、千股千评评语、六维评分（护城河、成长性、
  盈利能力、财务健康、安全边际、股息率）以及 AI 估值分析全文；支持按代码或名称查询、浏览点评列表。
  触发词：千股千评、个股点评、股票点评、好投资评级、好价格评级、护城河、六维评分、估值分析、
  AI 分析、估值合理、估值偏高、估值偏低、千股千评列表
description_zh: 查询证券之星千股千评：好投资评级、好价格评级、评语、六维评分与 AI 估值分析，支持 A 股与港股。
description_en: Query StockStar stock commentary and valuation ratings for A-shares and Hong Kong stocks, including good-investment and good-price star ratings, six-dimension scores, and AI valuation analysis.
version: 1.0.0
author: 证券之星 StockStar
---

# 证券之星-千股千评 Skill

```bash
PYTHON=python3.12
COMMENT=scripts/cli.py
```

通过自然语言查询证券之星千股千评数据：个股双评级、评语、六维评分、AI 估值分析，以及千股千评列表。数据来源 `https://quote.stockstar.com/Comment/`，覆盖沪深 A 股（6 位代码）与港股（5 位代码）。

## 信息分层（决定用哪个命令）

| 用户想知道 | 用哪个命令 |
|---|---|
| 某只股票好投资评级/好价格评级几星、评语是什么 | `query <代码或名称>` |
| 某只股票的护城河、成长性、盈利能力等六维评分 | `query <代码或名称>` |
| 某只股票的估值分析长文（估值区间、一致预期、研报观点等） | `eval <代码或名称>` |
| 千股千评列表有哪些股票、最新点评 | `list [--page N]` |
| 不知道代码，按名称/拼音查找 | `search <关键词>` |

路由规则：
- 出现“千股千评/点评/评级/几星/好投资/好价格/护城河/六维” → `query`
- 出现“估值分析/AI 分析/内在价值/一致预期” → `eval`
- 出现“列表/有哪些/排名/浏览” → `list`
- 出现“资金面/龙虎榜/大宗交易/融资融券” → 本 Skill 不含，提示使用配套技能 `stockstar-capital-chips`

## 适用场景

- **双评级查询**：“贵州茅台千股千评怎么样”“古茗好投资评级几星”
- **六维评分**：“600519 的护城河、成长性、盈利能力各打几分”
- **AI 估值分析**：“看看贵州茅台的估值分析”“茅台的内在价值区间是多少”
- **列表浏览**：“千股千评里有哪些股票”“看看千股千评第 2 页”

## 核心约束

1. **数据真实性** — 禁止编造评级、评分或分析内容，必须来自证券之星页面真实返回；页面没有的内容（如评级更新时间）不得编造。
2. **覆盖范围** — 沪深 A 股（6 位代码）+ 港股（5 位代码，如 01364 古茗、00700 腾讯控股）；名称查询走 `search`（按名称开头匹配，不支持中间子串），多匹配时返回 `ambiguous` 候选，引导用代码确认。
3. **评级含义** — 好投资评级反映公司质量（护城河/盈利/成长），好价格评级反映估值吸引力；星级为 0.5 星粒度（0–5 星）。转述时不要把两个评级混为一谈，也不要自行给出买卖结论。
4. **AI 分析边界** — `eval` 内容由证券之星 AI 模型自动生成，必须标注“AI 生成、可能存在不准确或滞后信息、不构成投资建议”，不得把其中的预测/估值区间当作事实陈述。
5. **数据时效** — 页面未标注评级更新时间，以当前页面展示为准；不要声称“实时”或“今日更新”。
6. **输出方式** — 所有命令加 `--json` 获取 JSON，AI 负责组织语言，不直接输出 JSON 原文。
7. **列表范围** — `list` 每页固定 30 条（全量约 270 余页、8192 条），支持 `--market all|a|hk` 在当页内筛选、`--limit` 限制条数；跨页筛选不在本版本范围。

## 命令速查

```bash
$PYTHON $COMMENT query <代码或名称> --json          # 个股千股千评（双评级 + 评语 + 六维评分）
$PYTHON $COMMENT eval  <代码或名称> --json          # AI 估值分析（按小节结构化）
$PYTHON $COMMENT list  [--page N] [--market all|a|hk] [--limit N] --json   # 千股千评列表
$PYTHON $COMMENT search <关键词> [--limit 10] --json  # 按名称/拼音/代码搜索
```

## 工作流

### 流程 1：查询个股千股千评（query）

1. 调用 `$PYTHON $COMMENT query <代码或名称> --json`。
2. 解析返回，向用户展示：
   - 名称、代码、市场（A股/港股）；
   - 好投资评级：星级 + 分数（如 ★★★★★（5.0））；
   - 好价格评级：星级 + 分数（如 ★★½☆☆（2.5））；
   - 评语原文；
   - 六维评分：护城河、成长性、盈利能力、财务健康、安全边际、股息率（0–5，1 位小数）。
3. 用户追问“为什么/估值分析”时再调用 `eval`，不要把 `query` 的评语扩写成分析。

**输出示例：**

```text
📊 贵州茅台（600519）千股千评
好投资评级：★★★★★（5.0）
好价格评级：★★☆☆☆（2.0）
评语：证券之星估值分析提示贵州茅台行业内竞争力的护城河优秀，盈利能力优秀，营收成长性良好，综合基本面各维度看，估值合理。
六维评分：护城河 4.9｜成长性 3.2｜盈利能力 4.8｜财务健康 4.2｜安全边际 1.5｜股息率 3.9
```

### 流程 2：AI 估值分析（eval）

1. 调用 `$PYTHON $COMMENT eval <代码或名称> --json`。
2. 返回 `sections[]`（每节含 `heading`、`level`、`paragraphs[]`、`bullets[]`）与 `disclaimer`、`snapshot`（双评级 + 评语速览）。
3. 先给 3–5 条要点，再按用户兴趣展开某小节；结尾必须保留风险提示（AI 生成、不构成投资建议）。

### 流程 3：浏览列表（list）

1. 调用 `$PYTHON $COMMENT list --page 1 --json`；返回 `page, pages, total, count, items[]`。
2. 每条含 `code, name, market, comment, good_investment_rating{score, stars}, good_price_rating{score, stars}, detail_url, eval_url`。
3. 用户只想看港股/ A 股时加 `--market hk|a`（只筛选当前页）；条数太多时用 `--limit` 控制展示。

### 流程 4：搜索股票（search）

`$PYTHON $COMMENT search <关键词> --json` 返回 `candidates[{code, name, pinyin, market, market_label}]`。名称按开头匹配（如“贵州茅台”“GZMT”可搜到，“茅台”搜不到），搜不到时改用完整名称、拼音首字母或代码。

## 输出要点（字段速查）

| 命令 | 关键字段 |
|---|---|
| `query` | `code, name, market(a/hk), market_label, good_investment_rating{score, stars}, good_price_rating{score, stars}, comment, dimensions{护城河, 成长性, 盈利能力, 财务健康, 安全边际, 股息率}, links{估值指针, 公司速览, AI分析}, note` |
| `eval` | `code, name, title, snapshot{good_investment_rating, good_price_rating, comment}, sections[{heading, level, paragraphs[], bullets[]}], disclaimer, note` |
| `list` | `page, pages, total, market, count, items[{code, name, market, comment, good_investment_rating, good_price_rating, detail_url, eval_url}], note` |
| `search` | `query, count, candidates[{code, name, pinyin, market, market_label}]` |

- 星级文本：`★` 满星、`½` 半星、`☆` 空星（如 2.5 → `★★½☆☆`）。
- 状态值：`ok` / `failed`（附 `error`）/ `ambiguous`（附 `message`、`candidates`）。

## 口径与免责

- 数据来源：证券之星千股千评（`quote.stockstar.com/Comment/`）及其个股页、AI 估值分析页；仅做信息整理，不构成任何投资建议。
- 好投资评级、好价格评级、评语、六维评分均为证券之星估值分析系统的展示结果；页面未标注更新时间。
- `eval` 为 AI 生成内容，引用时必须注明“AI 生成”并附风险提示。

## 异常处理

| 异常 | 处理方式 |
|---|---|
| 股票代码不存在 | 返回 `failed`，提示检查代码（A 股 6 位、港股 5 位）或改用 `search` |
| 名称匹配多只 | 返回 `ambiguous` + `candidates`，请用户用代码确认 |
| 名称搜不到 | 提示名称按开头匹配，改用完整名称、拼音首字母或代码 |
| 该股暂无 AI 估值分析 | 返回 `failed`，说明页面未提供该内容，不得用评语代写分析 |
| 页码超出范围 | 返回 `failed`，提示页码超出范围 |
| 用户问资金面/龙虎榜/两融/大宗交易 | 说明本 Skill 不含，提示使用配套技能 `stockstar-capital-chips` |
| 网络/接口异常 | 返回 `failed`，提示稍后重试 |

## 数据来源与使用边界

- 数据来源：证券之星（stockstar.com）千股千评公开页面。
- 本技能输出为公开页面信息的整理结果，仅供查阅；评级、评语、AI 分析均不代表本技能观点。
- 引用数据时标注来源“证券之星千股千评”与页面展示日期口径（该产品未标注更新时间）。
