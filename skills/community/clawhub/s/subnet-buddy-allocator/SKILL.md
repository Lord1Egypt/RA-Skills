---
name: subnet-buddy-allocator
display_name: "云网段二分分配与碎片测算"
version: "1.0.0"
description: "Plan aligned IPv4 blocks and distinguish fragmentation from capacity shortages."
description_zh: "扣除预留网段，按需求二分分配，核对块内余量和碎片阻塞。"
---
# 云网段二分分配与碎片测算

用于云网段规划和扩容前复核。仅作离线规划辅助工具，不构成最终审计结论或部署批准。
策略参数均为拟议 / PENDING_POLICY_PARAM。无额外告警阈值。
只计原始地址数，含网络和广播地址，不推断云平台保留量或可用主机数。
每项只分一个对齐块，不迁移、不回溯，不操作真实网络。

## 使用示例

在技能目录内运行，要求 Python 3.10+，仅用标准库。

~~~text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input plan.json
python -X utf8 engine.py --input - --format md --strict-exit
~~~

--demo 和 --input 路径必选其一，路径 - 从标准输入读取。
--format 可选 json（默认）或 md。-h / --help 查看帮助。
有效输入默认退出 0。启用 --strict-exit 时，OK 返回 0，CRITICAL 返回 2。
演示含两种失败，严格模式返回 2。输入或参数错误向标准错误输出并返回 1。

plan.json 示例（UTF-8，可带 BOM）：

~~~json
{
  "block": "192.0.2.0/28",
  "reservations": ["192.0.2.4/30", "192.0.2.12/30"],
  "requests": [
    {"id": "A", "count": "3.00"},
    {"id": "B", "count": 8}
  ]
}
~~~

B 先处理，空闲共 8，最大块仅 4，发生碎片阻塞。A 获得 192.0.2.0/30，
块内余量 1，剩余 192.0.2.8/30。整体状态 CRITICAL。

## 输入约束

所有字段必填，拒绝多余或重复键。

|字段|类型与约束|
|---|---|
|block|字符串，网络地址对齐的 IPv4 CIDR，十进制前缀 /0 至 /32，无前导零|
|reservations|同格式字符串数组，可空，必须在母块内且互不重叠，可占满母块|
|requests|非空对象数组，每项仅含 id、count|
|id|唯一非空可打印字符串，区分大小写，首尾无空白|
|count|普通十进制 JSON 数或数字字符串，整数值 1 至 4294967296，允许小数部分全零，字符串可有前导零|

拒绝布尔值、指数、非有限值、正号及数字中的空白。负零按零拒绝。
使用 Decimal 和 ROUND_HALF_UP，非整数不会通过舍入获准。

## 分配规则与边界

先剔除预留，保留最大对齐空闲块。需求取不小于 count 的最小二次幂 size
（如 3、4、5 分别取 4、4、8）。按 size 降序，同档按 id 的 Unicode 码点升序。
选容量最小的可容纳块，同容量选最低地址。每次二分保留低半继续，高半放回。
失败不消耗地址，继续处理下一项。

|分配前条件|result|
|---|---|
|largest_before ≥ size|ALLOCATED，块内余量为 size 减 count|
|largest_before < size ≤ free_before|FRAGMENTATION，碎片阻塞|
|free_before < size|INSUFFICIENT_SPACE，容量不足|

## JSON 输出

|字段|含义|
|---|---|
|title、policy、disclaimer|技能名称、拟议策略标记、辅助工具声明，均为字符串|
|status|全部成功为 OK，任一失败为 CRITICAL|
|block、reservations、free_blocks|母块字符串、升序预留 CIDR 数组、最终升序空闲 CIDR 数组|
|total、reserved、allocated、slack、free|总地址数、预留数、成功分配块总大小、成功块内余量之和、最终空闲数，均为整数|
|requests|按实际处理顺序的结果对象数组|
|requests[].id、count、size|原 ID 字符串、整数需求、整数块大小|
|requests[].free_before、largest_before|本项处理前空闲总数、最大空闲块大小，无空闲时均为整数 0|
|requests[].result、cidr、slack|上表结果码、分配 CIDR 字符串、整数块内余量，失败时后两项为 null|

total = reserved + allocated + free。slack 包含在 allocated 中。

## 资源索引

- engine.py 提供命令行、分配计算及中文报告。
- test_engine.py 提供 unittest 测试及文档示例核验。
