---
name: free-api-media
display_name: free-api 音视频工具箱
display_name_en: free-api Media Tools
description: 调用 free-api 媒体 MCP（音频格式转换/裁剪、多段音频合并、视频提取音轨、异步视频任务：压缩/裁剪/格式转换/转 GIF/合并/改尺寸/文字或图片水印/取帧/变速/旋转/马赛克/调色/字幕烧录、额度查询）。需要 02 网站登录 Bearer JWT，与网页共享日额度与共享额度包；支持公网/OSS URL 或 Base64 输入，产物走带 TTL 的签名下载链接/本地临时文件。触发词：音频转换、MP3 转 WAV、音频裁剪、音频合并、视频转音频、提取音轨、视频压缩、视频裁剪、视频转 GIF、视频合并、视频加水印、视频取帧、视频变速、视频调色、视频字幕烧录、媒体额度。
description_zh: 9 个媒体 MCP 工具：convert_audio、merge_audio、extract_audio、submit_video_job、submit_video_parts_job、get_job、download_job_result、cancel_job、get_quota；需要免费 API 登录令牌，复用网页额度。
description_en: 9 audio/video MCP tools (audio convert/merge/extract, async video jobs, quota) backed by free-api.
version: 0.1.0
author: aiconvg
allowed-tools: "convert_audio, merge_audio, extract_audio, submit_video_job, submit_video_parts_job, get_job, download_job_result, cancel_job, get_quota"
examples_zh:
  - "把这个 WAV 转成 192kbps 的 MP3，并裁出前 10 秒"
  - "把这三段音频按顺序合并成一个 MP3"
  - "把这个 MP4 的音轨提取成 MP3"
  - "把这个视频压缩到 10MB 以内"
  - "把这个视频转成 GIF，截取 0 到 8 秒"
  - "把两个视频合并，并烧录这份 SRT 字幕"
  - "查一下今天音频/视频还剩多少额度"
examples_en:
  - "Convert this WAV to a 192kbps MP3 trimmed to the first 10 seconds."
  - "Merge these three audio files into one MP3 in order."
  - "Extract the audio track from this MP4 as MP3."
  - "Compress this video to under 10 MB."
  - "Turn this video into a GIF from 0 to 8 seconds."
  - "Merge two videos and burn in this SRT subtitle."
  - "Check remaining quota for audio/video tools."
---

# free-api 音视频工具箱 MCP

本技能调用独立 MCP 服务 `free-api-media-mcp`（stdio 或 Streamable HTTP），把音频转换/合并/提取与异步视频任务做成 9 个结构化工具。所有工具一次调用返回一个 JSON，失败返回 `isError: true` 和 `[错误码] 消息`。

## 前置条件（必须先确认）

- 需要一个 **02 网站登录 Bearer JWT**（登录 `https://www.free-api.aiconvg.xin` 后的登录令牌），不是 API Key、不是页面 Cookie，也不是 `/api/*-gate/session` Cookie。
  - stdio：设置环境变量 `FREE_API_TOKEN`。
  - HTTP：请求头 `Authorization: Bearer <jwt>` 或 `X-Free-Api-Token: <jwt>`。
- 默认不带令牌返回 `[AUTH_REQUIRED]`，无效令牌返回 `[AUTH_INVALID]`，**不会静默降级为游客**。
- 仅在用户明确接受本机共用出口 IP 游客额度时，部署者才可设置 `MCP_ALLOW_GUEST=1`。
- **不要把令牌贴到对话、日志或仓库里**；提示用户在客户端环境变量/请求头里配置，不要要求发到聊天中。
- 用户未配置令牌时先说明；不要代持 Cookie 或绕过门卫。

## 工具选择

| 用户意图 | 调用工具 |
|---|---|
| 音频格式互转（MP3/WAV/M4A/FLAC/OGG/AAC）、码率调整、裁剪片段 | `convert_audio` |
| 按顺序合并 2–6 段音频 | `merge_audio` |
| 从视频中提取音轨为音频（可裁剪） | `extract_audio` |
| 单文件视频任务：压缩/裁剪/格式转换/GIF/改尺寸/文字水印/取帧/变速/旋转翻转/局部遮挡/调色 | `submit_video_job` |
| 多文件视频任务：合并视频/图片水印/字幕烧录 | `submit_video_parts_job` |
| 查询异步视频任务状态与结果元数据 | `get_job` |
| 下载已成功视频任务的结果产物 | `download_job_result` |
| 取消上传中/排队中/运行中的视频任务 | `cancel_job` |
| 查音频/视频共用日额度与共享额度包余额 | `get_quota` |

**不处理 / 边界：**
- 图片处理、PDF、文档/表格/字幕格式转换、简繁处理不在本包；分别走 image / pdf / docs MCP。
- 视频链接转文字（ASR 链路）不在本包。
- 视频任务为异步：提交后必须轮询 `get_job`，`status=succeeded` 后再调用 `download_job_result`；不要提交后立刻下载。
- 同一身份同时只能有 1 个进行中的视频任务；遇到 `VIDEO_USER_BUSY` 先查/取消旧任务或等待完成。

## 输入文件

音频/视频/水印图/字幕都支持二选一：

```json
{ "url": "https://example.com/clip.mp4" }
```
或
```json
{ "base64": "data:video/mp4;base64,AAAA...", "filename": "clip.mp4" }
```

- `url`：公网 URL 或 OSS 签名 URL；服务端拉取，已做 SSRF 防护（拒绝本机/私网/云元数据地址，重定向逐跳校验）。
- `base64`：标准 Base64 或 Data URL；可附 `filename`。**强烈建议带正确扩展名**（如 `.mp3`/`.mp4`/`.png`/`.srt`），供格式识别与上游参数校验。
- 大视频优先用 URL：HTTP 模式 JSON 请求体默认上限 32MB，Base64 无法传接近 200MB 的视频；stdio 模式虽可传更大 Base64，也受单文件上限与内存约束。
- 输入上限：音频单文件 ≤50MB/≤15 分钟；`merge_audio` 2–6 段总 ≤50MB；`extract_audio` 视频 ≤100MB/≤5 分钟；单视频任务 ≤200MB/≤10 分钟；分段任务总上传 ≤400MB，水印图 ≤5MB，字幕 ≤2MB。
- 如果用户只给了本地文件路径且客户端能读文件，可由客户端读成 Base64 或上传到可访问 URL；不要凭空编造 URL。

## 常用调用示例（JSON 参数）

```json
// convert_audio：WAV → 192kbps MP3，裁剪 0–10 秒
{
  "file": { "url": "https://example.com/tone.wav", "filename": "tone.wav" },
  "to": "mp3",
  "bitrate": 192,
  "start": 0,
  "end": 10
}
```

```json
// merge_audio：按顺序合并 2 段音频
{
  "files": [
    { "base64": "<base64>", "filename": "a.mp3" },
    { "base64": "<base64>", "filename": "b.mp3" }
  ],
  "to": "mp3",
  "bitrate": 128
}
```

```json
// extract_audio：从视频提取 MP3
{
  "file": { "url": "https://example.com/clip.mp4", "filename": "clip.mp4" },
  "to": "mp3",
  "bitrate": 128
}
```

```json
// submit_video_job：压缩到 10MB 以内
{
  "type": "compress",
  "file": { "url": "https://example.com/clip.mp4", "filename": "clip.mp4" },
  "target_mb": 10,
  "resolution": "720p"
}
```

```json
// submit_video_job：取帧（宫格）
{
  "type": "frames",
  "file": { "base64": "<base64>", "filename": "clip.mp4" },
  "frame_mode": "grid",
  "image_format": "jpg",
  "count": 9,
  "width": 480
}
```

```json
// submit_video_job：文字水印
{
  "type": "watermark",
  "file": { "base64": "<base64>", "filename": "clip.mp4" },
  "text": "free-api",
  "position": "br",
  "size": "medium",
  "opacity": 0.8,
  "color": "white"
}
```

```json
// submit_video_parts_job：合并 2 段视频
{
  "type": "merge",
  "files": [
    { "base64": "<base64>", "filename": "a.mp4" },
    { "base64": "<base64>", "filename": "b.mp4" }
  ],
  "resolution": "720p",
  "quality": "standard"
}
```

```json
// submit_video_parts_job：图片水印（第 2 个文件为 PNG/JPG/WebP）
{
  "type": "watermark",
  "files": [
    { "base64": "<video>", "filename": "clip.mp4" },
    { "base64": "<logo>", "filename": "logo.png" }
  ],
  "position": "br",
  "size": "medium",
  "opacity": 0.8
}
```

```json
// submit_video_parts_job：字幕烧录（第 2 个文件为 SRT/VTT/ASS/SSA）
{
  "type": "subtitle",
  "files": [
    { "base64": "<video>", "filename": "clip.mp4" },
    { "base64": "<srt>", "filename": "a.srt" }
  ],
  "position": "bottom",
  "size": "medium"
}
```

```json
// 轮询 / 下载 / 取消
{ "job_id": "<submit 返回的 job_id>" }
```

```json
// get_quota
{ "capability": "audio" }
```

### 视频参数速查

- `compress`：`target_mb` 0.5–200（默认 10）、`resolution` original/1080p/720p/480p。
- `trim`：`start`/`end` 秒，至少一个，`end > start`。
- `convert`：`format` mp4/webm/mov/mkv、`quality` high/standard/small、`resolution`。
- `gif`：`start`/`end` 区间 ≤15 秒、`width` 240/320/480、`fps` 5/10/15。
- `resize`：`aspect` original/16:9/9:16/1:1/4:3/3:4、`resize_mode` crop/pad、`quality`、`resolution`。
- `frames`：`frame_mode` single/grid/multi、`image_format` jpg/png；single 用 `time`；grid 用 `count` 4/6/9 与 `width` 320/480/640；multi 用 `times`（1–9 个秒数）与 `width`。
- `speed`：`speed` 0.25–4；`rotate`：`op` cw90/ccw90/180/hflip/vflip；`mosaic`：`style` mosaic/blur、`position`、`size`；`filter`：`preset` warm/cool/vivid/mono/film/bright、`strength` 0.1–1。
- `watermark` 文字：`text` ≤60 字符、`position` 九宫格、`size`、`opacity` 0.1–1、`color` white/black；图片水印与字幕走 `submit_video_parts_job`。

## 产物处理

成功结果 JSON 中包含 `output` 产物对象：

- HTTP 模式：`output.download_url` 是带 TTL 的签名下载链接（默认 1 小时），用 HTTP 下载后把文件交给用户/后续工具；过期/篡改返回 404/403；不要永久缓存链接。
- stdio 模式：`output.file_path` 是本地临时文件路径；小文件（默认 ≤256KB）还会带 `output.base64`。
- 产物元数据有 `artifact_id`、`filename`、`mime`、`bytes`、`sha256`、`expires_at`。
- 音频工具直接返回 `format`/`mode`/`bitrate`/`parts`/`input_bytes`/`output_bytes`/`input_duration`/`duration`/`elapsed_ms` 等响应头元数据。
- 视频任务：`submit_*` 返回 `job` 与 `next: { poll, download, cancel }`；`get_job` 返回 `status`（uploading/queued/running/succeeded/failed/canceled/expired）、`progress`、`queue_position`、`result`、`error`；`download_job_result` 返回 `output` 产物与格式/时长/耗时元数据。
- 视频任务上游结果默认保留 1 小时（`job.expires_at`）；本地产物 TTL 默认 3600 秒，过期后需重新提交任务。

## 额度与错误

- 音频与视频任务共用 `audio` 能力日额度及共享额度包（参考：游客 3 / 免费 20 / 付费 100，具体以 02 实际配置为准）；同步音频调用与视频任务创建各计 1 次；`get_job`、`download_job_result`、`cancel_job`、`get_quota` 不计数。
- 视频任务创建被上游拒单（400/429/5xx）时门卫自动返还 1 次；创建成功后处理失败/取消不返还。本地参数/SSRF/入参校验在请求上游前拦截，不扣额度。
- 常见错误码处理：
  - `AUTH_REQUIRED` / `AUTH_INVALID`：提示用户配置或更新登录令牌；不要降级成游客（除非部署者明确开启 `MCP_ALLOW_GUEST=1`）。
  - `QUOTA_EXCEEDED`：今日额度/共享额度包已用尽，或返回 `VIDEO_USER_BUSY`（已有进行中的视频任务）；前者提示兑换额度包/升级/次日再试，后者先用 `get_job` 查看并等待或 `cancel_job`。
  - `PAYLOAD_TOO_LARGE`：文件超过上限；压缩/裁剪/拆分后再试，或改用 URL 输入。
  - `INVALID_PARAM`：参数越界、不支持的格式/扩展名、水印图/字幕无效、任务未完成/已过期/不存在/不可取消；按错误消息修正，不要盲目重试浪费额度。
  - `URL_NOT_ALLOWED` / `FILE_FETCH_FAILED`：改用公网可访问 HTTPS/OSS 签名链接或直接 Base64，不要尝试绕过 SSRF 防护。
  - `SERVICE_UNAVAILABLE` / `UPSTREAM_ERROR`：队列已满（`VIDEO_QUEUE_FULL`）、上游超时/网络不可达或服务异常；稍后重试并告知用户。

## 连接配置

stdio：

```json
{
  "mcpServers": {
    "free-api-media": {
      "command": "npx",
      "args": ["-y", "free-api-media-mcp"],
      "env": { "MCP_TRANSPORT": "stdio", "FREE_API_TOKEN": "<jwt>", "LOG_LEVEL": "error" }
    }
  }
}
```

HTTP 模式：`POST http://127.0.0.1:8425/mcp`（Streamable HTTP），公网托管端点为 `https://www.free-api.aiconvg.xin/mcp/media`；请求头带 `Authorization: Bearer <jwt>` 或 `X-Free-Api-Token`。本地默认仅监听回环，自托管公网部署需放在 HTTPS 反代之后。

## 边界

- 本服务**不修改** 02 生产服务、nginx、门卫与现有 13 个托管 MCP 工具。
- 视频任务为异步，单身份同时 1 个进行中任务，全局并发 2、队列 20（由上游控制）；请勿并发提交多个任务。
- 分段任务在单次工具调用内完成创建/上传/commit；接近 400MB 总上传会占用较多内存，建议优先用 URL 并控制段数。
- 不承诺长期保存产物；TTL 过期后需重新调用生成。
