---
name: facility-cross-acceleration
display_name: "债务交叉加速触发核算"
version: "1.0.0"
description: "Simulate simultaneous cross-acceleration rounds and newly callable principal by peer group."
description_zh: "按关联债务组逐轮核算交叉加速，列示命中组、触发轮次与新增可要求偿还本金。"
---
# 债务交叉加速触发核算

适用于同币种债务的连锁触发情景分析。仅作辅助工具，不构成最终审计结论或加速到期认定。
所有输入阈值均按 **拟议 / PENDING_POLICY_PARAM** 处理，无默认阈值。

## 使用示例

在仓库根目录使用 Python 3.10+。将以下 JSON 保存为 input.json。

```json
{
  "facilities": [
    {"id":"甲","principal":"800000","initially_accelerated":true,"groups":[]},
    {"id":"乙","principal":"300000.005","initially_accelerated":false,
     "groups":[{"id":"关联组","peers":["甲","甲","乙"],"threshold":800000}]},
    {"id":"丙","principal":500000,"initially_accelerated":false,
     "groups":[{"id":"合计组","peers":["甲","乙"],"threshold":1000000}]},
    {"id":"丁","principal":200000,"initially_accelerated":false,
     "groups":[{"id":"观察组","peers":["丙"],"threshold":600000}]}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例与内置演示一致。甲初始加速，乙第 1 轮触发，丙第 2 轮触发，丁未触发。
新增合计 800000.01 元，等级 CRITICAL。前两条命令退出 2，第三条退出 0。

--demo 与 --input 路径必须二选一。--format 可选 json 或 md，默认 md。
输入或参数错误向标准错误流输出提示并退出 1。成功时默认退出 0，
启用 --strict-exit 后仅 CRITICAL 退出 2。-h 或 --help 显示帮助。

## JSON 输入

UTF-8，可含 BOM。所有字段必填，拒绝缺失、多余或重复键。

|层级|字段|约束|
|---|---|---|
|根对象|facilities|非空债务对象数组|
|债务|id|全局唯一标识符|
|债务|principal|非负本金，元|
|债务|initially_accelerated|布尔值，表示是否初始加速|
|债务|groups|触发组对象数组，可为空|
|组|id|债务内唯一标识符|
|组|peers|非空标识符数组，仅允许已定义债务，可前向引用|
|组|threshold|正数，元|

标识符区分大小写，限 1 至 64 个 ASCII 字母、数字、下划线、点、短横线或 U+4E00 至 U+9FFF 汉字。
金额接受 JSON 数字或十进制字符串，最多 128 个字符，可带负号表示负零，
整数部分必填，小数点后须有数字。拒绝指数、非有限值、空白和布尔值。

## 规则与边界

组内去重并排除自身，累计已加速关联债务的原始本金。各组独立比较。

|条件|结果|
|---|---|
|组内合计 < 阈值|该组未命中|
|组内合计 = 阈值|该组命中|
|组内合计 > 阈值|该组命中|
|多组同时命中|列出全部命中组，债务仅计一次|
|仅自身或没有初始加速的闭环|不会自行触发|

初始加速记第 0 轮。每轮以此前已加速集合判定，任一组命中即同时纳入当轮，
下轮起才贡献本金。无新增时停止。新增总额排除初始债务。
Decimal 原值比较和汇总，金额分别以 ROUND_HALF_UP 保留两位，故明细显示值之和可能与总额有尾差。

## JSON 输出

|层级|字段及含义|
|---|---|
|根对象|policy 为拟议阈值标签，disclaimer 为辅助工具声明，均为字符串|
|根对象|level 有新增为 CRITICAL，否则有触发组为 WARNING，无组为 OK|
|根对象|newly_callable_principal 为新增本金总额，facilities 和 groups 为按输入顺序排列的对象数组|
|facilities 项|id、principal 为债务标识符及本金，trigger_round 为轮次整数，未触发为 null|
|facilities 项|trigger_groups 为按标识符排序的命中组字符串数组，初始或未触发为空，newly_callable_principal 为该笔新增本金，未新增为零|
|groups 项|facility_id 为所属债务标识符，id 为组标识符，threshold 为拟议阈值|
|groups 项|accelerated_principal 为触发判定时或未触发时收敛后的组内加速本金，初始债务未判定为 null|

所有非空金额均为两位小数字符串。未建模币种转换、通知条件、宽限期、豁免或撤销。
需人工核对原始合同、阈值和初始状态。

## 资源索引

- engine.py 提供命令行、演示和报告。
- test_engine.py 提供标准库单元测试及独立进程验证。
