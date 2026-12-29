---
name: vat-partial-exemption
display_name: "混合业务进项分摊清算"
version: "1.0.0"
description: "Pool annual turnover, allocate shared input VAT and reconcile provisional claims offline."
description_zh: "排除范围外业务，按年度营业额占比分摊共用进项税额，核对暂抵差额。"
---
# 混合业务进项分摊清算

适用于同一年度、同一主体、同一金额单位的混合业务台账复核。
仅供辅助测算，不构成最终审计结论或申报依据。分类、年度归属及凭证真实性由使用者核实。
不判断适用税法，不内置法定比例、免征门槛或容差。差额预警规则均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在技能目录使用 Python 3.10+。将下列内容以 UTF-8 保存为 `annual.json`。

```json
{
  "rows": [
    {"id":"A","classes":["eligible"],"turnover":750000,"shared_input_tax":9000,"direct_eligible_tax":2400,"provisional_claims":9500},
    {"id":"B","classes":["exempt"],"turnover":250000,"shared_input_tax":1000,"direct_eligible_tax":0,"provisional_claims":600},
    {"id":"C","classes":["out_of_scope"],"turnover":50000,"shared_input_tax":500,"direct_eligible_tax":200,"provisional_claims":300}
  ]
}
```

```bash
python -X utf8 engine.py --input annual.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

`--input <path.json>` 和 `--demo` 必选其一。演示使用上例数据。
`--format json|md` 默认 md。有效输入默认返回 0，启用 `--strict-exit` 后有 CRITICAL 返回 2，正常或仅 WARNING 返回 0。
参数、读取或输入错误返回 1，错误写入标准错误流。`-h` 或 `--help` 显示帮助。

上例排除 C，年度占比 0.750000，分摊 7500.00 元，加直接进项后为 9900.00 元。
暂抵 10100.00 元，差额 -200.00 元，触发 OVER_CLAIM。两条命令分别返回 2 和 0。

## 输入约定

顶层对象仅含 `rows` 数组，1 至 10000 行。每行必须且只能包含下表字段。禁止重复 JSON 键。

|字段|含义|
|---|---|
|id|区分大小写的唯一行号，1 至 64 个 ASCII 字母、数字、下划线或短横线|
|classes|非空数组，元素为 eligible（可抵扣业务）、exempt（免税业务）或 out_of_scope（范围外），禁止重复元素|
|turnover|本行营业额|
|shared_input_tax|本行计入共用池的进项税额|
|direct_eligible_tax|本行记录的直接可抵扣税额|
|provisional_claims|本行暂抵额|

金额单位为元，接受非负 JSON 数字或同格式十进制字符串，整数最多 30 位，小数最多 2 位。
禁止多余前导零、空白、正号、指数、非有限值、布尔值和控制字符。负零按零处理。
类别标记营业额归属。各项税额分别汇总，每笔仅填一次，无金额填 0。范围外行仍须通过校验，整行金额排除。

## 分摊与边界

年度营业额为两类范围内营业额之和。年度占比为可抵扣业务营业额除以年度营业额。
共用进项合计乘以未舍入占比，按分取整得到分摊额。直接可抵扣税额合计加分摊额得到测算额。
差额为测算额减暂抵额合计。金额保留两位，占比保留六位，均用 Decimal 和 ROUND_HALF_UP。

|条件|级别与代码|处理|
|---|---|---|
|任一行含多个不同类别（包括范围外与范围内重叠）|CRITICAL OVERLAPPING_CLASSES|逐行提示，全部金额和占比为 null，优先于零营业额检查|
|年度营业额等于零（含全部排除）|CRITICAL ZERO_TURNOVER|保留输入汇总，占比、分摊额、测算额、差额为 null|
|年度营业额大于零|继续|占比可为 0 或 1|
|差额小于零|CRITICAL OVER_CLAIM|复核暂抵超出部分|
|差额等于零|无提示|一致|
|差额大于零|WARNING UNDER_CLAIM|核对暂抵不足部分|

## JSON 输出

单个对象，以下字段始终存在。数值以定点字符串输出，暂停计算时按上表返回 null。

|字段|含义|
|---|---|
|title、policy、disclaimer|标题、拟议参数标记、辅助工具声明，均为字符串|
|excluded_ids|仅标记范围外的行号字符串数组，按输入顺序|
|eligible_turnover、exempt_turnover、pooled_turnover|可抵扣业务、免税业务、两者合计营业额|
|shared_input_tax、direct_eligible_tax、provisional_claims|范围内对应税额合计|
|eligible_share、allocated_tax、eligible_tax、adjustment|年度占比（小数）、分摊额、测算额、差额|
|alerts|提示对象数组，每项含字符串 level、code、message（级别、代码、中文说明），无提示为空数组|

## 资源索引

- `engine.py` 离线 CLI 与内置示例
- `test_engine.py` 标准库单元测试和独立进程验证
- `SKILL.md` 使用说明和字段约定
