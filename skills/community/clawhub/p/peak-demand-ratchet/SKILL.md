---
name: peak-demand-ratchet
display_name: "基本电费需量申报与超限测算"
version: "1.0.0"
description: "Compare annual demand charges using offline interval energy, contract floors, historical peaks and graduated excess rates."
description_zh: "校验全年分时电量，按合同下限、历史峰值与超限费档比较固定申报方案，定位多付月份。"
---
# 基本电费需量申报与超限测算

适用于商业用电需量申报比选、账单复算和缺测排查。全部规则、阈值与示例参数均为**拟议 / PENDING_POLICY_PARAM**。
仅作辅助测算，须由专业人员复核，不构成最终审计或结算依据。

## 使用示例

在仓库根目录使用 Python 3.10+，仅需标准库。将下方 JSON 保存为 input.json 后可执行第三条命令。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一，`--format json|md` 默认 md，`-h` 或 `--help` 显示帮助。
有效输入默认返回 0。启用 `--strict-exit` 后任何方案出现 CRITICAL 即返回 2，清洁或仅 WARNING 返回 0。参数、文件或输入无效返回 1，错误写入 stderr。

```json
{
  "year": 2025,
  "minutes": 15,
  "history_kw": [100],
  "declarations": [{"id":"A","kw":90},{"id":"B","kw":100}],
  "schedule": [{
    "from_month":1, "floor_kw":80, "rate":30, "lookback":1, "ratchet_pct":80,
    "bands":[{"up_to_pct":10,"multiplier":1},{"up_to_pct":null,"multiplier":2}]
  }],
  "intervals": [{"start":"2025-01-01T00:00","kwh":25,"repeat":35040}]
}
```

示例假设全年每段电量相同。B 年费 36000.00 元，A 每月超限 10 kW，超限费 330.00 元，年费 36360.00 元，严格模式返回 2。

## 输入契约

UTF-8 JSON 对象，可带 BOM。除 repeat 外字段全必填，拒绝重复键和未知字段。
数值可用 JSON 数字或普通十进制字符串，整数部分 1 至 18 位，小数最多 6 位，非负，负零归零。
数值拒绝布尔值、非有限值、科学计数法（含 JSON 数字与字符串）及带空白的字符串。整数允许等值小数。
字段名和字符串值均不得含 C0（U+0000 至 U+001F）、DEL（U+007F）或 C1（U+0080 至 U+009F）控制字符，JSON 转义后仍检查。允许 JSON 结构中的合法空白。

|字段|类型、单位与约束|
|---|---|
|year|整数 1000 至 9999，完整自然年，按固定本地时钟，每日 24 小时|
|minutes|全表统一的计量分钟数，60 的正整数约数|
|history_kw|数组，年初之前连续 0 至 12 个月实测峰值 kW，由旧到新，末项为上年12月|
|declarations|1 至 100 个对象，id 为 1 至 40 个 ASCII 字母、数字、下划线、连字符或基本汉字（U+4E00 至 U+9FFF），kw 为正数，二者分别唯一，全年固定|
|intervals|1 至全年时段数个对象，start 为 YYYY-MM-DDTHH:MM，kwh 为单段电量，repeat 为连续相同电量的正整数段数，默认 1，可跨月|
|schedule|1 至 12 个费表对象，from_month 从 1 起严格递增，整数至 12，持续至下一表生效前或年末|
|floor_kw / rate|费表内合同下限 kW、正单价（元/kW·月）|
|lookback / ratchet_pct|费表内回溯整数月数 0 至 12、比例 0 至 100，须同时为零或同时为正，生效时须有足够历史|
|bands|费表内 1 至 32 个对象，up_to_pct 为超出基数的累计百分比上界，正数严格递增，末档且仅末档为 null，multiplier 为正单价倍数|

## 计算与边界

|条件|处理|
|---|---|
|时段未对齐年初网格、重叠、逆序或跨出本年|输入无效|
|年首、期间或年尾缺段|CRITICAL GAP，按年初起分钟偏移列出缺口，停止计费与排名|
|完整时段|需量 = kwh × 60 ÷ minutes，取各月最大值|
|历史下限|前 lookback 月实测峰值的最大值 × ratchet_pct ÷ 100，窗口为零时下限为零|
|计费基数|申报、合同下限、历史下限三者最大值，严格高于申报时 WARNING BASE_RAISED|
|月峰值小于或等于基数|仅收基数 × 单价|
|月峰值大于基数|CRITICAL EXCESS，超出部分逐档按段宽 × 单价 × 倍数累加；恰到基数 × up_to_pct ÷ 100 的超出量时不进入下一档|
|月费高于排名首位当月费用|WARNING PREMIUM，记录正差；相等或更低记零|

Decimal 计算，基本费与累计超限费各自 ROUND_HALF_UP 到分后相加，12 个月相加为年费。
按年费升序，同费按申报 kW 升序。首位也可能超限。各月正差之和未抵扣低价月份，净差看 annual_gap。
不推断缺失电量或政策，不含电度费、税费、夏令时和逐月改报优化。输入须脱敏。

## 报告输出

Markdown 排名表、月度标题和风险提示中的方案 id 均转义下划线。例如 `_A_` 写作 `\_A\_`，渲染后可与 `A` 区分。JSON 中的 id 和提示文本保留原始下划线。

### JSON 输出

- 根对象 title、policy、disclaimer 为字符串，year、minutes 为整数，complete 为计量完整布尔值，ranking、alerts 为数组。
- ranking 缺测时为空，否则按名次列出 id、kw、annual（年费）、annual_gap（相对首位年费净差）和 months 数组。
- months 含整数 month（1 至 12）、peak_kw、floor_kw、ratchet_kw、base_kw、excess_kw，依次表示月峰值、合同下限、历史下限、计费基数和超出量。
  basic、extra、charge、premium 依次为基本费、超限费、月费和相对首位当月多付金额。kW 用去尾零十进制字符串，金额用两位小数字符串（元）。
- alerts 每项含字符串 level（WARNING 或 CRITICAL）、code（见边界表）、message（中文说明），无提示时为空。

## 资源索引

- `engine.py` 离线 CLI、演示与报告。
- `test_engine.py` 单元测试、文档样例与进程内命令行回归。测试输入在内存中构造，不创建临时文件或启动子进程。
