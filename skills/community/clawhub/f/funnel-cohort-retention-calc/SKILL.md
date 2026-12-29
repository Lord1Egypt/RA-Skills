---
name: funnel-cohort-retention-calc
display_name: "产品转化漏斗流失定位、留存队列矩阵（D1/D7/D30）与阶段留存拐点确定性审计器"
version: "1.0.0"
description: "Audit ordered funnels, weighted cohort retention and independent two-proportion lifts."
description_zh: "定位漏斗流失与埋点倒增，计算日月留存矩阵、末段趋势及独立分组比例差。"
---
# 使用示例

在仓库根目录运行，以下命令分别输出演示报告、严格模式 JSON 和自备文件的结果。

```text
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input sample.json --format json --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一。仅当原始路径参数恰为 `-` 时读取标准输入。要读取名为 `-` 的文件，可用 `--input ./-`、Windows 下的 `--input .\-` 或该文件的绝对路径。文件和标准输入均使用 UTF-8，可带 BOM。

`--format json|md` 默认 md，`-h` 或 `--help` 查看帮助。Markdown 在组标题、风险提示、瓶颈说明及表格中用行内代码显示组、阶段和队列标识，保留首尾下划线。风险提示和分组比较的位置也用行内代码显示。JSON 保留原始标识。

正常返回 0，输入或参数错误返回 1。启用 `--strict-exit` 后有 CRITICAL 返回 2，仅 WARN 仍为 0。演示同时含 WARN 和 CRITICAL，以上两条演示命令分别返回 0 和 2。

以下为 sample.json，严格模式返回 0。甲组最大流失发生在注册，D7 加权留存为 30%，乙组 D7 提升 10 个百分点。

```json
{
  "stages": ["访问", "注册", "激活"],
  "periods": ["D1", "D7", "D14", "D30"],
  "flat_pp": "0.1",
  "groups": [
    {"id": "甲", "counts": [1000, 600, 300], "cohorts": [
      {"id": "早批", "size": 800, "retained": [400, 240, 160, 152]},
      {"id": "晚批", "size": 200, "retained": [120, 60]}
    ]},
    {"id": "乙", "counts": [900, 650, 450], "cohorts": [
      {"id": "早批", "size": 900, "retained": [540, 360, 270, 180]}
    ]}
  ]
}
```

## 输入约束

除 `flat_pp` 外均必填。拒绝未知字段、重复键、布尔数和非有限数。

阶段、组及队列标识限 1 至 48 个字符，允许英文字母、ASCII 数字、基本汉字（U+4E00 至 U+9FFF）、下划线和短横线，区分大小写。拒绝 C0、DEL 和 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F）。仅使用脱敏代号。

人数和 `flat_pp` 可用普通 JSON 十进制数或匹配 `-?[0-9]+(?:\.[0-9]+)?` 的字符串，数值文本最长 32 字符。两种形式均拒绝科学记数法（含 e 或 E），允许负零。人数为 0 至 999999999999999 的整数，允许全零小数部分。

|字段|约束|
|---|---|
|stages|2 至 100 个唯一阶段标识，按路径排列|
|periods|至少两个观察期，取 D1、D7、D14、D30 或 M1 至 M12 的严格递增子序列，禁止混用|
|groups|1 至 100 个独立渠道或发布期，首组为基准|
|groups[].id / counts|组标识全局唯一，人数数组与 stages 等长，首项为正|
|groups[].cohorts|每组 1 至 1000 个互斥队列|
|cohorts[].id / size / retained|组内唯一标识、正规模、按 periods 对齐的非空人数数组，每项不超过规模。只可省略未观测的尾部，允许留存回升|
|flat_pp|可选，0 至 100，最多六位小数，默认 0.1，单位为百分点/天或月|

## 计算与边界

全部策略阈值（含默认值、覆盖值、末期零值与 95% 置信度）均为拟议 / PENDING_POLICY_PARAM。
内部使用 64 位有效数字的 Decimal，Z 另用整数精确计算平方比值。所有判定均使用展示舍入前的值。转化率、留存率、百分点差及区间端点、斜率、Z 与 flat_pp 均为六位定点字符串，ROUND_HALF_UP，零无负号。人数为 JSON 整数。

|条件|处理|
|---|---|
|本步小于、等于、超过前步|流失为前步减本步，依次为正、零、负。倒增触发 CRITICAL TRACKING_INCREASE，保留原始比率，整组漏斗不排名、不参与比较|
|存在正流失|最大流失人数对应的目标阶段为唯一瓶颈，并列取最早。无正流失或倒增时为 null|
|前步为零|相邻转化为 null。首步两种转化均 100%，流失为 0|
|观察不足两期|不判趋势。各期加权留存为已观测留存人数之和除以对应规模之和|
|末次已观测加权留存为零且至少两期|CRITICAL TERMINAL_ZERO，优先于趋平|
|末期非零且末段斜率绝对值小于、等于、大于 flat_pp|前两者 WARN FLAT，后者无趋势告警。斜率为本期减前期的百分点差除以实际间隔天数或月数|

## JSON 输出

- 根对象含 policy、flat_pp、confidence_pct（字符串 95）、disclaimer、periods、groups、comparisons、alerts。
- groups[] 含 id、bottleneck、funnel、matrix、curve。
  - funnel[] 含 stage、users、drop、step_pct（除以前步）、cumulative_pct（除以首步）。
  - matrix[] 含 id、size、cells，cells[] 含 period、retained、pct。未到期尾项省略。
  - curve[] 含 period、retained、base、pct、delta_pp、slope_pp。首期变化及斜率为 null，未观测期省略。
- alerts[] 含 level、code、group、at（阶段或观察期）、message。
- comparisons[] 含 base、target（组标识）、kind（step、cumulative 或 retention）、at、lift_pp、z、low_pp、high_pp、status。
  比较各目标组与首组共有的非首步转化及共有观察期加权留存。提升为目标减基准的百分点差。
  设比例为 a、b，样本量为 n、m，合并比例为 p。Z 为 (b−a)/√[p(1−p)(1/n+1/m)]。
  设基准和目标成功人数分别为 x、y，则 Z² = (yn−xm)²(n+m) / [nm(x+y)(n+m−x−y)]。
  用整数平方根截取 |Z| 到小数第七位，恢复符号后舍入到六位，恰好半个末位时向远离零的方向舍入。例如 0.0000005 和 3.0000005 分别显示为 0.000001 和 3.000001。
  非退化时，精确比较 Z² 与双侧临界值 1.95996398454005423552 的平方，严格超过时为 SIGNIFICANT，否则 NS。
  95% Wald 区间为比例差加减临界值乘 √[a(1−a)/n+b(1−b)/m]，转成百分点并截至 ±100。
  零分母为 NO_BASE，四个数值均 null。非合并方差为零时为 DEGENERATE，区间为 null，合并方差也为零时 z 为 null。

## 限制与资源索引

仅作辅助分析工具，不构成最终审计结论。输入为预聚合人数，调用方负责去重、时间顺序、观察成熟度与可比性。
队列覆盖变化会影响斜率，末段趋平只描述最后一个区间。Z 检验及区间为正态近似，小样本、极端比例和多重比较需复核。
不做因果推断、样本分流检验或用户级轨迹核验。

- `engine.py` 提供 Python 3.10+ 标准库 CLI 与内置脱敏演示。
- `test_engine.py` 提供边界、统计量及 CLI 回归测试。
