# 输出

stdout 是一份 JSON。向用户只摘关键字段，不要整份粘贴。`empty` 不是失败。`payment_required` 也不是失败，它表示要先支付。`--dry-run` 只校验参数并打印 `request`，`status` 为 `dry_run`，不会下单。

命令内部会创建任务并按任务 id 查询。任务 id 会出现在成功结果的 `task_id` 里，但下一次新查询不要靠它复用，要重新支付。样例成功输出见 [../examples/sample-output.json](../examples/sample-output.json)；多状态信封见 [../examples/sample-envelopes.json](../examples/sample-envelopes.json)，均非实时结果。

## 仅校验

```json
{
  "status": "dry_run",
  "error_code": "OK",
  "message": "仅校验参数，未发起支付",
  "request": {}
}
```

## 待支付

```json
{
  "status": "payment_required",
  "error_code": "PAYMENT_REQUIRED",
  "message": "需要微信支付后才能获取内容",
  "out_trade_no": "S...",
  "WeixinPay-Required": "<paymentCode>",
  "weixin_pay_required": "<paymentCode>",
  "amount": "0.20",
  "currency": "CNY",
  "request": {}
}
```

`WeixinPay-Required` 和 `weixin_pay_required` 是同一段凭据，原样留在工具输出里，不要改写。硬约束：不得向用户展示原文，不得写入摘要、笔记或日志，不得转发到其它聊天、邮件或工具；只允许交给本机 `weixinpay_pay` 或支付卡片。对用户只说需要微信支付 0.20 元。没有 `weixinpay_pay` 时不要调用别的支付工具。付完后用 `request` 里的同一组业务参数，加上 `--out-trade-no`，再执行一次。不要改关键词、链接或条数。`request.url` 已是抽出后的链接。

## 成功、空结果、错误

```json
{
  "status": "success | empty | error",
  "error_code": "OK | NO_MATCH | PLAN_LIMIT | INVALID_ARGS | PENDING | AUTH_ERROR | RATE_LIMITED | EXPIRED | CANCELLED | BODY_MISMATCH | WXPAY | NOT_FOUND | API_ERROR | CONSUMED | FAILED | TASK | BAD_REQUEST",
  "message": "说明",
  "out_trade_no": "S...",
  "task_id": "uuid",
  "request_id": "可选，后端若返回则透传",
  "request": {},
  "results": []
}
```

- `status=success`：`results` 有数据。`error_code` 为 `OK`。
- `status=empty`：没有匹配。`error_code` 为 `NO_MATCH`。数组是 `null` 或空数组。退出码 0。
- `status=error`：看 `error_code` 和 `message`。
- `request` 是这次发给支付接口的正文，含 `skill_id`、`skill_version`、`action` 和业务字段。`action` 为 `wb_hot` / `wb_search` / `wb_post` / `wb_comment`。
- 没有 `cost`。价格固定在待支付信封的 `amount`，为 `0.20`。

## `results` 的形状

| 命令 | 成功时 |
| --- | --- |
| 热搜、搜索、评论 | 数组 |
| 博主微博 | 对象：`{ "post": [], "user": {} }` |

字段以接口原样为准。每个字段是什么意思，见 [fields.md](fields.md)。

## 向用户怎么说

- 热搜：排名、标题、热度。
- 搜索：正文摘要、作者、转发/评论/点赞、链接、时间。
- 博主：昵称、粉丝、关注、微博数、简介；有列表时再摘若干正文与互动。
- 评论：摘几条原文和点赞，不要把几十条 JSON 贴进对话。
- 不要编造手机号、微信号或未出现的数据。

错误应对见 [errors.md](errors.md)。

## English

stdout is one JSON object. Quote a few fields to the user. `empty` is a finished query with no match. `payment_required` means pay first, then rerun. `--dry-run` only validates and prints `request`; it does not pay.

`results`: hot / search / comments are arrays; posts are `{ post, user }`. Field glossary: [fields.md](fields.md). Actions: `wb_hot` / `wb_search` / `wb_post` / `wb_comment`.
