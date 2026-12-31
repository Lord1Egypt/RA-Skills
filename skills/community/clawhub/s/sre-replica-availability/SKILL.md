---
name: sre-replica-availability
display_name: "多副本可用性共因失效测算"
version: "1.0.0"
description: "Compute k-of-n availability and single-replica improvement under a shared outage."
description_zh: "根据副本独立在线概率和共因中断概率，测算至少 k 个在线的概率与逐个替换增益。"
---
# 多副本可用性共因失效测算

用于冗余方案评审、共因故障分析和副本改造排序。仅供辅助测算，不构成最终审计结论或可用性承诺。
在线数要求和可用性目标均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录使用 Python 3.10+。将下列假设场景保存为 `case.json`。

```json
{
  "replicas": [
    {"id": "A", "up": "0.9"},
    {"id": "B", "up": "0.8"}
  ],
  "common_outage": "0.1",
  "k": 1,
  "target": "0.88"
}
```

```text
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

示例文件的独立达标概率为 0.98，综合可用性为 0.882，单独替换任一副本均增加 0.018，无预警，退出 0。
内置演示含一个独立在线概率为 1 的副本，综合可用性为 0.9978004，低于拟议目标 0.999。

- `--demo` 与 `--input <path.json>` 必选其一。输入为 UTF-8 JSON，可带 BOM。
- `--format json|md` 默认 json。使用 `-h` 或 `--help` 查看帮助。
- 正常报告默认退出 0。指定 `--strict-exit` 后，含 CRITICAL 退出 2，其余退出 0。无效输入或参数向标准错误输出提示，退出 1。

## 输入结构

仅接受下表字段，禁止重复键。数值可用 JSON 数字或普通十进制字符串，整数部分 1 至 64 位，可带负号和 1 至 32 位小数。
禁止布尔值、空白、指数和非有限值。负零归零。概率范围均为闭区间 [0,1]。

|字段|含义|
|---|---|
|replicas|必填，1 至 200 个副本对象，容量限制用于控制计算资源|
|replicas[].id|必填，区分大小写的唯一字符串，1 至 64 个 Unicode 字母、数字、下划线、点或短横线|
|replicas[].up|必填，无共因中断时的独立在线概率|
|common_outage|必填，整个副本组同时中断的概率|
|k|必填，1 到副本总数之间的整数，允许整数等值小数|
|target|可选，最低综合可用性，省略时不比较目标|

## 计算与边界

初始仅在线数 0 的质量为 1。依次对在线概率 p 更新每个在线数 j 的质量，
新值为旧值 M[j] × (1−p) + M[j−1] × p，越界质量取 0。
对 j ≥ k 求和，再乘 (1−common_outage) 得综合可用性 A。
逐项假设该副本的 up 提至 1，其他条件保持不变。绝对增益为共因存活概率乘该副本离线概率，再乘其余副本恰有 k−1 个在线的概率。
各次替换独立评估，增益不可直接相加。

|未舍入条件|结果|
|---|---|
|A = 0|CRITICAL / UNREACHABLE，可与低于目标同时出现|
|A < target|CRITICAL / BELOW_TARGET|
|A = target 且 A > 0|WARNING / AT_TARGET|
|A > target 或省略目标且 A > 0|无预警|

## 输出结构

JSON 对象含以下字段，Markdown 以中文摘要和表格呈现相同信息。

- title、policy、disclaimer 为标题、拟议标记、辅助测算声明字符串。
- k 为整数，common_outage 和 target 为十进制字符串，未设目标时 target 为 null。
- independent_mass 为无共因中断时在线数 0 至 n 的概率字符串数组。
- independent_availability、availability 分别为无共因中断时的达标概率和综合可用性字符串。
- replacements 按输入顺序列出对象，id、up 为原标识和概率字符串，gain、availability_if_perfect 为绝对增益和替换后综合可用性字符串。
- alerts 为对象数组，每项含 level、code、message 三个字符串，无预警时为空数组。

计算结果仅在输出时按 ROUND_HALF_UP 保留 12 位小数，分布显示值之和可能有尾差。输入概率按原精度回显，零统一为 0。
假设同一观察窗口、共因中断使全部离线、其余情形各副本独立。局部相关失效、修复时间和切换延迟需另行评估。

## 资源索引

- `engine.py` 提供命令行和内置演示。
- `test_engine.py` 提供标准库单元测试和命令行验证。
