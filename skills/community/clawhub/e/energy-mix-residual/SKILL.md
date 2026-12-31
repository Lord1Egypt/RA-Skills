---
name: energy-mix-residual
display_name: "绿电属性剥离残余因子核算"
version: "1.0.0"
description: "Remove assigned electricity attributes and reconcile residual emissions for untracked consumption."
description_zh: "逐来源剥离已分配电量，计算残余排放因子，核对归属排放与未追踪用电排放。"
---
# 绿电属性剥离残余因子核算

适用于同一核算期间、同一边界内的电源台账核对。仅供辅助核算，不构成最终审计结论。
输入因子和未确认的政策参数均按 **拟议 / PENDING_POLICY_PARAM** 处理。无内置政策阈值。
不校验证书、因子出处、期间一致性或实际履约记录，不推断跨区调入、网损或跨期结转。

## 使用示例

在仓库根目录使用 Python 3.10+。以下 JSON 可保存为 input.json，也可通过标准输入传入。

~~~json
{
  "sources": [
    {"id": "A", "generation_mwh": 10, "factor": "0.8", "assigned_mwh": 4},
    {"id": "B", "generation_mwh": 8, "factor": 0, "assigned_mwh": 2}
  ],
  "untracked_mwh": 12
}
~~~

~~~bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --input - --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
~~~

示例共发电 18 MWh，归属排放 3.2 tCO₂e，剩余 12 MWh 对应 4.8 tCO₂e。
残余因子为 0.4，未追踪用电排放为 4.8 tCO₂e，两项差额均为 0，退出码为 0。
内置演示为独立模拟场景，720 MWh 用电超过 700 MWh 可用量，触发 EXCESS_USAGE。

- --demo 与 --input 路径必选其一。路径 - 表示标准输入。接受 UTF-8，可带 BOM。
- --format 可选 json 或 md，默认 md。-h 或 --help 查看帮助。
- 无预警或仅 WARNING 返回 0。CRITICAL 默认返回 0，启用 --strict-exit 后返回 2。
- 参数错误、文件读取失败或输入无效返回 1，错误写入标准错误。

## 输入约束

根对象仅含 sources 和 untracked_mwh。所有字段必填，任何层级拒绝重复键。

|字段|类型与含义|
|---|---|
|sources|数组，1 至 10000 个来源对象，每项仅含下列四个来源字段|
|sources[].id|唯一字符串，区分大小写，1 至 64 个 ASCII 字母、数字、下划线、点、短横线或 U+4E00 至 U+9FFF 汉字|
|sources[].generation_mwh|来源发电量，MWh|
|sources[].factor|来源排放因子，tCO₂e/MWh|
|sources[].assigned_mwh|已分配属性对应的该来源电量，MWh|
|untracked_mwh|待分摊的未追踪用电量，MWh|

全部数值接受非负普通十进制 JSON 数字或同形字符串，整数部分 1 至 24 位，小数部分如有为 1 至 12 位。
只接受 ASCII 数字，禁止多余前导零、正号、空白、指数、非有限值和布尔值。负零归零。

## 核算与边界

逐来源用发电量减已分配电量得到残余电量。发电量、已分配量和残余量分别乘本来源因子再汇总，
得到总排放、归属排放和残余排放。残余因子为残余排放除以残余电量合计。

|条件|结果|
|---|---|
|来源分配量小于或等于发电量|保留差量，允许单个来源余量为零|
|任一来源分配量大于发电量|CRITICAL OVERASSIGNED，禁止跨来源抵消，停止汇总|
|剥离后总余量等于零|CRITICAL EMPTY_MIX，停止计算因子|
|未追踪用电小于正的总余量|WARNING PARTIAL_USAGE，列出未使用部分|
|未追踪用电等于正的总余量|全部分摊|
|未追踪用电大于总余量且组合有效|CRITICAL EXCESS_USAGE，保留组合，停止分摊|

使用 Decimal 和 ROUND_HALF_UP。因子展示最多 12 位小数，极小因子可能显示为零。
用电排放按残余排放乘用电量再除以总余量，保留最多 24 位小数。未使用排放承接舍入尾差。

## JSON 输出

所有数值输出为无指数、去除小数尾零的字符串。排放字段以 tCO₂e 计，电量以 MWh 计。

|字段|内容|
|---|---|
|title、policy、disclaimer|标题、参数状态、辅助核算声明，均为字符串|
|alerts|数组，每项含 level、code、message 三个字符串，级别和代码见边界表，无提示为空数组|
|untracked_mwh|输入用电量|
|sources|按输入顺序返回四个来源字段，另含 residual_mwh、attributed_t、residual_t，分别为余量、归属和残余排放。超分配行的这三项为 null|
|mix|组合对象，超分配或空组合时为 null|
|usage|分摊对象，出现 CRITICAL 时为 null|

mix 含 generation_mwh、assigned_mwh、residual_mwh 三项电量合计，gross_t、attributed_t、residual_t 三项排放合计，
residual_factor 残余因子和 difference_t 总排放减归属和残余排放的差额。

usage 含 untracked_t 未追踪用电排放、unused_mwh 未使用电量、unused_t 未使用排放、
difference_t 总排放扣除归属、未追踪用电和未使用排放后的差额。

## 资源索引

- engine.py 提供离线 CLI、内置演示和两种报告格式。
- test_engine.py 提供核算、边界、命令行和本文示例回归测试。
