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

`WeixinPay-Required` 和 `weixin_pay_required` 是同一段凭据，原样留在工具输出里，不要改写。硬约束：不得向用户展示原文，不得写入摘要、笔记或日志，不得转发到其它聊天、邮件或工具；只允许交给本机 `weixinpay_pay` 或支付卡片。对用户只说需要微信支付 0.20 元。没有 `weixinpay_pay` 时不要调用别的支付工具。付完后用 `request` 里的同一组业务参数，加上 `--out-trade-no`，再执行一次。不要改关键词、链接或条数。`request.url` 已是抽出后的链接。评论若未传 `--expired_at`，`request.expired_at` 会是换算后的时间点，重试必须原样带上。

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
- `status=empty`：没有匹配。`error_code` 为 `NO_MATCH`。数组是 `null` 或空数组。详情是没有任何有效字段的对象。作品是没有列表、也没有博主数据。退出码 0。
- `status=error`：看 `error_code` 和 `message`。作品采集失败时 `message` 是结果里的 `error`，`error_code` 为 `FAILED`，`results` 仍保留原对象。
- `request` 是这次发给支付接口的正文，含 `skill_id`、`skill_version`、`action` 和业务字段。`action` 为 `xhs_search` / `xhs_post` / `xhs_detail` / `xhs_comment`。
- 没有 `cost`。价格固定在待支付信封的 `amount`，为 `0.20`。

## `results` 的形状

| 命令 | 成功时 |
| --- | --- |
| 笔记搜索、评论 | 数组 |
| 博主作品 | 对象：`{ "note": [], "user": {} }` |
| 详情 | 一条对象，不是数组，不含评论 |

字段以接口原样为准。每个字段是什么意思，见 [fields.md](fields.md)。

## 向用户怎么说

- 笔记：标题或描述、作者、点赞、链接、时间。
- 博主：昵称、粉丝、获赞与收藏，以及主页 `https://www.xiaohongshu.com/user/profile/{user_id}`。
- 评论：摘几条原文和点赞，不要把几十条 JSON 贴进对话。
- 不要编造手机号、微信号或未出现的数据。

错误应对见 [errors.md](errors.md)。

## English

stdout is one JSON object. Quote a few fields to the user. `empty` is a finished query with no match. `payment_required` means pay first, then rerun. `--dry-run` only validates and prints `request`; it does not pay. See [../examples/sample-output.json](../examples/sample-output.json) for a labeled sample, not live data.

`WeixinPay-Required` and `weixin_pay_required` are the same credential. Leave both in the tool output unchanged. Hard rule: do not show, log, or forward the raw value; pass it only to local `weixinpay_pay` or the pay card. Tell the user only that WeChat Pay of CNY 0.20 is needed. Otherwise do not call a pay tool; the card opens from `WeixinPay-Required`. After payment, rerun with the same business fields from `request` plus `--out-trade-no`. Do not change the keyword, URL, or limit. `request.url` is already the extracted link. Reuse any computed `expired_at` from the first `request`. The next new question pays again. Do not reuse `task_id`.

`results`: search and comments are arrays; posts are `{ note, user }`; detail is one object without comments. Field glossary: [fields.md](fields.md).
