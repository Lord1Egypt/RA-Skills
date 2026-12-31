---
name: accounting-oci-recycling
display_name: "现金流套保储备重分类核算"
version: "1.0.0"
description: "Reconcile cumulative cash flow hedge offsets and allocate signed reserves."
description_zh: "逐笔核对累计有效额、无效部分、期初毛储备变动及损益与资产基础分配。"
---
# 现金流套保储备重分类核算

适用于期末现金流套保储备勾稽及释放方案复核。仅作辅助核算，不构成最终审计结论或入账依据。
复核规则及待确认政策参数均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录运行，第三条命令读取下方示例保存的 input.json。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

```json
{
  "hedges": [
    {
      "id": "A",
      "hedge_change": "800",
      "hedged_change": -900,
      "opening_gross": 300,
      "earnings_fraction": 0.25,
      "basis_fraction": "0.5"
    }
  ]
}
```

示例累计有效额 800.00，无效部分 0.00，本期毛变动 500.00，转入损益 200.00，转入资产基础 400.00，期末 200.00，无预警，退出 0。

`--demo` 与 `--input <path.json>` 必选其一。演示含正常、无效和超额分配三笔。
`--format json|md` 默认 md。正常及仅预警退出 0。存在 CRITICAL 时加 `--strict-exit` 退出 2，否则退出 0。
参数错误、文件不可读或输入无效均退出 1，错误写入标准错误。帮助用 `-h` 或 `--help`。

## 输入约定

UTF-8 JSON 可带 BOM。顶层仅含 hedges 数组，1 至 1000 项。对象禁止重复键。每项仅含下列六个必填字段。

|字段|含义|
|---|---|
|id|区分大小写的唯一字符串，1 至 64 个 ASCII 字母、数字、下划线或连字符|
|hedge_change|套保工具累计有符号变动 H|
|hedged_change|被套保项目累计有符号变动 I|
|opening_gross|期初毛储备 O，沿用同一符号与累计口径|
|earnings_fraction|转入损益比例 p|
|basis_fraction|转入资产基础比例 q|

后五项接受 JSON 数或十进制字符串。仅允许可选负号、1 至 30 位 ASCII 数字及可选小数点后 1 至 18 位数字。
拒绝布尔值、指数、非有限数、空白和控制字符。正数表示利得，负数表示损失。同一笔使用同一货币单位。

## 规则与边界

|条件|处理|
|---|---|
|H 与 I 异号且 abs(H) 小于或等于 abs(I)|累计有效额 E = H|
|异号且 abs(H) 大于 abs(I)|E 取 I 的绝对值并沿用 H 的符号|
|同号或任一为零|E = 0|
|H − E 非零|WARNING / INEFFECTIVE，继续分配|
|任一比例小于 0 或大于 1|输入无效，整批拒绝|
|p + q 小于 1|分配 E × p、E × q，余量留存|
|p + q 等于 1|全额释放，期末为零|
|p + q 大于 1|CRITICAL / OVER_RELEASE，该笔三项分配结果均为 null，其他记录继续|

本期毛变动 = E − O。期末 = O + 本期毛变动 − 转入损益 − 转入资产基础。
两项比例均基于释放前累计有效额，假设该金额全部可分配，未另扣历史释放。
转出额沿用储备符号，不能直接解释为资产成本借贷方向。工具不判断套保资格、释放时点、税务或历史分录。

## 输出约定

JSON 顶层含 policy（拟议 / PENDING_POLICY_PARAM）、disclaimer（辅助核算声明）、results（按输入顺序）和 alerts（无提示时为空数组）。
每条 results 返回上述六个输入字段及以下字段。

|字段|含义|
|---|---|
|effective / ineffective|E / H − E|
|gross_movement|本期毛变动|
|to_earnings / to_basis|转入损益 / 转入资产基础|
|closing|期末余额|

金额以两位小数字符串输出，拒绝分配时的 null 除外。比例为去除多余小数零的普通十进制字符串。
负零归零。全精度计算与判断，仅在金额输出时逐项 ROUND_HALF_UP，展示值相加可能有分位尾差。
alerts 每项包含 id、level、code、message。中文 Markdown 列示预警、储备变动和分配，null 显示为“拒绝分配”。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库 CLI。
- `test_engine.py` 验证核算边界、输入校验和命令行行为。
