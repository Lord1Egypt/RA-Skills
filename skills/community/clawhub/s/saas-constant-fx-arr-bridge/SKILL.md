---
name: saas-constant-fx-arr-bridge
display_name: "多币种跨国 SaaS 固定汇率（Constant Currency）ARR 还原与汇兑影响拆解桥核算器"
version: "1.0.0"
description: "Reconcile reported and constant-currency ARR, check bookings and stress annual guidance."
description_zh: "按订阅组分离有机增长和汇兑影响，核对扩容、流失入账及年度指引偏差。"
---
# 固定汇率 ARR 桥

适用于跨币种订阅收入年化分析、月末关账复核及董事会计划偏差测算。
仅作内部测算辅助工具，不构成最终审计结论。汇率、计划和订阅数据由调用方提供。
以下均为合成示例。集中度阈值及压力幅度均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在技能目录执行，输入源二选一。默认 Markdown，`--format` 可选 `json` 或 `md`。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

演示包含正常组及扩容多记 7000.00 的组，严格模式退出 2。
将下列内容保存为 UTF-8 的 input.json。示例有机增长 10.00%，报表增长 20.00%，
期末折算顺风 11.00，桥差 0.00，集中度预警，严格模式退出 0。

```json
{
  "base": "USD",
  "board_plan": "130.00",
  "mix_warning_pct": 60,
  "rates": {"EUR": {"begin": 1.10, "locked": "1.10", "end": 1.20}},
  "cohorts": [
    {"id": "A-01", "currency": "EUR", "begin": 100, "new": 12,
     "expansion": 5, "contraction": 3, "churn": 4, "end": 110,
     "guidance": 120, "booked_expansion": "5.50", "booked_churn": "4.40"}
  ]
}
```

## 输入约定

只接受列出的字段，拒绝重复键。数值为非负普通十进制数或数字字符串，整数部分最多 24 位，
金额及百分数最多 2 位小数，汇率最多 12 位小数。JSON 数字和数字字符串均禁止科学计数法。
拒绝布尔值、非有限数及数字字符串中的空白字符。组标识不得含 C0、DEL 或 C1 控制字符。

|字段|含义与边界|
|---|---|
|base|报表本位币。全部币种限 USD、EUR、GBP、JPY、CNY、AUD|
|board_plan|本位币年度 ARR 计划|
|mix_warning_pct|可选，(0,100]，默认 60，拟议 / PENDING_POLICY_PARAM|
|rates|键恰为所有计费币种。每币种必填 begin、locked、end，分别为期初即期、上期或预算锁定、期末即期，每单位计费币折合本位币数，均大于零，本位币均为 1|
|cohorts|非空数组，每项为同一期间一个订阅组，字段见下表|

|组字段|含义|
|---|---|
|id、currency|唯一脱敏标识（1 至 64 个 Unicode 字母数字、下划线或短横线）及计费币种|
|begin、end|独立提供的本币期初及期末 ARR|
|new、expansion、contraction、churn|本币新增、扩容、缩减、流失，均填绝对额，扣减不得超过期初加新增及扩容|
|guidance|本币年度 ARR 指引，按期末即期汇率折算|
|booked_expansion、booked_churn|分别可选，本位币实际入账扩容、流失。缺项沿用锁汇桥对应值，该项无法独立查错|

## 核算与边界

金额逐组按 ROUND_HALF_UP 舍入至分再合计。按新增、扩容、缩减、流失顺序更新本币余额，
相邻余额分别锁汇取分后作差得到各项绝对额，防止分项独立舍入产生虚假差额。
期初期末均按同一锁定汇率计算有机增长。即期增长采用各自时点汇率。
期末折算影响 = 期末即期 − 期末锁汇。桥内汇率重估 = 期末折算影响 − 期初即期与期初锁汇之差。
桥差 = 期初即期 + 新增 + 扩容 − 缩减 − 流失 + 汇率重估 − 期末即期。
入账桥以入账扩容及流失替换对应项目。本币差按本币变动推算期末减实际期末。

|条件|结果|
|---|---|
|期末折算影响 < 0、= 0、> 0|逆风、中性、顺风|
|任一组本币差、桥差或入账桥差不等于 0.00|CRITICAL / BRIDGE_MISMATCH，即使组间抵消|
|入账扩容或流失与锁汇值不等|CRITICAL / BOOKED_EXPANSION_CONFLICT 或 BOOKED_CHURN_CONFLICT，即使同组净差为零|
|币种期末即期占比低于、等于、高于阈值|按未舍入比例依次为无、WARNING、WARNING，代码 CONCENTRATION|
|增长、占比、计划偏差分母为零|比率为 null，Markdown 显示 —，零总额不触发集中度提示|

本位币相对外币变动 s 为 −5%、0%、+5%（拟议 / PENDING_POLICY_PARAM）。
外币指引逐组按期末汇率除以 (1+s) 重算，本位币敞口不变。正值表示本位币升值。
报告仅反映 ARR 结构，不推断已确认收入、交易损益、对冲效果或错记原因。存在冲突时汇总仅供排查。

## 报告格式

Markdown 报告用行内代码显示核对提示的范围（组标识或币种）和变动桥表格中的组标识，
便于区分 `A` 与 `__A__`。JSON 的 `id` 和 `scope` 保留原值。

### JSON 输出

金额及百分数为十进制字符串（两位小数，情景变动为整数百分数字符串），零分母例外见上表。

- 顶层 title、base、policy、disclaimer、mix_warning_pct、board_plan 为标题、本位币、拟议标记、免责声明、集中度阈值、计划。
- total 为汇总对象，cohorts 为组数组。两者共有以下字段
  - begin_spot、begin_cc、end_spot、end_cc 为期初期末即期与锁汇余额。
  - new、expansion、contraction、churn 为锁汇变动，booked_expansion、booked_churn 为入账核对值。
  - fx_revaluation、translation、direction 为桥内重估、期末折算影响及方向。
  - organic_pct、reported_pct 为有机与报表增长率，bridge_gap、booked_gap 为桥差和入账桥差，guidance_spot 为即期指引。
  - 仅组对象另有 id、currency、local_gap（计费币差额）。其他金额均为本位币。
- currencies 数组各项含 currency、end_spot、mix_pct（计费币、期末即期金额及占比）。
- scenarios 数组各项含 base_shift_pct、guidance、impact、plan_gap、plan_gap_pct（本位币变动、情景指引、较即期变化、指引减计划、差额占计划百分比）。
- alerts 数组各项含 level、code、scope（组标识或币种）、message。无提示为空数组。

输入或参数错误退出 1。有效输入通常退出 0，指定 `--strict-exit` 且含 CRITICAL 时退出 2。

## 资源索引

- `engine.py` 离线命令行引擎和演示。
- `test_engine.py` 标准库 unittest 回归测试，在当前解释器内调用 CLI，不启动子进程。
- `SKILL.md` 输入输出和核算说明。
