---
name: supply-risk-pooling
display_name: "多仓需求风险池化测算"
version: "1.0.0"
description: "Validate a shared-horizon covariance matrix, price pooled buffer savings and rank site removals."
description_zh: "校验同周期多仓需求协方差，测算集中备货的缓冲降幅、持有成本节省及逐仓移除影响。"
---
# 多仓需求风险池化测算

适用于同一物料、计量单位和需求周期的库存方案比选。仅供辅助测算，不作为最终审计结论。
服务系数及节省下限均为拟议 / PENDING_POLICY_PARAM。工具不推断服务概率，不核实样本质量，
不计运输、调拨、缺货或设施成本。节省额仅指一个周期的缓冲持有成本差。

## 使用示例

在仓库根目录运行，使用 Python 3.10+ 标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input sample.json --format json --strict-exit
```

将以下 UTF-8 JSON 保存为 sample.json，或用 `--input -` 从标准输入读取。两种方式均接受 UTF-8 BOM。

```json
{
  "site_ids": ["A", "B"],
  "horizon_days": 30,
  "covariance": [[9, 0], [0, 16]],
  "z": "1.5",
  "unit_carrying_cost": "3",
  "min_savings": 9
}
```

示例分仓缓冲 10.5，池化缓冲 7.5，减少 3，节省 9 元，等于下限，无预警，退出 0。
内置演示另含第三仓，节省 27 元，低于拟议下限 30 元，严格模式退出 2。

`--demo` 与 `--input <路径或->` 必选其一。`--format json|md` 默认 md。
正常或仅警告退出 0。出现 CRITICAL 时仅加 `--strict-exit` 才退出 2，否则退出 0。
参数、文件、JSON 或矩阵错误向标准错误输出提示并退出 1。

## 输入对象

拒绝重复键、缺项和多余字段。数值接受普通 JSON 数字或十进制字符串，整数部分 1 至 18 位，
可有负号及 1 至 12 位小数，数字限 ASCII。拒绝布尔值、非有限数及数值字符串中的空白。
所有数值字段（含矩阵元素）的 JSON 数字和数值字符串均拒绝科学计数法（e 或 E）。
仓库标识按 Python `str.isprintable()` 校验，拒绝 C0、DEL 和 C1 控制字符，即使使用 JSON 转义也拒绝。

|字段|约束|
|---|---|
|site_ids|1 至 50 个唯一可打印字符串，区分大小写，每个 1 至 64 字符，无首尾空白|
|horizon_days|所有仓共用的正整数天数|
|covariance|按 site_ids 顺序排列的同周期需求协方差方阵，单位为需求单位的平方，允许负协方差|
|z|非负服务系数|
|unit_carrying_cost|每单位缓冲在该周期的非负持有成本，元|
|min_savings|唯一可选字段，非负最低节省额，元，省略时不比较|

## 规则与边界

矩阵必须精确对称。统一放大十的十二次方后按原顺序做无分数对称消元，
每步用主元乘剩余子矩阵，减去主元列与行的外积，再除以上一非零主元（初值 1）。

|条件|处理|
|---|---|
|主元 < 0 或主元 = 0 且剩余行有非零耦合|非半正定，拒绝|
|主元 = 0 且无耦合 / 主元 > 0|跳过该行列 / 继续消元|
|节省额 < 下限 / = 下限 / > 下限|CRITICAL BELOW_TARGET / 通过 / 通过，双方均按分比较|
|精确缓冲降幅 = 0|WARNING NO_REDUCTION，可与下限预警并存。仅展示为零不触发|

分仓缓冲 S = z × Σ√Cᵢᵢ，池化缓冲 P = z × √(ΣᵢΣⱼCᵢⱼ)，降幅 R = S − P。
节省额 = R × unit_carrying_cost。移除一仓时同时删去对应行列，空集缓冲为零。
设 V 为合计方差，Vᵢ 为移除仓 i 后的合计方差。移除损失为 z × (√Cᵢᵢ + √Vᵢ − √V)。
当 z > 0 时直接比较 √Cᵢᵢ + √Vᵢ，精确相等保留输入顺序。z = 0 时全部并列。

消元使用精确整数 Decimal 运算。方差放大 10¹² 倍转为整数，根号外对应缩小 10⁶ 倍。
若两个根号内整数的乘积为完全平方数，则精确合并或抵消这两个根式。
对放大后的根式从小数点后 64 位起用整数平方根求上下界，若无法确定舍入结果或排序，则逐次加倍位数。
缓冲和金额分别从未舍入的根式计算，金额乘持有成本后才按分舍入。节省额与下限各自按分舍入后比较。
缓冲最多六位小数，金额最多两位，均用 ROUND_HALF_UP，去尾零并将负零归零。
例如 (√26 + 10) − √26 = 10，单位成本 0.0005 元时节省 0.005 元，按分为 0.01 元，达到 0.01 元下限。

## JSON 输出

顶层及逐仓对象的数值均为十进制字符串，未设置下限时 min_savings 为 null。

|字段|含义|
|---|---|
|skill_id、policy、disclaimer|技能目录名、拟议 / PENDING_POLICY_PARAM、辅助测算声明|
|horizon_days、z、unit_carrying_cost、min_savings|规范化参数，下限按分显示|
|pooled_variance|矩阵全部元素之和|
|separate_buffer、pooled_buffer、reduction、savings|S、P、R、节省额（元）|
|removal_ranking|逐仓对象数组，按未展示舍入的 reduction_lost 降序，同值按输入顺序|
|alerts|预警对象数组，每项含 level、code、message 三个字符串，无预警为空数组|

逐仓对象含 site_id（移除仓标识）、pooled_without（剩余池化缓冲）、
reduction_without（剩余降幅）、reduction_lost（R 减剩余降幅）、
savings_lost（损失降幅乘周期单位持有成本，元）。排序反映池化收益变化，不代表关仓建议。

## 资源索引

- `engine.py` 提供输入校验、测算和中英文标识的中文报告。
- `test_engine.py` 提供边界、异常输入与命令行回归测试。
