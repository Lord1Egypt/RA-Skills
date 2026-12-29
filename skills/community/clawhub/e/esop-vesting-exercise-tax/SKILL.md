---
name: esop-vesting-exercise-tax
display_name: "员工期权/RSU 归属计划（4年/1年悬崖）、行权税负（股权激励单独计税 / AMT）与早行权核算器"
version: "1.0.0"
description: "Model monthly vesting, exercise funding, tax scenarios and after-tax proceeds for individual grants."
description_zh: "逐笔核对归属、离职行权窗口、税款和退出净收益。"
---
# 员工股权测算

适用于个人与人力资源部门核对期权、RSU、并购加速与离职窗口。仅作辅助工具，非正式税务建议或最终审计结论。
所有默认值、自定义阈值、税表及情景规则均为**拟议 / PENDING_POLICY_PARAM**。请按协议核实。

## 使用示例

在本技能目录运行 Python 3.10+，仅依赖标准库。将下方 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

--demo 与 --input 路径二选一。--format 可选 json（默认）或 md。--help 显示帮助。
正常返回 0，输入错误返回 1。加 --strict-exit 时存在 CRITICAL 返回 2，只有 WARN 仍返回 0。演示严格模式返回 2。

```json
{
  "as_of": "2026-01-01",
  "exit_date": "2029-01-01",
  "multiples": [0.5, 1, 3],
  "grants": [
    {
      "id": "A", "type": "OPTION", "regime": "NSO",
      "grant_date": "2025-01-01", "shares": 4800, "quantity": 2400,
      "strike": "2.00", "fmv": "5.00", "early": true
    }
  ]
}
```

示例严格模式返回 0。已归属 1200 股，早行权 2400 股需备款 6960.00。3 倍情景今日方案净收益 24240.00，等待净收益 21840.00。

## 输入契约

UTF-8 JSON 对象（可带 BOM）。拒绝重复键、未知字段、空值（税表末档上限除外）、非有限数和布尔代数值。
JSON 数字与数值字符串均不接受科学计数法。字段名和字符串值不得含 C0、DEL 或 C1 控制字符（即使使用 JSON 转义）。
数值为普通十进制数或对应字符串，最多 32 字符，非负。整数不带小数点。金额最多两位小数，同一输入使用同一货币。
比例按百分数给出，比例与倍数最多六位小数。日期均为 YYYY-MM-DD，推算日期也须在公历 1 至 9999 年内。

|顶层字段|约束或默认值|
|---|---|
|as_of / exit_date|必填，估值日 ≤ 退出日|
|multiples|必填，1 至 100 个互异的 0 至 1000 倍数，按输入顺序计算|
|grants|必填，1 至 100 笔独立授予|
|ordinary_pct / amt_pct / gain_pct|可选，0 至 100，默认分别 30、26、20|
|amt_buffer|可选，AMT 调整额缓冲金额，默认 0.00，最高 10^12|
|prc_brackets|可选，2 至 20 个 [累计金额上限,边际税率]，正上限严格递增且 ≤ 10^12，末档为 [null,45]，税率从 3 严格递增到 45|

默认拟议税表为 `[[36000,3],[144000,10],[300000,20],[420000,25],[660000,30],[960000,35],[null,45]]`。

|每笔 grants 字段|约束或默认值|
|---|---|
|id|必填，唯一且区分大小写，ASCII 字母开头，限字母、数字、下划线和短横线，共 1 至 32 字符|
|type / regime|必填，OPTION 选 PRC、NSO 或 ISO，RSU 选 PRC 或 ORDINARY|
|grant_date|必填，授予日不晚于估值日|
|shares / quantity|必填，授予总股数与拟测算股数，整数，1 ≤ quantity ≤ shares ≤ 10^12|
|fmv / strike|今日公允单价必填，行权单价仅 OPTION 必填且大于 0，两者最高 10^12|
|early|仅 OPTION 可选，布尔值，默认 false，true 假设协议允许提前购买未归属股|
|weights_pct|可选，1 至 10 年，年度比例合计 100，默认 [25,25,25,25]，后重可用 [10,20,30,40]|
|cliff_months|可选，整数 0 至 总年数×12，默认 12|
|pauses|可选，默认空数组，最多 100 组 [起月,止月]，含端点，按时间递增不重叠，整数 1 至 240，开始时尚未完成计划|
|ma|可选，含 mode（single 或 double）与 date（并购日 ≥ 授予日）|
|termination|可选，离职日 ≥ 授予日，可为未来计划日，假设符合双触发离职条件|
|ptew_days|仅已填 termination 的 OPTION 可选，整数 0 至 3650 个自然日，默认 90|

## 确定性规则与边界

每月取授予日对应日，短月截至月末，后续恢复原日。暂停按自授予起的日历月序号计，暂停几个月就延长几个月。
累计比例按完整服务年的权重加当年权重乘已服务月数除以 12。累计股数一次 ROUND_HALF_UP 至整数，金额按分 ROUND_HALF_UP。

|条件|处理|
|---|---|
|服务月 < / = / > 悬崖月|零归属 / 补齐累计 / 按月累计，零悬崖仍从首月开始|
|single / double|在职并购日 / 并购当日或之后离职日全部加速，暂停期间也可触发。离职早于并购，或触发日达到或晚于延长后的计划结束日时，不触发|
|离职当日|先计当日归属与加速，再取消剩余股数，后续冻结|
|期权估值日 < / = / > 离职日加窗口|离职前无窗口提示，离职后至截止日含当天有已归属股则 WARN PTEW_OPEN，超过截止日有已归属股则 CRITICAL PTEW_EXPIRED|
|期权今日 fmv < / = / > strike|CRITICAL / WARN / 无 UNDERWATER 提示|
|当前可用不足|CRITICAL UNAVAILABLE，今日事件置空|
|退出归属不足|WARN EXIT_UNVESTED，暂停两方案比较|
|退出归属足够且今日未过期但退出已过期|WARN EXIT_AFTER_PTEW，等待方案置空|

假设无历史行权或结算。RSU 仅模拟已归属份额今日结算，行权价记零，无等待行权方案。
行权款为 quantity × strike，价差为 quantity × (fmv − strike)。仅正价差计税。
PRC 按各档区间内的金额乘边际税率后合计。NSO 与 ORDINARY 用普通税率。
ISO 今日按正价差列 AMT 调整额，超过缓冲的部分乘 amt_pct。等待至退出同日行权出售按普通税率估算。
早行权假设适用时已有效选择 83(b)，按今日价差计入，不再在归属日重复计入。模型不判断选择资格或期限。

退出价为今日 fmv × 倍数，先舍入到分。今日方案净收益为退出款减行权款、今日税及卖出税。
卖出税按超过今日 fmv 与 strike 较高者的正增值乘 gain_pct。等待方案以退出价重算价差与税，价差非正时放弃行权，净收益为零。
不模拟年度跨笔合并、实际 AMT 对比与抵免、持有期、融资、回购、亏损抵扣或公司稀释。提前购买后离职的回购损益需另核。

## JSON 输出

金额均为两位定点字符串，包括 `parameters.amt_buffer` 和 `parameters.prc_brackets` 的每个有限上限。默认缓冲额为 `"0.00"`，首档上限为 `"36000.00"`。输入 `"2.5"` 的缓冲额和 `"99.9"` 的上限分别输出 `"2.50"` 和 `"99.90"`。Markdown 中的金额也保留两位小数。
税率与倍数为十进制字符串，税表末档上限为 null，股数和月序为整数。不可执行或不适用的事件、日期、情景结果为 null。

- 顶层 title、policy、disclaimer、as_of、exit_date、parameters（prc_brackets、ordinary_pct、amt_pct、amt_buffer、gain_pct）、grants、alerts。
- alerts 每项含 id、level（WARN 或 CRITICAL）、code、message。
- grants 每项含 id、type、regime、shares、quantity、strike、fmv、early、current、exit_balance、available、event、schedule、acceleration_date、deadline、scenarios。
- current 与 exit_balance 为估值日和退出日的 vested、unvested、forfeited（已归属、未归属、离职取消）。schedule 每月另含 month、date、service_months。窗口过期保留历史归属，当前可用 available 归零。
- event 含 cash（行权款）、spread（价差或结算价值）、amt_preference（AMT 调整额）、tax（估税）、funding（行权款加估税）。
- scenarios 每项含 multiple、price、sale_tax、net_today、tax_at_exit、net_wait、advantage（今日净收益减等待净收益）。

## 资源索引

- engine.py 提供命令行与内置演示。
- test_engine.py 提供标准库 unittest 回归测试。
