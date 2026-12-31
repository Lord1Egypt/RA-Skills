---
name: stream-sketch-width
display_name: "流式频数草图误差预算"
version: "1.0.0"
description: "Size a Count-Min Sketch and check counter storage against a byte budget."
description_zh: "根据流总量、加性误差限和失败概率计算草图宽深，核对计数器内存预算。"
---
# 流式频数草图误差预算

适用于非负更新流的单点频数估计选型。误差限、失败概率和内存上限均为**拟议 / PENDING_POLICY_PARAM**。
仅作辅助测算，不构成最终审计结论。仅计计数器数组，不含运行时开销。
未验证哈希独立性、计数器溢出或实际误差，也不提供多次查询的联合保证。

## 使用示例

在仓库根目录运行。以下 JSON 可保存为 `input.json`。

```json
{
  "scenarios": [
    {
      "id": "方案A",
      "stream_mass": 1000,
      "error_limit": "10",
      "failure_probability": "0.01",
      "counter_bytes": 4,
      "memory_ceiling_bytes": 5440
    }
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

`--input` 与 `--demo` 必选其一。`--format` 可选 `json` 或默认的 `md`。
输入无效时向标准错误输出诊断并返回 1。有效输入默认返回 0。
启用 `--strict-exit` 后任一方案 CRITICAL 返回 2，否则返回 0。
上例文件返回 0，宽度 272、深度 5、占用 5440 字节、剩余 0、状态 OK。演示含一项超限。

## 输入约束

UTF-8 JSON（可带 BOM）顶层对象仅含非空数组 `scenarios`。每项严格包含下表六个字段。禁止重复键。
数值接受普通 JSON 十进制数或同形字符串，整数和小数部分各最多 128 位。
两种写法均禁止科学计数法、非有限数和多余前导零。布尔值无效，负零按零处理。
字段值中的字符串不得包含空白或控制字符（包括 C0、DEL 和 C1）。JSON 结构间允许标准排版空白。

|字段|含义与边界|
|---|---|
|id|唯一且区分大小写，1 至 64 个 ASCII 字母、数字、下划线、点、连字符或 U+4E00 至 U+9FFF 汉字|
|stream_mass|流总量 M ≥ 0|
|error_limit|同单位加性误差限 A > 0|
|failure_probability|单次失败概率 0 < δ < 1|
|counter_bytes|单个计数器字节数 B，正整数|
|memory_ceiling_bytes|方案独立内存上限 C，非负整数字节|

## 规则与输出

宽度 W = ⌈e × M / A⌉，深度 D = ⌈−ln δ⌉，占用 S = W × D × B。
空流宽度和占用均为零，仅表示无需分配。宽深向上取整，占用字节按 ROUND_HALF_UP 取整。
各方案独立判断，保留原始 ID 和输入数值的精度。

|条件|status|remaining_bytes|
|---|---|---|
|S < C|OK|正数|
|S = C|OK|0|
|S > C|CRITICAL|负数，绝对值为缺口|

JSON 顶层为 `title`（标题）、`policy`（拟议标记）、`disclaimer`（辅助声明）三个字符串及
`results`（按输入顺序的对象数组）。每项含原六字段及 `width`、`depth`、`storage_bytes`、
`remaining_bytes`（C − S）、`status`。所有字段值均为字符串，数值用普通十进制并去除小数末尾零。
Markdown 表格按相同顺序展示同一组结果。方案 ID 用行内代码显示，保留下划线等原始字符，
例如 `__A__` 和 `A` 渲染后仍可区分。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库 CLI。
- `test_engine.py` 覆盖边界、输入校验、Markdown 标识、文档示例的真实文件读取和进程内 CLI 退出码。
