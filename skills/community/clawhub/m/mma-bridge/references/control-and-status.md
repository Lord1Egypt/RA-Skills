# P0/P1 控制与状态 API

> 适用于 mma-bridge **2.0.0 / App 5.15.0+**。本文件覆盖 2026-11-24 P0/P1 新增方法；公共请求头、信封、错误码见 [api_spec.md](./api_spec.md)。
> 所有方法都走 `POST /api/<method>`，请求头 `X-MMA-Bridge` / `X-MMA-Skill` 必填；跨机需 `X-MMA-Token`。

## 公共约定

- 业务失败仍是 HTTP 200 + `success:false` + `code`；鉴权失败是 HTTP 401。
- `mode`：0 首页 / 1 视频 / 2 直播 / 3 摄像头 / 4 图片序列 / 5 推流。
- 新增方法都是**纯加法**，不改变已有 15 个方法的契约。
- 控制类方法会受 `mode` / `workingStatus` 门禁；失败通常返回 `MODE_NOT_ALLOWED`。

---

## getStatus

轻量状态 + 进度，给高频轮询用（不要用 `getCurrentInfo` 轮询——它含 `imageList` / `starMapData`）。

```json
// 请求
{ "withDisk": false }
// data
{
  "mode": 2,
  "workingStatus": 5,
  "sessionId": "uuid:startTime",
  "input": { "path": "", "title": "", "durationMs": 0, "width": 0, "height": 0, "imageTotal": 0 },
  "progress": { "percent": 37.2, "phase": "analyzing-live", "processedMs": 120000, "totalMs": 322000, "speed": 1.4, "imageIndex": 0, "imageTotal": 0 },
  "counts": { "results": 42, "filtered": 3, "trackImgDone": 30, "trackImgFailed": 0, "trackImgPending": 12, "exifDone": 0, "exifFailed": 0, "exifPending": 42 },
  "playback": { "currentVideoTime": 120.5, "playing": true, "muted": false },
  "media": { "rtmpPort": 5000, "httpPort": 7000, "flvPath": "/live/MeteorMaster.flv" },
  "lastError": null
}
```

- `withDisk:true` 时额外返回 `disk`（`freeGB` / `level` / `canContinue` / `canStart`）。
- 建议 2–5s 轮询；`counts.filtered` 是全库过滤行数。

## getStatistics

服务端统计，筛选条件同 `getDataList`，但不需要 `orderBy`/`sort`。

```json
// 请求
{ "isCollect": 0, "type": [0,1], "meteorShower": ["4"], "from": 0, "to": 0, "gap": "1h", "withFiltered": false }
// data
{
  "total": 42, "targetTotal": 45, "meteorRows": 40,
  "classCounts": [{ "class": 0, "count": 30 }],
  "length": { "mode": "angular", "unit": "deg", "median": 12.3, "min": 1, "max": 30, "histogram": [] },
  "direction": { "mode": "horizon", "unit": "deg", "bins": [] },
  "timeSeries": { "bucketMs": 3600000, "labels": [], "total": [], "byClass": [] },
  "perPhoto": [],
  "filters_applied": [],
  "asOf": 1730000000000
}
```

- `gap`：`1m` / `5m` / `15m` / `1h` / `1d`，默认 `1h`。
- `from` / `to` 是 epoch 毫秒，按 `sortkey7` 过滤。
- `timeSeries.labels` 优先用 `sortkey7` / `detectedAt` / `eventTimeMs`；老视频行没有这些字段时退回 `start_time`（视频内偏移，此时不是绝对 epoch）。
- 长度优先 `pt1/2_coordinates` 的角距离，否则像素；方向优先地平方位角，否则屏幕角度。
- 大库可能较慢；建议配合 `from`/`to` 缩小范围。

## getDiagnostics

```json
// 请求
{ "withDisk": false, "includePaths": false }
// data
{
  "appVersion": "5.15.0", "platform": "win32", "arch": "x64",
  "bridgeProtocolVersion": "2.0.0", "minCliVersion": "2.0.0", "minSkillVersion": "2.0.0",
  "mode": 1, "workingStatus": 2,
  "bridge": { "status": "running", "port": 9000, "lanAccess": false },
  "media": { "rtmpPort": 5000, "httpPort": 7000 },
  "engines": { "metDetPyVersion": "MetDetPy2", "metDetPyConfigName": "", "aiModel": "", "metDetPyForceCPU": false }
}
```

- `includePaths:true` 才返回 `paths`（userData / temp / recordTempPath / customResultPath）。
- `bridge` 段是**实时**向主进程取的（不等设置页打开过；主进程不回包时才退回渲染端缓存）。
- **绝不返回 token**。

## stopVideoAnalysis

```json
// 请求：{}
// data：{ "stopped": true, "mode": 1, "workingStatus": 4 }
```

- 仅 `mode=1`；调用 App 的 `stopAnalizingVideo()`。

## stopImageAnalysis

```json
// 请求：{}
// data：{ "stopped": true, "mode": 4, "workingStatus": 4 }
```

- 仅 `mode=4`；调用 `stopAnalizingImages()`；监控文件夹模式也适用。

## setPlayback

```json
// 请求
{ "action": "play|pause|toggle", "muted": false }
// data：{ "playing": true, "muted": false, "currentVideoTime": 1.2 }
```

- 仅 `mode=1`；`workingStatus=3`（分析中）返回 `MODE_NOT_ALLOWED`。
- `action` / `muted` 都可选；只传 `muted` 也能用。

## seekVideo

```json
// 请求
{ "timeMs": 120000 }
// data：{ "currentVideoTime": 120, "timeMs": 120000 }
```

- 仅 `mode=1`；分析中不可 seek。
- 超过视频时长会夹到末尾（`videoMetaData.duration × 1000`）。

## getCameras

```json
// 请求：{}
// data
{
  "platform": "win32",
  "count": 1,
  "devices": [{ "name": "Integrated Camera", "url": "Integrated Camera" }]
}
```

- 复用 ffmpeg `-list_devices` 的文本解析；Windows 取 `(video)` 项，macOS 取 AVFoundation video 段。

## analyzeCamera

```json
// 请求
{ "url": "Integrated Camera", "videoSize": "1920x1080", "framerate": 30, "maskPath": "C:/mask.png", "title": "cam-1" }
// data：{ "started": true, "mode": 3, "workingStatus": 5 }
```

- 仅 `mode=0`；`cameraId` 可作为 `url` 的别名。
- 会打开摄像头预览并等待约 1.8s 启动分析；未启动时返回 `MODE_NOT_ALLOWED`（预览可能已打开）。
- `maskPath` 必须是绝对路径。

## getLiveSources

```json
// 请求：{}
// data：{ "count": 1, "sources": [{ "id": "…", "title": "…", "path": "rtmp://…", "httpProxy": "…" }] }
```

- 通过主进程 `livePathList:read` 读取；只返回 `sourceType` 缺失或为 `live` 的条目（camera/mma 不暴露给 bridge）。
- `path` / `httpProxy` 可能包含账号密码（由用户填写），BFF 不要把它们下发浏览器。

## saveLiveSource

```json
// 请求
{ "id": "可选，更新时传", "title": "我的直播", "path": "rtmp://…", "mark": "#FFAA47", "longitude": 100, "latitude": 28 }
// data：{ "id": "…", "source": { … } }
```

- `title` / `path` 必填；`path` 只允许 rtmp / srt / rtsp / http(s)。
- 不传 `id` 则新增；传入已存在的 `id` 则更新。
- 只能新增/更新 `live` 条目；命中 camera/mma 的 id 返回 `INVALID_PARAMS`（统一源管理请用 App UI）。
- 经纬度范围：经度 -180~180，纬度 -90~90。

## deleteLiveSource

```json
// 请求：{ "id": "…" }
// data：{ "deleted": true, "id": "…", "count": 0 }
```

- 只能删除 `live` 条目；camera/mma 返回 `INVALID_PARAMS`。

## testLiveSource

```json
// 请求
{ "url": "rtmp://192.168.0.10/live/test", "timeoutMs": 8000 }
// data
{ "url": "…", "timeoutMs": 8000, "success": true, "streams": [], "format": {}, "elapsedMs": 1200 }
```

- 用 ffprobe 直接探测 URL，不启动分析；超时 1–15s，默认 8s。
- 失败时 `success:false` + `error` / `code`（`TIMEOUT` / `PROBE_FAILED` / `INVALID_URL`）。

## getProjectInfo

```json
// 请求：{}
// data
{
  "mode": 1, "workingStatus": 2, "path": "…", "pathInfo": {}, "haveMask": false,
  "starMapData": {}, "totalNum": 42, "recordFolderPath": "", "recordFiles": 0,
  "actionLogEntries": 2, "isSaving": false
}
```

## saveProject

```json
// 请求
{ "path": "D:/output/night.meteor", "excludeFiltered": false }
// data：{ "path": "…", "size": 123456, "totalCount": 42, "savedAt": 1730000000000 }
```

- `path` 必须是绝对路径且以 `.meteor` 结尾；`mode=0` 返回 `NO_DATA`。
- 复用 App 的 `saveProject`；最多等待 15s。`excludeFiltered` 当前由 App 保存流程的全局设置决定，API 参数保留给后续版本。

## getTimerStatus

> **定时任务面板只在直播/摄像头/推流模式（mode=2/3/5）且已连接画面（workingStatus>0）时挂载**：`getTimerStatus` / `setTimerConfig` / `startTimer` / `stopTimer` 都要先连接直播/摄像头/推流画面再调用。没连直播源（没有定时任务面板）时返回 `MODE_NOT_ALLOWED`。

```json
// 请求：{}
// data：
{
  "running": false,          // 定时任务是否已启动（waiting / running / finishing 都算）
  "text": "",                // 状态文案（idle 时为空串）
  "form": { "autoStart": 0, "autoStop": 0, "customStartTime": "19:00", "customStopTime": "05:00" },
  "sourceId": "src-1",       // 当前直播源条目 id（临时直播源为空串）
  "savedRevision": 3,        // 磁盘上**已保存**的计划版本
  "activeRevision": 3,       // 当前**生效**的计划版本
  "nextAction": "start",     // start / stop / none
  "nextAt": 1730000000000,   // 下一次动作的时间（毫秒）
  "stopAt": 1730036000000,   // 本场生效的停止时间（已含本次覆盖）
  "override": null           // 本次停止覆盖 { cycleId, stopAt, changedAt, by }，没有则 null
}
```

- `form` 的语义是**已保存 / 待启用的配置**（读的是这一路直播源的长期计划），不是「正在跑的那份」。
- `savedRevision` 与 `activeRevision` 分开：调用方能分辨「保存了」和「生效了」——保存成功但没应用时，`savedRevision` 前进、`activeRevision` 不动。

## setTimerConfig

```json
// 请求
{ "autoStart": 2, "autoStop": 2, "customStartTime": "18:30", "customStopTime": "05:30" }
// 可选：{ "applyToRunning": false, "expectedRevision": 3 }
// data：{ "form": { … }, "sourceId": "src-1", "savedRevision": 4, "appliedRevision": 0 }
```

- 字段：`autoStart` / `autoStop`（0 不自动、1 日落、2 日出、3 自定义）、`customStartTime` / `customStopTime`（HH:MM）、`autoStartPlus` / `autoStartPlusMinute` / `autoStopPlus` / `autoStopPlusMinute`、`generateCollectionAfterTimerStop` / `generateDailyStackedTrackImgAfterTimerStop` / `generateTimelapseAfterTimerStop` / `autoSaveAfterTimerStop`。
- **按直播源保存**：配置写进当前直播源条目的长期计划（`livePathList.json` 的 `timerPlan`），**不再写全局 `userData/timerConfig.json`**。
- 只传的字段会被合并到该源**已保存**的配置上（不传的字段保持原值）。
- `applyToRunning`（默认 `false`）：旧调用**只保存配置，运行中的计划不自动替换**；显式传 `true` 才把新配置应用到当前正在跑的那一场。
- `expectedRevision`（可选，默认取磁盘上的当前版本）：乐观锁。版本已被其他窗口改动时返回 `REVISION_CONFLICT`（**不写盘**），需要重新读取后再保存。
- 临时直播源（没有可写回的已保存条目）返回 `NOT_FOUND`，不会静默保存到全局。
- 其它失败码：`VALIDATION_FAILED`（配置非法，回包带 `errors[]`）、`SOURCE_IN_USE`（该源正在另一个窗口中被占用）、`LOCATION_CONFLICT`。

## startTimer

```json
// 请求：{}
// data：{ "running": true, "text": "定时任务已启动", "nextAction": "start", "nextAt": 1730000000000 }
```

- 等价于界面的「启动定时任务」；至少需要一个自动开始/停止操作，否则返回 `INVALID_PARAMS`（文案：`定时任务启动失败：请至少选择一个自动开始/停止操作`）。
- 用的是该直播源**已保存**的配置；返回的是控制器的**真实结果**（不是「等一会儿猜成功」）。
- 已启动时**幂等**：直接回 `running:true`，不会用新配置替换运行中的计划。
- 只对 mode 2/3/5 有意义（它触发直播分析启停）。

## stopTimer

```json
// 请求：{}
// data：{ "running": false, "text": "" }
```

- **只暂停定时，不停正在跑的分析**；同时清掉本次停止覆盖与在途的启动重试。

## setTimerStopOverride

```json
// 请求：{ "stopAt": 1730036000000, "cycleId": "cycle-1" }
// data：{ "override": { "cycleId": "cycle-1", "stopAt": 1730036000000, "changedAt": 1730001000000, "by": "bridge" },
//         "stopAt": 1730036000000, "nextAction": "stop", "nextAt": 1730036000000 }
```

- 设置**本次**停止时间（绝对时间戳，毫秒）：只改本场的停止时刻，收尾选项（合集 / 叠加轨迹图 / 延时视频 / 自动保存）仍来自当前生效的计划。
- `cycleId` 可选：给了就必须还是当前这一场（旧周期的请求会被拒绝，返回 `INVALID_PARAMS`）。
- 没有进行中的场次、停止时间不是将来时刻、参数不是数字 ⇒ `INVALID_PARAMS`。
- 本次覆盖只在本实例有效：App 重启不重放；正常停止 / 手动停止 / 暂停 / 换源时自动清除。

## clearTimerStopOverride

```json
// 请求：{}
// data：{ "override": null, "changed": true, "stopAt": 1730036000000 }
```

- 取消本次停止覆盖、恢复计划时间（没有计划停止时间 = 回到手动停止）。

---

## 媒体出口（BFF 专用）

```text
GET /media/<resultId>/thumb|preview|large|track|video|source
Header: X-MMA-Token（BFF 注入；浏览器不直连）
200 / 206（Range）
Content-Type / Content-Length / Accept-Ranges / ETag
```

- 只允许 **同机或局域网 BFF** 调用；浏览器 `<img>/<video>` 不能带 `X-MMA-Token`，所以**不直连、不设计 ticket、不把 token 拼进 URL**。
- 路径白名单：只允许 userData / temp / recordTempPath / customResultPath，以及结果行自身引用文件所在目录。
- `video` 优先取 `outputFilePath`，没有则回退 `recordFilePath`。
- 404：id/kind 对应媒体不存在；403：路径不在白名单；401：缺 token / Origin。
