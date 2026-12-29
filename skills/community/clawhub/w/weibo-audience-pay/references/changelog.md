# 变更

## 1.0.1

- 新增博主微博命令 `post-cli.js`（`wb_post`）：数字 UID 或主页链接拉取已发微博；`--limit 0` 只要博主资料。
- 条数对齐包月：博主微博 ≤30。
- 消歧：正文链接走评论；UID / `weibo.com/u/{uid}` / `weibo.com/{uid}` 走作品；花名主页不支持。

## 1.0.0

- 首发微博按次付费技能：热搜、关键词搜索、单条评论。
- X402：`POST /skillpay/invoke` + `GET /skillpay/weibo/task`；单价 0.20 CNY。
- 条数对齐包月套餐：搜索 ≤30、评论 ≤50；热搜无条数参数。
- action：`wb_hot` / `wb_search` / `wb_comment`。
