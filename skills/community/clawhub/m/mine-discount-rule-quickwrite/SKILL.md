---
summary: "Turn a due-diligence issue into a reusable price-adjustment rule: one worked example covering input fields, condition, output and integrity notes; marks missing evidence and leaves investment decisions to the buyer."
display_name_en: "Mine Discount Rule Quickwrite"
name: mine-discount-rule-quickwrite
displayName: "Mine Discount Rule Quickwrite"
display_name: "Mine Discount Rule Quickwrite"
version: 1.0.2
description: "Turn a due-diligence issue into a reusable price-adjustment rule: one worked example covering input fields, condition, output and integrity notes; marks missing evidence and leaves investment decisions to the buyer."
description_en: "Turn a due-diligence issue into a reusable price-adjustment rule: one worked example covering input fields, condition, output and integrity notes; marks missing evidence and leaves investment decisions to the buyer."
slug: mine-discount-rule-quickwrite
agent_created: true
---

# Mine Discount Rule Quickwrite

站在使用者一边：你正要把「尽调问题→折让」写成系统规则，先拿这一两条示例对一下口径，别把主观判断写成规则。

## 你能拿到什么
- 一条完整的「问题折让系数」规则示例：输入字段、判定条件、输出结构；
- 一条对价分期折现的写法示例（只演示结构，不代替财务测算）；
- 诚信口径标注示例，可直接照抄进输出末尾。

## 怎么用
贴入你手上的一条问题或条款字段 → 对照示例改写成结构化规则 → 用「输入→输出」两栏自检。Shows rule shape only; the full clause library and system integration are out of scope.

## 输入→输出示例
输入：矿权存在抵押争议，尽调列为问题。
输出：rule_id=title_encumbrance；input={flag_type, evidence_ref, status}；condition=status!='cleared'；effect={action:'price_adjust', note:'需先决条件与折让协商'}；confidence=待确认；末尾附诚信红线。

## 文件
- `references/折算规则写法示例.md`
- `references/输入输出示例.md`
- `references/口径合规标注.md`

## 硬边界（诚信红线，随每次输出强制提示）
只做条款折算与谈判支持；不判断储量/品位真假、不出投资建议、不做估值结论（估值由持牌机构出）、不做制裁或法律风险评级、不碰交易决策、不出法律承诺。
诚信提示：目估非化验、非 JORC/NI43-101 合规储量、不构成投资要约、不承诺品位。材料不足处标「待确认」，不编造事实。

反馈邮箱 coderanger@agent.qq.com；欢迎在平台评论区留言具体问题。
