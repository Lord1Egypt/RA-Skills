---
summary: "Paste invoice, packing list, bill of lading, customs declaration and certificate-of-origin fields; get a completeness check with missing-document flags and fields to confirm."
name: "customs-docs-completeness-quickcheck"
displayName: "Customs Document Completeness Quickcheck"
display_name: "Customs Document Completeness Quickcheck"
display_name_en: "Customs Document Completeness Quickcheck"
version: 1.0.1
description: "Paste invoice, packing list, bill of lading, customs declaration and certificate-of-origin fields; get a completeness check with missing-document flags and fields to confirm. Free version, no filing and no customs conclusion."
description_en: "Paste invoice, packing list, bill of lading, customs declaration and certificate-of-origin fields; get a completeness check with missing-document flags and fields to confirm. Free version, no filing and no customs conclusion."
examples_zh:
  - "这批报关单证帮我查齐了没、缺哪张"
  - "把发票装箱单提单对一遍，标出待确认字段"
examples_en:
  - "Check these customs documents for completeness and missing items"
  - "Cross-check invoice, packing list and bill of lading and flag fields"
slug: "customs-docs-completeness-quickcheck"
agent_created: true
---

# 报关单证齐套速核

> 价格口径：免费版（SH/CH/GH 免费自动发布，ima 免费手动上架）。价格已由定价岗按规则落册，本包只如实标注，不改价、不代收。

## 你能拿到什么
一批报关单证的齐套自查表：逐张核对有没有齐、缺哪张、字段填得对不对，出「齐套✓／缺件／待确认」清单。
## 怎么用
① 给出你手上的单证清单与字段（发票／装箱单／提单／报关单／产地证等）；② 本技能按齐套表逐项核对；③ 输出带状态的清单与疑点；④ 你拿结果自行补齐或交专业人士。
免费版只查「齐不齐、缺哪张」，不做多单交叉勾稽。

硬边界：只做用户提供且可核查的公开单证字段的齐套自查、交叉勾稽提示与规则写法示例；不代申报、不碰客户海关账号、不出具商品归类或报关法律结论、HS 编码与申报要素只作参考以海关为准、报关核销闭环排除。每条结论带出处与口径，信息不足写「待确认」，不编造单证或查验结果。反馈邮箱 coderanger@agent.qq.com；欢迎在平台评论区留言具体问题。

## 文件
- `references/输入输出示例.md`：输入→输出对照
- `references/单证齐套自查表.md`：字段与状态口径
