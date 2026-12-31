---
name: deposit-replication
display_name: "无固定期限存款复制组合"
version: "1.0.0"
description: "Model rolling stable balances, dated maturities, reinvestment and overnight cash."
description_zh: "以滚动最低余额测算稳定本金，逐期核对到期补仓、锁定超额与隔夜资金。"
---
# 无固定期限存款复制组合

适用于无固定期限存款的历史情景复盘和期限配置核对。仅作辅助测算，不构成最终审计结论或交易指令。
窗口、期限份额、补仓顺序和预警阈值均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录执行。输入源二选一，默认输出 md。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input sample.json --format json --strict-exit
```

将下列 UTF-8 JSON 保存为 sample.json。

```json
{
  "window": 2,
  "history": [
    {"date":"2026-01-01","balance":100},
    {"date":"2026-01-02","balance":120},
    {"date":"2026-01-03","balance":80}
  ],
  "tenors": [{"days":1,"share":"0.4"},{"days":3,"share":"0.6"}],
  "lots": [{"id":"A","days":1,"maturity":"2026-01-02","amount":40}]
}
```

首期稳定本金 100.00，补仓 40.00 和 60.00，隔夜 20.00。次期到期 40.00，存续 60.00，补仓 20.00，锁定超额 12.00，隔夜 0.00，WARNING，严格退出码 0。

## 输入

仅接受示例所列全部字段，拒绝重复键。数值可用普通十进制 JSON 数字或字符串，整数部分最多 30 位，小数最多 18 位。拒绝指数、非有限数、布尔和负值，负零归零。日期为 YYYY-MM-DD。

|字段|规则|
|---|---|
|window|正整数，至多为观察记录数|
|history|非空数组，date 严格递增，balance 为非负余额（元）|
|tenors|非空数组，days 为唯一正整数自然日，末次观察加期限须为有效日期。share 非负，合计精确为 1|
|lots|首个完整窗口末日调仓前的批次数组，可空。id 为区分大小写的唯一字符串，限 1–64 个 ASCII 字母、数字、下划线或短横线。days 须已配置，amount 为正本金（元），maturity 在首次调仓日至该日加 days 之间，含两端|

## 规则与边界

每个完整窗口取最近 window 条余额（含本期）的最小值。仅在观察日调仓，间隔内到期款于下一观察日处理。余额已包含到期回款，不重复加回。

|条件|处理|
|---|---|
|到期日 ≤ 观察日 / > 观察日|回收 / 存续，同期限同到期日合并|
|存续 < 稳定本金 × 份额|按期限从短到长补仓，取目标差额与剩余可用稳定本金的较小值。首次可建仓|
|存续 = 目标 / > 目标|均不补仓，超出部分锁定，不提前解约|
|已配置 > 当日余额|CRITICAL，FUNDING_GAP，隔夜为零|
|已配置 ≤ 余额且任一期限超额|WARNING，LOCKED_EXCESS|
|其余|OK|

可用稳定本金先扣除全部存续，下限为零。新批次按观察日加期限到期。隔夜为余额减已配置的正部，缺口取反向差额的正部。
全程按未舍入值判断，金额独立 ROUND_HALF_UP 至两位，展示合计可能有尾差，微小缺口可能显示 0.00。未模拟利息、节假日或提前支取。

## 输出

JSON 根对象含 policy（拟议标记）、disclaimer（辅助声明）、window（整数）及以下三个数组。金额为两位小数字符串，days 为整数。

- periods 每期含 date、balance、stable（稳定本金）、committed（已配置）、locked_excess（各期限超额之和）、overnight、funding_gap、status 和 tenors。
- periods[].tenors 每项含 days、target、matured、surviving、replacement、maturity（新批次到期日，无补仓为 null）、locked_excess、closing（期末本金）。
- closing_buckets 为最后一期存续及新增的到期分布，每项含 days、maturity、amount。
- alerts 每个异常期一项，含 date、level（同 status）、code，严重缺口优先。

Markdown 展示逐期状态、期限明细和期末分布。正常输出返回 0，启用 --strict-exit 时任一期 CRITICAL 返回 2（内置演示含此情形）。参数或输入无效返回 1，错误写入 stderr。

## 资源索引

- `engine.py` 提供命令行、计算与报告。
- `test_engine.py` 覆盖边界、异常输入与命令行回归。
