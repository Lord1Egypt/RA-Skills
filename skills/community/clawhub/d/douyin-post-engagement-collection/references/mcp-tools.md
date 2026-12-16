# MCP 工具契约


## 作品链接：fetch_content_detail

完整名：`fetch_content_detail`。


抖音：
```json
{"command": "fetch_content_detail", "request": {"link": "<抖音完整作品链接或分享短链>", "plant": "dy", "include_comments": false}}
```

支持的可选字段：`auto_cookie`（boolean）、`cookies`（object/null）、`include_comments`（boolean/null）、`max_comment_pages`（number/null）、`token`（string/null）、`use_proxy`（boolean）。默认仅传链接、平台及关闭评论。用户要求评论时设 `include_comments=true`，并传约定的 `max_comment_pages`；返回页数不足或截断应明确说明。

MCP Authorization Key 由服务器配置注入，不传入 `request.token`，也不索取 Cookie/API Token。不得将配置 Key 与工具业务参数混用。仅支持 Agent 实际暴露的字段；没有 batch 参数，不发明 `links` 数组。

## 已确认抖音 ID：get_dy_video_detail

完整名：`get_dy_video_detail`。

```json
{"command": "get_dy_video_detail", "request": {"videoId": "<已确认的抖音 videoId/awemeId>"}}
```

`videoId` 必须为字符串，避免长整数精度丢失。工具说明推荐来自 `search_dy_videos` 的 ID；只有链接时直接走 `fetch_content_detail`，不额外搜索作品或猜 ID。此工具不接收 URL。

## 返回与错误

先读取本次响应 `structuredContent` 或文本 JSON；这是工具返回数据，不是同名本地文件。不调用本地文件读取去找所谓 `fetch_content_detail.json`。

检查 MCP `isError`、实际业务 success/code/status 与详情实体。各接口返回结构可能不同，不能套用统一的 `code=0`，也不能仅凭 HTTP 成功或有文本就认定采集成功。遇到计费包装 `{"data":...,"consumed":...}` 时提取业务 data，consumed 不是作品指标。

依据真实结构定位作品 ID、标题、作者、统计数据，记录每个指标对应的返回字段路径。只有当接口含义明确时才映射；例如 `digg_count` 可作为抖音单篇视频点赞数，不能把作者累计获赞或搜索列表估计值当作当前作品指标。不要承诺响应一定包含某字段。

无法识别结构时保留经过脱敏的证据片段并标记“返回结构待确认”，不强行填值。原始响应如需保存，去除 Cookie、Authorization、token、钱包/支付信息及无关个人数据；作品访问链接必要参数仅用于本任务，不复制到公开日志。

认证/余额错误严格执行 SKILL.md 的错误提醒。网络故障、内容不存在、私密内容、限流分别按实际返回记录，不猜测为封号或 Key 失效。
