---
name: pipl-gdpr-transfer-preaudit
display_name: "个保法（PIPL）/ GDPR 个人数据流映射、敏感级别与跨境出境法定申报阈值预审器"
version: "1.1.1"
description: "Screen annual outbound volume, privacy controls and recipient agreements using anonymized flow inventories."
description_zh: "按年度累计出境人数，预筛申报路径、敏感数据控制和接收方协议风险。"
---
# 个人数据流与出境预审

仅供隐私运营辅助预筛，不构成正式法律意见或最终审计结论。适用于年度盘点、上线前复核和接收方续约检查。
只输入脱敏代号和汇总值。离线运行，结果写入标准输出。

## 使用示例

在技能目录运行，`--demo` 和 `--input` 二选一。文件与标准输入均读取 UTF-8 JSON，可带 BOM。`--format json|md` 默认 json。
`--input` 只能指定一次，`--input 路径` 和 `--input=路径` 合并计次。正常解析完参数后，如有重复，无论顺序或参数值是否相同，
均在读取文件或标准输入前返回 1。帮助是例外，参数解析器执行 `-h` 或 `--help` 时立即向标准输出显示帮助并返回 0，
不再检查重复输入，不读取清单，不生成报告。例如 `--input - --input=- --help` 与末尾改用 `-h` 均返回 0，标准错误为空。
仅当 `--input` 的原始参数恰好为 `-` 时才读取标准输入。要读取名为 `-` 的文件，请用 `--input ./-`、
Windows 下的 `--input .\-` 或文件的绝对路径。文件读取失败时不会改读标准输入。

|结果|默认退出码|加 `--strict-exit`|输出|
|---|---:|---:|---|
|无预警或仅有 WARNING|0|0|标准输出为完整报告|
|有 CRITICAL|0|2|标准输出为完整报告|
|字段本身有效但取值冲突|1|2|标准输出为空，标准错误说明冲突|
|参数、读取或输入格式错误，含标准输入不可用|1|1|标准输出为空，标准错误说明原因|

先校验整份清单的结构、字段类型、格式、范围及必填项。重复 ID、空数据流、collected 为零、缺少必填的 under_14 均属输入错误。
通过后再检查取值冲突，包括重复人数超过本流或此前同类出境累计人数、境内流重复人数非零、年龄标记与人数矛盾、
necessary 大于 collected、scc 或 dpa 起日晚于止日。遇到冲突停止计算，不生成报告。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input - --strict-exit
```

将以下内容作为 input.json。预期路径 CONTRACT_OR_CERTIFICATION，只有 VERIFY_PATH 警告，退出 0。

```json
{
  "as_of": "2026-06-30",
  "ciio": false,
  "flows": [
    {
      "id": "SUPPORT", "source": "APP", "recipient": "SERVICE",
      "outbound": true, "important": false, "minors": false,
      "general": 100000, "sensitive": 0,
      "collected": 4, "necessary": 4,
      "basis": true, "transit": true, "at_rest": true,
      "pia": true, "retention_days": 30, "onward": false,
      "dpa": {"start": "2026-01-01", "end": "2026-06-30"}
    }
  ]
}
```

## 输入约定

顶层仅含三个必填字段。as_of 为盘点日，ciio 为处理者是否属于关键信息基础设施运营者（布尔），flows 为非空对象数组。
一个文件对应一个处理者，自盘点年 1 月 1 日累计至盘点日。日期均为有效 YYYY-MM-DD。
拒绝重复键、多余字段和类型混用。布尔仅接受 true/false。输入路径、JSON 键和字符串值均不得含 C0、DEL 或 C1 控制字符
（U+0000–001F、U+007F–009F），字符串中的转义按解码后的字符检查。字符串外允许标准 JSON 排版空白。

数量与天数均为 0 至 999999999999 的整数值（技术上限）。JSON 数字与十进制字符串遵循相同规则。

- 整数部分为单个 0 或 1 至 12 位无前导零的 ASCII 数字。可加小数点及 1 至 12 个零。仅零值允许负号，负零归零。
- 例如 `100`、`"100.00"`、`-0.0` 有效。`"0000100"`、小数部分超过 12 位、非零小数和任何指数形式（含 `1e5`、`0E-1`、`"1e5"`）均返回 1。

|流字段|类型及含义|
|---|---|
|id, source, recipient|必填，流、来源、接收方代号，均匹配 `[A-Z][A-Z0-9_-]{0,39}`，id 全局唯一|
|outbound, important, minors, onward|必填布尔，分别指从境内出境、含重要数据、涉及未成年人、存在再转移|
|under_14|布尔，是否涉及不满十四周岁人员。通常可省略，但 minors 为真且 sensitive 为 0 时必须明确填 false|
|general, sensitive|必填，流内分别去重的一般（不含敏感）及敏感个人信息人数，均为零时只允许无未成年人的重要数据流|
|repeat_general, repeat_sensitive|可选，默认 0。该流与此前全部出境流同类人员并集的交集人数，不得超过本流或此前累计人数，境内流须为 0|
|collected, necessary|必填，实际采集字段数及其中必要字段数，前者为正且不小于后者|
|basis, transit, at_rest, pia|可选布尔，分别确认合法依据已记录、传输加密、存储加密、适用 PIA/DPIA 已完成并留档|
|consent, approved|可选布尔，适用的单独同意及监护人同意均已留档、再转移已获批准|
|retention_days|可选，保存天数，null 表示未设|
|scc, dpa|分别可选，标准合同条款协议、数据处理协议。提供时仅含必填 start 和 end 日期，起日不得晚于止日|

每条流按一个来源与接收方组合登记。调用者负责核实敏感分类、年度范围、交集及特殊豁免。
两类人数分别累计，出境流逐行加本流人数减重复人数。省略交集即假定无重叠，变更顺序须重算交集。

依《个人信息保护法》第二十八条，不满十四周岁人员的个人信息属于敏感个人信息。请将相应人数计入 sensitive。
境内和出境流均在路径判定前执行下表校验。缺少必要确认返回 1。明确填报的值发生冲突时，严格模式返回 2，默认返回 1。
引擎不推算年龄，不自动调整人数。

|条件|校验结果|
|---|---|
|under_14 为真|必须同时满足 minors 为真、sensitive 大于 0，否则为取值冲突|
|minors 为真且 sensitive 为 0|省略 under_14 属于缺少必要确认。仅当 general 大于 0 且明确填报 under_14 为假时通过，仍检查 consent|
|minors 为真且 sensitive 大于 0|可省略 under_14，按敏感流检查。调用者须核实敏感人数已包括全部不满十四周岁人员|
|minors 为假|under_14 只能省略或为假|

## 判定边界

参考《促进和规范数据跨境流动规定》第五、七、八条的一般情形。以下政策阈值均为 **拟议 / PENDING_POLICY_PARAM**。
按表从上到下命中首项。G、S 分别为年度出境一般、敏感人数。

|条件|route|提示|
|---|---|---|
|无出境流|NO_EXPORT|无路径提示|
|有出境且 ciio，或有重要数据出境，或 G ≥ 1000000，或 S ≥ 10000|CAC_ASSESSMENT|须申报安全评估，命中项分别报 CRITICAL CIIO、IMPORTANT、GENERAL_LIMIT、SENSITIVE_LIMIT|
|100000 ≤ G < 1000000 或 0 < S < 10000|CONTRACT_OR_CERTIFICATION|标准合同或认证，WARNING VERIFY_PATH|
|G < 100000 且 S = 0|EXEMPT|仅按量免三项出境机制|

所有流独立执行以下内部控制检查，路径豁免不消除预警。

- basis、transit、at_rest、pia 缺失或为假分别触发 CRITICAL BASIS、TRANSIT、AT_REST、PIA。
- sensitive 正数或 minors 为真时，consent 缺失或为假触发 CRITICAL CONSENT。
- 仅涉及成年人一般个人信息的出境流（general 大于 0、sensitive 为 0、minors 为假）显式填报 `consent=false` 时触发 WARNING CONSENT_REVIEW，提示人工复核适用性和留档情况。省略或填 true 不触发此提示。境内流和仅重要数据流不触发 CONSENT_REVIEW。
- 保存天数缺失、null 或零触发 CRITICAL RETENTION。
- onward 为真且 approved 非真触发 CRITICAL ONWARD。协议首尾日有效，盘点日早于起日或晚于止日分别触发 CRITICAL SCC_FUTURE、SCC_EXPIRED 或 DPA_FUTURE、DPA_EXPIRED。
- collected 大于 necessary 触发 WARNING EXCESS，等于时通过。

## 输出与局限

Markdown 按路径、流映射、风险提示展示。映射表中的流代号、来源和接收方，以及逐流风险提示中的流代号均使用行内代码，
保留 `A-_B_-C` 等代号中的下划线。全局提示以普通文本“全局”标记。JSON 保留代号原文。

JSON 顶层字段如下。

- title、disclaimer、policy、as_of、route 为字符串，ciio 为布尔。thresholds 含 general_contract、general_assessment、sensitive_assessment 三个十进制整数字符串。
- general、sensitive 为年度出境人数十进制整数字符串。
- flows 按原顺序输出 id、source、recipient、outbound、important、minors，另含字符串 general、sensitive、repeat_general、repeat_sensitive 及 classification（有敏感人数为敏感，否则有一般人数为一般，否则仅重要数据）。under_14 仅用于输入校验，不回显。
- alerts 为数组，元素含 flow_id（代号或全局 null）、level（WARNING 或 CRITICAL）、code、message（中文说明）。无预警为空数组。

仅涉及成年人一般个人信息的出境流，即使无预警也不代表已核验同意记录。JSON 的 disclaimer 和 Markdown 均提示此限制。
不判断行业、区域、履约等特殊例外，不验证原始凭证或缺省协议的适用性。逐流加密、同意及影响评估要求为保守检查口径。
GDPR 仅辅助检查原则与控制记录，不判定欧盟传输机制、充分性或个案 DPIA 法定义务。实际申报前须复核最新规则。

## 资源索引

- `engine.py` 提供校验、演示、预审和报告。
- `test_engine.py` 覆盖边界、异常输入和命令行行为。
