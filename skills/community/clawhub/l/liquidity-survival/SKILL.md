---
name: liquidity-survival
display_name: "流动资产折扣变现生存期"
version: "1.0.0"
description: "Simulate daily sales by descending net price and identify the first cash shortfall."
description_zh: "按日消耗净价档位和库存，测算首个资金未覆盖日及缺口。"
---
# 流动资产折扣变现生存期

适用于付款排期、折价变现压力测试和库存复核。仅作情景测算辅助工具，不构成最终审计结论或变现承诺。
交易步长及未确认的场景参数均标记为 **拟议 / PENDING_POLICY_PARAM**。

## 使用示例

从仓库根目录运行。将下方 JSON 保存为 UTF-8 文件 `scenario.json`。

```json
{
  "opening_cash": "20",
  "assets": [{"asset_id": "A", "units": "5"}],
  "days": [
    {"date": "2026-04-01", "outflow": 50, "levels": [
      {"asset_id": "A", "net_price": 10, "depth": 4}
    ]},
    {"date": "2026-04-02", "outflow": 20, "levels": [
      {"asset_id": "A", "net_price": 8, "depth": 3}
    ]}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input scenario.json --format json
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例首日卖 3 份，次日卖完剩余 2 份，`covered_days` 为 `"1"`，
`first_uncovered_date` 为 `"2026-04-02"`，`shortfall` 为 `"4.00"`。
内置演示首个缺口为 2026-04-03 的 90.00 元。

`--demo` 和 `--input <path.json>` 必选其一。可选 `--format json|md`，默认 md。
成功返回 0，启用 `--strict-exit` 时 CRITICAL 返回 2。输入或参数错误返回 1，错误写入标准错误。
`-h` 或 `--help` 显示帮助。

## 输入 JSON

所有字段必填。拒绝重复键、多余字段及非法类型。数值接受 JSON 数字或普通十进制字符串，
非负且小于 10 的 24 次方，最多六位小数，负零归零。拒绝布尔、指数、非有限值、空白及控制符。

|位置|字段及含义|
|---|---|
|根对象|opening_cash 期初现金（元），assets 资产数组（可空），days 非空日程数组|
|assets 每项|asset_id 唯一字符串，units 期初份额|
|days 每项|date 严格递增的有效 YYYY-MM-DD 字符串，outflow 应付元数，levels 当日独立价档数组（可空）|
|levels 每项|asset_id 已登记资产，net_price 每份正净价（元），depth 该档可售份额（非累计）|

编号限 1 至 64 个 ASCII 字母、数字、下划线、连字符或 U+4E00 至 U+9FFF 汉字，区分大小写。
同日同资产同净价拒绝重复。先校验全部日程，允许日期跳跃，仅统计列示日。

## 规则与边界

|条件|处理|
|---|---|
|现金大于或等于应付|不出售，支付后余额结转|
|现金小于应付|跨资产按净价降序，同价按编号 Unicode 升序，每档只处理一次|
|需要出售|缺额除以净价，向上取至 0.000001 份，与深度、剩余份额取最小值|
|深度或库存为零|跳过，未用深度当日失效，未售份额结转|
|回款后仍不足且已无可售档|CRITICAL，期末现金记零，记录未付差额并停止|
|全部列示日付清|OK，缺口为零|

假定当日即时到账，净价已扣除费用，不提前卖出，不预测未列日期或未来行情。
判定使用未舍入值。金额汇总按 ROUND_HALF_UP 独立保留两位，分项展示可能有尾差。

## 输出 JSON

|位置|字段及类型|
|---|---|
|根对象|skill_id、title、policy、disclaimer、status 均为字符串|
|根对象|opening_cash 期初金额，covered_days 已付清日数的整数字符串，first_uncovered_date 首次缺口日期字符串或 null|
|根对象|shortfall 缺口金额，shortfall_exact 精确缺口，daily 截至停止日的数组，remaining_units 编号到精确剩余份额的对象|
|daily 每项|date 日期字符串，opening_cash、outflow、proceeds、closing_cash、shortfall 依次为期初、应付、变现、期末、缺口金额，fills 成交数组|
|fills 每项|asset_id 编号字符串，net_price、units、proceeds 依次为精确净价、成交份额、回款|

金额为两位小数字符串，精确值为去除小数尾零的普通十进制字符串。微小缺口以 shortfall_exact 和 status 为准。

## 资源索引

- `engine.py` 提供离线 CLI 和演示数据。
- `test_engine.py` 提供标准库单元测试和 CLI 验证。
