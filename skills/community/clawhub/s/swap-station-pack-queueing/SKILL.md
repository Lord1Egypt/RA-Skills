---
name: swap-station-pack-queueing
display_name: "换电站电池周转与排队测算"
version: "1.0.0"
description: "Replay offline swap and recharge queues and find the smallest feasible pack candidate."
description_zh: "按到站和亏电包归还时间回放换电与充电，筛选满足等待和未服务上限的最小候选库存。"
---
# 换电站电池周转与排队测算

用于离线容量比选、换电工位及充电排程复核。全部调度规则及阈值均为 **拟议 / PENDING_POLICY_PARAM**。
仅作辅助测算，须经专业复核，不构成最终审计或配置结论。演示数据为虚构情景。

## 使用示例

从仓库根目录执行，需 Python 3.10+，仅使用标准库。

```text
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input plan.json --format json --strict-exit
```

--demo 与 --input 文件路径必选其一。--format 可选 json 或 md，默认 md。
-h 或 --help 查看帮助。正常返回 0，--strict-exit 遇 CRITICAL 返回 2（演示命中），
仅 WARNING 仍返回 0。参数或输入无效返回 1，错误写入标准错误。

plan.json 示例（UTF-8，可带 BOM）如下。

```json
{
  "bays": 1, "chargers": 1, "swap_minutes": 2, "charge_minutes": 5,
  "close_minute": 12, "max_wait": 2, "max_unserved": 0,
  "candidates": [3, 2],
  "returns": [{"id":"R","minute":1}],
  "arrivals": [{"id":"A","minute":0},{"id":"B","minute":1},{"id":"C","minute":4}]
}
```

2 包方案的 B 等待 5 分钟。3 包方案三车分别在 0、2、6 开始换电，最大等待 2，最小达标包数为 3。

## 输入约定

所有字段必填，禁止额外字段及重复键。数值可用 JSON 数或同形字符串，范围 0 至 10^15，
最多六位小数，整数允许全零小数部分。拒绝指数、前导加号、多余前导零、空白、布尔值和非有限数。
零统一为 0。时间均为同一起点的分钟偏移。

|字段|约束及含义|
|---|---|
|bays、chargers|正整数，换电工位数、充电机数|
|swap_minutes、charge_minutes|正数，单次换电、单包充电时长|
|close_minute|正数，换电完成截止时刻|
|max_wait|非负数，已服务车辆最大等待上限|
|max_unserved|非负整数，未服务车辆上限，至多为到站数|
|candidates|1 至 100 个互异正整数，顺序不限，每项为总包数，至少覆盖 returns 数量|
|arrivals|1 至 10000 条到站记录，每车换一包|
|returns|0 至 10000 条期初尚未归还的亏电包记录，每条一包|

两类记录均仅含 id 和 minute。id 为 1 至 64 个可打印字符的字符串，首尾无空白，
全局区分大小写且唯一。minute 在 0 至 close_minute 之间（含端点），各数组内非递减。

## 调度及边界

以 Decimal、50 位精度和 ROUND_HALF_UP 运行，输入精度内精确加减，无中间取整。
初始满电包数为总包数减 returns 条数。每次换电开始占一工位并取一满电包，
结束释放工位并自动归还一亏电包，无需在 returns 重报。车辆和充电均先到先服务，
同刻按原数组顺序，预登记归还先于同刻换电归还。各设备同类等速且初始空闲。

|判定|结果|
|---|---|
|到站、工位释放和满电包可用|三者均满足即开始，允许同刻复用，等待从到站算到开始|
|换电结束 ≤ 截止|计为已服务，充电可跨截止继续|
|换电结束 > 截止|该车及后续均未服务，不占包、不生成归还|
|最大等待 > max_wait|WAIT_LIMIT，无已服务车时最大等待按 0 计|
|未服务数 > max_unserved|UNSERVED_LIMIT|
|两项均低于或等于上限|达标，按包数升序逐一比较，取最小达标候选|

等待上限仅用于事后比较，车辆不会中途离队。未建模电池兼容性、功率共享、故障和随机到站。
结果仅适用于给定候选及回放窗口，增加库存也可能让更多长等待车辆得到服务。

## 输出

JSON 数值均为无指数、无小数尾零的字符串。Markdown 按相同口径展示参数、方案和逐笔排程。

- title、policy、disclaimer 为标题、拟议标记、辅助工具声明。
- parameters 含 bays、chargers、swap_minutes、charge_minutes、close_minute、max_wait、max_unserved。
- candidates 按库存升序列出 packs、served、unserved、max_wait（实测最大等待）、feasible（布尔）、
  violations（上述超限代码数组，达标为空）。
- minimum_packs 为最小达标包数，无解为 null。replay_packs 为回放包数，无解时取最大候选，否则取最小达标值。
- vehicles 按到站顺序列出 id、arrival、start、end、wait，未服务时后三项为 null。
- charges 按归还顺序列出 id、source（return 为预登记，swap 为换电车辆）、returned（归还）、start、end（充电起止）。
- alerts 为含 level、code、message 的数组。无解报 CRITICAL / NO_FEASIBLE_CANDIDATE，
  最小达标方案仍有未服务车辆报 WARNING / UNSERVED，其余为空。单个落选方案仅列超限项。

## 资源索引

- engine.py 提供输入校验、回放、候选比较及报告。
- test_engine.py 提供标准库单元测试与命令行验证。
