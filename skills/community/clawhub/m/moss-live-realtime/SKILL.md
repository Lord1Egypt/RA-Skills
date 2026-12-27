---
name: moss-live-realtime
slug: moss-live-realtime-xiayutian77
displayName: MOSS-Live 实时全双工语音视频对话
version: 1.0.1
summary: 接入 MOSS-Live 1.1 全双工实时交互：WebSocket/WebRTC 边听边说、自然打断、实时视频、待机唤醒、主动播报与同声传译
license: MIT
description: >
  当需要接入或调试 MOSS（复旦 MOSS，platform.moss.cn）的 MOSS-Live 1.1 全双工实时交互能力时使用：
  WebSocket wss://api.mosi.cn/v1/realtime 实时语音/视频对话、WebRTC 浏览器语音对话（/v1/realtime/rtc/grants）、
  边听边说与自然打断、摄像头/屏幕共享视频上传、待机与唤醒策略（idle_timeout_s / wake_policy）、
  应用侧主动播报（response.create speech）、任务委派（server 沙箱 / client Pi）、同声传译（/v1/realtime/interpret）。
  也用于排查连接、鉴权、会话配置、播放回执、音频格式、限额与错误码问题。
  触发词：MOSS、MOSS-Live、moss-live-1.1、复旦 MOSS、实时语音对话、全双工、边听边说、自然打断、
  实时视频对话、WebSocket 实时对话、WebRTC 语音、同声传译接口、主动播报、待机唤醒。
---

# MOSS-Live 实时全双工交互

MOSS-Live 1.1 是 MOSS 开放平台的实时交互模型：一条长连接里同时收发音频（可选视频），模型边听边说、可被打断，流式返回文字与语音。

## 平台口径

| 项 | 值 |
|---|---|
| 文档站 | https://platform.moss.cn/docs |
| 场景指南 | https://platform.moss.cn/docs/scenarios/moss-live |
| 接口参考（WSS 全量事件） | https://platform.moss.cn/docs/reference/moss-live |
| WebRTC 参考 | https://platform.moss.cn/docs/reference/moss-live-webrtc |
| 模型页（计费/限额/能力） | https://platform.moss.cn/docs/models/moss-live-1.1 |
| 错误码 / 请求限制 | https://platform.moss.cn/docs/errors-and-limits/error-codes 、/limits |
| API Key 管理 | https://platform.moss.cn/app/api-keys/ |
| 在线体验 | https://platform.moss.cn/app/playground/ |

- API 域名为 **`api.mosi.cn`**（文档原文如此，不是 moss.cn）。`api.moss.cn` 与 `api.mosi.cn` 解析到同一 IP，可作备用 host，但**默认用文档原文的 `api.mosi.cn`**。
- 模型 ID：`moss-live-1.1`；快照 `moss-live-1.1-2026-12-03`（要复现固定版本时用）；兼容 ID `moss-live-1.0` 自动映射到 1.1。
- 文档站是 Next.js 单页渲染，`web fetch` 能抓到正文；抓不到时用 `curl -A "Mozilla/5.0"` 拿 HTML 再剥标签。

## ❗启动自举（每次新对话必做，不可跳过）

1. **先查凭据**：环境变量 `MOSS_API_KEY` → 项目 `.env` 的 `MOSS_API_KEY` → 问用户。**没有 Key 就不要发起任何连接**，只做代码编写与说明。
2. **重拉文档**：即使用户说"按上次的来"，也至少重拉一次 `https://platform.moss.cn/docs/reference/moss-live` 与 `.../models/moss-live-1.1`（模型/限额/计费随时变，例如限免到期、恢复计费公告都是直接在页面顶部滚动通知的）。
3. **对照差异**：本地 `references/` 与线上有出入时**以线上为准**，并把差异回写对应 reference 文件（用户看到这些文件被更新属于预期行为）。
4. **再动手**：按用户的接入目标选路径 —— 纯语音服务端 → WebSocket；桌面浏览器语音 → WebRTC；要摄像头/屏幕/屏幕声音 → 必须 WebSocket。

## 认证

```bash
export MOSS_API_KEY='your_api_key_here'
```

- 只放在 **WebSocket 握手请求头** `Authorization: Bearer $MOSS_API_KEY`，模型走 query 参数。
- 浏览器原生 `WebSocket` **无法设置请求头** → 要么服务端代理，要么用 WebRTC 路径（`POST /v1/realtime/rtc/grants` 由服务端换短期凭证）。
- Key 创建时只完整展示一次；**不写进 SKILL.md、不提交到仓库**，拿到后写 `.env` 并提醒加 `.gitignore`。

## 端点

| 能力 | 方法与路径 | 说明 |
|---|---|---|
| 实时对话（音频+视频） | `WSS /v1/realtime?model=moss-live-1.1` | 服务端持 Key 建连，音频/视频走二进制帧 |
| 实时语音对话（浏览器） | `POST /v1/realtime/rtc/grants` | 服务端换短期凭证，浏览器 WebRTC 收发音轨 |
| 同声传译 | `WSS /v1/realtime/interpret?model=moss-live-1.1&target=zh[&source=en&bidirectional=1&voice=<音色ID>]` | 只翻译不作答；按连接时长计费，一条连接一个说话人 |
| 音色列表（换音色用） | `GET /v1/audio/voices` | `data[].id` 即 `change_voice` 的 `voice_name` |

服务端事件用 `{"action":"事件名","data":{…}}` 文本帧下发；音频/视频用**独立二进制帧**。

## 最小可用流程（纯语音，服务端 Node/Python 同构）

1. 连 `wss://api.mosi.cn/v1/realtime?model=moss-live-1.1`，握手头带 `Authorization`。
2. 发 `{"action":"attach_session","session_id":null}` → 等 `session_attached`，存 `data.session_id`。
3. （可选）发 `session.update` 设人设/语言/待机 → 等 `session.updated`，**确认 `data.error` 为空**再开麦。
4. 发 `{"action":"mic_state","enabled":true}`。
5. 采集音频转 **16 kHz / 单声道 / 无文件头 PCM S16LE**，按实时速度持续发二进制帧；**说完别停，继续发静音帧**，否则模型判不出停顿。
6. 收 `input.transcript.updated/done`（用户字幕，`data.text` 是完整快照，覆盖显示）、`output.transcript.updated/done`（模型字幕）。
7. 收 `response.audio.context` 拿 `run_id/turn_id/chunk_id`，播放随后的二进制音频（**48 kHz / 单声道 / PCM S16LE**）；该片段真正播完后发 `playback.chunk.completed` 原样回传三个 ID；收到 `response.audio.done` 且整轮播完发 `playback.completed`。
8. 挂断：停采集放设备 → `{"action":"session.close"}` → 保持连接最多 5 秒等 `session.closed`，从 `data.usage` 存用量，再关连接。

一键自检（需要 Key，会建立真实会话）：

```bash
pip install websockets
python scripts/ws_smoke.py            # 建立会话 → 打印 session_attached / session.updated → 正常关闭 → 打印 usage
python scripts/ws_smoke.py --dry      # 只探测握手（不需要 Key 也能跑，看 401/403 判断鉴权链路）
```

## 硬性格式约束

| 项 | 值 |
|---|---|
| 上行音频 | 16 kHz、单声道、PCM S16LE、**无 WAV 头**，实时速度；可改 opus |
| 下行音频 | 48 kHz、单声道、PCM S16LE；`profile:"low"` 时是 Opus |
| 视频封装 | `tagged-v1`：音频前加 `0x00`，摄像头 `0x05`，屏幕 `0x06`，屏幕声音 `0x07` |
| 视频包 | 10 字节头 = 类型(1) + 采集时间(8, uint64 小端, 单位 16 kHz 采样计数) + 标志(1, bit0 关键帧/bit1 还有分片/bit2 接续分片) + 编码数据 |
| 视频编码 | vp8 / vp9 / h264（Annex B，关键帧含 SPS/PPS，禁 B 帧）；无 Base64、无 MP4/WebM 封装 |
| 默认视频参数 | 30 fps、1200 kbit/s、长边 960（`low` 预设 450 kbit/s、长边 640）；首帧必须关键帧 |
| 文本快照 | `data.text` 是完整文本，覆盖不拼接 |
| 字幕与音频 | 字幕按文本事件独立更新，**不能拿字幕当播放进度** |

视频完整封包与协商顺序见 `references/audio-video.md`。

## 接入方式怎么选

| 需求 | 选 |
|---|---|
| 服务端收发音频、要做语音助手/客服 | WebSocket |
| 摄像头、屏幕共享、屏幕声音、主动视觉提醒 | **只能** WebSocket |
| 桌面 Chrome/Safari 网页语音对话 | WebRTC（浏览器 SDK 管播放与打断） |
| 只要字幕流水、不需要本地实时播放 | WebSocket + `playback:"server"`（服务端代确认播放） |
| 把会议/直播语音实时翻成另一种语言 | `/v1/realtime/interpret` |

## 能力开关（都是你在 attach 之后发的客户端事件）

| 目标 | 事件 |
|---|---|
| 换音色 | `change_voice`（`voice_name`=音色 ID，通话中发从下一轮生效） |
| 人设/规则/语言/接话积极度 | `session.update`（`persona`、`instructions`、`reply_language` zh/en/ja/ko/de/fr/es/ru/it/pt/tr/el/id/ms、`scenario.preset` = eager/normal/cautious） |
| 待机与唤醒 | `session.update` 的 `idle_timeout_s`（5–60，0/null 关闭；默认关闭）+ `wake_policy.type`（speech / speech_and_vision / none） |
| 应用主动播报 | `response.create` + `response.speech`（朗读，1–2000 字符）或 `response.instructions`（按指令生成回答，1–4000 字符），`interrupt:true` 立即打断；排队上限 8 条 |
| 音量/语速/提前送音 | `media.output.configure`（`volume_db` -20~16、`speed` 0.5~1.5、`delivery_lead_ms` 300~10000） |
| 时区/位置 | `client_context.update`（`context.time_zone` 必填 IANA 名；不上报按北京时间） |
| 大脑委派（长任务） | `attach_session` 带 `delegation:{type:"server"}`（平台沙箱）或 `{type:"client"}`（自己后台，配 `@mossai/mosslive` 的 `attachDelegation` + Pi） |

## 错误自纠矩阵

| 症状 | 真实原因 | 该做什么 | 不要做什么 |
|---|---|---|---|
| 握手 **500** `billing error` / `internal_server_error` | 账户积分不足或未领限免额度（**不是 Key 错、也不是脚本问题**）；限免期内同样可能预检失败 | 去 https://platform.moss.cn/app 看积分与限免状态，充值或领额度 | 不要反复重连、不要重建 Key、不要改代码 |
| 握手 401 `authentication_error` | Key 错/没带 header | 确认 `Authorization: Bearer ` 前缀与 Key 完整性，检查是否误放到了 query | 不要重新生成 Key（先排查请求头） |
| 握手 403，还带 WAF 页面痕迹 | 网关返回 403 也可能表示 Key 无效/安全策略拦截 | 先用 `/v1/models` 带同一 Key 做一次普通 HTTP 调用验证 Key | 不要反复重试同一连接 |
| 浏览器里 `WebSocket` 连不上 | 浏览器不能设 Authorization 头 | 改服务端代理，或走 WebRTC `rtc/grants` | 不要在浏览器里硬编码 Key |
| 连上了但没声音 | 没发 `mic_state` / 音频格式不是 16 kHz PCM16 / 没发静音帧 | 校验采样率、位深、声道、无 WAV 头，说话后继续推静音 | 不要以为 `attach_session` 成功就能收音频 |
| 发了视频但服务端没画面 | 没先 `media.mode`+`media.configure`，或 `media.configured.data.video.stream.codec` 为空就发了 `video.state` | 严格按 协商 → 确认 codec → `video.state` 开启 → 首帧关键帧 的顺序 | 不要只发 `media.configure` 就以为视频开了 |
| 模型老是抢话/不说话 | `scenario.preset` 不合适 | 展厅用 `eager`，车内/会议用 `cautious`，日常 `normal`；也可用 `description` 覆盖 | 不要靠加大 VAD 阈值硬扛 |
| 播放完模型不停顿/打断异常 | 没发播放回执 | 按实际播放进度发 `playback.chunk.completed` / `playback.completed` | 不要收到音频就立刻回执 |
| `response_queue_full` | 主动播报排队超过 8 条 | 取消旧请求（`response.cancel`）或等播完 | 不要盲目连发 |
| `invalid_public_request` | 事件名/字段/类型不匹配，或 `session.update` 指令超 16000 字符 | 按事件表逐字段核对；超长拆成 `session.instructions.append` | 不要重试同一请求体 |
| `memory_scope_requires_user` | 用了 `memory_scope=user` 但 URL 没带稳定 `user` | URL 加 `&user=<稳定ID>` 并 URL 编码 | 不要临时换 user |
| `instructions_full` | 会话指令累计到 16000 字符上限 | 整理指令或新建会话 | 不要继续 append |
| `content_too_long` / `invalid_content` | 单次 append 超 2000 字符或内容为空 | 长结果先摘要再回传 | 不要分批塞满 |
| `presentation_capacity` | 待播报结果太多 | 保留已完成结果，稍后重试 | 不要丢弃结果重复提交 |
| 会话被 1008 关闭 | 会话参数错误（先返回 `error` 再关） | 读 `session.updated.data.error` 修参数 | 不要原样重连 |
| 429 / `concurrency_limit_exceeded` | 超并发（每用户 3 条）或超频率 | 复用连接、错峰 | 不要狂开新连接 |

其它协议错误码（`unknown_call_id`、`delegation_terminal`、`files_attach_failed`、`unsupported_control` 等）见 `references/errors-limits.md`。

## 费用与限额闸门

- **并发**：每个用户在 `moss-live-1.1` 下 WebSocket + WebRTC 合计最多 **3 条**连接。
- **单连接时长**：**60 分钟**（从 `session_attached` 起算）；服务端返回更短上限时以返回值为准，到点前主动 `session.close` 重连。
- **计费口径**：活跃语音 ¥0.25/分钟、活跃视频 ¥0.40/分钟、语音待机 ¥0.05/分钟、视频待机 ¥0.08/分钟、WebSearch ¥0.02/次（1 元 = 20 积分）。限免期间 ¥0，**但限免有明确结束时间（页面顶部公告）**。
- ❗动真钱前：先看模型页当前价格与限免状态；用户没明确说要上线付费流量时，先跑 1 分钟以内的验证会话。用量以 `session.closed.data.usage` 与控制台账单为准。
- 视频开启后**即使没上传画面也按视频状态计费**；不需要时立刻 `video.state enabled:false`。

## 安装到各 AI 工具（给不写代码的用户）

把整个 `moss-live-realtime/` 目录放进对应位置，**目录名必须与 frontmatter `name` 一致**：

- Cursor：`~/.cursor/skills/moss-live-realtime/`（项目级 `.cursor/skills/`）
- Claude Code：`~/.claude/skills/moss-live-realtime/`
- Codex：`~/.codex/skills/moss-live-realtime/`
- WPS 灵犀 / 通用 Agent Skills：技能管理里安装该目录
- Windsurf：`~/.windsurf/skills/moss-live-realtime/`

装好后说人话即可：「用 MOSS-Live 做一个能打断的语音客服 demo」「帮我把这段录音按 16k 单声道推给 MOSS-Live，看它回什么」。

## 持续规则

1. 不假设任何端点或字段存在，动之前以线上文档为准。
2. `MOSS_API_KEY` 只从环境变量/`.env` 读，永不写入本技能文件或提交物。
3. 每次接入都走「握手 → attach_session → 配置回执确认 → 开麦」顺序，不跳步。
4. 播放回执必须由实际播放进度驱动，不能用字幕或收到时间代替。
5. 建连前确认并发与时长余量，会话结束必须读 `data.usage` 记账后关连接。
6. 文档与实际不符、错误码未收录时，告知用户并回写 reference 文件。
