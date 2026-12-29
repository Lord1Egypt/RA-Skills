---
name: bid-price-trim95-calc
display_name: "国央企招投标异税率转不含税、去极值×95%算分与异常低价50%预警测算器"
version: "1.0.0"
description: "国央企招投标报价精确测算引擎：异税率自动折算不含税、国家调税锁定不含税价重算含税、多轮谈判总价分项等比反算、N>10/N>5/N≤5 去极值×95%精确6位小数评标基准与线性插值算分、以及异常低价50%三法预警。纯 Decimal (ROUND_HALF_UP)，零浮点误差。"
description_zh: "国央企招投标报价精确测算引擎：异税率自动折算不含税、国家调税锁定不含税价重算含税、多轮谈判总价分项等比反算、N>10/N>5/N≤5 去极值×95%精确6位小数评标基准与线性插值算分、以及异常低价50%三法预警。纯 Decimal (ROUND_HALF_UP)，零浮点误差。"
---
# 国央企招投标异税率转不含税、去极值×95%算分与异常低价50%预警测算器

> 来源蓝图：`BP-36321-01` / `BP-36321-04`（对应原子需求 `D36321-C1-26/27`、`D36321-C2-02/27`）

## 核心能力（全程 `decimal.Decimal` + `ROUND_HALF_UP`）

1. **异税率自动折算不含税**：支持 `13% / 9% / 6% / 3% / 1% / 0%` 混合报价同口径评审（`不含税 = 含税 / (1 + 税率)`）。
2. **国家增值税税率调整锁价重算**：保持合同不含税金额绝对不变，按新开票税率自动重算含税结算金额、新税额与差额。
3. **多轮最终总价分项等比反算**：按最终成交总价缩放各分项金额并自动将分位尾差归集到最大项，确保合计数与最终总价精确一致到分（`0.01`）。
4. **去极值 × 95% 精确 6 位小数评标算分**：
   - `N > 10`：去掉 2 个最高、2 个最低
   - `5 < N ≤ 10`：去掉 1 个最高、1 个最低
   - `N ≤ 5`：全部保留
   - 评标基准价 = `去极值算术均值 × 0.95`（精确至小数点后 **6 位**）
   - 默认评分规则：基础分 35 分，每高 1% 扣 0.5 分（最低 30），每低 1% 加 0.5 分（满分 40），直接线性插入法保留 2 位小数；支持通过 `scoring_rule` 全参数覆盖。
5. **异常低价 50% 三法安全线预警**：
   - 方法一（默认）：去极值算术均值 × 50%
   - 方法二：最高限价 × 50%
   - 方法三：次低价对比（50% 硬线 + 可配 80% 谈判质询提醒线）
   - 触发即输出 `COST_PROOF_REQUIRED` 及成本构成举证清单。

## 快速使用（CLI）

```bash
# 运行内置完整示例（含异税率 + 异常低价 + 调税 + 分项反算）
python -X utf8 engine.py --demo --format md

# 指定报价 JSON 并输出结构化 JSON
python -X utf8 engine.py --input sample_quotes.json --format json
```

## 输入 JSON 字段说明

| 字段 | 必填 | 说明 |
|---|---:|---|
| `quotes` | 是 | 数组，每项含 `bidder`, `tax_inclusive`, `tax_rate`, 可选 `valid` |
| `control_price` | 否 | 最高限价（配合 `control_price_is_ex_tax`, `control_tax_rate`） |
| `scoring_rule` | 否 | 可覆盖 `factor`, `base_score`, `up_deduct_per_pct`, `down_bonus_per_pct`, `min_score`, `max_score`, `benchmark_decimals`, `score_decimals`, `abnormal_low_ratio` |
| `vat_change` | 否 | `{ original_inclusive, old_tax_rate, new_tax_rate, locked_ex_tax? }` |
| `subitem_scaling` | 否 | `{ final_total, subitems: [{ name, qty, amount|unit_price }] }` |

## 免责声明

评分参数与异常低价判定口径须以具体招标/谈判文件最新条款及评标委员会认定为准；本工具用于投标前测算与复核，不构成法律或报价决策担保。
