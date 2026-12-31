---
name: ma-locked-box-leakage
display_name: "锁箱交易价值流失扣款核算"
version: "1.0.0"
description: "Calculate simple daily accrual, allocate permitted baskets and reconcile seller proceeds."
description_zh: "按锁箱日至交割日的日数计算单利，逐笔消耗分类额度，扣减未覆盖流失并核对卖方净额。"
---
# 锁箱交易价值流失扣款核算

适用于已取得锁定价、日增值率、分类许可额度和转移流水的交割复核。
仅为辅助核算工具，不构成最终审计结论或付款指令。日率、期间、额度和预警规则均为 **拟议 / PENDING_POLICY_PARAM**，须按交易文件核实。
不识别关联关系、核验凭证、判断合同效力或处理复利、税费和汇率。

## 使用示例

在仓库根目录运行，文件示例假定下方 JSON 已保存为 `input.json`。

```shell
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json
```

`--demo` 和 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
正常输出返回 0，指定 `--strict-exit` 时有 CRITICAL 返回 2，无严重风险返回 0。
输入或参数错误写入标准错误并返回 1。`-h` 或 `--help` 显示帮助。

```json
{
  "locked_price": "5000000",
  "daily_ticker": "0.0001",
  "lock_date": "2024-02-28",
  "close_date": "2024-03-01",
  "permitted_baskets": {"服务费": "10000"},
  "transfers": [
    {"id": "T1", "date": "2024-02-29", "category": "服务费", "amount": "8000"},
    {"id": "T2", "date": "2024-03-01", "category": "服务费", "amount": "3000"}
  ]
}
```

示例与演示一致。跨闰日计 2 天，增值 1000.00 元，第二笔仅剩 2000.00 元可覆盖，
扣款 1000.00 元，卖方净额 5000000.00 元，严格模式返回 2。

## JSON 输入

UTF-8 对象，所有字段必填，拒绝多余字段及重复键。数值可用 JSON 数字或普通十进制字符串，
整数部分最多 30 位，金额单位元且最多 2 位小数。禁用布尔值、指数、非有限数、前导正号、多余前导零及空白。负零按零处理。
编号和类别区分大小写，限 1 至 64 个 ASCII 字母、数字、下划线、点、短横线或 U+4E00 至 U+9FFF 汉字。

|字段|类型及含义|
|---|---|
|locked_price|正金额，锁定价|
|daily_ticker|非负日率，最多 18 位小数，0.0001 表示每日万分之一|
|lock_date、close_date|锁箱日、交割日，均为 YYYY-MM-DD 有效公历日期字符串|
|permitted_baskets|对象，类别名映射到非负额度，可为空|
|transfers|数组，可为空。每项含唯一字符串 id、日期字符串 date、类别字符串 category、正金额 amount|

## 规则与边界

|条件|处理|
|---|---|
|交割日早于、等于、晚于锁箱日|依次为拒绝、零天且无转移、按自然日差计息|
|转移日期 ≤ 锁箱日或 > 交割日|拒绝，交割日当天允许转移（须晚于锁箱日）|
|日期倒序或 id 重复|拒绝。同日保持数组顺序，不按金额或内容去重|
|金额 <、=、> 该类余额|依次为部分消耗、恰好用完、超额部分全扣。未列类别额度为零，类别间不调剂|
|单笔未覆盖金额 > 0|逐笔报 CRITICAL，代码 UNCOVERED_LEAKAGE|
|未舍入卖方净额 < 0|额外报 CRITICAL，代码 NEGATIVE_PROCEEDS，保留负差额，零净额不触发此项|

单利增值 = 锁定价 × 日率 × 日数。滚存价 = 锁定价 + 单利增值。
卖方净额 = 滚存价 − 各笔未覆盖金额合计。全程 Decimal，仅输出金额时按 ROUND_HALF_UP 到分。

## JSON 输出

|字段|类型及含义|
|---|---|
|skill_id、policy、disclaimer|字符串，分别为目录标识、拟议参数标记、辅助工具声明|
|lock_date、close_date、elapsed_days|两项日期字符串和整数日数|
|locked_price、daily_ticker、ticker、rolled_price|锁定价、规范化日率字符串、单利增值、滚存价|
|total_transfers、total_covered、deduction|转移总额、覆盖总额、扣款，第一项等于后两项之和|
|rounding_adjustment、seller_proceeds|展示舍入调整、卖方净额。展示净额等于展示滚存价减扣款再加调整，负净额半分边界可能调整一分|
|baskets|对象，按配置和流水所涉类别列出初始额度 limit 和最终余额 remaining|
|transfers|数组，保留 id、date、category、amount，逐笔增加 covered 覆盖额、leakage 扣款、remaining 该类扣后余额|
|alerts|数组，每项含字符串 level（CRITICAL）、code、message，无风险为空数组|

所有输出金额为两位小数字符串。Markdown 按交割对账、转移明细、分类额度和风险提示展示。

## 资源索引

- `engine.py` 提供命令行、输入校验和报表。
- `test_engine.py` 提供边界、对账、文档及命令行回归测试。
