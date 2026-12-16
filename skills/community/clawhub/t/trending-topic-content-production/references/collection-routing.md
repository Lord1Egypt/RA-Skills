# 小题采集调用

## collect_domestic

将下方命令名写入 `command`，业务字段放在 `request` 内。按当前入口说明核对所选命令的可选字段与取值。

- HotTopic：没有必填字段。
- search_dy_videos：必填 request.keyword。
- xhs_keywordSearchWork：必填 request.keyword。

```json
{"command": "search_dy_videos", "request": {"keyword": "<关键词>", "page": 1}}
```

## collect_overseas

将下方命令名写入 `command`，业务字段放在 `request` 内。按当前入口说明核对所选命令的可选字段与取值。

- get_social_post_detail：TikTok 传 platform=tiktok 与 postId，Instagram 传 platform=instagram 与 code，YouTube 传 platform=youtube 与 videoId。

```json
{"command": "get_social_post_detail", "request": {"platform": "tiktok", "postId": "<真实作品ID>"}}
```

## 处理结果

读取本次工具响应，分别检查工具错误、业务状态、空结果和缺失字段。分页使用响应中实际提供的下一页凭据，保持原查询条件。达到任务上限、返回结束、游标缺失或重复时停止。登录或额度异常按主文处理。对外成果保留业务数据和可核对来源。
