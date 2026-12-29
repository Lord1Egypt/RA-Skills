---
name: shareholder-vote-quorum
display_name: "股东表决出席比例与通过门槛"
version: "1.0.0"
description: "Check shareholder attendance, approval thresholds and minimum no-to-yes switches."
description_zh: "核对股东表决票数，按指定基数测算出席与赞成门槛及最低改投单位数。"
---
# 股东表决出席比例与通过门槛

用于议案表决复核和情景推演。仅作辅助测算，不构成最终审计结论或法律意见。
门槛与基数口径均为**拟议 / PENDING_POLICY_PARAM**，须自行核对适用规则。
不核验资格、授权或实际投票记录。仅支持可逐单位改投的整数表决权，不计算股东人数或整户改投。

## 使用示例

在本目录运行，最后一条命令使用下方保存为 `input.json` 的内容。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input input.json --format json --strict-exit
```

```json
{
  "motions": [
    {"id":"议案甲","E":100,"P":60,"Y":25,"N":25,"A":10,"q":"0.6","r":"0.5","base_mode":"votes_cast"},
    {"id":"议案乙","E":100,"P":60,"Y":25,"N":25,"A":10,"q":"0.6","r":"0.5","base_mode":"present"}
  ]
}
```

两项出席比例均为 60.00%。甲的基数为 50，赞成比例为 50.00%，恰好通过，需改投 0。
乙的基数为 60，赞成比例为 41.67%，最低赞成数为 30，需改投 5。严格模式返回 2。
内置演示另含出席不足的议案丙。

- `--demo` 与 `--input <path.json>` 必选其一。文件使用 UTF-8，可带 BOM。
- `--format json|md` 默认 md。使用 `-h` 或 `--help` 查看帮助。
- 成功输出报告返回 0。启用 `--strict-exit` 时任一 CRITICAL 返回 2。参数或输入错误始终返回 1，错误写入 stderr。

## 输入结构

顶层仅含非空数组 `motions`。每项为对象，下表字段全部必填。拒绝多余字段和重复键。

|字段|类型与约束|
|---|---|
|id|唯一字符串，1 至 64 字符，无首尾空白、C0、DEL、C1、行或段分隔符及孤立代理码位|
|E、P|可表决和出席单位数，整数，0 < P ≤ E|
|Y、N、A|赞成、反对、弃权单位数，非负整数|
|q、r|出席、赞成门槛，均为 [0,1] 内的比例|
|base_mode|字符串 present 取 B=P，votes_cast 取 B=Y+N。B 必须大于零|

数值可用 JSON 数字或同格式字符串，每个最多 128 字符。仅接受普通十进制写法，
无指数、前导加号、多余前导零、空白或非有限值。拒绝布尔值。整数可带全零小数部分，负零归零。

## 规则与边界

|条件|处理|
|---|---|
|P 小于或大于 Y+N+A|TALLY_CONFLICT，暂停本项测算|
|P = Y+N+A|分别检查以下两个门槛|
|P < q×E|QUORUM_SHORT，无法靠改投补足出席|
|P = q×E 或更高|出席达标|
|Y < r×B|APPROVAL_SHORT，赞成不足|
|Y = r×B 或更高|赞成达标|
|所需改投数 > N|INSUFFICIENT_NO，改投不可行|
|所需改投数 ≤ N 且出席达标|可按所需数量改投，允许用尽反对票|

仅两项均达标才通过。反对转赞成保持 P 和 B 不变，所需数量为 max(0, ⌈r×B⌉ − Y)。
Decimal 精确比较，显示百分数按 ROUND_HALF_UP 保留两位，不参与判定。

## JSON 输出结构

顶层 `policy` 为字符串“拟议 / PENDING_POLICY_PARAM”，`disclaimer` 为辅助测算声明字符串，
`results` 为按输入顺序排列的数组。每项字段如下。

|字段|类型与含义|
|---|---|
|id、base_mode|原输入字符串|
|E、P、Y、N、A、q、r|规范化十进制字符串，去除无意义的小数零|
|total、B|票数合计与所选基数，整数字符串|
|attendance_pct、approval_pct|100×P/E 与 100×Y/B 的两位小数字符串，不含百分号|
|min_present、min_yes|q×E 与 r×B 分别向上取整后的整数字符串|
|quorum_met、approval_met|出席和赞成是否分别达标，布尔值|
|passed|是否通过，布尔值，票数冲突时固定为 false|
|min_switches|整体通过所需最少改投单位数，整数字符串，已通过为 "0"，不可行为 null|
|alerts|数组，每项含字符串 level（CRITICAL）、code（见边界表）、message（中文说明），正常为空数组|

票数冲突时两个百分数、两个最低数、两个达标标记及 min_switches 均为 null。

## 资源索引

- `engine.py` 提供 CLI、内置演示与报告生成。
- `test_engine.py` 覆盖规则边界、输入校验、文档示例及退出码。
