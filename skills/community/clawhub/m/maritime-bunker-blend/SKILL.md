---
name: maritime-bunker-blend
display_name: "船燃换油冲洗量与达标时点"
version: "1.0.0"
description: "Estimate flushing mass, first sulfur target crossing and residual sulfur by flow stage."
description_zh: "按恒质量充分混合模型估算船燃换油所需冲洗量、首次达标时点及各阶段末硫分。"
---
# 船燃换油冲洗量与达标时点

用于换油计划测算和阶段复核。目标均为拟议 / PENDING_POLICY_PARAM。
仅为辅助估算工具，不替代实测、操作审批或最终合规审计。

## 使用示例

在仓库根目录执行。将下方 JSON 保存为 plan.json。

```bash
python -X utf8 scripts/engine.py --input plan.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

```json
{
  "mass_t": "10",
  "initial": "0.025",
  "incoming": "0.001",
  "target": "0.005",
  "stages": [
    {"id": "A", "end_h": 2, "rate_t_h": 3},
    {"id": "暂停", "end_h": "2.5", "rate_t_h": 0},
    {"id": "B", "end_h": 6, "rate_t_h": 4}
  ]
}
```

示例累计 20 t，首次达标在 B 段，约为起算后 5.479399 h，退出 0。
内置演示将末段终点改为 5 h，累计 16 t，触发 INSUFFICIENT。

- `--demo` 与 `--input <path.json>` 必选其一。UTF-8 文件可带 BOM。
- `--format json|md` 默认为 json。用 `-h` 或 `--help` 查看帮助。
- 输入或参数无效退出 1。有效报告默认退出 0。启用 `--strict-exit` 时有 CRITICAL 退出 2，其余退出 0。

## 输入字段

所有字段必填，拒绝重复键、未知字段和布尔数值。数值用普通 JSON 十进制数或十进制字符串，
整数部分 1 至 19 位，最多 18 位小数，范围 [0, 10^18]，负零归零。禁止指数、空白、正号及非有限值。

|字段|含义和约束|
|---|---|
|mass_t|回路质量 M，吨，严格大于 0|
|initial、incoming、target|初始 I、来油 F、目标上限 T，均为 [0,1] 硫质量分数，0.005 表示 0.5%|
|stages|按时间排序的数组，1 至 1000 段|
|stages[].id|区分大小写且唯一，1 至 64 个英文字母、数字、下划线、短横线或 U+4E00 至 U+9FFF 汉字|
|stages[].end_h|从 0 h 起算的累计终点，严格递增且大于 0|
|stages[].rate_t_h|本段恒定质量流量，吨/小时，0 表示停泵|

## 规则与边界

每段从前一终点开始。累计冲洗量 Q 为各段流量乘时长之和。
残余硫分为 F + (I − F) × exp(−Q/M)。首次累计量达到所需量时，
用段起点加上段初缺口除以本段正流量得到首次达标时点。恰在段末达标归本段。

|条件|结果|
|---|---|
|I ≤ T|所需量和时点均为 0，仍计算后续变化|
|I ≤ T < F|Q > M × ln((F − I)/(F − T)) 时 CRITICAL / LOST_COMPLIANCE，否则 WARNING / RISING_RISK|
|I > T 且 F ≥ T|有限冲洗不可达，CRITICAL / UNREACHABLE|
|I > T > F|所需量 M × ln((I − F)/(T − F))，计划不足为 CRITICAL / INSUFFICIENT，足量无预警|

## JSON 输出

- policy、disclaimer 为拟议标记与辅助工具声明。mass_t、initial、incoming、target 回显输入。
- required_t 为所需吨数，不可达时为 null。first_h 为首次达标小时，计划内未达标为 null。
  first_stage_id 为首次达标段 ID，起始达标或未达标为 null。
- total_t、final_residual、final_compliant 为计划总吨数、末端硫分、末端是否达标。
- stages 每项含 id、end_h、rate_t_h、throughput_t（本段吨数）、cumulative_t（累计吨数）、residual（段末硫分）、compliant（段末是否达标）。
- alerts 为空数组或含一条 level、code、message 字符串的对象数组，级别及代码见上表。
- 达标标志为布尔值。数值输出为十进制字符串，按 ROUND_HALF_UP 保留最多 18 位小数，去除小数末尾零。
  用 100 位有效数字计算，按展示前的冲洗量判断，极小非零值可能显示为 0。请以达标标志为准。

假设进出等质量、瞬时均匀混合、来油硫分恒定。未模拟管路滞留、分层和取样偏差。时点为相对时间。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库 CLI 与演示。
- `test_engine.py` 提供边界、输入校验与命令行测试。
