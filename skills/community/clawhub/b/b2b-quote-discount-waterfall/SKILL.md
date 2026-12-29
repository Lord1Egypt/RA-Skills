---
name: b2b-quote-discount-waterfall
display_name: "B2B 报价单阶梯折扣审批瀑布、返利堆叠防穿底与毛利泄漏（Margin Leakage）审计器"
version: "1.0.0"
description: "Trace pocket price, check discount stacking and margin floors, and route line and quote approvals offline."
description_zh: "离线拆解报价、核对返利叠加与毛利底线、识别行级和整单缺签并量化目标价差。"
---
# B2B 报价复核

适用于报价提交、改价复审、返利叠加测算。本工具仅辅助报价复核，不构成最终审计结论或实际审批。
所有折扣、目标、底线和审批规则（含自定义值）均为 **拟议 / PENDING_POLICY_PARAM**，须由业务方确认。

## 使用示例

在技能目录下用 Python 3.10+ 运行。以下 JSON 可保存为 `quote.json`。

```json
{
  "policy": {
    "cap_pct": "30", "gross_floor_pct": "20", "pocket_floor_pct": "15",
    "tier_limits_pct": [5, 10, 20, 30]
  },
  "approvals": ["Director"],
  "lines": [{
    "id": "A", "qty": 10, "list_unit": 100, "cost_unit": 60, "target_unit": 85,
    "mode": "compound", "volume_pct": 10, "contract_pct": 5, "promo_pct": 0,
    "rebate_pct": 2, "payment_pct": 1, "free_goods": 10, "freight": 5,
    "approvals": ["Director"]
  }]
}
```

```bash
python -X utf8 engine.py --input quote.json --format json --strict-exit
python -X utf8 engine.py --input quote.json --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例开票 855.00，净袋价 814.35，综合折扣 18.565000%，需 Director，泄漏 35.65，仅 WARNING，退出 0。
内置演示含正常行与穿底缺签行，严格模式退出 2。
`--demo` 与 `--input` 必选其一。`--format` 仅支持 json（默认）或 md。
输入或参数无效时向标准错误输出提示并退出 1。有效报告默认退出 0，开启 `--strict-exit` 后有 CRITICAL 退出 2。

## 输入约定

UTF-8 JSON 对象，允许 BOM。拒绝重复键、未知字段、空值、布尔数值、指数及非有限数。
数字可用十进制数或数字字符串，非负，整数部分最多 12 位，负零归零。金额均为美元，最多两位小数。
百分数 0 至 100（5 表示 5%），最多六位小数。

- 顶层必填 `lines` 非空数组。可选 `approvals` 为整单签批，`policy` 为部分或全部覆盖示例中的四个默认值。
- 每行必填 `id`（区分大小写且唯一，英文字母开头，限 ASCII 字母、数字和连字符，共 1 至 32 位），
  `qty`（正整数，可带至多两位零小数），`list_unit`（正目录单价），`cost_unit`（单位销售成本），`target_unit`（单位目标净价）。
- 可选 `mode` 为 compound（默认）或 additive。可选百分数 `volume_pct contract_pct promo_pct rebate_pct payment_pct`
  和行总额 `free_goods freight` 均默认 0。数量对应的量折率由报价方提供。
- 行与整单各自的 `approvals` 均默认为空数组，仅允许不重复的 Rep、Manager、Director、VP、CFO。任一同级或更高签批即可，两个范围互不代签。
- `tier_limits_pct` 为四个严格递增且小于 100 的百分数，依次对应前四级的含等号上限，其上为 CFO。

## 计算及边界（拟议 / PENDING_POLICY_PARAM）

按行计算，Decimal 逐项 ROUND_HALF_UP 到分。目录总价为数量乘目录单价。
量折、合同、促销依次扣除，compound 用每步余额，additive 均用目录总价。两种开票价都展示，仅所选方式参与审计。
返利与付款折扣各按正开票价计算，开票非正时两项为零。净袋价为开票价减返利、付款折扣、赠品成本及承担运费。
两种毛利均为对应收入减数量乘单位成本。毛利率为毛利除对应收入，综合折扣为目录总价与净袋价之差除目录总价。
整单逐项加总后重新算比率。审批取综合折扣所在职级，价格红线升至 CFO，整单至少取最高行职级。
用交叉乘积判断阈值，显示舍入不影响判定。已有签批不能解除价格红线。

|条件|结果|
|---|---|
|综合折扣 > cap_pct，等于时放行|CRITICAL CAP_EXCEEDED|
|开票或袋内毛利率 < gross_floor_pct 或 pocket_floor_pct 对应底线，等于时放行|CRITICAL GROSS_FLOOR 或 POCKET_FLOOR|
|开票或袋内收入 ≤ 0|对应比率为 null，CRITICAL GROSS_NONPOSITIVE 或 POCKET_NONPOSITIVE|
|行内相加模式前三率之和或任意模式后两率之和 ≥ 100%|行级 CRITICAL STACK_CONFLICT|
|缺签或职级不足|CRITICAL MISSING_APPROVAL|
|目标净价高于净袋价|WARNING LEAKAGE，逐行正差求和，超目标行不抵扣|

## JSON 输出

- 顶层 `title disclaimer policy status lines quote`。policy 含生效的四个输入参数及 `tag`。status 取全局最高 CRITICAL、WARNING 或 OK。
- lines 每项与 quote 共有 `amounts blended_pct gross_pct pocket_pct required approvals alerts`，
  分别为金额表、综合折扣率、开票毛利率、袋内毛利率、所需职级、已签数组及当前范围告警数组（每项 `level code message`）。
- 行另有 `id qty mode rates`，rates 包含输入中的五个折扣率。所有数值输出为定点字符串，金额两位，计算比率六位，不可计算时为 null。
- amounts 中 `list_amount volume contract promo invoice` 为目录总价、三项扣减和开票价；
  `rebate payment free_goods freight pocket` 为四项票外扣减及净袋价；
  `cost gross_profit pocket_profit target leakage` 为销售成本、开票毛利、袋内毛利、目标总额及泄漏；
  `compound_invoice additive_invoice` 为两种方式的开票总额。

仅处理单一币种、统一税口径的报价快照，不核验签名真实性、合同有效期、实际回款或赠品估值。输入请先脱敏。

## 资源索引

- `engine.py` 离线 CLI 与内置演示
- `test_engine.py` 边界、输入及命令行回归测试
- `SKILL.md` 接口说明和可运行示例
