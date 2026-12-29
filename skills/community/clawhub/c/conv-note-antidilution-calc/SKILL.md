---
name: conv-note-antidilution-calc
display_name: "可转债/认股权证与反稀释条款（广义加权平均 vs 棘轮 Full-Ratchet）下轮转股精确核算器"
version: "1.0.0"
description: "Compare weighted-average and full-ratchet resets, ACT/365 PIK conversion and founder dilution."
description_zh: "下轮融资时比较广义、狭义加权和完全棘轮，核算转债本息转股、权证行权和创始人持股降幅。"
---
# 下轮转股与反稀释测算

仅供企业融资辅助测算，不构成法律意见或最终审计结论。适用于单轮同价发行、一类受保护优先股和同日转股的债券。全部参数及阈值均为拟议 / PENDING_POLICY_PARAM，须按实际协议核对。

## 使用示例

在技能目录中运行（Python 3.10+，仅标准库）。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
python -X utf8 engine.py --input case.json --format md --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一，后者读 UTF-8 文件，也可用 `--input -` 读取 UTF-8 标准输入。可选 `--format json|md` 默认 md，`-h` 或 `--help` 显示帮助。有效报告默认退出 0，加 `--strict-exit` 后有 CRITICAL 退出 2，仅 WARNING 或无提示退出 0。参数或输入无效向标准错误输出错误并退出 1。

将下例保存为 case.json。示例与演示数据一致，广义转股价 8.4，完全棘轮增股 800000，复利本息 121000，上限价 1.5 胜出。到期日提示与降幅超限同时出现，严格模式退出 2。

```json
{
  "founders": 600000, "preferred": 200000,
  "broad": 1000000, "narrow": 800000,
  "cp1": 10, "round_price": 2, "new_shares": 250000,
  "conversion": "2026-01-01",
  "notes": [
    {
      "id": "N1", "principal": 100000,
      "issue": "2024-01-02", "maturity": "2026-01-01",
      "rate_pct": 10, "mode": "compound",
      "cap": 1500000, "discount_pct": 20,
      "coverage_pct": 10, "strike": 2
    }
  ]
}
```

## JSON 输入

除 threshold_pp 外全部必填。拒绝多余或重复键。字段名和字符串值不得含 C0、DEL 或 C1 控制字符（U+0000–U+001F、U+007F–U+009F），包括 JSON 转义解码后的控制字符。数字或数字字符串仅允许普通十进制（整数部分 1–18 位，小数最多 8 位，允许负零归零），不接受指数、布尔值或非有限值。金额统一币种，价格为每股金额，股数允许小数，百分数 10 表示 10%。日期均为 YYYY-MM-DD。

|根字段|定义与边界|
|---|---|
|founders, preferred|正数，创始人及受保护优先股原折算股数，互不重叠，初始转股比 1|
|broad, narrow|融资前完全摊薄及狭义股数，founders + preferred ≤ narrow ≤ broad。均不含此次新增股份、待转债及其权证|
|cp1, round_price, new_shares|原转股价、本轮价格、新发现金认购股数 C，均为正数|
|conversion|共同转股日|
|notes|0–16 个债券对象，空数组可单算反稀释|
|threshold_pp|可选，创始人总降幅阈值，0–100 个百分点，默认 25（拟议 / PENDING_POLICY_PARAM）|

|notes 每项|定义与边界|
|---|---|
|id|区分大小写的唯一字符串，1–40 位 ASCII 字母、数字、下划线或短横线|
|principal, cap, strike|本金、估值上限、权证行权价，均为正数|
|issue, maturity|发行日早于到期日，issue ≤ conversion ≤ maturity，实际计息最多 10950 天|
|rate_pct, mode|年利率 [0,100]，simple 单利或 compound 复利|
|discount_pct, coverage_pct|折扣率 [0,100)，本金权证覆盖率 [0,100]，无权证填 0|

## 规则与边界

- B = 本轮价格 × C / CP1。广义、狭义分别以 broad、narrow 作 A。只用本轮现金认购触发调价。
- ACT/365 按日期差 d 计息，发行日当天为零。设年率 r、本金 P、完整 365 天期数 k、余天 t。单利本息 P × (1 + r × d / 365)，复利本息 P × (1 + r)^k × (1 + r × t / 365)。PIK 利息随本金转股。
- 上限价 = cap / broad，折扣价 = 本轮价格 × (1 − 折扣率)。按低价将所选本息转股。权证按本金 × 覆盖率 / 行权价全部行权。
- 总股数 = broad + C + 转债股数 + 权证股数 + 保护增股。创始人分子不变。按未舍入分子分母判断阈值。输出 ROUND_HALF_UP 至 12 位小数，小于 1 的正数保留 12 位有效数字，去尾零。

|比较|小于|等于|大于|
|---|---|---|---|
|本轮价格对 CP1|加权 CP2 = CP1 × (A+B)/(A+C)，完全棘轮 CP2 = 本轮价格|保持 CP1|保持 CP1|
|上限价对折扣价|cap|tie|discount|
|转股日对到期日|正常|WARNING / AT_MATURITY|无效|
|降价轮完全棘轮总降幅对 threshold_pp|无严重提示|无严重提示|CRITICAL / FULL_RATCHET_CLIFF|

## JSON 输出

对象中的数值均为普通十进制字符串。布尔值、数组及对象按下表返回。

|字段|含义|
|---|---|
|policy, disclaimer|拟议标记与辅助工具声明|
|threshold_pp, conversion, cp1, round_price, new_shares, broad, narrow|实际采用的输入参数|
|down_round, equivalent_shares, founder_before_pct|降价布尔值、B、融资前创始人持股百分数|
|note_shares, warrant_shares|转债、权证各自合计股数|
|notes[]|按输入顺序，每项含 id、days（计息天数）、mode、simple_interest、compound_interest（两种利息）、balance（所选本息）、cap_price、discount_price、basis（cap/discount/tie）、price（成交转股价）、shares、warrant_shares（转债与权证股数）|
|scenarios|含 baseline（无保护，CP2 = CP1）、broad、narrow、full 四个对象|
|各方案 cp2, ratio, bonus_shares|新转股价、CP1/CP2、preferred × (ratio − 1)|
|各方案 total_shares, founder_pct, warrant_pct|完全摊薄总股数、创始人及本次权证各占百分数|
|各方案 loss_pp, extra_loss_pp|融资前占比减本方案占比、无保护占比减本方案占比，单位为百分点|
|alerts[]|每项含 level、code（见边界表）、message（中文说明），无提示为空数组。AT_MATURITY 的 message 以原始编号和一个空格开头|

## Markdown 输出

报告依次列出风险提示、反稀释与完全摊薄方案、转债与权证明细。到期提示和明细表编号列均用行内代码原样显示编号，保留下划线等字符。例如 `N1` 与 `__N1__` 是两笔不同的债券。

## 适用限制

不处理逾期续息、其他复利周期、零股结算、无现金行权、分层优先权、SAFE 或清算分配。总降幅包括本轮融资及转债权证影响，单独评估条款影响请看 extra_loss_pp。

## 资源索引

- `engine.py` 命令行入口、内置演示与报告。
- `test_engine.py` 单元与命令行回归测试。
