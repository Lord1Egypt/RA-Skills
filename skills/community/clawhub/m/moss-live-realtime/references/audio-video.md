# 音频与视频：编码、封包、播放

来源：https://platform.moss.cn/docs/reference/moss-live （以线上为准）

## 音频

| 方向 | 默认 | 可调 |
|---|---|---|
| 上行 | 16 kHz、单声道、PCM S16LE、**无文件头** | `media.configure.input_audio` 改 opus（采样率建议 8k/12k/16k/24k/48k，码率 6000–128000 默认 24000） |
| 下行 | 48 kHz、单声道、PCM S16LE | `output_audio.format` = pcm16 / opus / mp3；`profile:"low"` 时默认下行 Opus |

规则：

1. **按实时速度发送**：1 秒音频就在 1 秒内推完，不能攒一堆一起发。
2. **说完继续发静音帧**：模型靠持续的音频流判断停顿，停止发送会被当成网络中断。
3. 播放期间**继续保持采集并上传**，否则模型感知不到打断。
4. 下行 opus 是 `MLD1` 包表：`"MLD1" | 包数(uint16 小端) | 各包长(uint16 大端) | 包数据`；每个 `run_id` 新建解码器，长度为 0 的消息也要回执。
5. 下行 mp3 是恒定码率单声道帧，同 `run_id` 直接按序拼接；每句最后几帧单独一条二进制消息，紧挨在 `response.audio.done` 之前，**前面没有 `response.audio.context`**。
6. 非 48 kHz PCM 时，`response.audio.context` 会带 `duration_ms`（这块音频的毫秒数）。

### 播放回执的正确语义

- `response.audio.context` 描述的是**接下来这一条**二进制音频，不是整轮。
- 片段真的播完 → `playback.chunk.completed`（原样回传 run_id/turn_id/chunk_id）。
- `response.audio.done` 之后、整轮都实际播完 → `playback.completed`。
- 被打断 → 立即停播清队列 → `playback.stopped`，带当前片段已播的 `played_audio_ms`（没开始播就 0）。
- 字幕靠 `*.transcript.*` 事件独立更新，**不要用字幕当播放进度**。
- 不本地播放（只转写/录制）时，用 `media.configure.playback:"server"` 让服务端代确认，客户端回执会被忽略。

## 视频

### 协商顺序（错一步就不出画面）

```
1. media.mode  {"binary_protocol":"tagged-v1"}
2. media.configure {"video":{"stream":{"codecs":["vp9","vp8","h264"],"fps":30,"bitrate_kbps":1200,"max_long_side":960}}}
3. 等 media.configured → data.error 为空 且 data.video.stream.codec 有值
4. video.state {"source":"camera","enabled":true}
5. 按 data.video.stream 参数初始化编码器，首帧发关键帧，持续上传
```

- 没协商出 codec 就发 `video.state` 不生效，语音照常。
- `media.configure` 单独发**不会**开启视频。
- 开启后即使暂时没上传画面也按视频状态计时计费。
- 关闭：停上传 + `video.state {enabled:false}`；不影响会话。
- 当前部署**没有独立屏幕编码**，摄像头与屏幕共用 `video.stream` 参数；`video.screen_stream` 可省略；两路独立开关。

### 二进制帧格式（tagged-v1）

每条消息 = 10 字节头 + 编码数据：

| 偏移 | 长度 | 含义 |
|---|---|---|
| 0 | 1 B | 类型：`0x00` 音频、`0x05` 摄像头、`0x06` 屏幕、`0x07` 屏幕声音 |
| 1 | 8 B | 采集时间：uint64 小端，单位是 **16 kHz 采样计数**（1 秒 = 16000，不是毫秒） |
| 9 | 1 B | 标志：bit0 关键帧、bit1 后面还有分片、bit2 接续上一分片，其余位 0 |
| 10 | 剩余 | 一个编码帧或该帧的一段 |

- 整帧发送：关键帧 bit0=1，其余 0。
- 分片：同一帧用**相同采集时间**，按序发送，中间可以穿插音频。
- 编码：VP8/VP9 直接发编码帧；H.264 用 Annex B，关键帧含 SPS/PPS，禁 B 帧。**不要** Base64、**不要** MP4/WebM 封装。
- 下行二进制**不带**前缀。
- 关闭视频后，音频仍然带 `0x00` 前缀（tagged-v1 是连接级模式）。

### 弱网

降帧率、降码率；仍积压时暂停视频优先保语音。

## 待机与唤醒

```json
{"action":"session.update","session":{"idle_timeout_s":10,"wake_policy":{"type":"speech_and_vision"}}}
```

- `idle_timeout_s` 5–60 秒，0/null 关闭；**API 默认不自动待机**。
- `wake_policy.type`：`speech`（暂停视觉分析，等说话唤醒）、`speech_and_vision`（持续低频看画面，视觉规则命中也能唤醒）、`none`（不等待开口）。
- 首次交互前设 speech / speech_and_vision，会话以待机状态启动。
- 界面靠 `session.paused` / `session.resumed`（`data.reason`：speech/client/reply/output/disabled）更新。
- 待机时 WebSocket 保持连接，且待机时间计入 60 分钟连接时长。

## 应用主动播报

```json
{"action":"response.create","event_id":"notify-1","response":{"instructions":"用一句话提醒用户该休息了","interrupt":true}}
```

- `speech` 原样朗读（1–2000 字符）；`instructions` 让模型按指示自己组织话（1–4000 字符）；二者与 `call_ids` 互斥。
- `interrupt:true` 打断当前播报，`false` 排队（上限 8 条）。
- 主动播报与应用发起的回复**可能不对应用户发言**：收到 `response.created` 就建助手消息；`response.ended` 且 status=`aborted` 且没有任何文本/音频时清掉空消息。

## 同声传译 /v1/realtime/interpret

```
wss://api.mosi.cn/v1/realtime/interpret?model=moss-live-1.1&source=en&target=zh
  可选 &bidirectional=1（双向互译，此时 source 必填）&voice=<音色ID>
```

- 只翻译不作答；流式返回原文文字、译文文字、译文语音。
- 连接后先 `attach_session`，再 `media.mode`（tagged-v1），需要时 `media.configure`，然后持续推 `0x00` + 16 kHz PCM16（或 Opus 包表），没人说话也推静音。
- 时间戳以 16 kHz 上行音频时钟计时（毫秒）；把返回的时间偏移加到首帧采集时间上，字幕才对得上。
- 一条连接只接一个说话人，多人每人一条连接。
- 按连接时长计费，`video_duration_ms` 固定 0，`audio_duration_ms` 即计费时长。
