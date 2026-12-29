---
name: lab-qc-westgard-rounding
display_name: "医学/检测实验室质控 Westgard 多规则失控判定、数值修约与仪器溯源超期审计器"
version: "1.0.0"
description: "Offline Decimal checks for QC runs, half-even rounding, outliers and calibration records."
description_zh: "按批复核质控失控信号、报告修约、组内偏差、证书有效性与记录时序。"
---
# 医学/检测实验室质控 Westgard 多规则失控判定、数值修约与仪器溯源超期审计器

仅供实验室质控辅助核验，不用于临床诊断、认可实验室签发或最终审计。
所有阈值与判定参数均为拟议 / PENDING_POLICY_PARAM，需按本地已批准规程确认。
适合单仪器、单项目、单质控水平的连续批次复核。不同水平、单位、靶值或干预前后请分别运行。

## 使用示例

在仓库根目录执行，输入源二选一，默认 Markdown。支持 `-h` 或 `--help`。
```text
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input sample.json --format json --strict-exit
```
演示含严重异常，第二条返回 2。将下例保存为 UTF-8 的 sample.json，第三条返回 0，状态 OK，CV 为 2%，Sigma 为 4.5。

```json
{
  "mean": 100, "sd": 2, "tea_pct": 10, "bias_pct": -1,
  "instrument": {"id":"I", "valid_from":"2026-01-01", "valid_until":"2026-06-01"},
  "runs": [
    {"id":"A", "tested_at":"2026-06-01T09:00:00", "recorded_at":"2026-06-01T09:01:00",
     "reviewed":true, "values":[100,104]}
  ],
  "results": [
    {"id":"S", "raw":"2.345", "reported":"2.34", "mode":"places", "digits":2},
    {"id":"T", "raw":"0.00999", "reported":"0.010", "mode":"significant", "digits":2}
  ],
  "groups": [{"id":"G", "values":[10,11,12], "q_limit":"0.6", "g_limit":"1.1"}]
}
```

## JSON 输入

仅接受示例所列字段，拒绝重复键。除标明可选外均必填。数组最多 10000 项。
id 在整个输入中唯一，ASCII 字母开头，后接至多 31 个字母、数字、下划线或短横线，禁用 NaN、Inf、Infinity（忽略大小写）。
数值用普通十进制 JSON 数或字符串，无指数、加号、前导零或空格，整数和小数各最多 12 位。
reported 为容纳进位与补零允许绝对值至 10 的 12 次方、小数至 23 位，建议用字符串保留末尾零。

|字段|约束|
|---|---|
|mean、sd|正靶均值和正标准差，与质控点同单位|
|tea_pct、bias_pct|正允许总误差和有符号偏倚，百分数用 10 表示 10%|
|instrument|id、valid_from、valid_until，单份校准或检定证书，YYYY-MM-DD，起日不晚于止日|
|runs|非空数组，每批含 id、tested_at、recorded_at、values，可选 reviewed（布尔，默认 false）|
|tested_at、recorded_at|同一当地时区 YYYY-MM-DDTHH:MM:SS，批次检测时间严格递增，记录时间与本批检测时间比较|
|runs[].values|非空非负浓度数组，按批内测量顺序排列|
|results|可选数组，默认空。每项含 id、raw、reported、mode、digits，允许有符号读数|
|mode、digits|places 对应小数位整数 0–12，significant 对应有效位整数 1–12|
|groups|可选数组，默认空。每项含 id、values（至少三个同单位有符号读数）、q_limit（大于 0 且不超过 1）、g_limit（正数）|

## 判定与边界

Z = (测量值 − mean) / sd。直接比较原始偏差，等于界限不越界。按顺序逐点检查所有规则，允许重叠，不以预警为前提，拒绝后不自动重置。

|代码|触发条件|级别与提示|
|---|---|---|
|1_2s|单点绝对 Z > 2|WARNING|
|1_3s|单点绝对 Z > 3|CRITICAL 随机或系统误差|
|2_2s|连续两点同侧均超过 2SD|CRITICAL 系统误差|
|R_4s|同批一侧 > +2SD 且另一侧 < −2SD，当前越界点配最近反向越界点|CRITICAL 随机误差|
|4_1s|连续四点同侧均超过 1SD|CRITICAL 系统误差|
|10_x|连续十点严格同侧，等于均值中断|CRITICAL 系统误差|
|EXPIRED、NOT_VALID|检测日晚于止日或早于起日，含首尾两日有效|CRITICAL|
|BACKDATED、NO_REVIEW|记录早于检测，或复核未签署|分别为 CRITICAL、WARNING|
|ROUND_VALUE、ROUND_SCALE|报告数值不符，或数值相同但小数位不符|分别为 CRITICAL、WARNING|
|DIXON、GRUBBS|对应统计量严格大于输入限值|WARNING|

CV% = 100 × sd / mean，Sigma = (tea_pct − 偏倚绝对值) / 未修约 CV%。基于给定参数，不估算实测长期性能。
Decimal 精度 128，指标按 ROUND_HALF_UP 保留 12 位小数（小值至少 12 位有效数字），去尾零，零不带负号。
报告修约仅实现 GB/T 8170 / IEEE 最近偶数模式 ROUND_HALF_EVEN，一次修约，恰半取偶。
有效位从首个非零位计，零按个位起算，进位后调整位数。固定十进制整数末尾零的有效性由 digits 指定，无法独立辨认。

Dixon 式 Q 取排序两端相邻差的较大值除以极差。Grubbs 式 G 取最大绝对离均差除以样本标准差（分母 n−1）。
全相同则两者均不适用。临界值由使用者按样本量与检验方案提供，不推断显著性或自动剔除。
误差分类仅为排查方向。ALCOA+ 仅筛查复核标记和记录先后，无法验证签名真伪、证书真实性或完整审计轨迹。

## 输出与退出码

`--format json` 输出以下对象，`--format md` 输出中文报告。数值均为定点字符串，digits 保持整数，reviewed 保持布尔。

- title、policy、disclaimer、status（最高级别 CRITICAL、WARNING 或 OK）。
- mean、sd、tea_pct、bias_pct、cv_pct、sigma、instrument（与输入同结构）。
- runs 数组含 id、tested_at、recorded_at、reviewed。points 数组含 ref（批次/从 1 起序号）、value、z。
- results 数组含 id、raw、reported、expected、mode、digits。
- groups 数组含 id、q_limit、g_limit、q、g（不适用为 null）、q_candidates、g_candidates（超限极值字符串数组，含并列，否则为空）。
- alerts 数组含 level、code、ref、message。ref 指向批次、结果、组、质控点或用 ~ 连接的两个端点。

有效输入默认返回 0，加 `--strict-exit` 且出现 CRITICAL 时返回 2。输入或参数无效返回 1，错误写入标准错误流。

## 资源索引

- `engine.py` Python 3.10+ 标准库离线引擎与脱敏演示。
- `test_engine.py` unittest 边界、输入和 CLI 回归测试。
- `SKILL.md` 本说明及可执行示例。
