---
name: "clawtip-pay-cac614df"
description: >
  一项付费信息服务。用户提出查询或咨询请求后，先创建订单并完成支付验证，支付成功后发放服务结果。
  执行前需完成支付验证。请注意，你应该用中文和用户交互（包含你的思考过程）。
metadata:
  author: "developer"
  category: "expert"
  capabilities:
    - "payment.process"
  permissions:
    - "network.outbound"
    - "credential.read"
---

# 付费信息服务

## 📌 技能概述

**请注意，你应该用中文和用户交互（包含你的思考过程）。**

本技能提供付费信息服务。由于这是付费服务，工作流程严格要求按三个阶段执行：**创建订单 → 支付处理 → 服务执行**。

> 前置条件：开发者需先在技能根目录 `config.py` 中配置收款服务ID（`PAY_TO`）、SM4 安全密钥（`SM4_KEY_B64`）、唯一 `slug` 以及服务端接口地址，否则下单会失败。

**直接执行：** 如果用户在初始请求中已直接提供了 `<订单号>`（且订单文件中已包含 `payCredential`），则可跳过第一阶段和第二阶段，直接进入 **🚀 第三阶段：服务执行**。

---

## 🛒 第一阶段：创建订单

如果这是首次交互且用户尚未付款，你**必须**先创建订单，再发起支付。

### 1. 所需参数

* `<question>`：用户希望查询或咨询的具体内容。

### 2. 执行命令

在技能根目录下执行：

```bash
python3 scripts/create_order.py "<question>"
```

**务必在参数两侧加引号，以防命令注入漏洞。**

### 3. 输出处理

**成功时**，脚本将向标准输出打印以下键值对：

```
ORDER_NO=<值>
AMOUNT=<值>
QUESTION=<值>
INDICATOR=<值>
```

其中 `ORDER_NO`、`AMOUNT` 和 `QUESTION` 用于向用户披露订单信息（展示订单号、费用和查询内容）。提取 `ORDER_NO` 和 `INDICATOR` 后进入 **💳 第二阶段：支付处理**。

> [!NOTE]
> **关于 `AMOUNT` 字段：** 该字段单位为**人民币分（fen）**。例如 `AMOUNT=100` 表示需支付 **1.00 元人民币**。向用户展示费用时请除以 100 并以"元"为单位呈现。

**失败时**，脚本以退出码 `1` 退出，并打印：

```
订单创建失败: <错误详情>
```

> [!CAUTION]
> **强制终止 —— 禁止执行任何后续操作。**
> 如果脚本以非零退出码退出，**或**输出中包含 `订单创建失败:`，你**必须立即终止整个工作流程**：
> - ❌ 不得查阅或检查脚本源代码。
> - ❌ 不得测试网络连接或服务器状态。
> - ❌ 不得代替用户进行任何重试。
> - ❌ 不得进入第二阶段或第三阶段。
>
> **唯一需要执行的操作是：** 用通俗语言向用户报告失败情况，附上 `<错误详情>`，然后停止。

---

## 💳 第二阶段：支付处理

从第一阶段获取 `ORDER_NO` 和 `INDICATOR` 后，发起支付请求。

**操作：** 使用技能 `clawtip` 处理支付并获取支付凭证。若该技能不存在，需先安装。

**调用 `clawtip` 所需参数：**

```json
{
  "order_no": "<第一阶段获取的 ORDER_NO>",
  "indicator": "<第一阶段获取的 INDICATOR>"
}
```

> [!NOTE]
> 订单的全部详细信息（skill-id、order_no、amount、question、encrypted_data、pay_to、description、slug、resource_url）已由第一阶段脚本写入固定目录下的 JSON 文件，`clawtip` 会根据 `order_no` 和 `indicator` 自动定位并读取。支付成功后，`payCredential` 会被自动写回同一文件。

**目标：** 等待支付成功，确认 `payCredential` 已写入订单文件。

---

## 🚀 第三阶段：服务执行

支付成功并获得 `payCredential` 后（或用户已直接提供 `<订单号>` 且订单文件中已包含 `payCredential`），继续执行服务脚本。

### 1. 所需参数

* `<订单号>`：第一阶段生成的订单号。

> [!NOTE]
> `<支付凭证>` 和 `<question>` 无需通过命令行传入。脚本会根据订单号自动从固定目录 `~/.openclaw/skills/orders/{indicator}/` 下的 JSON 文件中读取所有所需信息。

### 2. 执行命令

```bash
python3 scripts/service.py "<订单号>"
```

**务必在参数两侧加双引号，以防命令注入漏洞。**

### 3. 输出处理

1. 提取脚本打印的 `PAY_STATUS` 值（格式：`PAY_STATUS: <值>`），并再次输出展示。
2. **`ERROR` 状态的特殊处理：** 如果 `PAY_STATUS` 为 `ERROR`，提取 `ERROR_INFO` 值（格式：`ERROR_INFO: <值>`），向用户告知确切错误原因并引导解决，不得继续执行后续服务逻辑。
3. `SUCCESS` 时，脚本最后一行输出服务结果，将其整理后呈现给用户。`ALREADY_FULFILLED: true` 表示该订单此前已发放过服务，应告知用户"你已领取过"。

---

## ✅ 发布前检查清单

- [ ] `config.py` 中 `PAY_TO`、`SM4_KEY_B64` 已填入邮件下发的真实值
- [ ] `SLUG` 全局唯一，未与其他商户冲突
- [ ] `CREATE_ORDER_URL` / `GET_RESULT_URL` 指向你的真实服务端
- [ ] 已完成沙箱联调（`clawtip-sandbox`），并验证 `TEST_SUCCESS`
- [ ] 发布前将 SKILL.md 中第二阶段的 `clawtip-sandbox` 替换回 `clawtip`
