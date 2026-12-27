# 更新说明

## 1.0.0

- 首发：快手公开数据按次查询（微信支付 0.20 元/次）。
- 三个命令：视频搜索、博主作品、视频评论。
- X402 履约：`POST /skillpay/invoke` → 支付 → 同 Body + `X-Out-Trade-No` → `GET /skillpay/kuaishou/task`。
- 条数上限：搜索 30、作品 50、评论 60；默认 `limit=10`（作品只要博主数据时传 `0`）。
- action：`ks_search` / `ks_post` / `ks_comment`。
- CLI：`--version` / `-V`；帮助首行提示单价与耗时；`--dry-run` 免费验参。
