---
name: fin-sensitivity-tornado-calc
display_name: "金融与商业模型确定性单因子敏感性龙卷风图（Tornado）与多情景压力矩阵核算器"
version: "1.0.2"
description: "Rank one-at-a-time KPI swings, estimate crossings and test two-way grids with exact formula ratios and Decimal reporting."
description_zh: "从驱动项和算术公式核算基准、弹性、零点、双因子矩阵及组合情景，标记低于拟议底线的结果。"
---
# 金融与商业模型确定性单因子敏感性龙卷风图（Tornado）与多情景压力矩阵核算器

适用于收入成本模型、单位经济性、DCF/NPV 和固定净现金流的静态回收期。
仅供模型测算的辅助工具，不构成最终审计结论或投资建议。所有底线均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录使用 Python 3.10+，仅依赖标准库。将下方 JSON 保存为 UTF-8 的 case.json（可带 BOM）。

```text
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
正常输出返回 0，加 `--strict-exit` 且有 CRITICAL 时返回 2。参数、输入或运算错误均返回 1，错误写到 stderr。

```json
{
  "drivers": [
    {"id":"price","low":8,"base":10,"high":12},
    {"id":"units","low":80,"base":100,"high":120},
    {"id":"cost","low":5,"base":6,"high":7}
  ],
  "kpis": [
    {"id":"profit","formula":"(price-cost)*units-300","floor":0},
    {"id":"margin","formula":"(price-cost)/price"}
  ],
  "scenarios": {
    "bear":{"price":8,"units":80,"cost":7},
    "bull":{"price":12,"units":120,"cost":5}
  },
  "matrix":{"row":"units","column":"price","rows":[80,100,120],"columns":[8,10,12]}
}
```

与演示相同，利润 Bear、Base、Bull 依次为 -220、100、540。价格摆幅 400 排首位，保本价格为 9。
成本高端利润为 0，恰好达标。共 5 条 CRITICAL，第二条命令返回 2。

## 输入契约

根对象必填 drivers、kpis，可选 scenarios、matrix。各层拒绝重复键、额外字段及缺项。

- drivers 为 1 至 32 个对象，每项必填 id、low、base、high，可选 signed（布尔，默认 false，true 允许负值）。
  low ≤ base ≤ high 且 low < high。数量使用默认非负范围，折现率等有符号变量可显式放开。
- kpis 为 1 至 8 个对象，每项必填 id、formula，可选数值 floor。省略时该指标不做底线检查。
  驱动项和指标 ID 全局唯一，区分大小写，匹配 `[A-Za-z][A-Za-z0-9_]{0,39}`，排除 Python 关键字。
- 数值可用普通 JSON 数字或同形字符串。整数部分最多 30 位，小数部分最多 18 位，无多余前导零、正号、空白或指数。
  数值字段拒绝布尔值、非有限数和科学计数法（含 JSON 数字与字符串）。键名和字符串值均拒绝
  C0、DEL、C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括转义后解码出的字符。
  金额、期间及单位由输入方统一，利率 10% 写为 0.1。
- formula 限 512 字符、128 个非空格词元。仅支持驱动项 ID、普通十进制常量、半角空格、括号、
  一元正负号及 `+ - * / **`，按 Python 优先级。幂次只接受 0 至 60 的无符号整数字面量，可套括号。
  `x**0`、`x**(2)`、`x**60` 写法合法，`x**2.0`、`x**60.000`、`x**+2`、`x**(1+1)` 均拒绝。
  禁止调用、属性、索引及 KPI 间引用。示例 `cash/(1+rate)+cash/(1+rate)**2-investment`、
  `investment/annual_net`（回收期应保证年净流入为正）。
- scenarios 提供时必须同时含 bear、bull，各为非空的驱动项 ID 到区间内数值的映射，未指定项沿用基准。
  省略整个对象时分别取全部 low、全部 high。成本等反向因素应显式设置，名称不保证收益顺序。
- matrix 提供时必含 row、column（两个不同驱动项 ID）、rows、columns（各 2 至 20 个区间内严格递增值）。
  每格仅替换两轴变量。其他输入保持基准。

## 输出与边界

JSON 所有核算值为无指数十进制字符串，去除小数尾零，负零归零。Markdown 以表格展示，— 表示无值。

|字段|含义|
|---|---|
|policy、disclaimer|拟议参数标签、辅助工具声明|
|scenarios|bear、base、bull 各自完整的驱动项值映射|
|matrix|同输入的轴定义，未请求为 null|
|kpis|以 KPI ID 为键的对象，每项含下述五个字段|
|formula、floor|原公式和拟议底线，未指定底线为 null|
|scenarios（指标内）|bear、base、bull 对应的 KPI 输出|
|cells|先行后列的二维 KPI 值数组，无矩阵为 null|
|tornado|每个驱动项一条，含 driver、low、high、swing、break_even、floor_crossings|
|low、high|各含 input、output、delta（输出减基准）、elasticity（差额 × 基准输入 ÷ (基准输出 × 输入变化量)）|
|swing|高低端输出差的绝对值，降序，同值按 driver 升序|
|break_even、floor_crossings|分别为输出等于零、等于底线时的驱动值估计数组，升序去重，无命中为空数组，无底线时后者为 null|
|alerts|每次违规一项，含 level（CRITICAL）、kpi、location、value、floor。位置为情景名、驱动项.low/high 或 行ID=值,列ID=值|

|条件|结果|
|---|---|
|组合情景含基准、单因子端点或矩阵格输出 < floor|CRITICAL，各位置独立计数|
|输出 = floor 或 > floor|通过|
|基准输入、基准输出或输入变化量为零|该端弹性为 null|
|除零、零的零次幂、数值上溢或下溢、交点求解未收敛|停止报告并返回 1，割线初估的溢出回退规则见下文|
|任一步公式运算约分后，分子绝对值或分母超过 65536 个二进制位|停止报告并返回 1，防止嵌套乘方耗尽资源|

输入数值和公式常量按 Decimal 精确读取。每次试算时，公式内部用标准库 Fraction 保存精确分数，
包括循环小数参与的后续运算。除法按精确分母判零。完整公式结果按 ROUND_HALF_UP 舍入为 80 位有效数字的
Decimal，用于报告、底线判断和交点搜索。差额、弹性、摆幅及求解器运算也使用 80 位 Decimal。
底线比较不加容差，完整公式舍入后与底线相等即通过。

Decimal 的 Emin 为 -500，Emax 为 500。公式中间结果接近或超出指数边界时，以 112 位精度检查
Decimal 上溢和下溢，检查值不参与后续运算。可精确表示的次正规数允许通过。

例如 x 依次取 1、2、3 时，`x/3*3-x` 和 `x*3/3-x` 均恒为 0，底线为 0 时无告警，
`--strict-exit` 返回 0。x 依次取 1、10、100 时，`1/(x/3*3-x)` 和 `1/(x*3/3-x)`
均在首次试算时报 DivisionByZero，返回 1。真实的微小负值仍会触发零底线告警。

交点搜索保留恰好命中目标的采样点。低端至基准、基准至高端分别处理，各段严格跨越目标时再求一个交点。

1. 每段最多试算 2048 步，含一次割线初估。初估落在开区间外或初估计算、试算公式发生上溢或下溢时，
   保留原区间并改用二分法。进入二分阶段时，若区间严格跨过零，先试驱动值 0。
   常规采样和二分试算的运算错误仍会停止报告。
2. 试算输出等于目标时直接采纳。否则保留跨越目标的子区间，直到中点无法再细分或耗尽步数。
   取最终区间中输出残差较小的端点，残差相同时取驱动值较小者。残差指输出与目标之差的绝对值。
3. 对未直接命中的估计值，最终区间宽度须不超过估计值绝对值的 10⁻²⁴ 倍，
   且残差须不超过该段原始两个端点中较小残差的 10⁻²⁴ 倍，否则判为未收敛。
   例如 x 的低端、基准、高端为 0、0、1 时，`(x*(10**55)**2)**2-1` 的零点估计为 10⁻¹¹⁰。

交点搜索仅适合区间连续、各段单调模型，精度受上述公式舍入影响。
未采样的相切点、多个根、间断点及区间外风险无法保证识别。零点是否代表保本由 KPI 定义决定。
底线仅适用于越高越好的指标。回收期上限可将指标改为负回收期并配置对应负底线。

## 资源索引

- `engine.py` 提供命令行、示例及报告。
- `test_engine.py` 提供 unittest 回归测试及文档示例校验。
