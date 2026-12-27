# WebRTC 接入（桌面浏览器语音对话）

来源：https://platform.moss.cn/docs/reference/moss-live-webrtc （以线上为准）

适合桌面 Chrome / Safari 只做语音对话；**要摄像头、屏幕共享、屏幕声音或主动视觉，走 WebSocket**。

## 凭证分层（关键设计）

| 凭证 | 谁持有 | 用途 |
|---|---|---|
| 长期 `API Key` | **只放业务服务端** | 申请 grant、管理会话 |
| `connect_credential` | 下发到浏览器 | 建连、中继 |
| `control_credential` | 下发到浏览器 | 会话控制（close / resume-grants） |

- 浏览器**永远拿不到** API Key。
- 凭证、完整 SDP、TURN 密码都不要写日志、URL 或持久化缓存。
- 每个请求都用 `Authorization: Bearer <对应凭证>`。

## 流程

```
1. 业务服务端 POST /v1/realtime/rtc/grants（API Key）→ 拿 connect_credential + rtc_configuration + 协议版本
2. 浏览器：收集中继地址（ICE）→ 提交完整 SDP Offer 到 /v1/realtime/rtc/offers
3. 服务端返回 Answer + session_id + control_credential
4. 浏览器应用 Answer → 等三条数据通道打开 → 发 attach_session
5. 收到 session_attached（开始计时）→ 发 session.update → 确认 data.error 为空/缺省 → 开麦与播放
6. 交互：音轨收发；按话轮更新字幕；随时插话
7. 结束：session.close，或 SDK 的 call.hangup()；分别保存各条连接的用量
```

- 页面要求：HTTPS 或 `localhost`；用户点「开始」后再申请麦克风权限并启用音频播放。
- 跨域提交 Offer 时预检要允许 `POST` 与 `Authorization`、`Content-Type`、`Idempotency-Key`；要读重试时间还需 `Access-Control-Expose-Headers: Retry-After`。
- 网络：当前**仅允许 TURN 中继**，必须能访问下发的 relay 地址；优先 UDP，并放通 TURN over TLS 的 TCP 443。HTTPS 能打开不代表中继通。
- 断线：提供 `getResumeGrant` 回调，调 `/v1/realtime/rtc/sessions/{session_id}/resume-grants` 恢复，恢复后沿用原会话编号。
- 主动挂断：调 `/v1/realtime/rtc/sessions/{session_id}/close`（带 `control_credential`）。

## 浏览器 SDK

```bash
npm install @mossai/mosslive
```

```js
import { PublicRTCCall } from '@mossai/mosslive/webrtc';

const call = await PublicRTCCall.connect(baseURL, grant, {
  stream,            // 必填：含可用麦克风音轨的 MediaStream
  audioContext,      // 必填：用户操作启动的 AudioContext，结束由应用释放
  memory_scope: 'session',        // 或 'user'（服务端申请 grant 时要带稳定 user）
  delegation: { type: 'client' }, // none | client（WebRTC 不支持 server）
  session: { reply_language: 'zh' }, // 只填 session.update 的 session 对象
  getResumeGrant,    // 可选：断线恢复回调
});
console.log(call.sessionId, call.maxConnectionSeconds);
await call.hangup();
```

- `baseURL` 填 `https://api.mosi.cn`；SDK 自动追加 `/v1/realtime/rtc/…`，**不要**在地址末尾再写 `/v1`。走代理时填到路径前缀（如 `https://example.com/gateway`），转发时去掉前缀。
- SDK 负责建连、播放、打断与播放进度回执，不需要额外部署 SDK 服务。
- 安装 SDK 需要 Node.js ≥ 22.19.0，且 **macOS / Linux 才能安装（不支持 Windows 安装）**；生成的网页在桌面 Chrome/Safari 运行。
