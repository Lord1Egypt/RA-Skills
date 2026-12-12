---
name: procurement-cost-quickcheck
displayName: 采购降本一次查清
display_name: 采购降本一次查清
display_name_en: Procurement Cost Quick Check
version: 1.0.0
license: MIT
description: "Give your purchase requests, quantities and three supplier quotes; get a ready-to-use cost QuickCheck with side-by-side quote comparison, cost breakdown and sourcing saving points. Free version; no purchasing, no promised savings."
description_zh: "给出采购需求、数量与三家供应商报价，输出降本自查清单、报价横向比、成本构成拆解与降本点。免费版，不代下单、不承诺降本金额。"
description_en: "Check whether your purchase overpaid and where savings are: quote comparison, cost breakdown and saving-point checklist from your own fields. Free version, no purchasing and no promised savings."
examples_zh:
  - "一批物料需求、数量与三家供应商报价（含单价/起批量/账期），帮我做降本自查"
  - "把这批采购的报价横向比一遍，标出哪家材质价高、账期差多少"
examples_en:
  - "Here are my material needs, quantities and three supplier quotes; run a cost QuickCheck"
  - "Compare these quotes side by side and flag which unit price and payment terms cost more"
slug: procurement-cost-quickcheck
agent_created: true
---

# 采购降本一次查清

> 价格口径：**¥0 免费版（SH/CH/GH 免费自动发布，ima 免费手动上架）**。价格已由定价岗按规则落册，本包只如实标注，不改价、不代收。

## 你能拿到什么
降本自查清单＋三家报价横向比＋成本构成拆解＋降本点提示＋采购台账模板。

## 怎么用
① 用户提供物料需求、数量、三家供应商报价（单价/起批量/账期）与公开出处；② 本技能按自查清单逐项核对；③ 输出带「已核/待确认/不适用」状态的清单与疑点；④ 用户拿结果自行核对或交专业人士。

## 硬边界
只做公开采购字段的汇总与比价/降本测算方法提示，**不伪造比价数据、不代下单、不代签合同、不承诺具体降本金额、不碰供应商账号与商务底价、不处理个人敏感信息**。每条结论必须带用户提供的出处与口径；信息不足写「待确认」，不编造价格、供应商或降本结果。依据公开字段与通用测算方法，以实际商务谈判为准。

反馈邮箱 coderanger@agent.qq.com；欢迎在平台评论区留言具体问题。

## 文件
- `references/输入输出示例.md`：输入→输出对照
- `references/齐套自查表.md`：自查维度与状态口径
