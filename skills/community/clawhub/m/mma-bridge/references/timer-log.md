# 定时任务日志 API（getTimerLogStreams / getTimerLog）

> 适用于 mma-bridge **2.0.0 / App 5.15.0+**（2026-12-03 增量）。本文件覆盖 2 个只读方法；公共请求头、信封、错误码见 [api_spec.md](./api_spec.md)。
> 所有方法都走 `POST /api/<method>`，请求头 `X-MMA-Bridge` / `X-MMA-Skill` 必填；跨机需 `X-MMA-Token`。业务失败仍是 HTTP 200 + `success:false` + `code`；鉴权失败是 HTTP 401。

## 公共约定

- **纯加法**：不新增错误码、不改既有方法，协议仍 `2.0.0`、`MIN_*` 不动。
- **只读**：这两个方法不写盘、不改状态、不碰定时任务本身；日志是旁路数据。
- **不要求进入分析模式**：首页（`mode=0`）也能读，历史日志在盘上。
- **读盘在主进程**：不依赖渲染端状态，所以「这一路流正被另一个实例占用」时本实例照样能读到它的历史日志。
- **脱敏**：事件在写入时已脱敏；场次索引（`source.path` 等）在返回前再过一遍 —— URL 里的 `user:pass` → `***@`，`token=` / `password=` / `streamKey=` 之类 → `<redacted>`。**推流码不会出现在流键或展示名里**（流键是 `s-<类型>-<slug>-<哈希>`）。
- 日志按**直播流**分目录：`userData/timer-logs/<流键>/{stream.json, sessions.json, events/<sessionId>.jsonl}`；每路流最多保留最近 400 场，超过 30 天的场次在打开该流时自动清理。

一场会话的 `status`：

| status | 含义 |
|---|---|
| `armed` | 定时任务已启动，还没到开始时间 |
| `running` | 分析已经开始（可能正在跑，也可能中途断了还没人发现） |
| `finished` | 正常收尾（自动停止 / 手动结束分析 / 手动取消定时任务） |
| `interrupted` | 没正常收尾：App 被关掉、崩溃、渲染进程没了、休眠…… `interruption.lastEventAt` 是「最后一次还活着」的时刻 |

`endReason` 取值：`auto-stop`（到点自动停止）/ `manual-stop`（autoStop=0 时人手动结束分析）/ `timer-aborted`（手动终止定时任务）/ `app-quit` / `crash`。

**发起方 `by`**（事件行与会话索引都带；老日志没有该字段 → `""`，读成「未知」，**不回填猜测**）：

| 取值 | 含义 |
|---|---|
| `user` | 人在界面点的（停止按钮、定时面板按钮、**顶栏「重新连接」、更换直播源 / 换 MMA 源**） |
| `timer` | 定时器到点 / 定时收尾 |
| `bridge` | mma-bridge（Agent / CLI） |
| `auto-connect` | 打开源后按 `actionAfterAutoConnect` 自动启动（启动时的自动连接进入某一路源也算） |
| `system` | 被动 / 主进程钩子 / 归档（**自动重连、设置里的定时重连**、断流、磁盘不足、休眠、崩溃、`app-quit`） |
| `""` | 旧日志 / 未知 |

`analysis-stop.data.reason` 常见取值：`user` / `timer` / `bridge`（与 `by` 同源，人 / 定时 / Agent 停的）、
`reconnect`（重连，含人点重连）、`switch-source`（换源）、`disk-full`（磁盘不足强制停止）、
`mma-unpublished` / `player-ended`（推流断开 / 播放器结束）。
`reconnect` 事件现在**三种来源都会写**：自动重连（`by: system`）、设置里的定时重连（`by: system`）、
人点顶栏「重新连接」（`by: user`，`level: info`）—— 靠 `by` 区分，别再假设「有 reconnect = 半夜断流」。

---

## getTimerLogStreams

列出**有任务日志的直播流**，以及本实例当前占用哪一路。

```json
// 请求：{}
// data
{
  "count": 2,
  "streams": [
    { "key": "s-live-example.com-live-1a2b3c4d5e6f7081", "label": "楼顶东机位", "type": "live", "sessions": 12, "lastAt": 1764316800000, "active": false, "heldByThisInstance": true },
    { "key": "s-camera-usb-video-device-99aa88bb77cc66dd", "label": "USB 摄像头", "type": "camera", "sessions": 3, "lastAt": 1764230400000, "active": true, "heldByThisInstance": false }
  ],
  "held": ["s-live-example.com-live-1a2b3c4d5e6f7081"],
  "current": "s-live-example.com-live-1a2b3c4d5e6f7081"
}
```

- `streams[].key`：**流键**，`getTimerLog` 用它指定流。`key` 为 `""` 的那一条是旧布局 / 未归属数据。
- `streams[].label`：展示名（来自 `stream.json`；没有元数据时回退成流键）。
- `streams[].sessions` / `lastAt`：这一路有几场、最近一场的时间（epoch ms）。
- `streams[].active`：这一路是否还有 `armed` / `running` 的场次（可能是本实例，也可能是别的实例）。
- `held`：本实例当前占用的流键（多开互斥锁，见 `utils-main/streamLock.js`）。
- `current`：本实例**只**占用一路时的那一路；占用 0 路或多路时为 `null`。
- `heldByThisInstance`：这一路是不是本实例在用。

错误码：

| code | 场景 |
|---|---|
| `INVALID_PARAMS` | 请求里带了 `uuid` 以外的参数 |
| `INTERNAL_ERROR` | 当前实例没有可用的 IPC invoke / 读盘抛错 |

---

## getTimerLog

读某一路流的日志。**不给 `sessionId`** → 回场次索引；**给 `sessionId`** → 回这一场的事件时间线。

```json
// 请求（只列场次）
{ "stream": { "sourceType": "live", "path": "rtmp://example.com/live", "title": "楼顶东机位" } }
// data
{
  "key": "s-live-example.com-live-1a2b3c4d5e6f7081",
  "label": "楼顶东机位",
  "type": "live",
  "heldByThisInstance": true,
  "total": 2,
  "sessions": [
    {
      "id": "tl-20261128-221500-ab12cd",
      "status": "interrupted",
      "endReason": "crash",
      "armedBy": "timer",
      "endedBy": "system",
      "date": "2026-11-28",
      "createdAt": 1764334500000, "startedAt": 1764335400000, "stoppedAt": 0, "endedAt": 1764340800000,
      "lastHeartbeatAt": 1764340800000,
      "planned": { "autoStart": 1, "autoStop": 1, "startAt": 1764335400000, "stopAt": 1764367800000 },
      "source": { "mode": 2, "title": "楼顶东机位", "path": "rtmp://example.com/live" },
      "engine": { "key": "MetDetPy2", "version": "2.6.1" },
      "app": { "version": "5.15.0", "platform": "win32" },
      "stats": { "results": 37, "filtered": 4, "trackImages": 30, "videos": 2 },
      "exports": [{ "type": "clips", "status": "success", "files": ["D:/out/clip1.mp4"] }],
      "autoSave": { "status": "success", "path": "D:/out", "error": "" },
      "counts": { "events": 128, "warns": 3, "errors": 1 },
      "interruption": { "reason": "crash", "lastEventAt": 1764340800000, "lastEventType": "heartbeat", "lastEventMsg": "" },
      "legacy": false
    }
  ]
}
```

```json
// 请求（读一场的事件）
{ "key": "s-live-example.com-live-1a2b3c4d5e6f7081", "sessionId": "tl-20261128-221500-ab12cd", "limit": 200, "levels": ["warn", "error"] }
// data
{
  "key": "s-live-example.com-live-1a2b3c4d5e6f7081",
  "label": "楼顶东机位",
  "type": "live",
  "heldByThisInstance": true,
  "session": { "id": "tl-20261128-221500-ab12cd", "status": "interrupted", "…": "与上面 sessions[] 里那一条同形" },
  "events": [
    { "t": 1764335400000, "type": "analysis-start", "level": "info", "msg": "开始分析", "data": {}, "by": "timer" },
    { "t": 1764340800000, "type": "heartbeat", "level": "info", "msg": "", "data": { "results": 37 }, "by": "timer" }
  ],
  "total": 128,
  "truncated": true,
  "broken": 0,
  "warns": 3,
  "errors": 1
}
```

参数：

| 参数 | 说明 |
|---|---|
| `key` | 流键（`getTimerLogStreams` 拿到的 `key`）。字符集 `A-Za-z0-9._-`，≤80。 |
| `stream` | 源描述对象，字段白名单 `sourceType` / `path` / `url` / `rtmpPort` / `streamKey` / `title` / `id`；至少要有 `path` / `url` / `rtmpPort` / `streamKey` / `id` 之一。**把 `getLiveSources` 的条目原样传进来即可**；主进程按「物理上是不是同一路」算流键（协议+主机+路径+排序 query，丢账号密码；摄像头按设备地址；推流按 `rtmpPort`+`streamKey`）。 |
| `sessionId` | 场次 id（`sessions[].id`）。省略 = 只回场次索引。 |
| `limit` | 事件条数上限（取**最后** N 条），整数 **1–5000**，默认 **500**。 |
| `levels` | 只要这些级别：`info` / `warn` / `error`，1–3 个，去重。 |
| `types` | 只要这些事件类型（开放字符串，如 `heartbeat` / `analysis-start` / `session-end` / `recovered` / `app-quit` / `stream-locked`），1–50 个，每个 ≤80 字符。 |

选流规则：

- `key` 与 `stream` 都给 → 必须算出同一路，否则 `INVALID_PARAMS`。
- 都不给 → 用本实例当前占用的那一路；占用 **0 路或多路** → `INVALID_PARAMS`（提示里会列出 `held`）。

返回字段：

- `total`（场次索引）：这一路共有几场；`sessions` 按时间从旧到新。
- `total` / `truncated` / `broken` / `warns` / `errors`（事件）：`total` 是**过滤前**的事件总数；`truncated:true` 表示被 `limit` / 过滤截掉了；`broken` 是坏行数（坏行只丢自己）；`warns` / `errors` 是这一场的告警 / 错误条数（过滤前）。
- 事件按时间从旧到新；`events[].t` 是 epoch 毫秒；`events[].by` 是发起方（见上面的表，老文件为 `""`）。
- `sessions[].armedBy` / `endedBy` 是「谁启动的定时任务 / 谁结束的」，老文件为 `""`。
- 两种新事件（2026-12-04 起）：`stop-skipped`（收到停止请求时其实没在分析，只记日志不动流程，`data` 带 `reason` / `by` / `workingStatus`）、`finish-canceled`（5 秒收尾窗口被手动终止取消，这一场不会有 `export` / `autosave`）。

### 计划相关字段（2026-12-09 增量）

「定时计划按直播源保存」之后，一场会话的 `planned` 里多了计划字段。**向后兼容**：旧日志没有这些字段 ⇒ 读成 `0` / `""` / `null`（页面上显示「未记录」），绝不拿默认值冒充。

`planned` 里的两组信息**分开**：

| 字段 | 含义 |
|---|---|
| `planned.sourceId` | 这一场用的是哪个直播源条目 |
| `planned.initialPlanRevision` | **开场时**的计划版本 |
| `planned.initialConfig` | 开场时的配置白名单快照（只有已知的 12 个字段；没有快照时为 `null`） |
| `planned.initialStartAt` / `planned.initialStopAt` | 开场时的计划开始 / 停止时间 |
| `planned.location` | 开场时的地点快照 `{ longitude, latitude }`（没有则 `null`） |
| `planned.timezone` | 开场时的系统时区 |
| `planned.activePlanRevision` | **当前生效**的计划版本 |
| `planned.activePlanUpdatedAt` | 最新计划时间（这一版落盘的时间） |
| `planned.activeStartAt` / `planned.activeStopAt` | 当前生效的计划开始 / 停止时间（**不含**本次覆盖） |
| `planned.stopOverride` | 本次停止覆盖 `{ cycleId, stopAt, changedAt, by }`，没有则 `null` |

计划相关的新事件类型（`type` 是开放字符串；`data` 的字段名固定，缺字段读成 `null`）：

| 事件 | `data` 字段 |
|---|---|
| `plan-updated` | `by` / `oldRevision` / `newRevision` / `changed` / `startChanged` / `appliedTo`（当前还是以后）/ `diff` / `fields` / `startAt` / `stopAt` / `activeRevision` |
| `stop-override-set` | `by` / `cycleId` / `previousStopAt` / `stopAt` / `reason` |
| `stop-override-cleared` | `by` / `cycleId` / `previousStopAt` / `stopAt` / `reason`（恢复原因） |
| `timer-clock-changed` | `by` / `previousOffset` / `currentOffset` / `timezone` / `reconciled` / `reason` |
| `timer-action-skipped` | `by` / `action` / `cycleId` / `reason` / `plannedStart` / `plannedStop` / `actualStart` / `actualStop` / `result` |
| `timer-stop` | `by` / `cycleId` / `actualStop` / `plannedStop` / `effectiveStop` / `override` |

- 事件 `data` 继续脱敏：地址里的 `user:pass` → `***@`，`token=` / `password=` / `streamKey=` 之类 → `<redacted>`；**推流码、地址密码、token 不落盘**。
- 日志目录结构与归属不变：仍按**物理流**分目录（`userData/timer-logs/<流键>/`），历史日志的归属不动。

错误码：

| code | 场景 |
|---|---|
| `INVALID_PARAMS` | 未知参数 / 类型或范围错误；`key` 与 `stream` 不是同一路；都没给且本实例占用 0 路或多路 |
| `NOT_FOUND` | 这一路流没有任何日志；`sessionId` 不属于这一路流 |
| `LOG_NOT_FOUND` | 场次在索引里，但事件文件不存在或已被清理 |
| `INTERNAL_ERROR` | 当前实例没有可用的 IPC invoke / 读盘抛错 |

注意事项：

- **这是排障接口，不要轮询**：`getStatus` 才是轮询用的；日志读取要扫盘（一场的事件文件上限 2MB）。
- `legacy: true` 的场次是从旧 `timerRuns.json` 导入的历史记录，**当时没有采集事件流**（只有一条 `legacy-import` 事件）。
- 只想知道「昨晚那一场最后活到几点」：`getTimerLog` 不给 `sessionId` 看 `interruption.lastEventAt`，或给 `sessionId` + `limit: 1`。
- 想知道「谁启动 / 谁结束的」：看 `sessions[].armedBy` / `endedBy`；每一条事件另有 `by`（`user` / `timer` / `bridge` / `auto-connect` / `system`，老日志为 `""`）。
- 手动终止定时任务（`stopTimer`）**不结束这一场**：分析还在跑时会话保持 `running`，等分析真正停下才以 `endReason: "timer-aborted"` 收尾（后续事件仍落在这场里）。
- 不要假设流键稳定可读：它含哈希，不可反推；要在 UI / 报告里写流名请用 `label`。
