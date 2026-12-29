---
name: reservoir-sequent-peak
display_name: "水库连续亏缺调蓄容量测算"
version: "1.0.0"
description: "Estimate storage from period volumes, locate the first deficit run and flag data gaps."
description_zh: "按入库、下泄和蒸发体积递推连续亏缺，定位首次亏缺区间，检查缺期与拟议容量超限。"
---
# 水库连续亏缺调蓄容量测算

适用于等时段水量序列复核与容量方案初筛。仅作辅助测算，须人工复核，不作为最终审计或调度依据。

## 使用示例

在仓库根目录用 Python 3.10+ 运行，无第三方依赖。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input <路径>` 必选其一，`--format json|md` 默认 md，`-h` 或 `--help` 查看帮助。
输入或参数错误返回 1。成功默认返回 0，开启 `--strict-exit` 后有 CRITICAL 返回 2，仅 WARNING 或无预警返回 0。
演示第 5 期缺失，峰值 54 超过拟议容量 45，首条命令返回 2。

将以下内容保存为 UTF-8 的 input.json。第 2 至 3 期连续亏缺，第 3 期峰值为 15，恰好达到拟议容量，无预警。

```json
{
  "period_count": 4,
  "capacity": "15.00",
  "periods": [
    {"period": 1, "inflow": 60, "release": 50, "evaporation": 2},
    {"period": 2, "inflow": "42.5", "release": 50, "evaporation": 2.5},
    {"period": 3, "inflow": 48, "release": 50, "evaporation": 3},
    {"period": 4, "inflow": 70, "release": 50, "evaporation": 2}
  ]
}
```

## 输入约定

只接受下表字段，拒绝重复键、未知字段、空值及布尔值。体积统一用万立方米，按期合计，不能直接填流量。

|字段|类型与约束|
|---|---|
|periods|必填数组，1 至 100000 条对象|
|period_count|可选，统计末期，JSON 整数 1 至 100000，省略时取最后一条期号|
|capacity|可选，拟议 / PENDING_POLICY_PARAM 容量，无默认阈值|
|periods[].period|必填，JSON 整数，从 1 起，严格递增且不超过统计末期及 100000|
|periods[].inflow|必填，入库体积|
|periods[].release|必填，下泄体积|
|periods[].evaporation|必填，蒸发损失体积|

四类体积均为非负普通十进制 JSON 数字或同形字符串，整数部分 1 至 30 位，无多余前导零，
可带 1 至 12 位小数。只用 ASCII 数字，负零归零，拒绝空白、控制字符、正号、指数和非有限值。

## 规则与边界

每段初始亏缺为零。净需求 = 下泄 + 蒸发 − 入库。令 S = 上期亏缺 + 本期净需求。

|条件|处理|
|---|---|
|S < 0|期末亏缺归零，多余水量不结转|
|S = 0|恰好补足，该期不计入亏缺区间|
|S > 0|期末亏缺为 S，即使净需求为负仍计入亏缺区间|
|峰值 < 或 = 拟议容量|无超限提示|
|峰值 > 拟议容量|CRITICAL，CAPACITY_EXCEEDED|
|未提供容量|跳过容量比较|
|首部、中间或已知尾部缺期|每段缺口报 WARNING，MISSING_PERIODS，后续从零重新递推|

不插补、不跨缺口合并。缺期时峰值仅为全期所需容量下界，首次区间仅指观测记录，须补齐后复算。
不推断未指定的尾部，不循环衔接首尾，不模拟库容曲线或实际调度。

## JSON 输出

|字段|含义|
|---|---|
|title、policy、disclaimer|标题、拟议 / PENDING_POLICY_PARAM 标记、辅助工具声明，均为字符串|
|capacity|拟议容量，未提供为 null|
|peak_storage|所有观测期末亏缺的最大值|
|peak_period|首次达到正峰值的整数期号，无亏缺为 null|
|first_deficit_span|首次连续正亏缺的整数起止期号对象 `{"start":2,"end":3}`，含两端，无亏缺为 null|
|periods|按原顺序输出对象数组，每项含整数 period、净需求 net_demand、期末亏缺 deficit|
|alerts|对象数组，每项含字符串 level、code、message，缺期范围见 message，无提示为 []|

所有输出体积为十进制字符串。仅展示时用 ROUND_HALF_UP 保留至多两位小数并去尾零。
递推、区间、峰值和超限比较均用未舍入值，显示相等时仍可能超限。Markdown 展示同一测算结果。

## 资源索引

- `engine.py` 命令行入口与测算规则
- `test_engine.py` 边界、示例与命令行回归测试
- `SKILL.md` 输入输出及复核说明
