---
name: reinsurance-sliding-scale
display_name: "再保浮动手续费追补核算"
version: "1.0.0"
description: "Calculate sliding scale commission and identify the payer of a reinsurance adjustment."
description_zh: "根据分出保费、已发生赔款、预付手续费及费率节点核算追补或退回金额，可核对申报终值。"
---
# 再保浮动手续费追补核算

适用于单笔再保结算复核。节点、费率上限和未确认限值均为**拟议 / PENDING_POLICY_PARAM**，请按合同复核。
仅作辅助核算，不构成最终审计意见或付款指令。假定预付方向为再保接受人付给分出人，不处理币种转换、税费或其他合同调整。

## 使用示例

从仓库根目录执行。来源必须二选一，默认输出中文 Markdown，`--format` 可选 `json` 或 `md`。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

第三条命令的 input.json 示例（UTF-8，可带 BOM）。

```json
{
  "ceded_premium": "800000.00",
  "incurred_losses": 520000,
  "provisional_commission": "200000",
  "knots": [
    {"loss_ratio": "0.5", "commission_rate": "0.34"},
    {"loss_ratio": "0.8", "commission_rate": "0.22"}
  ],
  "stated_final_commission": "224000"
}
```

赔付率 0.65，插值费率 0.28，终值 224000.00 元，再保接受人补付 24000.00 元，退出 0。
演示把申报值改为 225000.00 元，触发 CRITICAL。有效输入默认退出 0，加 `--strict-exit` 时有 CRITICAL 退出 2，否则退出 0。参数或输入无效时错误写入标准错误，退出 1。

## 输入约束

仅接受单个对象，除申报值外全部必填。拒绝重复键、额外字段和空值。
数值为非负普通十进制 JSON 数字或数字字符串，整数部分 1 至 24 位，金额最多 2 位小数，比例最多 12 位小数。
负零归零。禁止布尔值、指数、非有限值、空白、控制符和百分号。比例 1 表示 100%。

|字段|含义与边界|
|---|---|
|ceded_premium|分出保费（元），严格大于 0|
|incurred_losses|已发生赔款（元），可超过保费|
|provisional_commission|实际预付手续费（元）|
|knots|至少两个对象，按赔付率严格递增，不自动排序|
|knots[].loss_ratio|节点唯一标识，赔付率可大于 1，数值相同视为重复|
|knots[].commission_rate|手续费率在 [0,1]，随赔付率上升可持平或下降|
|stated_final_commission|可选申报最终手续费（元），仅供比对|

## 规则与输出

赔付率 x = 已发生赔款 / 分出保费。相邻节点为 (a,u)、(b,v)。

|条件|method|最终费率|
|---|---|---|
|低于首节点|below|首节点费率|
|等于任一节点|exact|对应费率|
|a < x < b|linear|u + (v − u) × (x − a) / (b − a)|
|高于尾节点|above|尾节点费率|

保费乘最终费率，按 ROUND_HALF_UP 舍入到分，再减预付手续费。展示比例不参与结算。
JSON 输出为一个对象，金额均为两位小数字符串，比例为最多 12 位小数的字符串，按 ROUND_HALF_UP 展示并去掉无效尾零。

|字段|含义|
|---|---|
|policy, disclaimer|拟议参数标记、辅助核算声明，均为字符串|
|ceded_premium, incurred_losses, provisional_commission|输入金额|
|loss_ratio, method, final_rate|赔付率、上表方法字符串、最终费率|
|final_commission, stated_final_commission|核算终值、申报值（缺省为 null）|
|adjustment, amount|带符号差额、差额绝对值|
|payer|差额正为 reinsurer（再保接受人补付），负为 cedent（分出人退回），零为 none|
|alerts|无冲突时为空数组。申报与核算终值不等时含一个对象，level 为 CRITICAL，code 为 COMMISSION_CONFLICT，message 为中文提示字符串|

## 资源索引

- `engine.py` 提供离线 CLI、内置演示和中文报告。
- `test_engine.py` 覆盖边界、输入校验、文档示例和退出码。
