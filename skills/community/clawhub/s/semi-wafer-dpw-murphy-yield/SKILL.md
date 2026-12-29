---
name: semi-wafer-dpw-murphy-yield
display_name: "半导体晶圆单片裸片数（DPW）与泊松/墨菲缺陷密度良率模型及单颗芯片成本核算器"
version: "1.0.0"
description: "Compare fixed-grid wafer counts, three defect yield models and packaged good die costs."
description_zh: "根据晶圆几何、缺陷密度及工序费用估算裸片数、良率与封装良品成本，检查曝光场与良率下限。"
---
# 半导体晶圆单片裸片数（DPW）与泊松/墨菲缺陷密度良率模型及单颗芯片成本核算器

适用于晶圆排版初估、缺陷密度敏感性分析与封装报价复核。仅供晶圆工程辅助测算，不构成最终审计结论或实际良率承诺。
曝光场上限和良率下限均为**拟议 / PENDING_POLICY_PARAM**，由输入指定，无默认值。

## 使用示例

在技能目录运行。以下 JSON 可保存为 case.json，也可用 --input - 从标准输入读取。

~~~sh
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
~~~

~~~json
{
  "cases": [{
    "id": "A-01",
    "diameter_mm": 300, "edge_exclusion_mm": 3,
    "die_x_mm": 10, "die_y_mm": 8,
    "kerf_x_mm": 0.08, "kerf_y_mm": "0.1",
    "reticle_x_mm": 26, "reticle_y_mm": 33,
    "d0_per_cm2": 0.12, "alpha": 2.5,
    "wafer_cost": 12000, "probe_cost_per_wafer": 600,
    "packaging_cost_per_die": 3.2, "final_test_yield": 0.98,
    "yield_floor": 0.8
  }]
}
~~~

示例网格计数为 771，泊松模型封装良品单价约 21.62149 元，无告警。Markdown 表格中的泊松裸片良品单价和封装良品单价分别为 17.98905863 元和 21.6214884 元。
--demo 与 --input 必须二选一。--format 可选 json（默认）或 md。-h 或 --help 查看帮助。
正常报告返回 0。加 --strict-exit 时存在 CRITICAL 返回 2，演示的越限方案触发 1 条曝光场告警和 3 条良率告警。输入或参数错误写入标准错误并返回 1。

## 输入约定

UTF-8 JSON（可带 BOM）对象仅含 cases 数组（1 至 50 项），每项仅含下表全部字段。禁止重复键。字段名和字符串值中禁止 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括转义后解码得到的控制字符。
数值接受普通十进制 JSON 数字或同形字符串，整数最多 16 位，小数最多 12 位，均只用 ASCII 数字。禁止多余前导零、数值内空白、科学计数法（含 e 或 E 的数字及数字字符串）、布尔值和非有限值。负零归零。

|字段|单位与范围（含端点）|
|---|---|
|id|区分大小写且唯一，1 至 64 字符。首字符为 ASCII 字母、数字或 U+4E00 至 U+9FFF 汉字，后续还可用点、下划线、短横线|
|diameter_mm|晶圆直径 1 至 500 mm|
|edge_exclusion_mm|单侧边缘排除 0 至 250 mm，须小于半径|
|die_x_mm、die_y_mm|裸片宽、高各 0.01 至 500 mm|
|kerf_x_mm、kerf_y_mm|相邻裸片间的 X、Y 划片道各 0 至 500 mm|
|reticle_x_mm、reticle_y_mm|拟议曝光场宽、高各大于 0 且不超过 500 mm|
|d0_per_cm2|每平方厘米缺陷数 D0 为 0 至 1000，且 D0 × A 不超过 1000|
|alpha|聚类参数大于 0 且不超过 1000000|
|wafer_cost、probe_cost_per_wafer|每片晶圆制造费、整片探针测试费各 0 至 10¹⁵ 元|
|packaging_cost_per_die|每颗送封良裸片的组装封装费 0 至 10¹⁵ 元|
|final_test_yield|终测良率 (0, 1]|
|yield_floor|拟议晶圆良率下限 [0, 1]|

## 计算规则与边界

- 可用半径 R = 直径 / 2 − 边缘排除。圆心为中央裸片中心，节距 Px、Py 分别为对应裸片尺寸加划片道。第 j 行最远纵坐标 y = |j| Py + 高 / 2。若 y ≤ R 且横向余量 b = √(R² − y²) − 宽 / 2 非负，计入 2 floor(b / Px) + 1 颗。相切计入，外沿无需额外划片道。
- 解析估算取 max(0, πR² / S − 2πR / √(2S))，S = Px × Py。只用网格整数计费。
- A = 宽 × 高 / 100（cm²，不含划片道），λ = D0 × A。poisson 为 exp(−λ)，murphy 为 ((1 − exp(−λ)) / λ)²，negative_binomial 为 (1 + λ / alpha)^(−alpha)。λ 为零时三者均取 1。
- 各模型预计良裸片数 G = 网格计数 × 晶圆良率，预计封装良品数 = G × 终测良率。裸片良品单价 = (制造费 + 探针费) / G，封装良品单价 = (裸片良品单价 + 封装费) / 终测良率。期望数量不取整。
- 几何计算使用 90 位 Decimal 工作精度。模型计算增加 floor(λ / 2) 位保护位，负二项因子 (1 + λ / alpha)^alpha 另加 30 位。以良率分子、分母直接计算数量和成本，避免对已舍入的良率再求倒数。
- λ > 0 时墨菲良率严格小于 1 / λ²。即使展示值与下限相同，仍按展示舍入前的良率判定。例如 λ = 250、下限为 0.000016 时，墨菲模型触发 YIELD_BELOW_FLOOR。
- 输出按 ROUND_HALF_UP 取有效数字，舍入中点向上进位。两种格式的解析估算和 JSON 模型值最多 40 位，Markdown 模型表格直接从工作精度取最多 10 位，去掉小数末尾的零。不可算单价在 Markdown 中显示为“不可算”。

|比较条件|小于|等于|大于|
|---|---|---|---|
|裸片任一轴与对应曝光场上限|通过|通过|RETICLE_EXCEEDED|
|各模型晶圆良率与下限|YIELD_BELOW_FLOOR|通过|通过|
|网格计数与零|不可能|NO_DIE，两个单价为 null|可分摊|

全部告警均为 CRITICAL。曝光场越限仍展示理论结果。固定方向与偏移，无旋转或最优排版搜索，忽略缺口、局部禁布区、系统性失效及额外封装损耗。

## JSON 输出

- 根对象含 title、policy、disclaimer 三个字符串，results 方案数组及 alerts 告警数组。
- 每项结果含 id、parameters（除 id 外的全部输入参数，规范十进制字符串）、usable_radius_mm、area_cm2、defect_load、gross_dpw（整数）、approx_dpw 和 models。
- models 按 poisson、murphy、negative_binomial 分组。每组含 wafer_yield、expected_kgd、expected_packaged、cost_per_kgd、cost_per_good_package，依次为晶圆良率、两阶段期望良品数与两阶段单价。除整数计数和不可算单价外，数值均为普通十进制字符串。
- alerts 无告警时为空数组。每项含 level、id、code、model、message，方案级告警的 model 为 null，良率告警填写对应模型名。

## 资源索引

- engine.py 提供命令行与内置脱敏演示。
- test_engine.py 提供几何、模型、成本、校验与退出码回归测试。
- SKILL.md 提供调用约定和可运行示例。
