---
name: speculative-decode-acceptance
display_name: "推测解码接受率与加速比测算"
version: "1.0.0"
description: "Rank draft depths by expected tokens and latency using conditional acceptance probabilities."
description_zh: "按条件接受率和耗时测算每轮期望输出，比较推测解码深度并提示降速风险。"
---
# 推测解码接受率与加速比测算

适用于已有条件接受率和同口径耗时估计时的深度选型。仅作辅助测算，不代表实测性能或最终审计结论。

## 使用示例

在技能目录执行，`--demo` 和 `--input` 必选其一，`--format` 默认 `md`，可选 `json`。可用 `-h` 或 `--help` 查看帮助。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json
```

`input.json` 示例与内置模拟场景数值一致。

```json
{
  "conditional_acceptance": [0.9, "0.8", 0.5],
  "draft_ms": 2,
  "baseline_ms": 10,
  "verify_ms_by_depth": {"1": 10, "2": 22.2, "3": 28}
}
```

深度 1、2、3 的前缀概率依次为 0.9、0.72、0.36，期望输出为 1.9、2.62、2.98。深度 1 最快，深度 2 持平，深度 3 降速。上述三条命令的退出码依次为 2、0、0。

## 输入契约

UTF-8 JSON 对象（允许 BOM），以下字段全部必填，拒绝重复或额外字段。

|字段|含义与约束|
|---|---|
|conditional_acceptance|长度 N 为 1 至 256 的数组，第 i 项为前 i−1 个均接受时第 i 个被接受的概率，闭区间 [0,1]|
|draft_ms|每个草稿 token 的耗时，正数，ms|
|baseline_ms|基线每个 token 的耗时，正数，ms|
|verify_ms_by_depth|对象，键恰为 "1" 至 "N" 的十进制深度编号，无前导零，值为该深度整轮验证耗时，正数，ms|

数值可用 JSON 数字或同格式十进制字符串，整数和小数部分各最多 36 位。拒绝布尔值、指数、非有限值、字符串内空白及控制字符。负零按零处理。

## 规则与边界

- 前缀概率 P₀ = 1，Pᵢ = Pᵢ₋₁ × 第 i 项条件接受率。
- 每轮期望输出 E_d = 1 + Σᵢ₌₁…d Pᵢ。首次拒绝补一个纠正 token，全接受则补一个奖励 token。
- 单轮耗时 T_d = d × draft_ms + verify_ms_by_depth[d]。加速比 S_d = E_d × baseline_ms / T_d。
- 加速比降序，精确相等时浅层优先。以未舍入值判定，阈值为 **拟议 / PENDING_POLICY_PARAM**。

|加速比|level|开启 --strict-exit 时该行是否触发退出码 2|
|---|---|---|
|小于 1|CRITICAL|是|
|等于 1|WARN|否|
|大于 1|OK|否|

有效输入默认返回 0。开启 `--strict-exit` 后任一深度触发则返回 2，否则返回 0。参数、文件或数据无效返回 1，错误写入标准错误。

## 输出契约

JSON 顶层字段如下，Markdown 展示相同测算结果。

|字段|类型与含义|
|---|---|
|title、disclaimer|字符串，标题与辅助工具声明|
|policy、threshold_speedup|字符串，拟议 / PENDING_POLICY_PARAM 与阈值 "1"|
|draft_ms、baseline_ms|十进制字符串，输入的单 token 耗时|
|best_depth|整数，排名首位的深度，即使全部降速也返回|
|ranking|数组，按上述顺序排列的各深度结果|

每行含整数 `depth`、等级字符串 `level`，以及十进制字符串 `conditional_acceptance`（该位置条件概率）、`prefix_probability`（P_d）、`expected_tokens`（E_d）、`verify_ms`（整轮验证耗时）、`cycle_ms`（T_d）、`speedup`（S_d）。仅加速比按 ROUND_HALF_UP 保留 12 位有效数字，去掉小数末尾零。

假设草稿和验证串行，纠正或奖励的开销已计入耗时。未单独建模提前终止、批处理或并行重叠。上线前需用目标负载复核。

## 资源索引

- `engine.py` 提供离线 CLI 与内置示例。
- `test_engine.py` 验证输入、公式、排序、边界和退出码。
