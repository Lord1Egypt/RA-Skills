---
name: tensor-padding-buckets
display_name: "张量长度分桶与填充开销优化"
version: "1.0.0"
description: "Minimize padding tokens for a sequence length histogram under a bucket limit."
description_zh: "根据长度频数和桶数上限计算连续分桶方案、最少填充量与相对单桶节省量。"
---
# 张量长度分桶与填充开销优化

用于批处理前的长度分组和词元开销比较。仅作分桶规划辅助工具，不构成最终审计结论或性能保证。
桶数上限与填充预算均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在本技能目录运行，要求 Python 3.10+，仅使用标准库。

```text
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input input.json --format json --strict-exit
```

将以下演示输入保存为 UTF-8 的 `input.json`（可带 BOM）。

```json
{
  "counts": [
    {"length": 128, "count": 8},
    {"length": 32, "count": 20},
    {"length": 48, "count": 12},
    {"length": 160, "count": 4}
  ],
  "k": 2,
  "max_padding": 500
}
```

实际词元共 2880，切点为 `["48"]`。两桶分别填充 320 和 256 个词元，合计 576，较单桶的 4160 节省 3584。
超过预算 500，状态为 `CRITICAL`，严格模式返回 2。

## 输入约定

`--demo` 与 `--input 路径` 必选其一。输出 `--format json|md`，默认 md。可选 `--strict-exit`。

|JSON 字段|约束|
|---|---|
|counts|必填非空对象数组，可乱序|
|counts[].length|正整数，作为唯一标识，换写法后重复也拒绝|
|counts[].count|该长度的序列数，正整数|
|k|正整数，最多使用的桶数|
|max_padding|可选非负整数，最优方案的总填充预算，省略时不设限|

只接受上述字段，拒绝重复键。数值可用 JSON 数字或十进制字符串，允许小数部分全为零。
数值字符串须完整匹配 `-?[0-9]+(?:\.[0-9]+)?`，可含前导零。负零归零后检查范围。
拒绝布尔值、空值、非有限值及科学计数法（JSON 数字和字符串均禁用 e/E 指数）。
数值字符串内不允许空白或控制符（含 C0、DEL、C1），转义后解码出的字符也按此规则检查。

## 规则与边界

按长度递增排序，以序列数与实际词元的前缀和计算区间开销。
半开区间 [i,j) 的填充量等于序列总数乘区间最大长度再减去实际词元数。
前 j 项分 g 桶的最小开销为所有合法 i 上，前 i 项分 g−1 桶的最小开销与末桶开销之和的最小值。
单桶直接计算。并列时按数值字典序选最小的完整切点向量。使用 Decimal 和 ROUND_HALF_UP，整数计算无须舍入。

设 n 为不同长度数。前缀和、区间开销与总填充量均不超过 n × 最大长度 × 最大序列数（单行 count）。
局部计算精度取这三个整数的十进制位数之和与 34 中的较大值，调整指数上限 Emax 至少为该精度减一。
例如，单桶的长度和序列数均为 1 后接 500000 个零时，实际词元为 1 后接 1000000 个零，填充为 0。
不另设输入位数上限，计算和输出受 Python Decimal 实现上限及可用内存限制。

|边界|结果|严格退出码|
|---|---|---|
|k 小于不同长度数|每次拆分都严格减少填充，使用 k 桶|依预算|
|k 等于或超过不同长度数|每种长度独占一桶，零填充|依预算|
|未设预算或最少填充低于预算|OK|0|
|等于预算|WARNING|0|
|高于预算|CRITICAL|2|
|无效输入或参数错误|标准错误流输出诊断|1|

非严格模式有效输入均返回 0。预算只影响提示，不改变优化结果。输入或参数错误时两种模式均返回 1，标准输出为空。

## JSON 输出

所有数值均为完整十进制整数字符串，无小数点或指数。

|字段|含义|
|---|---|
|title、policy、disclaimer|标题、拟议参数标签和辅助工具声明，均为字符串|
|status|字符串，取值见边界表|
|k、max_padding|请求桶数上限及预算，未设预算时后者为 null|
|actual_tokens|输入实际词元总数|
|one_bucket_padding、min_padding|单桶填充量与最少填充量|
|savings|前者减后者，单位为词元|
|cuts|除末桶外各桶的最大长度数组，单桶为空数组|
|buckets|升序桶对象数组，每项含 min_length、max_length、count、actual_tokens、padding，依次为最短长度、目标长度、序列数、实际词元和填充词元|

仅考虑连续分桶、桶内补至最长序列。未计设备对齐、批次容量或实测耗时。
不同长度数为 n 时，最多考察 O(k·n²) 个候选，切点向量复制与比较另需至多 O(k) 时间。

## 资源索引

- `engine.py` 提供输入校验、动态规划和报告。
- `test_engine.py` 覆盖边界、大整数、穷举对照、文档示例和命令行。测试在内存中提供输入，在当前进程检查脚本退出码。
- `SKILL.md` 给出接口和计算口径。
