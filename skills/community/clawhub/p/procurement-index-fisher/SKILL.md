---
name: procurement-index-fisher
display_name: "采购价量几何指数分解"
version: "1.0.0"
description: "Match two procurement baskets, calculate Fisher price and volume relatives, and verify spend closure."
description_zh: "按物料匹配两期采购明细，计算交叉总额、价格与数量指数，核验支出比并提示涨幅。"
---
# 采购价量几何指数分解

仅供采购分析辅助使用，不构成最终审计结论。适用于两期物料可逐项对应的复盘。
调用方负责统一币种、税费口径、规格与计量单位。工具不推断缺失价格，不补齐新增或退出物料。

## 使用示例

在仓库根目录使用 Python 3.10+。以下内容可保存为 UTF-8 文件 `case.json`。

```json
{
  "base": {
    "date": "2025-01-01",
    "items": [{"id": "耗材甲", "price": "100", "quantity": 2}]
  },
  "current": {
    "date": "2026-01-01",
    "items": [{"id": "耗材甲", "price": 105, "quantity": "4.00"}]
  },
  "warn_pct": 5,
  "critical_pct": "10"
}
```

```bash
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例文件得到价格指数 1.05、数量指数 2、支出比 2.1，闭合通过，WARN，退出 0。
内置演示包含价格持平与上涨的两项物料，整体 CRITICAL，以上两条演示命令分别退出 2 和 0。

- `--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。`-h` 或 `--help` 查看帮助。
- 有效报告默认退出 0。加 `--strict-exit` 后 CRITICAL 退出 2，OK 与 WARN 仍退出 0。
- 文件、参数或数据无效时退出 1，错误写入标准错误流，无计算报告。

## 输入约定

仅接受以下字段，禁止重复键、多余字段、空值和布尔值。

|层级|字段|规则|
|---|---|---|
|根对象|base、current|必填的基期、现期对象|
|根对象|warn_pct、critical_pct|可选价格涨幅百分数，默认 5、10，均为拟议 / PENDING_POLICY_PARAM，须满足 0 < warn_pct < critical_pct|
|每期|date|必填 YYYY-MM-DD 有效日期，基期严格早于现期|
|每期|items|必填数组，1 至 10000 项|
|每项|id|必填字符串，1 至 128 个可打印字符（按 Python `str.isprintable()`，拒绝 C0、DEL、C1 控制字符），禁止首尾空白，期内唯一，两期集合完全一致，区分大小写，顺序不限|
|每项|price、quantity|必填非负单价和数量，允许单项为零，四个交叉总额均须大于零|

所有数值接受 JSON 数字或十进制字符串。整数部分 1 至 20 位 ASCII 数字，无多余前导零。
可带小数点及 1 至 8 位小数。负零归零。禁止空白、正号、科学计数法和非有限数。

## 计算与边界

以 0、1 表示基期、现期。A、B、C、D 依次为 Σp₀q₀、Σp₁q₀、Σp₀q₁、Σp₁q₁。
两个篮子价格比分别为 B/A、D/C。价格指数 P = √(BD/AC)，支出比 S = D/A，数量指数 Q = √(CD/AB) = S/P。
使用 320 位 Decimal 精度，从交叉总额独立计算 P 和 Q。以展示舍入前的结果核验 |PQ/S − 1| ≤ 10⁻³⁰⁰，这是计算精度检查。
闭合通过时按恒等式 PQ = D/A 展示乘积，避免近似平方根相乘影响中点舍入。未通过时展示实际计算的乘积。
价格涨幅 g = (P − 1) × 100，以平方交叉乘积比较阈值，避免显示舍入改变判定。

|条件（按顺序）|level|
|---|---|
|未闭合|CRITICAL|
|g ≥ critical_pct|CRITICAL|
|warn_pct ≤ g < critical_pct|WARN|
|g < warn_pct，含降价|OK|

## JSON 输出

输出为单个对象。Markdown 展示相同口径。

|字段|类型和含义|
|---|---|
|title、policy、disclaimer|字符串，标题、拟议 / PENDING_POLICY_PARAM 标记、辅助工具声明|
|base_date、current_date|日期字符串|
|item_count|匹配项数，整数|
|warn_pct、critical_pct|生效的拟议涨幅阈值|
|totals|对象，p0q0、p1q0、p0q1、p1q1 分别为 A、B、C、D|
|base_price_relative、current_price_relative|基期篮子、现期篮子价格比|
|price_relative、volume_relative、spend_relative|P、Q、S，基期为 1|
|price_change_pct|价格涨幅 g，单位 %|
|product、closed|按上述闭合规则展示的 PQ、闭合布尔值|
|level、reason|等级字符串、中文原因字符串|

除项数外，数值均为普通十进制字符串。ROUND_HALF_UP 保留总额最多 16 位小数，其余最多 8 位小数，去掉无效尾零。
例如单项价格从 7 变为 8、数量从 200000000 变为 200000001 时，Q 恰为 1.000000005，展示为 1.00000001。
极小指数可能显示为 0。展示值相乘可能有尾差，闭合与阈值判断均在展示前完成。

## 资源索引

- `engine.py` 提供本地计算及命令行报告。
- `test_engine.py` 在同一进程内测试舍入边界、输入校验、文档示例、命令行输出与退出码。
- `SKILL.md` 说明输入输出和计算口径。
