# 变更

## 1.1.0

- 搜索支持可选 `--region`（ISO 3166-1 alpha-2；省略则默认按美国区检索；`UK`→`GB`；非法码付钱前 `INVALID_ARGS`）。仅 `tt_search`；作品/评论无此参数。
- 有值时写入支付正文 `region`；空/省略不传该字段。

## 1.0.0

- 首发 TikTok 按次付费技能：关键词搜索、博主作品、视频评论。
- X402：`POST /skillpay/invoke` + `GET /skillpay/tiktok/task`；单价 0.20 CNY。
- 条数对齐包月套餐：搜索 ≤30、作品 ≤30、评论 ≤40。
- action：`tt_search` / `tt_post` / `tt_comment`。
- 搜索 `sort` 0/1、`time` 0/1/7/30/90/180；作品 `sort` 0/1；无 duration、无 detail。
- `results` 三命令均为数组；过滤无 `aweme_id`/`cid` 占位。
- 字段表见 `fields.md`；空搜索可能表现为 `PENDING`。
