---
name: quality-sequential-wald
display_name: "质量序贯抽样收拒边界核算"
version: "1.0.0"
description: "Find the first inclusive Wald boundary crossing for ordered binary inspections."
description_zh: "按逐件检验顺序累计坏批相对好批的对数似然比，给出首次接收、拒收位置或继续抽样提示。"
---
# 质量序贯抽样收拒边界核算

适用于按顺序记录合格与缺陷的独立伯努利抽样。参数和边界均为拟议 / PENDING_POLICY_PARAM。
仅供抽样复核辅助使用，不替代最终验收或审计结论。工具不核验样本独立性、实际顺序或方案审批状态。

## 使用示例

在仓库根目录运行，Python 3.10+，仅用标准库。将下列示例保存为 input.json。

```json
{
  "p_good": "0.2",
  "p_bad": "0.8",
  "alpha": "0.2",
  "beta": "0.2",
  "outcomes": [0, 1],
  "sample_ids": ["A", "B"]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例首件合格，累计值等于接收下界，返回 ACCEPT，first_index 为 1，退出码为 0。
演示在第 5 件拒收，严格模式返回 2。--demo 与 --input 二选一，--format 可选 json 或 md，默认 md。
输入或参数无效时错误写入标准错误并返回 1。有效输入默认返回 0，仅 --strict-exit 遇 CRITICAL 时返回 2。

## 输入 JSON

UTF-8 对象，允许 BOM，拒绝重复键、多余字段。数值可用 JSON 数字或普通十进制字符串，
最多 64 位小数，字符串须有整数部分，允许前导负号，负零按零处理。禁止布尔、空白、指数和非有限数。

|字段|规则|
|---|---|
|p_good、p_bad|必填，好批与坏批缺陷概率，0 < p_good < p_bad < 1|
|alpha、beta|必填，误拒与误收风险参数，均大于 0 且和小于 1|
|outcomes|必填，有序数组，1 至 10000 项，0 合格，1 缺陷|
|sample_ids|可选，与结果等长的唯一非空字符串数组，区分大小写，禁止首尾空白、控制符、行段分隔符及孤立代理码|

先校验全部记录。标识仅用于查重，按数组顺序计算，首件编号为 1。

## 规则与输出 JSON

累计值 llr 从 0 开始，缺陷加 ln(p_bad/p_good)，合格加 ln((1-p_bad)/(1-p_good))。
下界 lower = ln(beta/(1-alpha))，上界 upper = ln((1-beta)/alpha)。首次触界即停。
接近边界时用未取对数的似然比交叉相乘精确复核。

|条件|decision|severity|first_index|
|---|---|---|---|
|llr ≤ lower|ACCEPT 接收|OK|首次触界序号|
|lower < llr < upper 且已用完记录|CONTINUE 继续抽样|WARNING|null|
|llr ≥ upper|REJECT 拒收|CRITICAL|首次触界序号|

输出为单个对象。decision、severity 为上表字符串，first_index 为整数或 null。其余字段如下。

|字段|类型及含义|
|---|---|
|examined、defects|整数，实际累计件数和其中的缺陷件数|
|lower、upper、llr|十进制字符串，下界、上界及停止或用完记录时的累计值。仅输出按 ROUND_HALF_UP 保留最多 12 位小数并去尾零，显示相等时以判定字段为准|
|policy|字符串，拟议 / PENDING_POLICY_PARAM|
|disclaimer|字符串，仅供抽样复核辅助使用，不替代最终验收或审计结论。|

## 资源索引

- engine.py 提供命令行、判定和中文报告。
- test_engine.py 提供标准库 unittest 回归测试。
