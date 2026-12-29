---
name: cap-table-esop-waterfall
display_name: "创业公司股权稀释、ESOP 期权池、SAFE/可转债转股与清算优先权瀑布模拟器"
version: "1.0.0"
description: "Model a priced round, pool dilution, SAFE and note conversion, votes and preferred exit payouts offline."
description_zh: "以整股、分和四位百分比核对一轮融资的股本、表决权及多档退出分配。"
---
# 使用示例

适用于融资条款试算、股权表复核和退出敏感性分析。全部条款和阈值均为**拟议 / PENDING_POLICY_PARAM**。
仅供辅助财务模拟，不构成法律或投资建议，不能替代最终审计。

在技能目录中用 Python 3.10+ 运行。将下列 JSON 保存为 input.json。

```json
{
  "holders": [{"id":"F","kind":"founder","shares":800,"votes":2}],
  "pool": {"shares":0,"timing":"pre","target_pct":20},
  "round": {
    "id":"B","pre_money":10000,"investment":2000,
    "preference":{"rank":1,"multiple":1,"participating":false}
  },
  "instruments": [
    {"id":"S","kind":"SAFE","principal":400,"cap":8000,"discount_pct":10},
    {"id":"N","kind":"note","principal":175,"interest":5,"discount_pct":10}
  ],
  "authorized_shares":1270,
  "exits":[1000,30000]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例补池 200 股，定价每股 10 元，B、S、N 分别新增 200、50、20 股，合计 1270 股，严格模式返回 0。
--demo 和 --input 路径必选其一。--format 选 json 或 md（默认），-h/--help 显示帮助。
输入错误优先于模拟预警，返回 1，诊断写到标准错误，不输出报告。有效模拟默认返回 0，--strict-exit 遇 CRITICAL 返回 2，单有 WARNING 返回 0。
内置演示含授权超额与保留原池两类提示。

## JSON 输入

UTF-8 对象（允许 BOM），拒绝重复键和未列字段。数值用普通十进制数字或数字字符串，绝对值最多 10^15。
数字字符串须匹配 `-?[0-9]{1,16}(?:[.][0-9]{1,4})?` 全串。两种输入均拒绝指数写法、布尔值和非有限数。

- 金额以元计，包括 pre_money、investment、principal、interest、cap 和 exits 各项。最多两位小数，零值和尾随零也计入精度。允许为零的金额可写为 `0`、`0.00` 或 `"-0.00"`，统一输出为 `"0.00"`。`0.000`、`"0.000"` 和 `1.000` 均返回 1。
- 百分数、multiple 和 cap_multiple 最多四位小数。股数、每股票数和顺位用整数。仅在整数字段允许零时，兼容最多四位小数的零值写法，如 `-0.0`。
- id 区分大小写，ASCII 字母开头，后接字母、数字或下划线，总长 1–32，全局唯一，保留 ESOP。拒绝 C0、DEL 和 C1 控制字符，包括转义后解码出的控制字符。仅使用脱敏代号。

|字段|约束|
|---|---|
|holders|1–100 项，必填 id、kind、shares（非零）。kind 为 founder、common 或 preferred，至少一个 founder。preferred 另须正投资额 investment 和 preference，其他股种禁止这两项|
|pool|shares 为未授予预留股数，timing 取 pre 或 post，target_pct 为非负最低目标，20 表示 20%|
|round|id、正投前估值 pre_money、正新增现金 investment、preference。与存量合计最多 8 笔优先股|
|preference（嵌套）|rank 正整数，越小越优先。multiple 正倍数，如 1 或 2，优先额舍入后至少一分。participating 为布尔值，仅 true 可选 cap_multiple（含优先额的总倍数，不低于 multiple）|
|instruments（可选，默认空）|0–50 项，id、kind（SAFE 或 note）、正本金 principal。至少提供正估值 cap 或 discount_pct（默认 0，范围 [0,100)）。仅 note 可选非负已计利息 interest，默认 0|
|votes（嵌套可选）|holders 项、round、instruments 项均可指定每股票数，非负整数，默认 1|
|authorized_shares（可选）|正整数，含池授权上限，省略则不核对授权|
|declared_pct（可选）|投后完全稀释申报比例对象，键为全部 id 和 ESOP，值为非负百分数。合计不等于 100 触发 CRITICAL OWNERSHIP_TOTAL，合计正确但逐项与四位分摊不符触发 CRITICAL OWNERSHIP_MISMATCH，均保留按股数计算的结果|
|exits|1–30 个严格递增的非负可分配净额|

## 模型和边界

每次模拟一轮。持股或原池为负触发 NEGATIVE_SHARES，池目标达到或超过 100% 触发 POOL_CONFLICT。两种情况均停止模拟。
令 S 为既有已发行股数，R 为原池，t 为目标百分数除以 100。
池最终股数为 max(R, 向上取整(S×t/(1−t)))。pre 在定价前补足，post 在发行后用含新股与转股的 S 补足。
定价基数 B 为既有已发行股加定价时的池。投前估值 V 除以 B 得每股价，投后估值只加本轮现金。
所有工具共用冻结的 B，按普通股转入。折扣价为 V×(1−折扣比例)/B，上限价为 cap/B。
按本息或新增现金乘 B 再除以对应有效估值，直接四舍五入到整股。任一笔舍入为零股触发 ZERO_ISSUE 并停止模拟。
原池在补池时点的占比高于目标时保留原池，提示 POOL_RETAINED。未授予池计入完全稀释，无票且不分配退出款。

|比较|小于|等于|大于|
|---|---|---|---|
|上限价与折扣价|取 cap|取 discount|取 discount|
|目标与 100%|正常计算|严重冲突|严重冲突|
|完全稀释总股数与授权|正常|正常|严重冲突，保留模拟|
|可用款与本顺位优先额合计|按优先额比例分完|刚好付清|余额进入下一顺位|
|转普实收与保留优先股实收|保留|两者均可|转普|

优先额为投资额乘 multiple。同顺位同比例，逐级完成后按普通股、转普股及参与股股数分余款。
达到参与上限即移出并重新分摊。无上限参与股保留优先权。其余优先股枚举组合，按分比较，
选无人可单独切换获益的组合，优先转普笔数最少，再按 id 升序的选择向量（保留在前）取首个。
金额及上限四舍五入到分。退出款按分分配，投后持股和表决权按 0.0001 个百分点分配，均采用最大余数法，余数相同按 id 升序。
例如创始人 F 持 1 股、本轮 B 持 127 股、池为 0 股时，两者余数相同，B 优先取得最后一个单位。B 占 99.2188%，F 占 0.7812%，创始人投后摘要为 0.7812%。
使用 Decimal 112 位精度与 ROUND_HALF_UP。未模拟利息计提、零股补偿、反稀释、税费、期权行权或特殊循环定价条款。

## JSON 输出

所有数值为无指数十进制字符串。金额两位，每股价最多 32 位小数，百分数四位。精确发行价可用 pre_money / pricing_shares 复原。

- 始终有 policy、disclaimer、alerts（每项 level、code、message）。NEGATIVE_SHARES、POOL_CONFLICT 或 ZERO_ISSUE 为 CRITICAL，仅返回这三项。
- 正常计算另有 pre_money、post_money、pricing_shares、price、pool_added、total_shares、ownership_pct、total_votes、vote_pct。
- founder_before_pct 为创始人合计股数除以补池前完全稀释股数（含原池），换算为百分数并四舍五入到四位小数。
- founder_after_pct 为 cap_table 中所有 kind 为 founder 的 ownership_pct 之和。JSON、Markdown 摘要和 declared_pct 核对共用同一份逐行分摊结果。
- founder_dilution_pct 为相对摊薄率，按 1 减补池前完全稀释股数与投后总股数之比计算，换算为百分数并四舍五入到四位小数。
- conversions 每项 id、amount、cap_price（无上限为 null）、discount_price、basis（cap 或 discount）、price、shares。
- cap_table 每项 id、kind（输入类别，本轮 preferred，ESOP 为 pool）、shares、ownership_pct、votes（总票数）、vote_pct。
- waterfalls 每项 exit、distributed、payouts。payouts 每项 id、mode（common、preferred 或 converted）、preference、residual、total。
- OVER_ALLOCATED、RECONCILIATION（比例不平）、NO_VOTES（表决比例均为 null）、NO_STABLE_ELECTION（跳过该档）为 CRITICAL。POOL_RETAINED 为 WARNING。

## 资源索引

- engine.py 提供离线模拟和中文报告。
- test_engine.py 提供标准库 unittest 回归测试。
