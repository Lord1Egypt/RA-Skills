---
name: project-evm-cpi-spi-auditor
display_name: "工程与研发项目挣值管理（EVM: CPI/SPI/EAC/TCPI）成本进度偏差与完工预测审计器"
version: "1.0.0"
description: "Reconcile WBS earned value, flag CPI/SPI/TCPI risks and compare four EAC forecasts."
description_zh: "核对工程与研发项目工作包挣值、成本及进度偏差，比较四种完工预测并提示恢复风险。"
---
# 工程与研发项目挣值管理审计器

适用于同一状态日的项目月报复核、成本超支排查及剩余预算评估。本辅助工具仅供复核，不构成最终审计结论。
采用 PMBOK 挣值管理常用公式。风险阈值均为**拟议 / PENDING_POLICY_PARAM**，需由项目方确认。

## 使用示例

在本目录下运行，使用 Python 3.10+ 标准库。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input snapshot.json --format json --strict-exit
python -X utf8 engine.py --input - --format md < snapshot.json
```

最后一条使用支持输入重定向的终端。`--demo` 与 `--input` 必选其一，路径为 `-` 时读取标准输入。
`--format` 可选 json 或 md，默认 md。`-h` 或 `--help` 查看帮助。
正常生成报告返回 0，启用 `--strict-exit` 后有 CRITICAL 返回 2，仅 WARN 或无告警仍为 0。
参数、读取或输入格式错误向标准错误输出提示并返回 1。演示含成本红线和进度预警。
Markdown 明细和工作包告警均用行内代码显示 WBS 编号，保留 `A` 和 `_A_` 等编号的区别。
JSON 的 `id` 和工作包告警的 `message` 保留原始编号，不加反引号。

以下为 snapshot.json，预期无告警，项目 EV 为 50000，CPI、SPI、TCPI 均为 1，四种 EAC 均为 100000。

```json
{
  "totals": {"bac": 100000, "pv": 50000, "ev": 50000, "ac": 50000},
  "etc": 50000,
  "wbs": [
    {"id": "A", "bac": 40000, "pv": 20000, "complete_pct": 50, "ac": 20000},
    {"id": "B", "bac": 60000, "pv": 30000, "complete_pct": "50", "ac": 30000}
  ]
}
```

## 输入约定

UTF-8 JSON，允许 BOM。上述各层字段均必填，拒绝多余字段和重复键。
字段名和字符串值不得含 C0、DEL 或 C1 控制字符（U+0000–001F、U+007F–009F），转义后也不接受。
数值用普通十进制数或十进制字符串，整数部分最多 20 位，均不接受科学记数法（e 或 E）、布尔、非有限值或空白。
金额单位为元，最多 2 位小数，申报 ev 最多 10 位。负零归零。

|字段|意义及限制|
|---|---|
|totals|申报对象，bac 为正的完工预算，pv 为非负计划价值，ev 为非负挣值，ac 为实际成本|
|etc|项目自下而上估算的剩余成本，非负|
|wbs|1 至 10000 个不重复计量的叶节点，按输入顺序输出|
|wbs[].id|区分大小写的唯一编号，1 至 48 个英文字母、数字、下划线或短横线|
|wbs[].bac、pv、ac|正预算、介于 0 和预算之间（含端点）的计划价值、实际成本|
|wbs[].complete_pct|非负完成百分数，最多 6 位小数，50 表示完成一半|

## 规则与边界

叶节点 EV = BAC × complete_pct / 100，逐项累加 BAC、PV、EV、AC 后逐字段精确比对。
叶节点及项目 CV = EV − AC，SV = EV − PV，CPI = EV / AC，SPI = EV / PV。
项目 TCPI = (BAC − EV) / (BAC − AC)。项目指数一律由汇总金额计算。
仅对项目执行绩效预警，使用未舍入金额交叉相乘。下表绩效阈值均为拟议 / PENDING_POLICY_PARAM。

|条件|级别与代码|边界处理|
|---|---|---|
|完成率 > 100% 或任一 AC < 0|CRITICAL OVER_COMPLETE 或 NEGATIVE_AC|100% 和零成本允许，异常时 project 为 null，明细仅供核对|
|申报与汇总不等|CRITICAL MISMATCH_BAC、MISMATCH_PV、MISMATCH_EV、MISMATCH_AC|无容差，若无上述原始异常仍按汇总预测|
|CPI < 0.80|CRITICAL CPI_LOW|等于 0.80 仅就 CPI 发 WARN|
|0.80 ≤ CPI < 0.90|WARN CPI_WARN|等于 0.90 不触发|
|SPI < 0.90|WARN SPI_WARN|等于 0.90 不触发|
|TCPI > 1.15|CRITICAL TCPI_HIGH|等于 1.15 不触发|
|AC ≥ BAC 且 EV < BAC|CRITICAL NO_BUDGET|工作已完不触发此项|

成本红线提示在原范围和预算下难以恢复，需复核范围或预算。各项独立判断，同一 CPI 仅报最高级。
分母为零、所需指数未定义或 TCPI 剩余预算非正时，相应结果为 null，Markdown 显示 —，未定义指数不触发比较。

|forecasts 键|EAC 公式|
|---|---|
|typical|BAC / CPI|
|atypical|AC + BAC − EV|
|composite|AC + (BAC − EV) / (CPI × SPI)|
|bottom_up|AC + ETC|

各方法 VAC = BAC − EAC。使用 Decimal，指数最多显示 6 位小数，EAC 与 VAC 分别从未舍入值按 ROUND_HALF_UP 保留至分，其他金额保留精确值。数值均输出为去除小数末尾零的普通十进制字符串。

## JSON 输出

- `policy`、`rules`、`disclaimer` 分别为拟议标记、阈值说明和辅助工具声明字符串。
- `declared` 和 `rollup` 分别为申报和汇总对象，均含 `bac, pv, ev, ac`。
- `wbs` 为明细数组，每项含 `id, complete_pct, bac, pv, ev, ac, cv, sv, cpi, spi`。
- `project` 为 null 或含 `bac, pv, ev, ac, cv, sv, cpi, spi, etc, tcpi, forecasts` 的对象。
  `forecasts` 包含上表四键，每键对应 `eac, vac` 对象，无法计算时两个值均为 null。
- `alerts` 为数组，每项含字符串 `level`（WARN 或 CRITICAL）、`code`、`message`。无告警为空数组。

仅处理单期快照，需自行确保口径一致、无父子重复计量且完成率有依据。SV 以金额衡量，不推算工期、关键路径或考核得分。

## 资源索引

- `engine.py` 提供命令行、脱敏演示及报告。
- `test_engine.py` 提供回归测试，CLI 入口在同一进程内验证。运行 `python -X utf8 -m unittest discover -s . -p "test_*.py" -v`。
- `SKILL.md` 提供字段、边界及使用示例。
