# 事件协议速查（WSS /v1/realtime）

来源：https://platform.moss.cn/docs/reference/moss-live （以线上为准）

帧格式：客户端与服务端的事件都是 JSON 文本帧 `{"action":"事件名", ...}`（服务端事件把数据放在 `data`）；音频/视频是独立二进制帧，不混在 JSON 里。

## 客户端事件（应用 → 服务端）

### 会话控制

| 事件 | 必填 | 要点 |
|---|---|---|
| `attach_session` | `action` | 连接后第一条消息。`session_id`（新会话 null / 恢复传原 ID）、`memory_scope`（session 默认 / user 需 URL 带稳定 `user`）、`delegation.type`（none / server / client）。**`memory_scope` 与 `delegation` 只能在 attach_session 里设**，URL 参数无效 |
| `session.update` | `action`、`session` | 只发要改的字段，未发的保留原值；任一流字段不合法则本次全部不生效 |
| `session.close` | `action` | 挂断；发完保持连接最多 5 秒等 `session.closed` |
| `ping` | `action` | 可选保活，`timestamp` 原样回显 |

`session.update` 的 `session.*` 字段：

| 字段 | 取值 |
|---|---|
| `persona` | `{name, aliases[], prompt}`；`prompt` ≤ 8000 Unicode 字符；传 null 恢复默认 |
| `instructions` | ≤ 16000 Unicode 字符；空字符串清空，**不接受 null**；未知字段整条被拒 |
| `tools` | 自定义前台工具数组，≤ 128 个；更新时整体替换，空数组清空 |
| `scenario` | null / 字符串 / `{preset, description}`；preset = `eager`（积极）/`normal`/`cautious`（谨慎）；description ≤ 4000 字符，冲突以描述为准 |
| `idle_timeout_s` | 5–60 秒；0 或 null 关闭；默认关闭 |
| `wake_policy` | `{type: speech \| speech_and_vision \| none, vad_threshold?: 0–1}`；首次交互前设 speech/speech_and_vision 会以待机状态启动 |
| `reply_language` | zh/en/ja/ko/de/fr/es/ru/it/pt/tr/el/id/ms；`auto` 或 null 恢复自动 |

### 音色与音频输入

| 事件 | 必填 | 要点 |
|---|---|---|
| `change_voice` | `voice_name` | 音色 ID（来自 `GET /v1/audio/voices` 的 `data[].id`）；通话中改，从下一轮生效，正在播的不变 |
| `mic_state` | `enabled` | true/false |
| `media.mode` | `binary_protocol:"tagged-v1"` | 发视频前必须启用；启用后音频帧前加 `0x00` |
| `media.output.configure` | 三项至少一项 | `volume_db` -20~16、`speed` 0.5~1.5、`delivery_lead_ms` 300~10000（0 恢复默认） |

### 媒体协商

`media.configure`（字段全部可选，`profile` 有 `standard` / `low` 预设，单项可覆盖）：

- `output_audio`: `format` pcm16/opus/mp3、`sample_rate`（pcm16: 48000 默认/24000/16000；opus 固定 48000；mp3: 16000–48000）、`bitrate`
- `input_audio`: `format` pcm16/opus、`sample_rate`（仅 opus 建议值）、`bitrate`（仅 opus，6000–128000，默认 24000）
- `video.stream`: `codecs`（vp9/vp8/h264，按优先序）、`fps` 1–30、`bitrate_kbps` 16–4000、`keyframe_interval_ms` 1000–60000、`max_long_side` 128–1920
- `video.max_long_side` 服务端抽图长边（默认 512）、`video.jpeg_quality` 0.1–1（0.75）、`video.interval_ms` 200–5000（1000，高频跟踪可 250–500）
- `playback`: `client`（默认，按真实播放进度回执）/ `server`（服务端代为确认，用于只转写/录制/转发、本地不实时播放的场景）

### 视频

| 事件 | 必填 | 要点 |
|---|---|---|
| `video.state` | `source`、`enabled` | `source` = camera / screen；必须**协商成功并拿到 codec 之后**再发；`audio:true` 只对 screen 有效（0x07 帧：1B Tag + 8B uint64 小端 16 kHz 采样计数 + 16 kHz 单声道 PCM16 或 Opus MLD1） |
| `video.stream_focus` | `source` | camera / screen / auto（都有输入时优先摄像头） |

### 播放回执

| 事件 | 必填 | 说明 |
|---|---|---|
| `playback.chunk.completed` | `run_id`、`turn_id`、`chunk_id` | 该片段**实际播完**时发，三个 ID 原样回传 |
| `playback.completed` | `run_id`、`turn_id` | 收到 `response.audio.done` 且整轮音频实际播完 |
| `playback.stopped` | 同上 + `played_audio_ms` | 被打断时先确认已完整播完的片段，再回传当前片段已播毫秒数（未开始为 0） |

### 主动播报与取消

```json
{"action":"response.create","event_id":"welcome-1","response":{"speech":"欢迎使用，请问有什么可以帮您？","interrupt":false}}
```

- `response.call_ids`（工具续答，需先收到 `conversation.item.created`）、`response.speech`（1–2000 字符，原样朗读）、`response.instructions`（1–4000 字符）—— 三者每次只能填一个。
- `interrupt:true` 立即打断当前播报；`false` 排队，最多 8 条（超限 `response_queue_full`）。
- `event_id` 会回显在 `response.created.data.client_event_id`，可据此 `response.cancel`。
- `response.cancel`：`run_id` 或 `event_id` 二选一，都不填取消当前回复；不取消后台异步工具任务（用 `session.tool_task.cancel`）。

### 上下文与工具

| 事件 | 说明 |
|---|---|
| `client_context.update` | `context.time_zone` 必填 IANA 名，`context.location{latitude,longitude}` 可选；不上报按北京时间 |
| `session.thinking.append` | 发事实/进度，≤ 2000 字符，可带 `delegation_id`、`event_id` |
| `session.commentary.append` | 可向用户表达的进度/结果，≤ 2000 字符，`status` = completed（默认）/in_progress/failed |
| `session.instructions.append` | 追加会话级指令，≤ 2000 字符，累计不超过 16000 |
| `session.files.attach` | 仅 server：`file_ids[]` 关联沙箱文件（上传成功 ≠ 关联成功） |
| `session.delegation.submit` / `.list` / `.cancel` | 仅 server 提交/查询；cancel 对 client/server 都可 |
| `conversation.item.retrieve` / `.delete` | `item_id` 读取/删除历史条目（手动条目上限 2000） |

## 服务端事件（服务端 → 应用）

### 生命周期

| 事件 | 关键字段 |
|---|---|
| `session_attached` | `data.session_id`、`data.memory_scope`、`data.delegation`（实际生效值，以返回为准）。**计费从这里开始计时** |
| `session.updated` | `data.error`（空 = 成功，非空 = 本次配置未生效）、`data.tools`、`data.reply_language` |
| `voice_changed` | `data.name`（当前生效音色 ID） |
| `session.paused` | 待机原因与唤醒策略 |
| `session.resumed` | `data.reason`（speech/client/reply/output/disabled）、`data.paused_ms` |
| `session.closing` | `data.code`、`data.reason`、`data.reconnect`；收到后继续监听，无需补发 close |
| `session.closed` | `data.session_id`、`data.usage{audio_duration_ms, video_duration_ms, web_search_count}` |
| `error` | 协议错误，读 `error.code` 分派处理；连接通常保持 |

### 文本

| 事件 | 说明 |
|---|---|
| `input.transcript.updated` / `.done` | 用户语音文本；`data.text` 是当前**完整**文本，覆盖显示 |
| `input.transcript.revised` | 已确认用户文本的修订 |
| `output.transcript.updated` / `.done` | 模型语音文本，同上按快照覆盖 |
| `response.created` | 一次回复开始；`data.run_id`、`data.turn_id`、`data.client_event_id` |
| `response.ended` | `data.status` = completed / aborted（aborted 且没收到任何文本音频时清理空消息） |
| `response.cancelled` | 回复被取消 |
| `response.done` | 本轮结束汇总 |

### 音频

| 事件 | 说明 |
|---|---|
| `response.audio.started` | 准备接收该回复音频 |
| `response.audio.context` | 携带**下一条二进制音频**的 `run_id`、`turn_id`、`chunk_id`；非 48 kHz PCM 时带 `duration_ms` |
| `response.audio.stop` | 立即停止对应 `run_id`/`turn_id` 播放并清空待播，然后发 `playback.stopped` |
| `response.audio.done` | 该回复音频已发完 |
| `response.interrupted` | 被打断，按 run_id/turn_id 标记并清进行中状态 |

### 其它

`media.configured`（音频/视频协商结果，含 `data.video.stream.codec`）、`media.output.configured`、`client_context.updated`、`input.speech.started` / `.stopped`、`response.function_call_arguments.done`、`response.function_call.cancel_requested`、`conversation.item.created/retrieved/deleted`、`session.files.attached`、`session.delegation.submitted/created/updated/listed/cancelled`、`session.tool_task.revise/cancel/updated`、`session.thinking.appended`、`session.commentary.appended`、`session.instructions.appended`。

## 订阅顺序（别弄反）

```
握手 → attach_session → session_attached
     → session.update → session.updated(error 为空)
     → (视频) media.mode → media.configure → media.configured(codec 有值) → video.state
     → mic_state → 持续上行音频
     → response.created → response.audio.context → 二进制音频 → playback.chunk.completed …
     → response.ended
     → session.close → session.closed(usage)
```
