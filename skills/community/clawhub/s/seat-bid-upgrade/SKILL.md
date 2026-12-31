---
name: seat-bid-upgrade
display_name: "客舱升舱竞价连锁分配"
version: "1.0.0"
description: "Rank adjacent upgrades by net bid, cascade vacancies and reconcile proceeds."
description_zh: "按净出价分配相邻舱空位，逐级释放原舱座位并核对增量收益。"
---
# 客舱升舱竞价连锁分配

适用于单个航段、单次批量竞价复核。仅供辅助测算，非最终审计结论或实际升舱指令。
每人占一席，假定原舱持座信息已核实。无客票或总容量数据，无法核实实际持座、适航或升舱资格。

## 使用示例

在仓库根目录用 Python 3.10+ 运行。将以下内容保存为 UTF-8 文件 input.json。

```json
{
  "cabins": [
    {"id":"Y","vacancies":2},
    {"id":"J","vacancies":0},
    {"id":"F","vacancies":1}
  ],
  "bids": [
    {"key":"A","origin":"Y","destination":"J","bid":"250.005","cost":50},
    {"key":"B","origin":"J","destination":"F","bid":700,"cost":100}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例文件先录取 B，再录取 A，最终 Y、J、F 空位分别为 3、0、0，净收益 800.01 元。
`--demo` 和 `--input 路径` 必选其一。可选 `--format json|md` 默认 md。
正常返回 0。加 `--strict-exit` 时存在 CRITICAL 返回 2（内置演示含冲突）。
参数、文件、JSON 或数据无效时返回 1，错误写入标准错误。`-h` 或 `--help` 查看帮助。

## 输入与边界

根对象仅含 cabins、bids 两个数组。所有对象字段必填，不允许多余或重复字段。

- cabins 按舱级从低到高排列，至少两项。每项 id 为唯一代码，vacancies 为非负整数空位。
- bids 可为空。每项 key 为乘客匿名键，origin、destination 为已列舱位代码，bid 为出价，cost 为置换成本，单位元。
- 代码和匿名键只接受 1 至 32 个 ASCII 字母、数字、下划线或短横线，区分大小写。
- 数值为非负十进制 JSON 数字或字符串，整数部分 1 至 24 位，可带 1 至 12 位小数。允许负零及整数值空位如 2.00。拒绝指数、布尔值、空白包裹的字符串及非有限数。

净出价须大于零（拟议 / PENDING_POLICY_PARAM）。先校验全部数据，再逐条排除冲突，其他记录继续测算。

|条件|处理|
|---|---|
|舱位未知、同舱或降舱|输入无效|
|同一 key 全局出现多次|全部排除，每条报 DUPLICATE_PASSENGER|
|向上跨过至少一舱|排除并报 SKIPPED_CABIN，可与重复告警并存|
|净额小于或等于零|NON_POSITIVE，不占位|
|净额大于零，目标空位为零|NO_VACANCY|
|净额大于零，目标空位大于零|ACCEPTED，目标减一席，原舱加一席|

从最高目标舱向下处理每对相邻舱。按 bid 减 cost 的精确值降序，同额按 key 的 ASCII 字典序升序。
仅录取项计入收益。核对总空位守恒、各段精确净收益之和等于录取总出价减总成本。
仅输出时用 ROUND_HALF_UP 保留两位小数，逐项显示值相加可能有尾差，微小正净额显示为 0.00 仍可录取。

## JSON 输出

金额均为两位小数字符串，席数为 JSON 整数。根字段如下。

- title、policy、disclaimer 为标题、拟议门槛和辅助工具声明字符串。
- alerts 为告警数组，每项含 level（CRITICAL）、code（见表）、key、origin、destination，均为字符串。
- routes 为处理顺序数组，每项含 origin、destination、available（含上级释放）、released（录取并释放数）、remaining（目标剩余）、proceeds（段净收益）、decisions。
- decisions 为该段排序后的有效申请数组，每项含 key、bid、cost、net（净额）、status（见表）。
- final_vacancies 为各舱代码到最终空位数的对象。
- totals 含 gross（录取出价）、cost（录取成本）、proceeds（增量净收益）、rounding_delta、route_delta。
  显示值满足 gross − cost + rounding_delta = proceeds = 各段 proceeds 之和 + route_delta。

## 资源索引

- `engine.py` 提供离线计算、脱敏演示和报告。
- `test_engine.py` 覆盖分配、输入校验、命令行及本页示例。
