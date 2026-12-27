# 错误时怎么做

| error_code | 退出码 | 含义 | 怎么做 |
| --- | --- | --- | --- |
| `PAYMENT_REQUIRED` | 0 | 需要微信支付。`status` 是 `payment_required` | 不要当失败，不要改参数重跑。不得展示、记录或转发原始 `WeixinPay-Required` / `weixin_pay_required`，只留给本机支付拉起。有 `weixinpay_pay` 就把凭据交给它；没有就不要调用 register、feedback、retry，卡片会从工具输出自动弹出。付完后用相同参数加 `--out-trade-no` 再执行一次 |
| `PLAN_LIMIT` | 1 | 条数超过付费上限 | 不要自动改成 30 或 40 再跑。说明上限（搜/作品 ≤30、评论 ≤40），或引导到 https://www.guaikei.com 开通 TOKEN。用户同意降低条数后才能重跑，那是一次新的支付 |
| `INVALID_ARGS` | 1 | 缺参数，或关键词、链接、枚举、条数不合法。还没支付 | 按 message 追问。不要猜，也不要改成合法值后自动执行 |
| `PENDING` | 1 | 结果还在处理。本轮轮询约 24 秒仍未完成 | 用同一个 `--out-trade-no` 和相同业务参数再执行一次。这是接着等，不是新的支付。**搜索**：空结果时后端可能不落库，会反复 PENDING；同单再等后仍无结果 → 换关键词去掉单号重新支付。**不要**把 PENDING 说成 `NO_MATCH` |
| `NO_MATCH` | 0 | 没有结果。`status` 是 `empty` | 如实说。作品/评论空数组，或过滤「No more videos」等占位后为空。搜索很少直接落到这里（见上条 PENDING）。放宽时间或换词必须先问过用户，而且是一次新的支付 |
| `AUTH_ERROR` | 1 | HTTP 401/403，鉴权或访问被拒绝 | 转述 `message`。本技能不带 TOKEN，少见。不要连续重试；有单号就保留，稍后再查 |
| `RATE_LIMITED` | 1 | HTTP 429，请求过快 | GET 取结果会自动短退避再试一次；若仍失败，转述 `message`，稍后再用相同参数（有单号就带上）再试，不要立刻连打。下单 POST 不自动重试 |
| `EXPIRED` | 1 | 支付码已过期，用户还没付成 | 去掉 `--out-trade-no` 重新执行。这是新的一笔支付。不要带着过期单号再查 |
| `CANCELLED` | 1 | 订单已取消 | 去掉 `--out-trade-no` 重新执行。不要再查这个单号 |
| `BODY_MISMATCH` | 1 | 这次参数和第一次下单时不一致 | 保留 `--out-trade-no`。用第一次输出里 `request` 的同一组关键词、链接、条数、枚举再执行。不要改参数，也不要新开一笔 |
| `WXPAY` | 1 | 支付渠道这次没确认完成 | 保留 `--out-trade-no` 和相同参数再执行一次。不要新开一笔 |
| `NOT_FOUND` | 1 | 单号或任务不存在 | 不要编任务 id。转述 `message`。用户要再查就去掉 `--out-trade-no` 重新支付 |
| `CONSUMED` | 1 | 这个 `--out-trade-no` 已经取过结果 | 不要用同一单号再查。下一次查询去掉 `--out-trade-no`，重新支付 |
| `FAILED` | 1 | 这次没有拿到可用内容 | 转述 `message`。不要用同一单号反复查。用户同意后再付一笔 |
| `TASK` | 1 | 任务暂时没确认 | 保留 `--out-trade-no` 和相同参数再执行一次。不要换任务 id |
| `BAD_REQUEST` | 1 | 请求不完整 | 转述 `message`。不要支付，也不要换单号硬查 |
| `API_ERROR` | 1 | 没有任务、结果无法识别、网络、超时、首次下单 5xx，或上面没有列出的失败 | 转述 `message`。已经有 `--out-trade-no`，且是超时或网络失败时，用相同参数再试一次。**首次下单**（还没有单号）遇到 5xx / 超时：**不要立刻再执行**，可能已生成订单；告诉用户可能没拿到支付码，稍后再确认或新开一笔。若信封带 `request_id`，转述给排查方 |

单次 HTTP 超时约 20 秒；付完后轮询最多约 24 秒（8×3s）。**仅 GET 取结果**在 5xx / 429 时自动短退避再试一次；**下单 / 履约 POST 不自动重试**（避免无单号时重复开单）。付款后带着同一 `--out-trade-no` 同参再跑是接着履约，不重复扣费。进程还在跑时不要再开一条相同命令。成功、`NO_MATCH`、`FAILED` 或 `CONSUMED` 之后，下一次新问题都要重新走支付。

## English

中文表是准的。Caps: search 30 / posts 30 / comments 40. Leave `WeixinPay-Required` untouched; after pay, rerun with `--out-trade-no`; `PENDING` continues the same trade; `PLAN_LIMIT` must not silently shrink the limit.
