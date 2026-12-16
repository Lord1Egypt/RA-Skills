# 作品链接补全

1. 优先采用同一条作品的 `post_url`，确认是快手作品页。
2. 原链接缺失时，检查该条作品自己的 `video_urls` 与 `cover_url`。仅从 `kwaicdn.com`、`kwimgs.com`、`yximgs.com` 及其合法子域的媒体 URL 查询参数 `clientCacheKey` 提取 `3x` 开头的分享标识。样式类似 `3x..._b.mp4`。多个地址有不同标识时不补全。
3. 按 `https://www.kuaishou.com/short-video/<分享标识>` 生成候选作品页。抽检页面的作者与文案后才纳入交付。数字作品 ID 和媒体直链不能作为作品页替代品。

可用随包脚本整理已取得的成功页。脚本只在本地提取链接和去重。核对 `resolved_post_url` 后将它映射到 Excel 的 `post_url`，其他链接证据字段留在内部数据。

```bash
python3 scripts/prepare-export.py page-1.json page-2.json --out posts-for-review.json
```
