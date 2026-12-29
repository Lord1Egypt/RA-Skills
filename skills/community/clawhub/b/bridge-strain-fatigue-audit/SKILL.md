---
name: bridge-strain-fatigue-audit
display_name: "铁路/公路桥梁健康监测应变/挠度阈值超限与疲劳循环损伤（Miner 准则）审计器"
version: "1.0.0"
description: "Screen bridge deflection, stress, cable imbalance, sensor health and cumulative fatigue from JSON summaries."
description_zh: "基于桥梁监测摘要筛查挠度、温补应力、对称索力、传感器异常与累计疲劳损伤。"
---
# 桥梁监测摘要筛查

适用于铁路、公路桥梁 SHM 报警复核与疲劳台账核算。仅作数据辅助筛查，不构成最终审计或持证结构工程师检验签章。
所有限值、曲线及分级均为拟议 / PENDING_POLICY_PARAM，须由专业人员按项目核定。无联网、无写文件。

## 使用示例

在技能目录用 Python 3.10+ 运行。输入来源只能指定一次，必选 `--demo` 或 `--input 路径`。混用两者、重复 `--demo` 或重复 `--input`（即使路径相同）均在读取文件前退出 1。
`--format json|md` 默认 md。生成报告时写入标准输出。发生采样计数冲突或输入错误时，只向标准错误写入 `[ERROR]` 诊断，不生成报告。

|结果|默认退出码|加 `--strict-exit`|
|---|---:|---:|
|OK 或 WARN 报告|0|0|
|CRITICAL 报告|0|2|
|采样计数冲突|1|2|
|参数、文件、JSON 格式或其他输入校验错误|1|1|

只报告首个错误。先校验命令行，再读取并解析整个 JSON（含重复键、JSON 数字格式检查）。随后校验顶层字段，按 spans → gauges → cables → sensors → fatigue 的固定顺序处理，与 JSON 键的排列无关。数组按下标顺序逐项校验。每条传感器记录先检查字段和 id，再校验四个计数的类型与取值，接着检查计数关系，最后校验间断与漂移。

例如，将下方示例的 received 改为 601 后，若同时将 fatigue.C 设为 `true`，先遇到采样计数冲突，严格模式退出 2。若改为同时将 gauges[0].raw_ue 设为 `true`，先遇到应变输入错误，严格模式退出 1。两种情况在默认模式下均退出 1，且均不生成报告。

~~~text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input example.json --format json --strict-exit
~~~

演示综合 CRITICAL。将下列内容保存为 example.json，预期综合 WARN，D 为 0.8，疲劳余年和设计期内剩余均为 5，退出 0。

~~~json
{
  "spans": [{"id":"L1","span_mm":60000,"ratio":600,"live_mm":-100}],
  "gauges": [{"id":"G1","material":"steel","E_mpa":200000,"raw_ue":520,
    "temp_delta_c":10,"alpha_ue_c":12,"tension_mpa":120,"compression_mpa":100}],
  "cables": [{"id":"P1","left_kn":1050,"right_kn":950,"grade2_pct":10,"grade3_pct":15}],
  "sensors": [{"id":"S1","expected":600,"received":600,"same_run":3,"stuck_limit":30,
    "gap_s":0,"gap_limit_s":5,"drift_ue":-5,"drift_limit_ue":5}],
  "fatigue": {"C":1000000000000,"m":3,"elapsed_years":20,"design_years":100,
    "bins":[{"delta_mpa":50,"cycles":800000},{"delta_mpa":100,"cycles":700000}]}
}
~~~

## 输入约定

UTF-8 JSON（可带 BOM）。各层字段与示例完全一致，全部必填，拒绝重复键、未知键。键名和字符串值均禁止 C0、DEL、C1 控制字符（U+0000–001F、U+007F–009F），包括转义后解码得到的字符。
各数组 1 至 10000 条，无斜拉索时 cables 可为空数组。id 为全局唯一字符串，限 1 至 64 个英文字母、数字、下划线、短横线或 U+4E00 至 U+9FFF 汉字。
数值用普通十进制 JSON 数或字符串，整数部分 1 至 30 位，若有小数则为 1 至 12 位，均用 ASCII 数字。不接受布尔、非有限值、带空白或正号的数值，JSON 数和数值字符串均禁止科学计数法。整数按数值检查，允许全零小数部分。下文未说明符号时取非负值。

- spans 每跨一项。span_mm 为正跨径，ratio 为大于 1 的分母（如 600、800），live_mm 为有符号跨中活载挠度，单位 mm。
- gauges 每测点一项。material 取 steel 或 concrete。E_mpa 为正弹性模量，tension_mpa、compression_mpa 是正拉压应力限值幅值（MPa）。
  raw_ue 为相对基准的有符号微应变，temp_delta_c 为有符号温差（℃），alpha_ue_c 为线膨胀系数（με/℃）。
- cables 每对一项。left_kn、right_kn 为同步索力（kN），和须为正。百分数满足 0 < grade2_pct < grade3_pct ≤ 200。
- sensors 每通道一项。expected 为正应收次数，received 为实收次数，same_run 为最长连续同值次数，stuck_limit 为正恒值次数限值，均为整数。
  各计数通过整数和符号校验后，须满足 same_run ≤ received ≤ expected，且 same_run 与 received 同时为零或同时为正。违反任一关系即为采样计数冲突。例如仅将示例的 received 或 same_run 改为 601，严格模式退出 2。负数、非整数等格式或取值错误退出 1。
  gap_s 与 gap_limit_s 为最大缺测时长及限值（秒）。
  drift_ue 为上游按同载基线扣除温度影响后的有符号漂移（με），离线时必须为 null。drift_limit_ue 为正漂移幅值限值。
- fatigue 每次处理一个疲劳细节。C 为正 S-N 常数（配套 MPa 与循环次数），m 为 1 至 12 的整数斜率。
  0 < 已服役 elapsed_years ≤ 设计 design_years。bins 覆盖全部已服役期，正应力范围代表值 delta_mpa（MPa）严格递增，cycles 为非负整数循环数。

## 判级边界

|指标|判定|
|---|---|
|跨中挠度|绝对值 > span_mm / ratio 为 CRITICAL|
|温补应力|应变 = raw_ue − temp_delta_c × alpha_ue_c，σ = E_mpa × 应变 / 1000000。超过拉限或低于负压限为 CRITICAL|
|对称索力|绝对差 × 200 / 两侧和。超过三级为 III，超过二级且不超过三级为 II，均 CRITICAL|
|采样|实收为零判离线 CRITICAL，部分缺测 WARN|
|间断、恒值、温补漂移幅值|分别超过限值为 WARN，离线跳过恒值和漂移|
|Miner D|D < 0.8 为 OK，0.8 ≤ D < 1 为 WARN，D ≥ 1 为 CRITICAL|

其余情况 OK。每箱允许次数 N = C / Δσ^m，分箱损伤 n / N。累计分子 Σ(n × Δσ^m) 精确求和后除以 C 得 D。
按历史平均损伤速率不变估算疲劳余年 max(0, 1 − D) × elapsed_years / D，再以设计年限减已用年限封顶。
D 为零时疲劳余年未知，仅列设计余年。无原始时序处理、雨流计数或载荷预测，传感器异常不会自动剔除结构数据，须人工复核关联结果。

## 输出约定

JSON 数值均为无指数十进制字符串，去除小数尾零及负零。两种格式中的商（含温补应力）及 D > 0 时的推算余年按 Decimal ROUND_HALF_UP 展示至多 34 位有效数字。温补应变、累计分子及 D 为零时的设计余年保留精确值。判级使用未舍入的乘积和累计分子，即使显示值与限值相同也可能超限。
Markdown 汇总同一判级、检查值与分箱明细，表中标识用行内代码保留下划线等字符，JSON 中 id 保持原文。

- 顶层 title、policy、disclaimer 为标题、拟议标识、辅助声明，level 为 checks 和 fatigue 中最高等级（OK、WARN、CRITICAL）。
- checks 数组逐行含 id、metric（指标含单位）、value、limit（适用幅值上限或二级限值）、upper（三级限值）、grade（II 或 III）、level。无适用 upper 或 grade 时为 null。仅应力行另含 strain_ue。
- fatigue 含 C、m、elapsed_years、design_years、bins、numerator（累计分子）、damage（D）、level、fatigue_years（疲劳余年或 null）、remaining_years（设计期内剩余年数）。
  bins 各项含 delta_mpa、cycles、allowable_cycles、damage。

## 资源索引

- `engine.py` 提供解析、审计和报告 CLI。
- `test_engine.py` 提供边界、进程和文档示例回归测试。
