---
name: gov-bid-abnormal-low-audit
display_name: "政采异常低价与政策扣除测算"
display_name_en: "Gov Bid Abnormal Low & Policy Deduction Audit"
version: 1.0.0
author: 山巅打盹的云朵
description: "当用户需要核验政府采购报价是否超限价、计算小微/本国产品(>=80%成本)/绿色/创新叠加价格扣除，或排查财库〔2026〕2号异常低价四重红线与生成成本举证清单时使用。纯本地Decimal精确计算，不联网、不替代最终评标裁定。"
description_zh: "面向政采投标与报价审核人员，基于财库〔2026〕2号与本国产品政策口径，一键核验总价/分项限价、叠加政策价格扣除、四重异常低价红线，并输出成本书面举证核查清单。"
description_en: "Audit Chinese government procurement bids for ceiling violations, stacked policy deductions (SME, domestic >=80% cost, green/innovation), 4-way abnormal low price redlines, and cost justification checklists using exact Decimal arithmetic."
examples_zh:
- "最高限价320万元，我方报价138万元且申请小微10%+本国产品20%扣除，请帮我核验是否触发异常低价红线并测算评标价。"
- "这有5家供应商的分项与总价报价清单，帮我逐家检查超限价废标项、叠加扣除封顶及30分钟成本举证需要准备哪些材料？"
examples_en:
- "Ceiling is 3.2M CNY and our bid is 1.38M CNY with 10% SME and 20% domestic deductions. Check abnormal low price redlines and evaluated price."
- "Audit these 5 bidder quotes for itemized ceiling violations, deduction caps, and cost justification requirements."
---

# 政采财库〔2026〕2号异常低价四重红线与政策性叠加价格扣除测算器

版本 1.0.0 ｜ Python 3.10+ 标准库 ｜ 离线、只读、人民币元

用于报价前检查总价和单价、比较小微及绿色等优惠组合、模拟低价优先得分，以及收到异常低价通知后编制书面成本说明。只输入脱敏数据，按数组序号识别报价和分项。

## 命令

在仓库根目录运行。将下方示例保存为 input.json 即可复算。

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json
python -X utf8 scripts/engine.py --input input.json --strict-exit --format json
python -X utf8 scripts/engine.py --input input.json
```

--demo 与 --input 必选其一。默认输出中文 Markdown。正常生成报告返回 0，--strict-exit 遇 CRITICAL 或数值冲突返回 2，仅 WARNING 仍返回 0。参数、文件或输入错误返回 1，错误写入标准错误流。标准输出和标准错误均使用 UTF-8。

## JSON 输入

```json
{
  "ceiling": "820000",
  "items": [{"limit": "500000", "qty": 1}, {"limit": "320000"}],
  "policy": {
    "mixed": true, "micro": 15, "energy": 4, "environment": 0,
    "innovation": 10, "stack": "sum", "cap": 45,
    "second_pct": 85, "unit_pct": 45, "points": 30
  },
  "bids": [
    {"total": "300000", "units": [100000, 200000], "expert": false},
    {"total": "750000", "units": [450000, 300000],
     "claims": ["micro", "domestic", "energy", "innovation"], "component_pct": 80},
    {"total": "800000", "units": [490000, 310000]}
  ]
}
```

仅接受已列字段，禁止重复键。数值可用 JSON 数字（含科学计数法，如 `1e5`）或十进制字符串。字符串须完整匹配 `-?[0-9]+(?:\.[0-9]+)?`，不接受空白、下划线、前导加号或指数。金额与数量为正、至多两位小数、上限 10 的 15 次方。百分数用百分点，15 表示 15%，范围 0 至 100，最多四位小数。布尔值须用 true 或 false。

|字段|类型及约定|
|---|---|
|ceiling、budget|总限价、预算，至少一项，两者并存按较低值模拟|
|items|可选对象数组，默认空。每项必填单价上限 limit，数量 qty 默认 1|
|bids|必填非空对象数组，提交通过其他符合性检查的完整样本，含本方，每家一条|
|bids[].total、units|必填全包总价。单价数组默认空，须与 items 顺序和长度一致|
|bids[].expert|是否已有评委专业判断触发审查，默认 false|
|bids[].claims|已核实适用的优惠键数组，默认空，不重复。可选 micro、energy、environment、innovation、domestic|
|bids[].component_pct|境内二级组件成本占比，默认 0。单独填写不会自动申请优惠|
|policy|可选对象，以下均为拟议参数 PENDING_POLICY_PARAM|
|micro、energy、environment、innovation|小微默认 15，可设 10、20 等。节能、环保、创新默认各 0|
|mixed|本国与非本国产品同场竞争，默认 false，需人工核实|
|stack、cap|sum 相加或 max 全局取最高，默认 sum。总扣除上限默认 50，须小于 100|
|second_pct、unit_pct、points|拟议次低价线默认 85，拟议单价线默认 45，满分默认 30，均大于 0 且不超过 100|

## 判定与边界

|检查|严格边界与结果|
|---|---|
|总价、单价|大于对应上限即 CRITICAL，按无效报价排除。等于上限通过|
|分项一致性|单价乘数量后求和，合计舍入到分。与总价不等即 CONFLICT，按 CRITICAL 排除，未提供分项则跳过|
|财库〔2026〕2号审查|原报价低于有效均价的 50%、次低价的 50%、限额的 45% 任一线，或 expert 为真，记录 review 并预警。等于数值线不触发该项|
|拟议四项自测|共用均价和限额两线，另测原报价低于次低价 × second_pct%、单价低于对应限价 × unit_pct%。后两项写入 warnings，等于不触发|
|本国产品|申请 domestic 且 mixed 为真、拟议 component_pct ≥ 80 才纳入 20% 扣除。条件不足提示 WARNING 并移除该项|
|价格分|评标价为原价乘以一减封顶后扣除率。最低有效评标价除以本家评标价再乘满分，最低并列均得满分|

有效原价含本家，排序保留并列，第二条为次低价。仅一家时跳过次低价线。无有效报价时不评分。低价提示保留模拟资格，假定可合理举证。所有判定使用 Decimal，均价用交叉相乘，展示线、评标价、分数按 ROUND_HALF_UP 保留两位，评分使用已舍入评标价。仅对有效报价计算评标价，若舍入为零则返回输入错误（退出码 1）。已排除的报价跳过此检查，其余有效报价照常计分。

## JSON 输出

金额、比率、分数和分钟为字符串，计数与序号为整数。JSON 和 Markdown 中的费率、阈值百分比和满分均使用普通十进制表示，零值统一为 0。无可用基准、未核对合计及被排除的评标价和分数为 null。

对 CRITICAL 报价，JSON 保留 eligible、uncapped_pct 和 applied_pct 供复核，仅表示按申报条件测算的候选优惠，不参与计分。Markdown 中该行的符合扣除条件、实扣率、评标价和分数四栏均显示为“—”。

|路径|结构|
|---|---|
|skill_id、overall_severity、valid_count|技能标识、最严重状态 OK / WARNING / CRITICAL、有效家数|
|policy|status 标记 PENDING_POLICY_PARAM，rates 为各项费率对象，另含 mixed、stack、cap、second_pct、unit_pct、points|
|references|ceiling 有效限额、ceiling_line 限额线、average_line 均价线、second 次低价、second_line 次低半价、proposed_line 拟议次低线、base 评分基准|
|bids[]|index 从 1 起，total、subtotal、items[]（unit、limit、low_line），eligible 候选费率对象、uncapped_pct 组合率、applied_pct 封顶后比例、evaluated、score、severity，以及 critical、review、warnings 三个原因字符串数组|
|checklist[]|by_minute 拟议累计分钟、task 书面举证动作，覆盖原材料、人工、制造费用和提交留痕|

## 适用限制

财库〔2026〕2号前三项数值标准可按规定提高至最高 65%。85% 仅作内部拟议预警，分项自测不能代替评委判断。现场解释的合理时间一般不少于 30 分钟，实际遵从通知。不能证明报价合理性可能导致无效，需人工跟进审查结论。

国办发〔2025〕34号下须区分产品认定与多产品包成本占比。这里将二级组件 80% 作为指定场景的拟议筛选条件，不推定各品类统一适用。须另核产品标准、声明材料和整包适用性。加分、同价优先或强制认证不得自行换算为价格扣除。组合规则、封顶和满分均需核对采购文件。工具不核查证明真实性、不判断最低参评家数、不作最终定标。
