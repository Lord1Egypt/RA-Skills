---
name: mbs-psa-pool
display_name: "抵押贷款池提前偿付推演"
version: "1.0.0"
description: "Project monthly mortgage cash flows under a capped annual prepayment ramp."
description_zh: "按月龄推演等额本息贷款池的计划还本、提前偿付与剩余本金，提示期限和概率冲突。"
---
# 抵押贷款池提前偿付推演

适用于固定月票息、同质贷款池的情景分析。所有情景参数均为拟议 / PENDING_POLICY_PARAM。
仅作辅助推演，须人工复核，不构成最终审计结论或投资建议。

## 使用示例

在仓库根目录运行，第三条命令读取下方保存为 `input.json` 的 UTF-8 示例（可带 BOM）。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

```json
{
  "pools": [
    {
      "id": "POOL-A",
      "balance": "1200.00",
      "age": 29,
      "remaining_months": 2,
      "monthly_coupon": "0.00",
      "ramp": "0.002",
      "cap": "0.06"
    }
  ]
}
```

示例首期月龄 30，计划月供 600.00 元，CPR 为 0.06，提前偿付 3.09 元，期末余额 596.91 元，次期结清。

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
正常或仅警告返回 0，演示包含严重冲突，指定 `--strict-exit` 时有 CRITICAL 返回 2，否则返回 0。
参数、文件或输入格式错误返回 1，错误写到标准错误流。`-h` 或 `--help` 查看帮助。

## 输入及边界

顶层仅含 pools 数组，含 1 至 100 个对象。下表字段均必填，禁止多余字段和重复键。
数值可用 JSON 数字或十进制字符串，整数部分 1 至 30 位，可带负号及 1 至 18 位小数。
数字仅用 ASCII 0 至 9。JSON 数字和数值字符串均拒绝科学计数法，数值字符串不能带首尾空白。
拒绝布尔值及非有限数。字段名及字符串值拒绝 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、
U+007F 至 U+009F），包括转义后解码为这些字符的情况。负零按零处理。位数及容量限制为实现边界。

|字段|含义与边界|越界处理|
|---|---|---|
|id|区分大小写的唯一字符串，1 至 64 个英文字母、数字、下划线或短横线|输入错误|
|balance|期初本金，元，非负，须为整分|输入错误|
|age|已过月数，整数 0 至 1200|输入错误|
|remaining_months|剩余月数，整数 0 至 1200|输入错误|
|monthly_coupon|月票息小数，0 至 1 含两端|输入错误|
|ramp|每增加一个月龄的年提前偿付率增量，0 至 1 含两端|CRITICAL INVALID_PROBABILITY|
|cap|年提前偿付率上限，0 至 1 含两端|CRITICAL INVALID_PROBABILITY|

正余额且剩余月数为零触发 CRITICAL TERM_EXHAUSTED。无严重冲突且余额为零触发 WARNING ZERO_BALANCE。
上述有提示的池保留空明细，其余池独立推演。

## 计算与输出

- 当期月龄 m 从 age + 1 起。CPR = min(ramp × m, cap)，达到或超过上限即封顶。
  SMM = 1 − (1 − CPR)^(1/12)。CPR 为 1 时 SMM 为 1。
- 每期按期初本金 B、剩余期数 n 和月票息 r 重算计划月供。利息为 B × r。
  r 为零时计划本金为 B / n，否则为 B × r / ((1 + r)^n − 1)。末期计划本金为 B。
  月供等于计划本金加利息。提前偿付为扣除计划本金后的余额乘 SMM。
- 为避免逐月扣减引入的误差，引擎使用上述公式的等价形式。设初始期限为 N，已推演期数为 k（从 0 起），
  S 为初始余额乘以前 k 期的月留存率连乘积，月留存率为 (1 − CPR)^(1/12)。
  零票息时计划本金和月供均为 S / N，利息为零，扣除计划本金后的余额 R = S × (N − k − 1) / N。
  正票息时令 q = 1 + r，D = q^N − 1。计划本金为 S × r × q^k / D，利息为 S × r × (q^N − q^k) / D，
  月供为 S × r × q^N / D，R = S × (q^N − q^(k+1)) / D。
  提前偿付为 R × SMM，期末余额为 R × 当期月留存率。S 乘以当期月留存率后用于下一期。
- Decimal 常规计算用 96 位有效数字，舍入模式为 ROUND_HALF_UP。金额距半分不足 10^−36 元时，
  从初始余额重新计算分子和分母，交叉相乘比较金额与半分界线。有提前偿付时将两边取十二次方，
  用各期 (1 − CPR) 的乘积计入累计留存率，只有期末余额包含当期留存率。
  比较时若出现非精确运算，且两边之差的绝对值不超过半分一侧数值的 10^(48 − p) 倍，
  则将当前精度 p 加倍后重新比较，直至能区分两边或得到精确结果。
  恰好半分向上进位，低于半分舍去。期末显示值与下期期初一致，展示舍入不参与推演。
  结清或到期即停，即使余额显示为 0.00，只要实际仍有余额且未到期就继续。各列独立舍入，相加可能有尾差。
- 例如零票息、24 期、初始余额 0.50 元、每期 CPR 均为 0.10 时，12 期累计留存率恰为 0.90。
  第 12 期期末和第 13 期期初均为 0.50 × 12 / 24 × 0.90 = 0.225 元，显示为 0.23 元。
  初始余额 158.77 元、4 期、月票息 0.016 且无提前偿付时，第 2 期期末和第 3 期期初均为
  158.77 × 1.016² / (1.016² + 1) = 80.645 元，显示为 80.65 元。
- JSON 顶层为 title（标题）、policy（参数标记）、disclaimer（复核声明）、pools 和 alerts 两个数组。
  pools 按输入顺序列出 id 和 months 数组。每行 month 为从 1 起的期次，age 为当期月龄，均为整数。
  opening、payment、interest、scheduled_principal、prepayment、closing 分别为期初余额、计划月供、
  利息、计划本金、提前偿付、期末余额，均为两位小数字符串。cpr、smm 为十八位小数概率字符串。
  alerts 每项含 id、level、code、message 四个字符串。Markdown 先列风险提示，再按池列示月表。
  风险提示和贷款池标题中的 ID 均用行内代码保留原字符，便于区分 `__A__` 和 `A` 等标识。JSON 中 ID 原样输出。
- 不含违约、费用、浮动利率或逐笔差异，情景输入不代表历史表现。

## 资源索引

- `engine.py` 运行入口与内置演示，Python 3.10+ 标准库。
- `test_engine.py` 边界、现金流及命令行回归测试。
