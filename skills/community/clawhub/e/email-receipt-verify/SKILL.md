---
name: email-receipt-verify
slug: email-receipt-verify
displayName: 发信回执核对
version: 1.0.2
description: "A companion check for the email setup advisor. After an email is sent, it verifies receipts and delivery status: checks receipt fields, reviews the Sent log, flags bounce warnings, and produces a three-tier verification report. Verification only - it never sends mail, troubleshoots setup, drafts body text, or claims delivery success."
summary: 信发出去之后，帮你查「到底到没到」，出一份说得清的核对报告。
tags: [邮件, 邮箱, 送达核对, 回执, 退信, 已发送, 邮件核验, 办公效率, 发信核对]
agent_created: true
display_name_en: "Email Receipt Verification"
description_en: "A companion check for the email setup advisor. After an email is sent, it verifies receipts and delivery status: checks receipt fields, reviews the Sent log, flags bounce warnings, and produces a three-tier verification report. Verification only - it never sends mail, troubleshoots setup, drafts body text, or claims delivery success."
---
examples_zh:
  - "帮我核一下今天发出去的邮件回执"
examples_en:
  - "What can this skill do for me?"


# 发信回执核对

## 这是什么

邮箱配置参谋（花名「邮必通」）蜂窝体的配套技能第 2 件。

配套的发信技能负责「把信发出去」并发回一张结构化回执；本技能负责「核对」——拿着回执查证据，告诉你这封信到底到了哪一步：已确认送达、已确认退回，还是无法确认。

## 什么时候用

- 你刚让助手发过一封邮件，想知道「到底到没到」；
- 你收到一封退信或系统警告邮件，想知道是哪封、为什么退；
- 批量发信后想出一列核对清单，逐封看清状态。

## 三项核对能力

1. **回执核验**：检查发信技能产出的结构化回执——收件人 / 主题 / 时间 / 通道 / 提交状态，字段缺一列出来，状态异常标出来。
2. **已发送核对**：走已配置通道查「已发送」文件夹，确认这封信真的投出去了；按收件人 / 主题 / 时间对上号。
3. **退信与警告识别**：识别来信中的退信通知、投递延迟警告、垃圾邮件退回，归类原因（地址不存在 / 对方拒收 / 内容被判垃圾 / 临时故障），关联到对应发信记录。

## 核对报告（三级结论，不许合并）

每次核对输出一份报告，结论只有三档，如实标注、不向上靠：

| 结论 | 意思 |
|---|---|
| **已确认送达** | 在已发送记录中找到该信，且未收到退信或延迟警告 |
| **已确认退回** | 收到明确退信，标注退回原因 |
| **无法确认** | 只能确认「提交成功」——通道不支持送达回执时如实写这一档，不说「发送成功」了事 |

## 试试这样说（实例）

装好后直接对助手说这样的整句话，就能用起来（中文）：

- 「帮我核对一下刚才发给李四的那份报价单，看到没到他」
- 「查一下今天的退信，告诉我是哪几封、为什么退」
- 「把我今天发出去的邮件列个核对清单，逐封标状态」

英文说法：

- "Verify the delivery status of the quotation I just sent to Li Si"
- "Check today's bounce-backs and tell me which emails failed and why"
- "List all emails I sent today with a delivery status for each"

前提：邮箱已通过配套的邮箱配置参谋完成接入；发信动作由配套的发信技能执行并产出回执，本技能只核对、不代发。

## 工作规矩

1. **核对完主动回告**：报告固定三段——核对了什么 / 三级结论是什么 / 需不需要转介处理。
2. **只读不改**：核对过程只读取记录与来信，不删信、不改信、不重发。
3. **结论三档不合并**：查不到证据就写「无法确认」，不把「提交成功」说成「送达成功」。

## 四条边界（不做什么，必须守住）

1. **不发邮件**——发信是配套发信技能的活；用户要发信时转介回去。
2. **不做邮箱接入选路与排障**——那是邮箱配置参谋专家包的活；连不上、配不对，转介回专家包。
3. **不代写正文、不二次利用内容**——核对读取的信件内容只用于本次核对结论，不存储、不挪作他用。
4. **不碰机器人通道与节点通报**——归另一条产品线；遇到直接拒绝并说明分工。

## 异常与卡点

- 通道未配置 / 鉴权失败：停止核对，回告「通道未就绪」，转介邮箱配置参谋专家包排障。
- 回执缺失：请用户补发信记录或直接按已发送文件夹核对，不臆造回执字段。
- 查无已发送记录：如实写「无法确认」，给出可能原因（时间范围不对 / 走了其他通道），不硬给结论。

## 诚实边界

- **邮件系统做不到 100% 确认「对方打开看过」**——本技能结论只到「送达 / 退回 / 无法确认」这一层，做不到「已读」，不夸口。
- 部分通道不提供送达回执，此时结论封顶「无法确认（提交成功）」。
- 涉及具体邮箱账号、密码、令牌的操作由用户本人完成，本技能不接触凭证。

## 兼容环境

- 适用通道：已配置的 IMAP/SMTP 邮箱或平台内建邮箱通道。
- 依赖：发信动作由配套发信技能执行并产出结构化回执；邮箱接入由邮箱配置参谋专家包引导完成。

---

## 结果示例（客户输入 → 交付输出）

> 给客户看的真实产出样例——一眼看懂"这是什么、能拿到什么、是不是我的痛点"。内容为脱敏示例，实际输出依输入与规则表而定。

**客户输入**：「帮我核一下今天发出去的邮件回执」

**交付输出**：

```
回执核对表：每封邮件状态（已读/未回/退回）、时效、异常项标红，附原文路径。
```

