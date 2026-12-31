---
name: credit-merton-distance
display_name: "企业资产违约距离测算"
version: "1.0.0"
description: "Compute Merton distance to default, implied target assets and shortfall."
description_zh: "根据资产、债务壁垒和年度参数测算违约距离，反推达到拟议目标所需的资产值。"
---
# 企业资产违约距离测算

适用于给定模型参数后的信用情景分析。仅作情景测算辅助工具，不构成最终审计结论或授信建议。
所有目标距离均为拟议 / PENDING_POLICY_PARAM，须由使用方核实。工具不估计参数、违约概率或实际违约事实。

## 使用示例

从仓库根目录运行。将下方示例保存为 UTF-8 文件 input.json。

```json
{
  "scenarios": [
    {"id":"基准","V":100,"B":"100","m":0.02,"s":"0.2","T":1,"target_distance":0},
    {"id":"压力","V":90,"B":"100","m":0.02,"s":"0.2","T":1,"target_distance":0}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

示例文件中两行目标资产值均为 100。基准距离为 0，状态 OK。压力距离为 -0.526803，缺口为 10，状态 CRITICAL。

`--demo` 和 `--input <path.json>` 必选其一。`--format json|md` 默认 md，`-h` 或 `--help` 显示帮助。
成功默认返回 0。启用 `--strict-exit` 且任一行 CRITICAL 时返回 2，仍输出完整报告。输入或参数错误返回 1，错误写入标准错误流。

## 输入约定

顶层对象仅含 scenarios 数组，长度 1 至 1000。每个对象严格包含以下字段，禁止重复键。

|字段|约束|
|---|---|
|id|JSON 字符串，区分大小写且批内唯一，1 至 64 个英文字母、ASCII 数字、汉字（U+4E00 至 U+9FFF）、下划线或连字符|
|V、B|资产值和债务壁垒，均为正，同一金额单位|
|m|年资产漂移率，可负|
|s|年资产波动率，正数|
|T|剩余年限，正数，可含小数|
|target_distance|拟议目标距离，可负，无默认值|

数值可用 JSON 数字或十进制字符串，整数部分必填，可有前导负号及小数部分，整数和小数各最多 36 个 ASCII 数字。两种形式均拒绝科学计数法。拒绝数值字符串中的空白、布尔值和非有限值。年率按小数输入，0.2 表示 20%。
id 和数值字符串均禁止 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括 JSON 转义解码后出现的控制字符。

## 公式与边界

令 L = ln(V/B)，A = (m − s²/2)T，S = s√T。
距离 D = (L + A)/S，目标资产值 R = B exp(target_distance × S − A)，缺口为 max(0, R − V)。
反推指数绝对值大于 10000 时拒绝计算。Decimal 工作精度至少 256 位，输出按 ROUND_HALF_UP 舍入。

|舍入前距离与目标比较|level|缺口|
|---|---|---|
|小于|CRITICAL|正值，显示时可能舍入为 0|
|等于|OK|0|
|大于|OK|0|

## 输出约定

JSON 顶层含 policy（拟议 / PENDING_POLICY_PARAM）、disclaimer（辅助工具声明）和 results（按输入顺序排列的数组）。
每行含 id、inputs（原始六个数值字段 V、B、m、s、T、target_distance 规范化后的对象）及以下字段。

|字段|含义|
|---|---|
|log_cushion、distance|对数缓冲 L、距离 D，最多 6 位小数|
|target_asset_value、shortfall|目标资产值 R、资产缺口，最多 2 位小数|
|level|OK 或 CRITICAL|

所有输出数值为普通十进制字符串，去除小数末尾零，负零归零。Markdown 用中文表格展示相同数据，场景列使用行内代码原样显示 id，确保 `_abc_` 与 `abc` 在渲染后仍可区分。

## 资源索引

- `engine.py` 命令行入口、演示及报告生成
- `test_engine.py` 公式、输入边界及命令行回归测试
