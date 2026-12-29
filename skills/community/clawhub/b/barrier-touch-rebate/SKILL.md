---
name: barrier-touch-rebate
display_name: "障碍期权触碰返款核算"
version: "1.0.0"
description: "Check discrete upper-barrier observations and calculate the rebate or terminal call payoff."
description_zh: "筛选闭区间内的报价，锁定首次触碰，核算返款或到期看涨收益，提示重复时间与缺收盘价。"
---
# 障碍期权触碰返款核算

适用于离散报价复核。监控窗口、上障碍、行权价、份数、返款和输出精度均为**拟议 / PENDING_POLICY_PARAM**。
仅作辅助核算，不构成最终审计结论或结算指令。请按合同核实参数、时区、币种和数据完整性。
不推断观测点之间的触碰，不折现，不计费用，不验证交易日历。

## 使用示例

使用 Python 3.10+，在仓库根目录运行。将下方 JSON 保存为 UTF-8 文件 input.json。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

```json
{
  "start": "2026-04-08T09:30:00",
  "end": "2026-04-08T15:00:00",
  "upper_barrier": "110",
  "strike": 100,
  "units": "3.00",
  "rebate": "1.25",
  "scale": 2,
  "observations": [
    {"id": "A", "time": "2026-04-08T09:29:00", "price": 112},
    {"id": "B", "time": "2026-04-08T09:30:00", "price": 109},
    {"id": "C", "time": "2026-04-08T15:00:00", "price": 102.345}
  ]
}
```

示例窗内 2 个时点，未触碰，CALL 金额为 7.04，无预警，退出 0。
内置演示触碰后回落，同价重复且缺收盘价，REBATE 金额为 617.50，严格模式退出 2。

必须二选一使用 `--demo` 或 `--input <path.json>`。可选 `--format json|md`，默认 json。
可选 `--strict-exit` 使含 CRITICAL 的报告退出 2。其他有效输入退出 0，输入或参数错误退出 1，错误写入标准错误流。
`-h` 或 `--help` 显示帮助。

## JSON 输入

单个对象，除标明可选外均必填。拒绝重复键、未知字段、控制字符及行段分隔符。
数值可用 JSON 数字或普通十进制字符串，整数和小数部分各最多 40 位，禁止指数、布尔值、非有限数及空白。负零归零。

|字段|约束|
|---|---|
|start, end|同一时区的 YYYY-MM-DDTHH:MM:SS，起点不晚于终点|
|upper_barrier, units|上障碍、份数，均大于零，允许小数|
|strike, rebate|行权价、每份返款，均非负|
|scale|可选，0 至 40 的整数，默认 2|
|observations|按时间非降序排列的数组，可为空。窗外记录也校验格式、顺序及 ID|
|每条记录的 time, price|时间格式同 start，报价非负|
|每条记录的 id|可选，非空白字符串，按原文全局唯一|

## 边界与计算

|条件|处理|
|---|---|
|time < start 或 time > end|排除，不参与重复时间判定|
|start ≤ time ≤ end|两端均计入，只有 end 时刻的报价是收盘价|
|首个 price ≥ upper_barrier|锁定 REBATE，金额为 rebate × units，不受后续回落影响|
|所有窗内价格低于障碍且有收盘价|CALL，收盘价 ≤ strike 时为零，否则为 (收盘价 − strike) × units|
|窗内同一时刻与该时刻首价相同|WARNING / DUPLICATE_TIME，忽略重复行|
|窗内同一时刻与该时刻首价不同|CRITICAL / PRICE_CONFLICT，优先暂停核算，清空触碰及收盘结果|
|无终点报价|CRITICAL / MISSING_CLOSE，已确定触碰仍列返款，否则暂停核算|

仅总金额按 scale 使用 ROUND_HALF_UP 舍入。暂停核算时不以零代替未知金额。

## JSON 输出

|字段|类型与含义|
|---|---|
|title, policy, disclaimer|字符串，标题、拟议参数标记及辅助工具声明|
|start, end|监控起止时间字符串|
|upper_barrier, strike, units, rebate|规范化十进制字符串，去掉多余小数零|
|scale, observed_count|整数，输出小数位、窗内不同时间数|
|first_touch|含 time 和 price 两个字符串的对象，未观察到触碰或报价冲突时为 null|
|close|收盘价字符串，缺失或报价冲突时为 null|
|branch|REBATE、CALL 或 BLOCKED（暂停核算）|
|payout|固定 scale 位小数的金额字符串，BLOCKED 时为 null|
|alerts|数组，每项含字符串 level、code、message，级别与代码见边界表，无提示为空数组|

## 资源索引

- `engine.py` 提供离线核算与中文报告。
- `test_engine.py` 提供标准库单元测试及命令行验证。
