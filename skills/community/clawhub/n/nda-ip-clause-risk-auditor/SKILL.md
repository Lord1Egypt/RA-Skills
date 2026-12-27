---
name: nda-ip-clause-risk-auditor
display_name: 政企外包与定制开发合同知识产权归属、禁转分包、期满数据清退与保密条款合规核验器
version: "1.0.0"
description: Offline buyer-side legal operations pre-screen for structured outsourcing and custom development contracts.
description_zh: 检查定制成果归属、开源保证、禁转分包、数据退出、保密、责任上限及服务救济，生成风险分和协商清单。
examples_zh:
  - 复核专有交付中涉及 GPL 的组件
  - 核对期满清退与移交是否分别满足约定期限
---

# 买方合同条款初筛

仅供法务运营辅助初筛，不构成正式法律意见或最终审计结论。适用于签约前逐项核对外包或定制开发合同、续约时比较修订条件。所有默认值、覆盖阈值、分级及计分均为**拟议 / PENDING_POLICY_PARAM**，需由买方确认。

## 调用

在仓库根目录运行 Python 3.10+。将下方示例另存为 UTF-8 文件 `contract.json`，允许 BOM。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input contract.json --format json --strict-exit
```

`--demo` 和 `--input <路径>` 必选其一。`--format json|md` 默认 json。`--strict-exit` 使含 CRITICAL 的报告返回 2，其余有效报告返回 0。未启用时有效报告均返回 0。参数或输入错误返回 1，错误写入标准错误。`-h` 或 `--help` 显示帮助。

## 输入示例

```json
{
  "contract_value": "250000.00",
  "liability_cap": "250000.00",
  "buyer_ip_transfer": true,
  "oss_warranty": true,
  "ban_subcontract": true,
  "ban_assignment": true,
  "sanitize_days": 30,
  "handover_days": 20,
  "survival_years": 5,
  "sla_remedy_clear": true,
  "components": [
    {"id": "C0001", "license": "GPL", "proprietary_delivery": false},
    {"id": "C0002", "license": "OTHER", "proprietary_delivery": true}
  ],
  "policy": {"max_days": 30, "min_years": 5, "min_cap_pct": "100.00"}
}
```

示例应得 PASS、风险分 0、责任比例 100.00%，退出 0。内置演示应得 CRITICAL、风险分 45，严格模式退出 2。

## 输入约束与规则

顶层对象仅 policy 可省略。所有层级拒绝额外键和重复键。数值可用 JSON 数字或十进制字符串，整数部分 1 至 16 位 ASCII 数字，最多两位小数，禁止空白、正号、指数、非有限值和布尔值。负零归零。整数量允许小数部分全零。金额单位为元，范围 0 至 9999999999999999.99，contract_value 必须大于零，liability_cap 为有限责任上限。期限从期满或终止起算，天数为 0 至 36500 的整数，年数为 0 至 100 的整数。期限字段可用 null 表示未约定，直接触发红线。

policy 是可选对象，内部字段可独立覆盖。以下均为拟议 / PENDING_POLICY_PARAM。

|参数|默认|允许范围|
|---|---:|---|
|max_days|30|整数 0 至 36500 天|
|min_years|5|整数 1 至 100 年|
|min_cap_pct|100.00|大于 0 且不超过 10000 的百分数，100 表示一倍|

components 为 0 至 1000 个组件对象的数组，空数组表示已确认没有组件。每项必填唯一 id（大写 C 加四位 ASCII 数字）、license（仅 GPL 或 OTHER，由人工将 GPL 各版本归类为 GPL）、proprietary_delivery（布尔，是否纳入专有交付）。以下 true 条件均要求 JSON 布尔值。

|编号|通过条件|未通过|
|---|---|---|
|IP|buyer_ip_transfer 为 true，明确将定制成果权利转让给买方|CRITICAL|
|OSS|oss_warranty 为 true，明确保证开源许可兼容|CRITICAL|
|SUBCONTRACT|ban_subcontract 为 true，禁止分包|CRITICAL|
|ASSIGNMENT|ban_assignment 为 true，禁止转让及转包|CRITICAL|
|GPL|没有 license 为 GPL 且 proprietary_delivery 为 true 的组件，即使已有保证也单独核验|CRITICAL|
|SANITIZE|sanitize_days ≤ max_days，已约定数据清退|CRITICAL|
|HANDOVER|handover_days ≤ max_days，已约定移交|CRITICAL|
|NDA|survival_years ≥ min_years|CRITICAL|
|CAP|liability_cap × 100 ≥ contract_value × min_cap_pct|CRITICAL|
|SLA|sla_remedy_clear 为 true，服务违约触发、补救时限和赔付办法明确|WARNING|

## 输出

JSON 顶层字段如下。所有数值输出为定点字符串，金额与百分数保留两位，期限和分数为整数。Decimal 按 ROUND_HALF_UP 舍入，CAP 使用原值交叉相乘。

- title、disclaimer、policy_tag 分别为标题、辅助初筛声明和拟议标记。policy 含生效的 max_days、min_years、min_cap_pct。
- contract_value、liability_cap 为合同额和责任上限，cap_pct 为上限除以合同额乘 100。
- checks 按上表顺序列出十个对象。code 为编号，label 为中文事项，actual 为实际描述（GPL 命中 ID 排序列出），target 为目标，level 为 PASS、WARNING 或 CRITICAL，action 为协商建议字符串，通过时为空。筛选 action 非空项即协商清单。
- status 取最高等级，CRITICAL 高于 WARNING 高于 PASS。risk_score 累加每项分值，分别为 10、5、0，范围 0 至 95，越高风险越大。多个 GPL 命中只计一次。Markdown 展示同一核验表及待协商项。

仅核对人工编码，不解析合同原文，不验证组件清单完整性、实际销毁记录或条款效力。GPL 命中提示复核组合与分发条件，不能据此认定侵权。OTHER 不代表许可安全。无限责任、永久保密和分段责任等无法直接表达的约定需另行人工复核。
