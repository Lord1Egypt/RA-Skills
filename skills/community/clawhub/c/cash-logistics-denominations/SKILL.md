---
name: cash-logistics-denominations
display_name: "金库配钞最少捆数规划"
version: "1.0.0"
description: "Plan exact cash requests with bounded stock and prefer larger denominations on ties."
description_zh: "按面额、每捆张数和库存独立试算整捆配钞，列出最少捆数和剩余库存。"
---
# 金库配钞最少捆数规划

适用于金库备钞、库存复核和多个备选金额的比较。仅作配钞辅助工具，不构成最终审计结论或出库指令。
参数标记为拟议 / PENDING_POLICY_PARAM。每笔请求均从相同初始库存开始，不处理连续扣库、拆捆或实物核验。

## 使用示例

在技能目录下运行，Python 3.10+，仅需标准库。将下方 JSON 保存为 UTF-8 的 `input.json`。

```json
{
  "denominations": [
    {"id":"A","face_value":"100.00","bundle_size":100,"stock":2},
    {"id":"B","face_value":50,"bundle_size":100,"stock":3}
  ],
  "requests": [{"id":"甲","cash":25000},{"id":"乙","cash":25100}]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

示例与演示等价。甲用 A 两捆、B 一捆，剩余分别为 0、2 捆。乙无法配出，库存保持 2、3 捆。第一条命令返回 2，第二条返回 0。

- `--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md，`-h` 或 `--help` 显示帮助。
- 有效输入默认返回 0。加 `--strict-exit` 后任一 CRITICAL 返回 2，否则返回 0。参数、文件、数据或容量错误返回 1，错误写入标准错误流。

## JSON 输入

根对象仅含以下两个数组，各 1 至 32 行。所有字段必填，拒绝额外字段和重复键。

|数组|字段|含义|
|---|---|---|
|denominations|id, face_value, bundle_size, stock|编号、面额（元）、每捆张数、库存捆数|
|requests|id, cash|编号、请求金额（元）|

id 为 1 至 64 个 ASCII 字母、数字、下划线、短横线或 U+4E00 至 U+9FFF 汉字，各数组内区分大小写且唯一。
数值接受 JSON 数字或普通十进制字符串，最长 64 字符，上限含 10^18。仅可用可选负号、ASCII 数字和可选小数部分，拒绝指数、布尔值和非有限值。负零归零，允许小数尾零。

## 规则与边界

|检查|小于|等于|大于|
|---|---|---|---|
|面额、每捆张数与零比较|无效|无效|允许|
|库存、请求与零比较|无效|零库存可用，零请求用零捆|允许|
|请求与库存总额比较|检查能否凑整|用尽库存|无法配出|

张数和捆数必须为整数，金额必须是分的整数倍。每捆金额为面额乘每捆张数。
有界动态规划对库存二进制分组，按金额保留最少捆数，最后一类按差额匹配。
平局按面额降序逐项优先使用更多捆，同面额先合计比较。仍平局按面额降序、id 升序逐行优先使用更多捆。
每笔最多保留 100000 个金额状态，累计最多扫描 2000000 个状态，超限停止计算并报输入容量错误。

## JSON 输出

- 根对象含 title（标题）、policy（参数标记）、disclaimer（辅助说明）、results（按请求顺序排列）。
- results 每项含 id、cash、status、code、min_bundles、items。精确配出时为 OK、EXACT 和最少捆数。无法配出时为 CRITICAL、UNREACHABLE 和 null，所有使用量为零。
- items 按面额降序、id 升序列出 id、face_value、bundle_size、bundle_value（每捆金额）、stock、used（使用捆数）、unused（剩余捆数）、subtotal（使用金额）。
- 金额均为 ROUND_HALF_UP 保留两位小数的元字符串，计数为 JSON 整数（无解时的 min_bundles 除外）。

## 资源索引

- `engine.py` 提供离线计算与中文报告。
- `test_engine.py` 覆盖边界、穷举对照与命令行验证。
