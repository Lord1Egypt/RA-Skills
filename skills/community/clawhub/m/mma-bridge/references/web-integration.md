# 局域网 Web 页面集成（BFF）

> **适用**：用户想在局域网里自建前端页面，做数据显示和简单控制。
> **结论**：浏览器**不能**直连 mma-bridge；标准做法是**同源后端代理（BFF）**：页面 → BFF → bridge。
> **版本**：mma-bridge 协议 / CLI / skill 均为 `2.0.0`。本文是 2.0.0 的集成指南，不新增 API、不改协议。

## 1. 为什么不能直连

- 带 `Origin` 头的请求一律 **HTTP 401 + `UNAUTHORIZED`**（防 DNS rebinding / CSRF；默认模式也生效）。
- 没有 CORS：带 `X-MMA-Bridge` / `X-MMA-Skill` 的跨源请求会先发 `OPTIONS` 预检，预检过不去。
- `/api/<method>` 只接受 POST，必须带版本头；局域网非 loopback 还必须带 `X-MMA-Token`。
- 请求体上限 1MB；响应可能很大（单页 100 条媒体字段可达十余 MB）。
- 没有静态托管、没有 SSE/WebSocket；bridge 只做请求/响应。

所以：**浏览器页面永远只访问 BFF；BFF 作为普通 HTTP 客户端（或 `mma` CLI）访问 bridge。**

## 2. 三种模式

| 场景 | 做法 | token | 能读 App 本地媒体 |
|---|---|---|---|
| Agent 自身调用 | `mma post` | 本机不需要；跨机需要 | — |
| 浏览器页面 + BFF 同机 | 页面 → BFF → `127.0.0.1:<port>` | 不需要 | 可以（BFF 按白名单读文件） |
| 浏览器页面 + BFF 跨机 | 页面 → BFF → `http://<App-IP>:<port>` | 需要，只放 BFF 服务端 | 不能（只能吃内联 base64） |

**同机**指 BFF 和 Meteor Master AI 跑在同一台机器上。

> 官方 Web UI 已独立到 `feat/web-console-ui` 分支（`npm run web-console`，默认 `0.0.0.0:8800`；含 62 个方法的页面、`/api` 代理和 `/media` Range 代理），不随 master 分发；它按「可信局域网、免登录」设计，生产部署请自行加认证。

★ **BFF 的监听地址决定了哪些浏览器能访问**：只监听 `127.0.0.1` 时只有 App 本机浏览器能打开；要让局域网其他设备打开页面，BFF 必须显式监听 `0.0.0.0`，并至少加自己的登录/会话或 CSRF + Origin 校验（见 §3.1）。示例默认 `127.0.0.1`，是为了避免“裸奔的 BFF”。

决策顺序：

1. 只是让 agent 读写数据 → 用 `mma post`，不要为了“统一”再套一层 BFF。
2. 需要浏览器页面 → 用 BFF；优先同机（少 token、能读本地媒体）。
3. 不能跑常驻服务 → 只能做静态快照/桌面壳，不建议硬做实时控制台。

## 3. 最小 BFF（Node 18+ / Express）

准备：App 已启用 MMABridge；同机模式确认 bridge 端口（设置页，9000–10000 自动分配）。跨机还要开「允许局域网访问」并放行防火墙。

```bash
npm init -y
npm i express
```

`bff.js`：

```js
// Node 18+；默认只监听 127.0.0.1，给本机/反向代理用。
const express = require('express')
const app = express()
app.use(express.json({ limit: '1mb' }))

const BRIDGE_HOST = process.env.BRIDGE_HOST || '127.0.0.1'
const BRIDGE_PORT = process.env.BRIDGE_PORT || '9000'
const TOKEN = process.env.MMA_BRIDGE_TOKEN || '' // 跨机 + 局域网模式才需要

// 只读看板：默认只放查询；要控制再加 analyze*/collect/deleteGroup 等。
const ALLOWED = new Set(['getCurrentInfo', 'getFilterList', 'getDataList', 'getDataDetail'])

app.post('/api/:method', async (req, res) => {
  const method = req.params.method
  if (!ALLOWED.has(method)) {
    return res.status(403).json({ success: false, code: 'FORBIDDEN', message: 'method not allowed' })
  }

  const headers = {
    'content-type': 'application/json',
    'x-mma-bridge': 'mma-bridge/2.0.0',
    'x-mma-skill': '2.0.0',
  }
  if (TOKEN) headers['x-mma-token'] = TOKEN

  try {
    const upstream = await fetch(`http://${BRIDGE_HOST}:${BRIDGE_PORT}/api/${method}`, {
      method: 'POST',
      headers,
      body: JSON.stringify(req.body || {}),
    })
    const body = await upstream.json()
    res.status(upstream.status).json(body)
  } catch (error) {
    res.status(502).json({ success: false, code: 'BAD_GATEWAY', message: String((error && error.message) || error) })
  }
})

app.use(express.static('public'))
// 只给本机浏览器：127.0.0.1。要让局域网访问，改成 0.0.0.0，并先加自己的登录/会话校验。
app.listen(8080, '127.0.0.1')
```

启动：

```bash
# 同机
node bff.js

# 跨机（App IP + 设置页 token）
BRIDGE_HOST=192.168.0.113 BRIDGE_PORT=9000 MMA_BRIDGE_TOKEN=<token> node bff.js
```

前端用相对路径即可：

```js
fetch('/api/getCurrentInfo', {
  method: 'POST',
  headers: { 'content-type': 'application/json' },
  body: '{}',
})
```

**说明：**

- 版本头必须 ≥ `MIN_CLI_VERSION` / `MIN_SKILL_VERSION`；App 升级到新的破坏性版本时，BFF 要跟着改。
- `X-MMA-Bridge` / `X-MMA-Skill` 的语义是“客户端支持的最低兼容版本”，不是“必须是 CLI”；服务端只比较版本号。BFF 发 `mma-bridge/2.0.0` 只是声明协议兼容级别。
- 收到 `OUTDATED_CLI` / `OUTDATED_SKILL` 时，错误信封里有 `upgrade.minVersion`，可据此更新版本头或提示升级。
- BFF 要自己处理 `success:false`（HTTP 仍可能是 200）。
- 示例里的 `FORBIDDEN` / `BAD_GATEWAY` 是 **BFF 自己的错误码**，不是 bridge 的 23 个错误码；前端要能区分“BFF 拒绝”和“bridge 业务失败”。
- 不要把 BFF 做成“任意方法透传 + 无鉴权 + 监听 0.0.0.0”；默认只读 + 方法白名单 + 本机监听。
- 如果你更希望完全走 skill 的 CLI 约定，也可以让 BFF `execFile('mma', ['post', ...])`；它会自动带版本头，但每次请求要起进程、参数走临时文件，适合低频控制，不适合秒级看板。

### 3.1 让局域网其他设备访问

把 `listen` 改成 `0.0.0.0` 之前，先给 BFF 加自己的鉴权。下面是最小示例（HTTP Basic，浏览器会弹登录框；生产环境请用会话 cookie/HTTPS 或放在带 auth 的反向代理后面）。把这段中间件插到主示例的 `/api` 与静态路由之前，并用最后一行替换主示例的 `app.listen(8080, '127.0.0.1')`：

```js
const BFF_USER = process.env.BFF_USER || 'mma'
const BFF_PASSWORD = process.env.BFF_PASSWORD
if (!BFF_PASSWORD) throw new Error('请设置 BFF_PASSWORD')

// 放在所有 /api 与静态路由之前
app.use((req, res, next) => {
  const raw = String(req.headers.authorization || '')
  const decoded = raw.startsWith('Basic ') ? Buffer.from(raw.slice(6), 'base64').toString('utf8') : ''
  const sep = decoded.indexOf(':')
  const user = sep === -1 ? '' : decoded.slice(0, sep)
  const pass = sep === -1 ? '' : decoded.slice(sep + 1)
  if (user !== BFF_USER || pass !== BFF_PASSWORD) {
    res.set('WWW-Authenticate', 'Basic realm="mma-bff"')
    return res.status(401).end()
  }
  next()
})

app.listen(8080, '0.0.0.0')
```

要点：

- BFF 的口令是**给浏览器访问 BFF 用的**，与 bridge 的 `X-MMA-Token` 不是同一个东西；bridge token 仍然只放 BFF 服务端。
- Basic 口令在 HTTP 上是明文（Base64 不是加密）；只适合可信局域网，跨网段请用 HTTPS。
- 更稳的做法：BFF 只监听 `127.0.0.1`，前面放一个带登录/HTTPS 的反向代理（Nginx / Caddy / 公司 SSO）。
- 不要用“页面里写死一个 `X-BFF-Token`”代替登录：那等于把 BFF 口令发给所有能打开页面的人。

## 4. 前端接入约定

### 4.1 状态与列表

- `getCurrentInfo`：`mode` / `workingStatus` / `totalNum` / `useTime` / `currentVideoTime` / `playing` / `mediaServerHTTPPort`。
  - 它包含 `imageList`（图片模式下每张图的 base64 缩略图）和 `starMapData`，**很重**；建议 3–10s 轮询，不要 1s。
  - 用 `totalNum` 的变化触发列表刷新，不要每帧拉全量。
- `getFilterList`：先拿 `type` / `meteorShower` / `date` / `order` 的可用值。
- `getDataList`：`orderBy`（0–7）+ `sort`（ASC/DESC）必填；`pageSize` 建议 10–20；`pageIndex` 从 1 开始。
  - 媒体字段（`preview`/`thumb`/`largePreview`/`trackImg`/`source`）原样内联；`preview` 可能是 data URL，也可能是本地路径。
- `getDataDetail`：按 id 取全字段；过滤行（`filterState=1`）默认 `NOT_FOUND`，要回看传 `withFiltered:true`。

### 4.2 简单控制

- `analyzeVideoFile` / `analyzeImageFolder` / `analyzeLiveStream`：只能从 `mode=0` 启动；`filepath` / 文件夹路径在 **App 机器**上，浏览器不能直接传本机文件。
- `stopAnalyze`：只适用于 `mode=2/3/5`（直播/摄像头/推流）；视频/图片分析停不了。
- `collect` / `incollect` / `deleteGroup`：`deleteGroup` 不可逆，建议二次确认。
- `adjustResult` / `addResult`：对应“调整结果/添加结果”对话框；`addResult` 视频模式要 `startTime`/`endTime`。
- `exportTrackImg` / `exportGroupVideo`：输出路径在 App 机器上；BFF 若跨机，需要把结果路径映射成可下载的 URL（同机 BFF 可以直接读文件）。

### 4.3 直播画面

`getCurrentInfo.mediaServerHTTPPort` 是媒体服务器的 HTTP 端口；直播/摄像头/推流时可以用：

```text
http://<App-IP>:<mediaServerHTTPPort>/live/_MeteorMaster.flv
```

它带 `Access-Control-Allow-Origin: *`，浏览器可直接用 flv.js 播；但它是**独立于 bridge 的无鉴权通道**，只在直播/摄像头/推流时存在，不要把它当成安全边界。摄像头配置面板的预览走另一台独立预览服务器（`_CameraPreview`，端口由 `cameraPreview:start` 返回），不占用这个分析地址。

### 4.4 本地图片/视频

- 同机 BFF 可以按白名单读 `largePreview` / `trackImg` / `source` / `preview` 指向的文件，再以 `/media/...` 暴露给浏览器；**必须做路径白名单**，不要直接透传用户给的路径。
- 跨机 BFF 读不到 App 本地文件；只能用 `preview` / `thumb` 里的 data URL（如果有）。
- `atom:///` 是 App 内部协议；BFF 读文件时要自己把 `atom:///` 前缀转成文件路径，并限制在允许目录内。

## 5. 坑清单

| 现象 | 原因 | 处理 |
|---|---|---|
| 401 `UNAUTHORIZED` | 浏览器带 `Origin` | 走 BFF；不要给 bridge 加 CORS |
| 401 `UNAUTHORIZED` + token 提示 | 跨机没带/带错 token | 设置页复制 token；BFF 端注入 |
| `OUTDATED_CLI` / `OUTDATED_SKILL` | 版本头低/缺 | 更新 BFF 的 `X-MMA-*`；看 `upgrade.minVersion` |
| 连接拒绝 / 超时 | App 没开 LAN / 防火墙 / 端口漂移 | 开开关、放行、确认当前端口 |
| 列表很慢/很大 | 媒体 base64 内联 | `pageSize` 10–20；BFF 裁剪/gzip |
| 图片不显示 | 字段是本地路径 | 同机 BFF 读文件；跨机只能用 data URL |
| 操作返回 `MODE_NOT_ALLOWED` | 当前不在允许的 mode | 先 `getCurrentInfo`，按 mode 禁用按钮 |
| HTTP 200 但没数据 | `success:false` | 前端必须检查 `success` / `code` |
| 前端 dev server 调 BFF 跨源 | Vite/Webpack 与 BFF 不同端口 | 开发态在 dev server 配 `proxy` 把 `/api` 转到 BFF；生产让 BFF 托管静态文件。不要为此给 BFF 加 `*` CORS |

## 6. 安全清单

- **token 只放 BFF 服务端**：不进浏览器源码、`localStorage`、`sessionStorage`、URL query、日志。
- BFF 监听 `0.0.0.0` 时**必须有自己的登录/会话**；默认只监听 `127.0.0.1`。
- 方法白名单：默认只读；删除/导出/分析等控制方法单独开，最好二次确认。
- **不要**给 bridge 加 `Access-Control-Allow-Origin: *`，**不要**删 Origin 守卫；那会重新打开 DNS rebinding/CSRF。
- HTTPS 或可信局域网；限流；记录谁在什么时候做了什么（审计）。
- token 轮换：删除 `userData/mma-bridge-token` 并重启 App 会生成新 token；所有 BFF/远端要同步更新。
- 媒体服务器 FLV/HTTP 是无鉴权通道，不要把它暴露到可信 LAN 之外。
- **媒体 / 事件（`/media`、`/events`，如果提供）只走 BFF**：浏览器 `<img>` / `<video>` / `EventSource` 加不了 `X-MMA-Token`；由 BFF 同源代理并注入头，不要让浏览器直连，也不要把 token 拼进 URL（要么 BFF 代理，要么 JS `fetch` + Blob/流）。

## 7. 版本与支持边界

- 本文描述的是 **2.0.0** 的自托管集成方式；不新增 API、不改信封、不抬 `MIN_*`。
- BFF/页面是**用户自建**，不是官方 UI；产品不承诺第三方页面的兼容性。
- bridge 侧**不做 CORS、不做 SSE/WebSocket、不做静态托管**；轮询/推送由 BFF 自己实现。
- 方法契约以 [api_spec.md](./api_spec.md) / [control-and-status.md](./control-and-status.md) 为准；不要请求未列出的接口。

## 8. 最小验收

1. `curl -X POST http://127.0.0.1:8080/api/getCurrentInfo -H "Content-Type: application/json" -d "{}"` → `success:true`（如果加了 §3.1 的 Basic 鉴权，curl 要带 `-u mma:<BFF_PASSWORD>`）。
2. 浏览器页面能显示 `mode` / `totalNum` / 结果列表；DevTools Network 里浏览器→BFF 的请求**没有** `X-MMA-Token`。
3. 调用白名单外的 `deleteGroup` → BFF 403（默认只读）。
4. 关掉 App → BFF 返回 502/错误信封，不是挂死。
5. 跨机模式：App 开 LAN + 防火墙放行；BFF 带 token 能查询；浏览器仍然不接触 token。
