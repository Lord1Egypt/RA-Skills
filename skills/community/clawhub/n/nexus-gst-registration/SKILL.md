---
name: nexus-gst-registration
display_name: "跨境数字服务纳税登记门槛监测"
version: "1.0.0"
description: "Screen offline VAT, GST and sales tax thresholds by destination and dated period."
description_zh: "按目的地和统计期筛查数字服务销售额与交易笔数，标出首次触发和证据缺口。"
---
# 跨境数字服务纳税登记门槛监测

适用于数字服务销售台账月结、规则换期和登记前复核。全部规则与门槛均为
**拟议 / PENDING_POLICY_PARAM**。仅作离线辅助筛查，非最终审计或纳税登记结论，须由专业人员复核。

## 使用示例

在仓库根目录运行。将下方 JSON 保存为 UTF-8 的 `input.json`，可带 BOM。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
`-h` 或 `--help` 显示帮助。演示的两条命令依次返回 2、0。

|结果|默认退出码|`--strict-exit` 退出码|输出|
|---|---:|---:|---|
|OK 或 WARNING|0|0|标准输出写入报告|
|CRITICAL（组合门槛触发）|0|2|标准输出写入报告|
|期内币种冲突（两个代码均合法但不同）|1|2|仅标准错误输出冲突信息|
|其他输入、文件读取或命令行参数错误|1|1|仅标准错误输出错误信息|

```json
{
  "rules": [
    {
      "jurisdiction": "A", "tax": "GST", "currency": "XXX",
      "start": "2026-01-01", "end": "2026-12-31",
      "customers": "B2C", "include_collected": false,
      "combine": "ALL", "evidence_complete": true,
      "turnover": {"limit": "500.00", "inclusive": true},
      "transactions": {"limit": 1, "inclusive": false}
    }
  ],
  "sales": [
    {"id": "S1", "date": "2026-04-01", "jurisdiction": "A", "currency": "XXX",
     "amount": "499.995", "customer": "B2C", "marketplace": "DIRECT"},
    {"id": "S2", "date": "2026-04-02", "jurisdiction": "A", "currency": "XXX",
     "amount": "30", "customer": "B2C", "marketplace": "NOT_COLLECTED"}
  ]
}
```

示例累计 530.00、2 笔。S1 首次满足金额条件，S2 首次满足笔数及组合条件。
余量分别为 0.00 和 0，总体 CRITICAL，严格模式返回 2。

## JSON 输入

所有层级字段均如示例，必填，拒绝重复键和额外字段。键名及字符串值禁止 C0、DEL 和 C1
控制字符（U+0000–U+001F、U+007F–U+009F），包括 JSON 转义后的字符。
rules、sales 为数组，不能同时为空。
日期为本地日历日 YYYY-MM-DD。辖区和交易 ID 区分大小写，须匹配
`[A-Za-z0-9][A-Za-z0-9_-]{0,63}`。币种为三位大写英文字母，示例使用模拟单位。

|rules 字段|含义|
|---|---|
|jurisdiction / tax / currency|目的地代码，税种 VAT、GST 或 SALES_TAX，统计币种|
|start / end|独立统计期，含首尾，可同日。同辖区按时间升序且不得重叠，换期清零|
|customers|B2B、B2C 或 BOTH|
|include_collected|布尔值，是否纳入平台已代征订单|
|combine|ANY 任一项满足，ALL 全部启用项满足|
|evidence_complete|布尔值，调用方是否确认期间资料齐备，未核实应填 false|
|turnover / transactions|销售额 / 笔数测试。null 表示关闭，至少启用一项。对象含正数 limit 和布尔值 inclusive，笔数须为整数|

每条 sales 代表一笔交易。id 全局唯一，date 全局非降序，同日按输入顺序。
按 jurisdiction 和 date 匹配统计期，分类前核对 currency。即使交易会因客户或平台
被排除，或分类信息为 UNKNOWN，仍须与匹配期币种一致。无匹配期时只检查币种格式。

仅修改示例的 `sales[0].currency`，使用上方带 `--strict-exit` 的输入命令复核。
`YYY` 返回 2 并提示“交易与统计期币种冲突”，`yy` 返回 1 并提示“标识或币种格式无效”。
两种情况均停止计算，标准输出为空，即使此前交易已触发门槛也不输出部分报告。

customer 为 B2B、B2C 或 UNKNOWN。marketplace 为 DIRECT（直销）、
COLLECTED（已代征）、NOT_COLLECTED（平台未代征）或 UNKNOWN。
amount 为非负本币金额，零额交易计一笔。amount、limit 接受十进制数字或字符串，
可带负零，整数部分最多 24 位，小数最多 8 位，数字和字符串均拒绝指数表示，拒绝布尔值及非有限数。
金额逐笔、金额门槛各按 ROUND_HALF_UP 保留两位，正值舍入为零时报错。

## 判定与边界

按下列顺序取首个匹配分类。仅 INCLUDED 同时累计金额与笔数。

|条件|status|
|---|---|
|辖区或日期无匹配期|NO_RULE，标记辖区证据不全|
|任一分类信息未知|UNKNOWN，该期证据不全|
|客户不符|EXCLUDED_CUSTOMER|
|已代征且开关关闭|EXCLUDED_PLATFORM|
|其他|INCLUDED|

|累计值与 limit|inclusive 为 true|inclusive 为 false|
|---|---|---|
|小于|未触发|未触发|
|等于|触发|未触发|
|大于|触发|触发|

余量 headroom 为门槛减累计值，最低为零。严格大于时余量为零仍可能未触发。
组合触发为 CRITICAL，优先于证据不全的 WARNING，其余为 OK。
证据不全时，首次触发仅指已计入样本，实际可能更早，未触发也不能排除登记义务。

## JSON 输出

- 根对象含 title、policy、disclaimer、level（总体最高等级）、
  incomplete_jurisdictions（去重排序的证据不全辖区）、periods 和 sales，后两者保持各自输入顺序。
- periods 每项保留规则字段。evidence_complete 为结合 UNKNOWN 后的状态。
  新增 total、count、first_crossing（组合首次触发）、level（本期等级）。
  turnover、transactions 关闭时仍为 null，启用时保留 limit、inclusive，
  并增加 met（布尔值）、headroom、first_crossing（单项首次触发）。
- 所有 first_crossing 为含 date、id 的对象，未触发为 null。
  sales 每项保留交易字段并增加 status。所有金额输出为两位小数字符串，笔数为整数字符串。

## 限制与资源索引

不联网核实政策，不推算缺失交易，不换汇，不处理退货、滚动窗口或跨期结转。
同一辖区同期只接受一套规则。调用方须预先核实统计口径、期间、币种及证据。

- `engine.py` 提供命令行、内置脱敏演示与报告。
- `test_engine.py` 提供标准库 unittest 回归测试。CLI 测试在进程内运行，使用内存输入，不创建临时文件。
