# 大宗交易模块参考（blocktrade）

## 1. 页面与 URL

| 用途 | URL |
|---|---|
| 最新交易日第 1 页 | `https://quote.stockstar.com/BlockTrade/` |
| 指定日期第 N 页 | `https://quote.stockstar.com/BlockTrade/{YYYY-MM-DD}_{N}.html`（30 条/页） |
| 个股大宗交易历史 | `https://stock.quote.stockstar.com/info/blocktrade_{code}.shtml`，第 N 页 `.../blocktrade_{code}_{N}.shtml`（30 条/页） |

- 非交易日返回 200 空态页（提示“该交易日暂无大宗交易数据”），`items=[]`，服务层返回 `failed`。
- 页面无筛选、无汇总，只有日期查询、个股跳转和分页；所有筛选/排序/汇总均为本地计算。

## 2. 列表页结构

- 分页信息：`共 138 条，第 1 / 5 页`。
- 表格 `table.bt-table` 的 `tbody` 每行 11 列：交易日期、证券代码、证券简称、收盘价、成交价、折溢率、成交量(万股)、成交额(万元)、买方营业部、卖方营业部、详情。
- 折溢率：`span.bt-premium-value` 文本（如 `-1.20%`）；缺失时为 `--` → `premium: null`，归入 `unknown` 桶。
- 机构专用：营业部单元格含 `span.bt-inst` → `is_institution_buy / is_institution_sell = true`。
- 基金：代码/名称链接指向 `fund.stockstar.com` → `is_fund = true`（ETF、REITs 等，如 588000、508028）；基金行详情列通常为“—”，`detail_url = null`。

## 3. 个股页结构

- 表格 `table.globalTable` 的 `tbody` 每行 6 列：交易日期、成交价(元)、成交量(万股)、成交额(万元)、买方营业厅、卖方营业厅。
- 分页：`共<strong>92</strong>条记录` + `data-pager-count="4"`。
- **个股页不提供收盘价与折溢率**，`stock` 命令与 `stock` 视图会明确提示。

## 4. 汇总口径（blocktrade summary，全部为计算值）

| 字段 | 说明 |
|---|---|
| `total_count` | 成交笔数（应等于 `page_total`；不一致说明部分页抓取失败） |
| `total_amount` / `total_volume` | 总成交额（万元）/ 总成交量（万股），逐笔累加 |
| `avg_amount` | 笔均成交额（万元） |
| `premium` / `flat` / `discount` | 溢价（>0）/ 平价（=0）/ 折价（<0）：`{count, amount, volume}` |
| `unknown` | 折溢率缺失的成交：`{count, amount, volume}` |
| `institution` | `{buy_count, buy_amount, sell_count, sell_amount, both_count}`，按营业部字段为“机构专用”识别 |
| `top_by_amount` | 成交额 Top5（完整明细字段） |
| `top_premium` / `top_discount` | 溢价率最高 / 折价最深的各 Top3 |

折溢率公式：`折溢率 =（成交价 − 收盘价）/ 收盘价 × 100%`，负值折价、正值溢价、0 平价。

## 5. 命令与筛选

```bash
python scripts/cli.py blocktrade list --date 2026-12-24 --type discount --institution buy --sort premium_asc --limit 10 --json
python scripts/cli.py blocktrade summary --date 2026-12-24 --json
python scripts/cli.py blocktrade stock 000560 --limit 5 --json
```

- `list` 默认抓取当日全部页（上限 30 页）后筛选排序，`scope="date"`；`--page N` 只抓第 N 页，`scope="page"`，筛选只作用于该页。
- `--type`：`discount` / `premium` / `flat`（折溢率为 null 的成交不匹配任何类型）。
- `--institution`：`buy`（买方机构专用）/ `sell`（卖方机构专用）/ `any`（任一方）。
- `--sort`：`premium`（折溢率从高到低，溢价在前）、`premium_asc`（从低到高，折价最深在前）、`amount`（成交额降序）、`volume`（成交量降序）；默认保持页面顺序。
- `--keyword`：代码或名称子串（不区分大小写）。
- 输出字段：`date, scope, page, pages, total, matched, count, filters, items[], notes[]`。
- 部分页抓取失败时 `notes` 会注明；`total`（页面总数）与 `total_count`（实际累计）可能不一致。

## 6. 示例（summary 片段）

```json
{
  "status": "ok", "date": "2026-12-24", "source": "computed",
  "total_count": 138, "page_total": 138, "total_amount": 169064.99, "total_volume": 41642.27,
  "premium": {"count": 0, "amount": 0.0, "volume": 0.0},
  "flat": {"count": 38, "amount": 28909.74, "volume": 5211.63},
  "discount": {"count": 96, "amount": 130260.14, "volume": 35755.64},
  "unknown": {"count": 4, "amount": 9895.11, "volume": 675.0},
  "institution": {"buy_count": 42, "buy_amount": 40619.06, "sell_count": 11, "sell_amount": 25260.94, "both_count": 8}
}
```

## 7. 限制

- 无跨日/跨营业部统计（规划中）；营业部维度只能按日抓取后本地筛选。
- 单个交易日页数超过 30 页时只抓前 30 页。
