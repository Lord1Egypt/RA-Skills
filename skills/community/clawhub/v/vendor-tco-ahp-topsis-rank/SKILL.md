---
name: vendor-tco-ahp-topsis-rank
display_name: "采购供应商全周期 TCO 与多准则量化比选（AHP 一致性校验 / TOPSIS 贴近度）决策核算器"
version: "1.0.4"
description: "Compare vendor lifecycle costs and test AHP consistency, TOPSIS and weighted-sum rank stability offline."
description_zh: "汇总逐年成本与现值，校验判断矩阵，比较两种排名并检查权重敏感性。"
---
# 采购供应商全周期 TCO 与多准则量化比选（AHP 一致性校验 / TOPSIS 贴近度）决策核算器

适用于同币种、同期限的供应商方案比选。仅为决策辅助工具，不构成最终审计意见或采购结论。
全部项目参数、阈值及敏感性幅度均为拟议 / PENDING_POLICY_PARAM。输入须脱敏。
不核验业绩、报价真实性或招标评分表加总，不自动补税费、残值或通胀。

## 使用示例

在技能目录内使用 Python 3.10+，仅依赖标准库。将以下 UTF-8 JSON 保存为 input.json。

```json
{
  "years": 1,
  "discount_rate": "0.10",
  "criteria": [
    {"id": "npv_tco", "direction": "cost"},
    {"id": "quality", "direction": "benefit"}
  ],
  "matrix": [[1, 1], [1, 1]],
  "vendors": [
    {"id": "A", "costs": [{"year": 0, "acquisition": 100}, {"year": 1, "license_maintenance": 11}], "metrics": {"quality": 4}},
    {"id": "B", "costs": [{"year": 0, "acquisition": 198}, {"year": 1, "license_maintenance": 22}], "metrics": {"quality": 3}}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例 A、B 的折现 TCO 分别为 110.00、218.00 元，A 两项排名均第一，退出 0。
--demo 与 --input 路径二选一。--format 接受 json 或 md，默认 md。-h 或 --help 显示帮助。
输入或参数错误退出 1，诊断写入 stderr。成功生成报告默认退出 0。
--strict-exit 下存在 CRITICAL 时退出 2（内置演示），仅 WARNING 或无预警仍退出 0。

Markdown 报告在指标权重、排名表、年度成本表和敏感性列表中，将含下划线或短横线的
供应商和指标 id 排为行内代码，纯字母数字 id 直接显示。例如 `V-_X_-_Y_` 与 `V-_X-Y_`
渲染后仍可区分。JSON 中的 id 和排名对象的键始终保留原文。

## 输入结构

对象拒绝重复键、缺项与额外字段。除单项费用外均必填。
十进制量须有限且非负，默认上限 10^15、最多 12 位小数。不接受布尔值。负零按零处理。
十进制量用 JSON 数表示时可用科学计数法，按展开后的值和小数位数校验，保留小数末尾的零。
尾数为正零或负零且非负指数已抵消全部小数位时，先归零再按字段规则校验，
即使指数超出 Decimal 的指数范围也能解析。例如 0e999999999999999999、
0e1000000000000000000 和 -0e1000000000000000000 均按零处理。
剩余小数位仍受字段精度限制，例如费用可填 0.000e1，不能填 0.0000e1 或 0e-3。
字符串仅接受普通十进制写法，整数部分为 1 至 16 个 ASCII 数字，可带前导负号，
小数点后须有数字，不允许指数、空格或正号。例如费用可填 1e10，不能填 "1e10"。
years 和 year 仅接受 JSON 整数，不接受字符串、小数或指数写法。
id 为英文字母开头、后接至多 31 个英文字母、数字、下划线或短横线，区分大小写，各列表内唯一。
所有输入字段名和字符串值均拒绝 C0、DEL 和 C1 控制字符，包括 JSON 转义后还原的字符。

- years 为整数 1 至 50，discount_rate 为年折现率小数，范围 [0,1]。
- criteria 为 2 至 10 项的数组，每项含 id 和 direction（benefit 越大越好，cost 越小越好）。
  必含 npv_tco 且方向为 cost，由引擎计算。
- matrix 为按 criteria 顺序的同阶正数方阵，元素表示行相对列的重要度。对角为 1。
  互反乘积与 1 的绝对差须 ≤ 0.000001，校验后以下三角等于上三角倒数进行计算。
- vendors 为 2 至 200 项的数组。每项含 id、metrics、costs。
  metrics 对象的键必须恰为除 npv_tco 外的全部指标 id，值为十进制量。
- costs 为按 year 整数 0 至 years 连续排列的年度对象数组。各项费用以元计，最多两位小数，
  省略视为零。acquisition 采购、implementation_migration 实施迁移、license_maintenance 许可维护、
  training 培训、energy_infra 能源设施、exit_switching 退出切换。每年独立填列，不自动续费。

## 规则与边界

Decimal 基础工作精度为 64 位，输出按 ROUND_HALF_UP 舍入。设年折现率去掉小数末尾零后
有 s 位小数，成本与评分的工作精度增加 years × s 位。一般除法与开方使用有限精度。
基准及扰动权重、两项排名得分和基准报告的两项距离在舍入中点附近另做精确比较，规则见下文。
TCO 为逐年费用总和。设 F = 1 + discount_rate，第 t 年费用为 Aₜ，现值为 Aₜ / Fᵗ。
第 0 年不折现。折现 TCO 先在共同分母下精确累加，从 N₀ = A₀ 开始逐年计算
Nₜ = F × Nₜ₋₁ + Aₜ，最后只除一次，得到 N_years / F^years。
评分使用未按分舍入的折现 TCO。各供应商的分母相同，列归一化时直接使用精确分子。
年度现值和合计各自舍入，展示分项之和可能存在尾差。
例如折现率为 0.04、逐年费用为 0、1.21、0.29、0.78 时，合计 2.125 显示为 2.13。

判断矩阵以有理数保存上三角及其精确倒数。各行元素乘积的 n 次根为行几何均值，
除以所有行几何均值之和得权重 w。计算时先将各行乘积同除以最小行积，再开 n 次根。
以各行 (Aw)ᵢ/wᵢ 的均值估计 λ，下限为阶数 n。CI = (λ − n)/(n − 1)。
n 为 2 至 10 时，拟议 RI 依次为 0、0.58、0.90、1.12、1.24、1.32、1.41、1.45、1.49。
有理根按精确分数处理，其余根用整数运算求上下界。以根的下界计算权重近似值，
以 λ 的下界计算诊断值。若 λ 的界限尚不能确定是否超过 n + (n − 1) × RI × 0.10，
或十进制计算与界限判定不一致，则加倍精度重算。判定先于展示舍入，略超限时
cr 可能仍显示为 0.100000000000000000000000，应以 consistent 为准。

|条件|处理|
|---|---|
|n = 2|RI 为零，CR 记零|
|n ≥ 3 且 CR = CI / RI 小于或等于 0.10|通过|
|未舍入 CR 大于 0.10|CRITICAL AHP_INCONSISTENT，排名仅供试算|
|矩阵不合法、年份乱序或手填折现指标|输入错误|
|所有供应商各指标完全相同，含折现 TCO 相等但现金流不同的情形|WARNING NO_VARIATION，C* 取 0.5，两种方法在基准和全部扰动下均并列第一|
|任一扰动下任一方法名次变化|WARNING RANK_SHIFT|

每列除以欧氏范数得 r，全零列取 r = 0。效益取 r，成本取 1 − r，再乘对应权重。
加权和直接求和。TOPSIS 以加权列最大、最小值构成正、负理想解，欧氏距离为 D+、D-。
距离计算先对原值求差，再除以列范数并乘权重，全零列的距离贡献为零。
C* = D- / (D+ + D-)。两种得分分别按 ROUND_HALF_UP 舍入到 24 位小数后降序排名，
同分同名次，后续跳号。恰好位于中点时向上舍入，例如 1 − 5 × 10⁻²⁵ 与 1 并列。
按指标输入顺序，逐一将该项未按展示位数舍入的原权重先后分别乘 0.90 和 1.10，
每次对全部权重重新归一，各场景独立对比基准名次。折现率不参与权重的确定。
金额或距离显示相同不代表未舍入值相同。折现 TCO 即使展示到分后相同，仍可能影响排名。

基准与扰动均使用同一权重和得分舍入规则。权重及基准报告的 D+、D- 各自舍入到 12 位小数，
计算 C* 使用展示舍入前的距离。初算权重、距离或得分与相应位数的最近舍入中点 q 相差
不超过 10⁻⁵⁰ 时，用精确行积比复核，距离和得分还使用原始列值。设 gᵢ 为行积比的 n 次根，
扰动场景将被调整项的行积比乘以扰动因子的 n 次方，等价于将对应 gᵢ 乘以该因子。

- 对于第 i 项权重，比较 gᵢ 与 q × Σ gⱼ。权重比为 7∶25∶160∶8000 时，前两项
  7/8192、25/8192 分别显示为 0.000854492188、0.003051757813，等价判断重排后结果相同。
  权重比为 1317∶6250 时，第二项上调 10% 后为 6875/8192，显示为 0.839233398438。
- 对于 D+ 或 D-，设 Δᵢ 为原值与对应理想值之差，Sᵢ 为列平方和。
  比较 Σ gᵢ² Δᵢ² / Sᵢ 与 q² (Σ gᵢ)²，全零列在左侧贡献零。等权三指标中若仅一列
  有差值 33，列范数为 2 × 10¹²，则距离 0.0000000000055 显示为 0.000000000006。
- 对于 C*，比较 (1 − q)² D-² 与 q² D+²。
- 对于加权和，比较未归一化的加权和与 q 乘以权重总和。

以上比较先合并比值为有理数的同阶根式，再以有理数上下界确定差值符号，必要时加倍精度。
差值为零时进位。10⁻⁵⁰ 仅用于触发复核，同名次仍取决于最终 24 位小数得分是否相等。

## JSON 输出结构

金额、比率、权重、距离和得分均为非科学计数十进制字符串，零统一为 "0"。
金额两位，cr、closeness、weighted_sum 为 24 位，cr_limit 和 change 两位，其余 12 位。
年份和名次为整数，通过和稳定标志为布尔值。

- 根对象含 skill_id、policy、disclaimer、years、discount_rate 及下列字段。
- ahp 对象含 lambda_max、ci、ri、cr、cr_limit、consistent。
- criteria 数组按输入顺序返回 id、direction、weight。
- vendors 数组按 topsis_rank、id 升序，每项含 id、tco、npv_tco、categories（六项费用合计对象）、
  annual（每年 year、amount、pv 对象数组）、d_plus、d_minus、closeness、weighted_sum、topsis_rank、weighted_rank。
- stable 表示两个方法在全部场景中均保持名次。sensitivity 数组每项含 criterion、change（相对变化）、
  weight（调整归一后的该项权重）、topsis_ranks、weighted_ranks（供应商 id 到名次的对象）、
  topsis_stable、weighted_stable。
- alerts 为含 level、code、message 的对象数组，无预警为空数组。

## 资源索引

- engine.py 提供离线命令行与 calculate(data)。
- test_engine.py 在进程内调用命令行入口，用内存输入测试示例、边界和错误处理。
