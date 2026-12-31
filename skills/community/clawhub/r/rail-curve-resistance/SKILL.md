---
name: rail-curve-resistance
display_name: "铁路曲线附加阻力核算"
version: "1.0.0"
description: "Compute sampled curve resistance and the earliest peak added force."
description_zh: "按各曲线占列车长度的比例核算附加阻力，检查重叠和零长度，定位首次采样峰值。"
---
# 铁路曲线附加阻力核算

适用于等线密度列车的曲线占长复算、线路区间冲突检查和采样峰值比较。
仅供辅助核算，不作为最终审计或行车依据。阻力常数、力限值均为拟议 / PENDING_POLICY_PARAM，须由使用方核实单位和适用性。

## 使用示例

在仓库根目录执行。将下方 JSON 保存为 input.json，或以 --input - 从标准输入读取 UTF-8 JSON。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

```json
{
  "train_length_m": "200",
  "mass_t": 800,
  "resistance_constant": 6000,
  "force_limit_n": 8800,
  "curves": [
    {"id":"A", "start_m":100, "end_m":200, "radius_m":600},
    {"id":"B", "start_m":200, "end_m":400, "radius_m":500}
  ],
  "front_positions_m": [0, 200, 300, 600]
}
```

示例在 300 m 时各占 100 m，单位阻力 11.000000 N/t，峰值 8800.000000 N，等于限值，无告警。
内置演示另采样 400 m，峰值 9600.000000 N 超过拟议限值 7000 N。

--demo 和 --input 二选一。--format 可选 json（默认）或 md（中文表格）。
正常返回 0。--strict-exit 使 CRITICAL 返回 2，仍输出报告。无效输入或参数返回 1，错误写入 stderr。

## 输入结构

仅 force_limit_n 可省略。禁止重复键或额外字段。数值允许 JSON 数字或同形字符串，
格式为 -?(0|[1-9][0-9]{0,23})([.][0-9]{1,12})?，须全串匹配。
不接受负值、布尔、指数、非有限值或空白，负零归零。位数和数组上限为实现容量限制。

|字段|约束与单位|
|---|---|
|train_length_m|列车长度 L，m，零值触发冲突|
|mass_t|质量 M，t，正数|
|resistance_constant|常数 K，N·m/t，正数|
|force_limit_n|非负拟议峰值限值，N，省略时不比较|
|front_positions_m|1 至 1000 个严格递增的非负车头里程，m|
|curves|1 至 128 个曲线对象，输入顺序不限|
|curves[].id|唯一字符串，1 至 64 个 ASCII 字母、数字、下划线或短横线，区分大小写|
|curves[].start_m、end_m|非负起止里程，m，起点大于终点无效|
|curves[].radius_m|正半径 R，m|

## 规则与边界

车头里程 x 对应车身区间 [x−L,x]，允许车尾位于里程零之前。
对每段 [a,b] 取 d = max(0,min(x,b)−max(x−L,a))。
单位阻力为各段 (K/R) × (d/L) 之和，附加力为单位阻力乘 M。直线贡献为零。

|判定|处理|
|---|---|
|车长或弧长为零|ZERO_TRAIN_LENGTH 或 ZERO_ARC_LENGTH，暂停核算|
|两正长度弧相交长度 > 0|每对报告 OVERLAP，暂停核算|
|相离或仅共端点|无重叠，零占长不列入明细|
|采样力小于、等于、大于当前最大值|依次为保留、保留首次、更新峰值|
|峰值小于或等于限值|无超限告警|
|峰值大于限值|FORCE_LIMIT，保留结果|

使用 Decimal 通分，比较前不舍入。仅在给定位置取峰值，未搜索连续线路极值，未考虑速度、坡度或非均匀载重。

## 输出结构

JSON 顶层对象包含以下字段。数值均为定点字符串，里程、长度、限值去尾零，占比、单位阻力和力按 ROUND_HALF_UP 保留六位小数。

- policy 为拟议 / PENDING_POLICY_PARAM，disclaimer 为辅助用途声明，force_limit_n 为输入限值或 null。
- alerts 为告警数组，每项含 level（CRITICAL）、code（见边界表）、message（中文说明）。
- positions 为采样数组，每项含 front_m、occupied、resistance_n_per_t、force_n。
  occupied 按曲线起点排列，每项含 id、length_m（占长）、fraction（占整车长度比例）。
- maximum 含 front_m 与 force_n。暂停核算时 positions 为空数组，maximum 为 null。

## 资源索引

- engine.py 提供命令行、示例数据与报告。
- test_engine.py 提供标准库 unittest 回归测试。
