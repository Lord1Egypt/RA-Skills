---
name: ship-trim-moments
display_name: "船舶移载纵倾变化核算"
version: "1.0.0"
description: "Sum signed shift moments, predict end drafts and check measured readings."
description_zh: "汇总纵向移载力矩，按支点分配吃水变化并核对艏艉读数。"
---
# 船舶移载纵倾变化核算

适用于排水量不变、支点和纵倾系数固定的小变化线性估算。仅供辅助核算，不构成最终审计结论或装载、航行许可。
不验证船型参数、稳性、强度或水文条件。限值与容差均为拟议 / PENDING_POLICY_PARAM，无内置安全限值。

## 使用示例

从仓库根目录运行，Python 3.10+，仅依赖标准库。

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一。`--format` 可选 json 或 md，默认 md。
正常返回 0。启用 `--strict-exit` 后存在 CRITICAL 返回 2，仅 WARNING 仍返回 0。参数或输入无效返回 1，错误写入 stderr。
演示包含 WARNING 和 AFT_CONFLICT，严格模式返回 2。

以下为 case.json，预期严格模式返回 0，仅触发 TRIM_LIMIT 警告。

```json
{
  "fore_m": "5.2",
  "aft_m": "5.4",
  "pivot_fore_m": 60,
  "pivot_aft_m": 40,
  "mtc_tm_per_cm": 100,
  "moves": [
    {"id": "A", "tonnes": 120, "shift_m": 20},
    {"id": "B", "tonnes": 40, "shift_m": -10}
  ],
  "limit_cm": 20,
  "readings": {"fore_m": "5.08", "aft_m": "5.49", "tolerance_m": "0.01"}
}
```

合力矩 2000 t·m，纵倾由 20 cm 变为 40 cm，预测艏、艉吃水分别为 5.08 m、5.48 m。艉偏差恰为 0.01 m。

## 输入

UTF-8 JSON 对象，拒绝重复键和多余字段。数值可用普通十进制数或字符串，允许负号，整数部分 1–16 位，小数部分可省略或为 1–6 位，仅 ASCII 数字。拒绝布尔值、指数、空白及非有限值。

|字段|要求|
|---|---|
|fore_m、aft_m|初始艏、艉吃水，非负，m|
|pivot_fore_m、pivot_aft_m|支点距艏、艉的非负距离，m，和为跨度 L，L > 0|
|mtc_tm_per_cm|每厘米纵倾力矩 K，正数，t·m/cm|
|moves|1–1000 个对象，各含 id、tonnes、shift_m|
|id|唯一字符串，区分大小写，1–64 个 Unicode 字母数字、下划线、点或短横线|
|tonnes、shift_m|正重量 t，有符号纵移 m，向艉正、向艏负，绝对值不超过 L|
|limit_cm|可选，纵倾变化绝对值限值，正数，cm|
|readings|可选对象，须同时含实测 fore_m、aft_m 和绝对容差 tolerance_m，均为非负数，m|

## 规则与边界

合力矩 M = Σ(tonnes × shift_m)，纵倾变化 C = M / K（cm）。
艏变化 = −C × pivot_fore_m / (100 × L)，艉变化 = C × pivot_aft_m / (100 × L)，单位 m。
各端预测吃水 = 初始值 + 变化，负预测值拒绝。纵倾 = (艉吃水 − 艏吃水) × 100，单位 cm。
以下比较使用舍入前的量，未提供对应可选项则跳过该检查。

|比较项|小于|等于|大于|
|---|---|---|---|
|变化绝对值与 limit_cm|通过|WARNING|CRITICAL|
|各端实测减预测的绝对值与 tolerance_m|通过|通过|CRITICAL|

## 输出

JSON 数值均为十进制字符串，ROUND_HALF_UP 至最多 6 位小数，去尾零，负零转 0。各项独立舍入，显示值可能有尾差。

- title、policy、disclaimer 为名称、拟议标记和辅助工具声明。
- fore_m、aft_m、pivot_fore_m、pivot_aft_m、mtc_tm_per_cm 回显输入，span_m 为跨度。
- moves 按输入顺序列出 id、tonnes、shift_m 和 moment_tm（t·m）。total_moment_tm 为合力矩。
- initial_trim_cm、trim_change_cm、final_trim_cm 为初始纵倾、变化和最终纵倾。
- fore_change_m、aft_change_m 为两端变化，final_fore_m、final_aft_m 为两端预测吃水。
- limit_cm 回显限值。readings 含 fore_m、aft_m、tolerance_m、fore_error_m、aft_error_m，偏差为实测减预测。两项可选输入缺省时对应输出为 null。
- alerts 为数组，无异常为空。每项含 level（WARNING 或 CRITICAL）、code（TRIM_LIMIT、FORE_CONFLICT 或 AFT_CONFLICT）、message（中文说明）。

## 资源索引

- `engine.py` 提供 CLI、演示、计算和报告。
- `test_engine.py` 提供 unittest 回归测试和示例校验。
