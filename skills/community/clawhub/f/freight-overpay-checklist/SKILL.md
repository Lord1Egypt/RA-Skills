---
name: freight-overpay-checklist
displayName: 运费多付核对清单
display_name: 运费多付核对清单
display_name_en: Freight Overpay Check
version: 1.0.0
license: MIT
description: "Give your shipments (waybill no, carrier, transport mode, chargeable weight, rate, surcharges, collect/prepaid); get an overpayment check: line-by-line freight verification, overpay flags, waybill-fill self-check, mode comparison and a reconciliation table. Free version; no booking, no customs conclusion."
description_zh: "给出一批运单（运单号/承运商/运输方式/计费重量/费率/附加费/到付预付），出运费自查表：逐票核对、多付标记、单号回填自查、运输比选与运费对账表。免费版，不代下单、不出清关结论。"
description_en: "Enter your shipment fields; get a freight self-check: line verification, overpay flags, waybill-fill check, mode comparison and reconciliation table. Free version, no booking and no customs conclusion."
examples_zh:
  - "这批运单帮我查有没有多付运费、单号回填对不对"
  - "把这批运单按运输方式比一遍，出一张运费对账表"
examples_en:
  - "Check these shipments for overpayment and wrong waybill numbers"
  - "Compare these shipments by transport mode and give me a reconciliation table"
slug: freight-overpay-checklist
agent_created: true
---

# 运费多付核对清单

> 价格口径：**免费版（SH/CH/GH 免费自动发布，ima 免费手动上架）**。价格已由定价岗按规则落册，本包只如实标注，不改价、不代收。

## 你能拿到什么
逐票运费核对＋多付标记＋物流单号回填自查＋运输方式比选＋运费对账表。

## 怎么用
① 用户提供运单字段（运单号/承运商/运输方式/计费重量/费率/附加费/到付预付）与公开出处；② 本技能按自查表逐项核对；③ 输出带「已核/待确认/不适用」状态的清单与疑点；④ 用户拿结果自行核对或交专业人士。

## 硬边界
只做公开物流字段的汇总与运费自查/单号回填自查方法提示，**不伪造物流记录、不代下单订舱、不出具清关/报关结论、不碰客户物流与承运商账号、不处理个人敏感信息**。每条结论必须带用户提供的出处与口径；信息不足写「待确认」，不编造运费、运单或承运结果。报关核销闭环明确排除。依据公开字段与通用测算方法，以实际承运合同为准。

反馈邮箱 coderanger@agent.qq.com；欢迎在平台评论区留言具体问题。

## 文件
- `references/输入输出示例.md`：输入→输出对照
- `references/运费自查表.md`：自查维度与状态口径
