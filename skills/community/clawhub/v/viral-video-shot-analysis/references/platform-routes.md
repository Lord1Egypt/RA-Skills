# 从作品链接获取可分析的视频

| 输入 | 工具和命令 | 参数 |
| --- | --- | --- |
| 小红书或抖音作品链接 | `collect_domestic` → `fetch_content_detail` | `request.link`、`request.plant`（`xhs` 或 `dy`）、`include_comments=false` |
| TikTok 作品 | `collect_overseas` → `get_social_post_detail` | `request.platform="tiktok"`、`request.postId` |
| Instagram 帖子或 Reels | 同一入口和命令 | `request.platform="instagram"`、`request.code` |
| YouTube 视频或 Shorts | 同一入口和命令 | `request.platform="youtube"`、`request.videoId` |
| 本地视频或可访问的视频直链 | 按 [媒体工具](mcp-tools.md) 处理 | 实际文件或可分析的媒体资源 |

作品标识取自标准链接或可核对的已知数据，保留为字符串。只使用响应中可确认属于目标作品、当前可读的媒体资源。只有标题、封面或指标时，请用户补视频文件或直链。其他平台可使用用户提供的文件或视频直链。

```json
{"command":"get_social_post_detail","request":{"platform":"instagram","code":"<作品编码>"}}
```

各条作品独立处理。若拿不到媒体，仍可整理已取得的公开信息，按实际情况说明该条视频的分析范围。
