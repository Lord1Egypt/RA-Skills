---
name: outpatient-noshow-queue
display_name: "门诊爽约与候诊排队推演"
version: "1.0.0"
description: "Compare offline attendance scenarios and extra bookings using deterministic eligible-clinician dispatch."
description_zh: "按显式到诊情景比较门诊加号模板的候诊分位数、班内空闲与加班。"
---
# 门诊爽约与候诊排队推演

用于预约台排班试算、爽约情景复盘和加号方案比较。仅供辅助推演，须经专业人员复核，
不作为最终审计或诊疗依据。全部规则与阈值均为拟议 / PENDING_POLICY_PARAM。
仅使用脱敏编号。离线运行，Python 3.10+ 标准库，无随机抽样。

## 使用示例

在技能目录执行。将下方 JSON 保存为 UTF-8 文件 input.json（可带 BOM）。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input 路径` 必选其一。`--format json|md` 默认 json。
输入或参数错误返回 1。有效输入默认返回 0。启用 `--strict-exit` 后任一结果有
CRITICAL 返回 2，正常或仅 WARNING 返回 0。演示严格模式返回 2。

```json
{
  "clinicians": [{"id":"C","start":0,"end":30}],
  "bookings": [{"id":"A","slot":0,"duration":20,"eligible":["C"]}],
  "templates": [{"id":"PLUS","extra":[
    {"id":"B","slot":10,"duration":15,"eligible":["C"]}
  ]}],
  "scenarios": [
    {"id":"FULL","arrivals":{"A":0,"B":10}},
    {"id":"GAP","arrivals":{"A":null,"B":10}}
  ],
  "limits": {"p95":"9.5","overtime":5}
}
```

示例严格模式返回 0。FULL 的 BASE 空闲 10 分钟，PLUS 候诊 0、10 分钟，
P50 为 5，P95 为 9.5，加班 5 分钟，两项恰好达限。GAP 的 BASE 无人到诊。

## 输入契约

上述字段全部必填，不接受额外字段、重复键或空数组。编号为 1–48 位 ASCII
字母、数字、下划线或短横线，区分大小写。各类编号分别唯一，所有预约共用一个编号空间。
分钟使用同一起点的非负十进制 JSON 数或字符串，整数部分 1–24 位，无多余前导零，
可附 1–6 位小数。拒绝正号、科学计数、布尔和非有限值，负零归零。

|字段|结构及校验|
|---|---|
|clinicians|人员数组，每项 id、班次 start、end，start < end，每人一班|
|bookings|基线预约数组，每项 id、预约时刻 slot、正时长 duration、无重复的已知人员编号数组 eligible|
|templates|模板数组，每项 id（保留 BASE）、加号数组 extra，元素结构同 bookings|
|scenarios|场景数组，每项 id、对象 arrivals，键恰为基线及所有加号预约编号，值为到达时刻或 null（爽约）|
|limits|对象，p95 为候诊预警线，overtime 为总加班严重线，单位分钟|

bookings 和各 extra 内 slot 分别非递减，且至少有一位 eligible 满足 start ≤ slot < end。
到达可早可晚。每个场景先算 BASE，再按输入顺序逐一给基线加上单个模板，独立重置班次。

## 拟议规则与边界

爽约不占资源。按到达、slot、预约编号升序排队，允许早到早诊。
每次选择 max(到达, 人员下次可用时刻) 最小的 eligible，平局取 ASCII 编号最小者。
初始可用时刻为班次开始，后续为上次结束。允许班后继续接诊，无中断、休息或急诊优先。
班内空闲为总班长减班内实际接诊分钟，加班仅累加班后实际接诊分钟，均按人求和。
候诊为开始减到达。到诊者候诊升序后在零基位置 (人数−1)×0.50 或 ×0.95
线性插值。Decimal 精度 64，ROUND_HALF_UP，不提前舍入。

|指标|低于阈值|等于|超过|
|---|---|---|---|
|p95|无|无|WARNING / P95_WAIT|
|overtime|无|无|CRITICAL / OVERTIME|

## 输出契约

JSON 根对象含 title、policy、disclaimer（文本）、limits（p95、overtime）及 results 数组。
分钟均为无多余小数零的十进制字符串。Markdown 展示比较表和接诊明细。

|results 每项字段|含义|
|---|---|
|scenario、template|场景编号、模板编号或 BASE|
|booked、attended、absent|预约数、到诊数（整数）、爽约编号升序数组|
|p50、p95|候诊分位数，无到诊时均为 null，不触发候诊提示|
|unused、overtime|班内空闲、加班分钟|
|visits|按派诊顺序的数组，每项 id、slot、arrival、clinician、start、finish、wait，依次为预约编号、预约时刻、到达、人员编号、开始、结束、候诊|
|alerts|提示数组，每项 level、code，取值见边界表，无提示为空数组|

## 资源索引

- `engine.py` 离线命令行与脱敏演示
- `test_engine.py` 边界、文档样例及命令行回归测试
