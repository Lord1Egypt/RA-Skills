---
name: withholding-grossup-remittance
display_name: "跨境服务费代扣与税款倒算"
version: "1.0.0"
description: "Select dated withholding schedules, gross up promised net fees and reconcile remittances offline."
description_zh: "按付款日期、服务类别及有据资格匹配税表，倒算含税总额并逐笔核对支出与代扣。"
---
# 跨境服务费代扣与税款倒算

适用于跨境服务费净额报价复核、汇款台账对账及资格材料缺口检查。
仅为离线辅助工具，不构成最终审计或税务意见，须由专业人员复核。
税表、资格规则、零差额阈值与示例均为 **拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在技能目录中运行（Python 3.10+，仅标准库）。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
有效输入默认退出 0。启用 `--strict-exit` 时，有 CRITICAL 退出 2，其余退出 0。
参数或输入错误退出 1，错误写入标准错误。演示依次包含相符、缺凭证、代扣不符三笔。

将以下内容保存为 UTF-8 的 input.json（允许 BOM）。示例返回 MATCH，支出 1000.00，代扣 100.00。

```json
{
  "currency": "USD",
  "schedules": [
    {"id":"S1","category":"咨询","start":"2026-01-01","end":"2026-12-31",
     "eligibility":"eligible","rate_pct":"10"}
  ],
  "payments": [
    {"id":"A","category":"咨询","date":"2026-06-01","eligibility":"eligible",
     "evidence_id":"E1","promised_net":"900","reported_outlay":"1000","reported_withheld":"100"}
  ]
}
```

## 输入约定

不接受重复键、额外字段或 null。除注明可选外均必填。

|位置|字段及类型|约束|
|---|---|---|
|根|currency 字符串|三个大写英文字母，同批同币种|
|根|schedules、payments 对象数组|各 1 至 1000 条，按付款输入顺序输出|
|两类记录|id、category 字符串|各数组内 id 唯一，类别区分大小写|
|税表|start、end 日期字符串|生效首尾日，允许同日|
|税表|eligibility 字符串|eligible 或 ineligible，分别表示具备或不具备资格|
|税表|rate_pct 数值|单一综合代扣率，百分数，最多六位小数，10 表示 10%|
|付款|date 日期字符串|付款日|
|付款|eligibility 可选字符串|同税表，另支持 unknown，省略视为 unknown|
|付款|evidence_id 可选字符串|脱敏凭证索引，两种明确资格均须有据才能计算|
|付款|promised_net 数值|承诺净额，须大于零|
|付款|reported_outlay、reported_withheld 数值|申报总支出及其中代扣，代扣不得超过支出|

日期均为有效 YYYY-MM-DD。id、category、evidence_id 限 1 至 64 个 ASCII 字母、数字、
汉字（U+4E00 至 U+9FFF）、下划线或短横线，首字符不可为下划线或短横线。
数值可用 JSON 数字或相同写法的字符串，最长 64 字符，非负，负零归零。
拒绝布尔、前导加号、多余前导零、指数、非有限数和空白包裹的数字字符串。
金额最多 18 位整数、2 位小数。上述长度和精度为技术限制。

## 判定与边界

|条件|处理|
|---|---|
|税率 < 0 或 ≥ 100，起日 > 止日|输入错误|
|税率 = 0|总额等于净额|
|资格未知或缺凭证|PENDING，WARNING / MISSING_EVIDENCE，先暂停判定|
|付款日 < 起日或 > 止日|排除该表，等于任一端点则在期内|
|类别、资格完全相同且在期的税表为 0 / 1 / 多条|PENDING（WARNING / NO_SCHEDULE） / 倒算 / CONFLICT（CRITICAL / SCHEDULE_CONFLICT）|
|任一差额 < 0 / = 0 / > 0|少报 / 相符 / 多报，任一非零即 CONFLICT，全部为零才 MATCH|

按 Decimal、ROUND_HALF_UP 计算。代扣 = 含税总额 × 税率百分数 ÷ 100，四舍五入至分。
含税总额每增加一分，代扣增加零或一分，故可二分查找交付净额达到承诺值的最小整分总额。
若多个总额均能满足净额，以最小值对账。付款支出 = 承诺净额 + 代扣。
不自动回退税表，不验证凭证真伪，不处理汇率、手续费、分税种独立舍入或累进计税。

## JSON 输出

- 根字段 title、policy、disclaimer、currency 为字符串，payments 为逐笔结果数组。
- 每笔包含 id、category、date、eligibility、evidence_id（缺失为 null）、promised_net、
  reported_outlay、reported_withheld、reported_net（申报支出减申报代扣）、status、calculation、alerts。
- 未倒算时 calculation 为 null，否则含 schedule_id、start、end、rate_pct（去尾零的十进制字符串）、
  gross（最小含税总额）、withheld、delivered_net、payer_outlay、outlay_delta、withheld_delta、net_delta。
  三种差额均为申报值减应计值。所有输出金额为两位小数字符串。
- alerts 为对象数组，每项含 level、code、message 三个字符串。除表中提示外，
  支出、代扣、净额非零差额分别触发 CRITICAL 的 OUTLAY_MISMATCH、WITHHELD_MISMATCH、NET_MISMATCH。
  MATCH 时数组为空。Markdown 按笔展示同一测算及风险提示。

## 资源索引

- `engine.py` 提供命令行、内置演示与两种报告。
- `test_engine.py` 提供标准库单元测试和命令行回归测试。
- `SKILL.md` 提供字段、示例与判定边界。
