---
name: patent-term-overlap
display_name: "专利期限补偿重叠日核算"
version: "1.0.0"
description: "Merge inclusive delay intervals, deduct applicant overlap once and apply a proposed day cap."
description_zh: "合并各类延误区间，去重扣除申请人延误，按拟议上限推算到期日。"
---
# 专利期限补偿重叠日核算

适用于已人工确定可计入类别、日期与上限，需复核重叠日或排查倒置区间的场景。
仅供辅助核算，须人工复核，不构成最终审计或法律结论。
上限一律标记为拟议 / PENDING_POLICY_PARAM，无默认值。工具不判断资格、法定上限、
证据效力或节假日调整，不依据基础到期日裁切输入区间。

## 使用示例

在本目录使用 Python 3.10+。以下为脱敏演示和文件模式。

~~~shell
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input sample.json --format json --strict-exit
python -X utf8 engine.py --input sample.json --format md
~~~

`--demo` 和 `--input <path.json>` 必选其一，`--format json|md` 默认 json。
演示含正常重叠及 D3 倒置，暂停核算，启用 `--strict-exit` 时返回 2，否则返回 0。
`-h` 或 `--help` 显示帮助。

将以下内容保存为 UTF-8 的 sample.json（允许 BOM）。

```json
{
  "base_expiry": "2030-12-30",
  "cap_days": "6.00",
  "eligible_delays": [
    {"id":"A1","category":"审查","start":"2024-02-25","end":"2024-02-29"},
    {"id":"A2","category":"审查","start":"2024-02-28","end":"2024-03-02"},
    {"id":"B1","category":"复核","start":"2024-03-01","end":"2024-03-05"}
  ],
  "applicant_delays": [
    {"id":"D1","start":"2024-02-29","end":"2024-03-01"},
    {"id":"D2","start":"2024-03-01","end":"2024-03-01"}
  ]
}
```

审查 7 天、复核 5 天，并集 10 天，实扣 2 天，净计 8 天。触发 WARNING，
按拟议上限顺延 6 天至 2031-01-05，严格模式仍返回 0。

## 输入约定

所有对象仅接受列出的必填字段，拒绝重复键。根对象包含以下字段。

|字段|类型及约束|
|---|---|
|base_expiry|公历日期字符串，所有日期严格使用 YYYY-MM-DD，年份 0001 至 9999|
|cap_days|非负整天数，JSON 数字或普通十进制字符串，可带全零小数部分，负零归零。拒绝布尔、指数、非有限值、正号和空白|
|eligible_delays|对象数组，每项含 id、category、start、end|
|applicant_delays|对象数组，每项含 id、start、end|

两数组都允许为空及乱序。start、end 为日期。id 与 category 为非空字符串，
禁止首尾空白、C0、DEL、C1、行段分隔符及孤立代理码。id 跨两数组唯一，
类别和标识按原文区分大小写。不同 id 可对应相同日期。

## 核算规则与边界

|条件|处理|
|---|---|
|起日 < 止日 / 相等 / 晚于止日|含首尾计日 / 1 天 / CRITICAL，列出全部倒置记录，暂停整体核算|
|重叠或相邻 / 中间有空日|按类别排序合并 / 保留分段，再对各类别合并结果求总并集|
|申请人延误在并集外 / 部分相交 / 覆盖全部|先合并申请人区间，仅扣交集一次，分别扣 0 天 / 交集天数 / 全部天数|
|净天数 < 上限 / 相等 / 超过|顺延净天数 / 顺延净天数 / WARNING，顺延上限天数|
|顺延为零 / 超出可表示日期|日期不变 / 输入无效|

净天数为并集天数减实扣天数。按自然日直接加到基础到期日。使用 Decimal，
整天输出采用 ROUND_HALF_UP，不对输入的非整天数作舍入。

## 输出约定

JSON 根对象字段如下。Markdown 为同一报告的中文展示。

- title、policy、disclaimer 为标题、拟议政策标记及辅助工具声明字符串。
- base_expiry 为基础日期，cap_days 为规范化整数字符串。
- alerts 为数组。每项含 level、code、message 字符串。
  CRITICAL 对应 REVERSED_INTERVAL，另含 source（输入数组名）和 id。
  WARNING 对应 CAP_APPLIED。无预警为空数组。
- result 在倒置时为 null，否则为包含下表全部字段的对象。

|字段|含义|
|---|---|
|categories|按类别名排序的数组，每项含 category 字符串、intervals 区间数组、days 整数天数|
|union_intervals、applicant_intervals、excluded_intervals|跨类并集、申请人并集、实扣交集的区间数组，每段仅含 start、end 日期字符串，按日期升序|
|union_days、excluded_days、net_days、applied_days|并集、实扣、净计、实际顺延的整数天数|
|adjusted_expiry|推算到期日字符串|

正常及仅预警返回 0。严重冲突仅在严格模式返回 2。参数、文件、JSON 或字段无效
返回 1，错误写入标准错误流。结构错误优先于业务冲突。

## 资源索引

- `engine.py` 提供命令行、内置演示和报告。
- `test_engine.py` 覆盖核算边界、输入校验、文档示例和命令行。
