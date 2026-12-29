---
name: brier-reliability-split
display_name: "概率预测校准与布里尔分解"
version: "1.0.0"
description: "Check grouped binary forecasts and reconcile the Brier score with its decomposition."
description_zh: "按预测概率分组核验命中频率，分解布里尔分数并核对逐结果均方误差。"
---
# 概率预测校准与布里尔分解

适用于二元事件预测回测。仅作辅助分析，不构成最终审计结论。
只接受同组内预测概率完全相同的汇总数据。区间中点代替原始概率会改变分数。
工具不验证样本来源、独立性或统计显著性。

## 使用示例

在仓库根目录运行，需 Python 3.10+。将下列演示数据保存为 UTF-8 文件 `sample.json`。

```json
{
  "groups": [
    {"p": "0.2", "n": 10, "h": 2},
    {"p": "0.8", "n": 20, "h": 10}
  ],
  "max_brier": "0.25"
}
```

```text
python -X utf8 scripts/engine.py --input sample.json --format json
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

`--demo` 和 `--input` 必选其一，路径为 `-` 时读取标准输入。支持 UTF-8 BOM。
`--format` 可选 json（默认）或 md。输入或参数错误返回 1，错误写入标准错误流。
成功输出默认返回 0，启用 `--strict-exit` 后有 CRITICAL 返回 2，否则返回 0。

示例两组 f 分别为 0.2、0.5，g 为 0.4。R 为 0.06，S 为 0.02，U 为 0.24。
两种算法均得 0.28，超过拟议上限 0.25，触发 BRIER_LIMIT_EXCEEDED。

## 输入与边界

根对象必填非空数组 `groups`，可选 `max_brier`。每组只能且必须有 p、n、h。
每个数值可用 JSON 数字或普通十进制字符串（ASCII 数字，可带负号，小数点两侧须有数字）。
两种写法都拒绝科学计数法和非有限值。拒绝布尔、空值、重复键及多余字段。
字符串内不得有空白或控制字符（含 C0、DEL、C1），即使通过 JSON 转义写入也会拒绝。

|字段或条件|规则|
|---|---|
|p|0 ≤ p ≤ 1，以数值为唯一标识，重复即拒绝|
|n|正整数，整数形式的小数如 2.00 也可用|
|h|整数，0 ≤ h ≤ n|
|max_brier|0 到 1 含端点，拟议 / PENDING_POLICY_PARAM，省略则不检查上限|
|分数小于或等于上限|无超限提示|
|分数大于上限|CRITICAL，BRIER_LIMIT_EXCEEDED|
|精确分解值与直接分数不等|CRITICAL，RECONCILIATION_CONFLICT|

## 计算与 JSON 输出

令 N = Σn，H = Σh，f = h/n，g = H/N。各组按 n/N 加权。
使用 Decimal 通分核对，阈值比较使用未舍入值。
所有数值输出为定点字符串，去除多余小数零，负零归零。派生比率和分数按
ROUND_HALF_UP 保留最多 12 位小数，显示分项相加可能有尾差。

通分后的公共分母为 (∏n) × N³，单组时为 n⁴。计算使用局部 Decimal 上下文，
指数范围设为当前 Python 实现的 `decimal.MIN_EMIN` 至 `decimal.MAX_EMAX`。
例如单组 p = h = 0 时，n 为 1 后接 249999 或 250000 个零，两者的分数均为 0。

处理规模受可用内存和 Decimal 实现限制。令 d 为各组 n 的整数位数，w 为最大 d
加上组数的十进制位数，s 为 p 与可选上限的最大小数位数（零按 0 位计）。
所需精度 Σd + 4w + 2s + 48 不得超过 `decimal.MAX_PREC`。
精度或中间结果超出 Decimal 可处理范围时返回 1，不输出分数。

|字段|内容|
|---|---|
|title, disclaimer, policy|标题、辅助分析声明、拟议 / PENDING_POLICY_PARAM 标识|
|max_brier|输入上限，省略时为 null|
|groups|按输入顺序排列的对象数组，每项含 p、n、h、f|
|total_n, total_h, g|N、H、全局频率|
|reliability|R = Σn(p−f)²/N，越小表示校准误差越小|
|resolution|S = Σn(f−g)²/N|
|uncertainty|U = g(1−g)|
|decomposed|R−S+U|
|brier|Σ[h(1−p)²+(n−h)p²]/N|
|reconciled|舍入前两种算法是否一致，布尔值|
|alerts|数组，每项含 level（CRITICAL）、code 和中文 message，无预警时为空数组|

## 资源索引

- `engine.py` 提供命令行、输入校验、计算与报告。
- `test_engine.py` 提供标准库 unittest 回归测试。
