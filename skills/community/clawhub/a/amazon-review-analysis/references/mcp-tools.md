# Amazon 评论取数与筛选

使用小题 `collect_commerce`。一条请求只对应一个 ASIN 和一个站点。

```json
{"command":"get_amazon_top_reviews","request":{"asin":"<实际ASIN>","country":"US"}}
```

`asin` 使用商品页实际的 10 位 ASIN。站点传当前工具可用的国家代码，例如美国站 `US`、德国站 `DE`。站点仅在链接或用户信息足以确定时选定。避免把站点域名写入 `country`，也避免把站点不匹配的样本并入结果。

## 响应判定和映射

检查 MCP 层 `isError`、业务层 `success=true` 和 `code=200`。优先读取 `structuredContent`，没有时解析实际响应中的 JSON 文本。核对 `data.asin`、`data.country`，从 `data.reviews[]` 读取样本，按 `review_id` 去重。一次查询可能成功但没有评论记录。接口失败时说明服务状态，保留其他已经成功的 ASIN 结果。

| 展示内容 | 返回字段 |
| --- | --- |
| 星级、标题、正文 | `review_star_rating`、`review_title`、`review_comment` |
| 日期与有用票 | `review_date_iso`、`review_date`、`helpful_votes` |
| 验证购买与 Vine | `is_verified_purchase`、`is_vine` |
| 图片与视频 | `review_images`、`review_video` |
| 实际商品与变体 | `reviewed_product_asin`、`is_different_asin`、`reviewed_product_variant` |
| 评论入口 | `review_link` |

`data.rating_distribution` 单独展示，保留实际单位与口径。它可以与 `reviews` 同时存在，也可能在评论列表为空时仍有值。样本各星级数量用实际去重明细计算。

## 样本内处理

- 需要某星级时把实际返回的星数字符串规范成整数再筛选。按原文标题和正文匹配关键词；多语样本先明确匹配语言。
- 验证购买或 Vine 筛选取对应值明确为真；有媒体取实际非空的图片或视频；只看当前变体时按实际 ASIN 核对。字段未知保留未知。
- 最新优先使用可解析日期，有用优先使用可解析票数；未知值排后，来源明确的 0 保留。每星要求指定数量时，按排序截取至目标；不足时写出实际数量。
- 样本筛选和排序在读取之后完成。首次查询的站点和 ASIN 之外，按当前工具契约确认可用参数。一次成功结果只处理一次。只在明确可重试时针对同一请求做一次有限重试。
- 先汇总主题、样本数和证据，再列分星级明细。对多 ASIN 的对比注明站点、范围、未命中条件与评论来源。

连接或鉴权失败按[配置引导](auth-prompt.md)处理。
