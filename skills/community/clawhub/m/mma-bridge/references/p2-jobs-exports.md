# P2 任务与导出 API（Job / 按 tab 导出）

> 适用于 mma-bridge **2.0.0 / App 5.15.0+**（P2 增量 2026-11-24；Phase 3 按 tab 导出 2026-12-02）。本文件覆盖通用 Job 与 Phase 3 的 10 个按 tab 导出方法；公共请求头、信封、错误码见 [api_spec.md](./api_spec.md)。数据管理见 [p2-data-management.md](./p2-data-management.md)，首页/设置/星图/蒙版见 [p2-home-settings-starmap.md](./p2-home-settings-starmap.md)。
> 所有方法都走 `POST /api/<method>`；业务失败仍是 HTTP 200 + `success:false` + `code`。

## Job 模型（P2.1）

所有导出方法都**只创建 Job 并立即回包 `{jobId, configUsed, defaultsUsed, duplicate}`**，不等待导出完成。执行进度 / 结果通过 `getJobStatus` / `listJobs` 查询。

```json
{
  "jobId": "job-1730000000000-1",
  "type": "exportVideoClips | exportTrackImages | exportVideoTimelapse | exportPhotoArchive | exportPhotoTimelapse | exportPhotoStack | exportVideoData | exportSubtitles | exportPhotoPanorama | exportMeteorShower",
  "state": "queued | running | succeeded | failed | canceled",
  "progress": 0,
  "message": "",
  "cancelable": true,
  "cancelRequested": false,
  "clientRequestId": null,
  "createdAt": 1730000000000,
  "startedAt": 0,
  "finishedAt": 0,
  "result": null,
  "error": null
}
```

- **13 个字段**，顺序固定；`getJobStatus.data` 就是这份快照。`type` 等于创建 Job 的方法名。
- `progress`：0–100，**单调不减**；无法精确时按阶段推进。`message` 给 UI 展示（如 `已导出 3/10`）。
- `cancelable`：由任务声明（导出任务通常为 `true`）。
- `cancelRequested`：只表示「已请求取消」，最终状态仍由执行器落 `canceled` / `succeeded` / `failed`。
- `createdAt` 建 Job 即写；`startedAt` 开始执行时写；`finishedAt` 终态时写；未到该阶段为 `0`。
- 终态 `succeeded` 时 `result` 为任务结果对象、`error:null`；`failed` 时 `result:null`、`error:{code,message}`；`canceled` 时两者都是 `null`。
- `error.code` 可能是任务级码（如 `EXPORT_FAILED` / `INVALID_PATH` / `MODE_NOT_ALLOWED` / `INTERNAL_ERROR`），**不一定**在信封的 23 个错误码里；信封错误码只用于「创建 Job 前」的失败。

**并发与保留**：

- **同一 `type` 同时只跑 1 个**：已有 `running` 时新 Job 进 `queued`（FIFO），当前结束后自动启动下一个。`JOB_BUSY` 错误码已定义但**当前不返回**（实现选择排队）。
- 内存最多保留 **50 条**；超出时只淘汰**已结束**的最旧 Job，`running` / `queued` 永不淘汰。
- **会话级**：每个 renderer 会话一份注册表，重载 / `exitToHome` 后清空；旧 `jobId` 一律 `JOB_NOT_FOUND`，不假装任务还在。
- **幂等**：相同 `clientRequestId` 重复提交 → 返回**原 `jobId`**（响应里 `duplicate:true`），不重复执行。`clientRequestId` 最长 128 字符。

**取消语义**：

- `queued` → 直接 `canceled`，从队列移除。
- `running` + `cancelable:true` → 置 `cancelRequested`，执行器协作退出，最终落 `canceled`。
- `running` + `cancelable:false` → `JOB_NOT_CANCELABLE`。
- 已结束（`succeeded` / `failed` / `canceled`）→ 幂等返回当前状态，不报错。

---

## getJobStatus

```json
// 请求
{ "jobId": "job-1730000000000-1" }
// data：Job 对象（见上）
```

错误码：

| code | 场景 |
|---|---|
| `INVALID_PARAMS` | 缺 `jobId` / 不是非空字符串 / 含未知参数 |
| `JOB_NOT_FOUND` | id 不存在，或已超出会话保留 / 已被淘汰 |

注意事项：建议 0.5–2s 轮询到终态；不要用 `listJobs` 代替单 Job 轮询（列表有 limit 与排序）。

---

## listJobs

```json
// 请求
{ "limit": 20, "type": "exportVideoClips", "state": "running" }
// data
{ "jobs": [], "total": 0 }
```

- `limit`：整数 1–100，默认 **20**。
- `type`：可选字符串，按创建 Job 的方法名过滤（`exportVideoClips` / `exportTrackImages` / `exportVideoTimelapse` / `exportPhotoArchive` / `exportPhotoTimelapse` / `exportPhotoStack` / `exportVideoData` / `exportSubtitles` / `exportPhotoPanorama` / `exportMeteorShower`；未知值返回空列表，不报错）。
- `state`：可选，必须是 `queued` / `running` / `succeeded` / `failed` / `canceled` 之一。
- `jobs` 按 `createdAt` **倒序**（同一毫秒按创建序号倒序）；`total` 是**过滤后、分页前**的条数。
- 只返回当前会话的 Job。

错误码：

| code | 场景 |
|---|---|
| `INVALID_PARAMS` | `limit` 越界、`state` 非法、含未知参数 |

---

## cancelJob

```json
// 请求
{ "jobId": "job-1730000000000-1" }
// data
{ "jobId": "job-1730000000000-1", "cancelRequested": true, "state": "running" }
```

错误码：

| code | 场景 |
|---|---|
| `INVALID_PARAMS` | 缺 `jobId` / 类型错 |
| `JOB_NOT_FOUND` | Job id 不存在 |
| `JOB_NOT_CANCELABLE` | 正在运行且 `cancelable:false` |

注意事项：`cancelRequested:true` 不等于已经停下 —— 需要继续轮询 `getJobStatus` 直到 `state=canceled`。已结束的 Job 再取消会原样返回当前 `state`（幂等）。

---

## 按 tab 的导出方法（Phase 3）

10 个方法按导出弹窗的 tab 拆分；全部**只创建 Job**。`configUsed` 是「请求参数 + 已保存 tab 配置 + 全局默认」解析后的快照，`defaultsUsed` 记录哪些字段用了默认值；Job 运行中再改弹窗不影响本次任务。

| 方法 | 对应 tab / 模式 | 请求 | Job result |
|---|---|---|---|
| `exportVideoClips` | 视频弹窗「片段」（mode 1/2/3/5） | `{ids, outputDir?, options?, beforeSec?, afterSec?, clientRequestId?}` | `{files, failed, skipped, configUsed, defaultsUsed}` |
| `exportTrackImages` | 视频弹窗「轨迹图」（mode 1/2/3/5） | `{ids, outputDir?, options?, clientRequestId?}` | `{files, failed, skipped, configUsed, defaultsUsed}` |
| `exportVideoTimelapse` | 视频弹窗「延时视频」（mode 1/2/3/5） | `{outputDir?, speed?, fps?, width?, height?, ratioLock?, recordFiles?, clientRequestId?}`（`recordFiles` 显式给出时按顺序只导出这些录像，省略时用当前模式录像；`configUsed.recordFiles` 仅在提供时出现） | `{files, failed, skipped, configUsed, defaultsUsed}` |
| `exportVideoData` | 视频弹窗「数据」（mode 1/2/3/5） | `{ids, format, outputPath?, location?, fields?, clientRequestId?}`（`location` = `source` / `custom`；`source` 可省 `outputPath`，`custom` 必填绝对文件路径；省略 `location` 时带 `outputPath` 按 `custom`，不带仍报 `INVALID_PATH`） | `{file, count, skipped, configUsed, defaultsUsed}` |
| `exportSubtitles` | 视频弹窗「字幕」（mode 1/2/3/5） | `{ids, outputPath?, format?, minDuration?, location?, clientRequestId?}` | 由字幕导出器返回，附加 `configUsed` / `defaultsUsed` |
| `exportMeteorShower` | 视频弹窗「导出流星雨」（mode 1/2/3/5） | `{outputDir, baseName?, options?, renderType?, randomTimeRange?, baseTime?, recordFile?, clientRequestId?}` | `{files, failed, skipped, configUsed, defaultsUsed}` |
| `exportPhotoArchive` | 照片弹窗「导出图片」（mode 4） | `{ids, outputDir?, options?, clientRequestId?}` | `{files, failed, skipped, configUsed, defaultsUsed}` |
| `exportPhotoTimelapse` | 照片弹窗「导出延时视频」（mode 4） | `{ids?, outputDir?, duration?, fps?, width?, height?, ratioLock?, style?, freezeDuration?, freezeScope?, clientRequestId?}`（`duration` 整数秒，0 / 省略 = 按照片数自动；`fps` 只控制输出帧率；`style` = `plain`（完整延时视频）/ `freeze`（带定格的延时视频）；`freezeDuration` = 定格秒数 0.1–10，最多一位小数，默认 0.5；`freezeScope` = `filtered`（当前筛选出的结果，默认）/ `all`（全部结果，忽略工具栏筛选）） | `{files, failed, skipped, configUsed, defaultsUsed}` |
| `exportPhotoStack` | 照片弹窗「导出星轨」（mode 4） | `{ids?, outputDir?, range?, timeRangeEnabled?, timeStart?, timeEnd?, fadeMode?, fadeStrength?, fadeCurve?, clientRequestId?}` | `{files, failed, skipped, configUsed, defaultsUsed}` |
| `exportPhotoPanorama` | 照片弹窗「导出流星雨照片」（mode 4） | `{outputDir, baseName?, projection?, fov?, raOffset?, blendMode?, starMap?, clientRequestId?}` | `{files, failed, skipped, configUsed, defaultsUsed}` |

通用约定：

- `ids` 是 1–500 个显式结果 id；**没有**「全部 / 当前筛选」的隐式语义（照片延时 / 星轨允许省略 `ids`，表示当前 `imageList`）。
- `outputDir` / `outputPath` 中 `outputDir` 必填的方法（`exportPhotoPanorama` / `exportMeteorShower`）缺失或不是绝对路径 → `INVALID_PATH` + `missing:['outputDir']`；其它方法可省略，回退到已保存 tab 配置 / 全局默认。
- `exportVideoData` 的 `location`（2026-12-13 纯加法、向后兼容）：`source` 把文件写到**第一条结果所在目录**（多源工程不会拆成多个文件，需要统一目录请用 `custom`），文件名 `<源文件名>_数据_<YYYYMMDD_HHmmss>.<ext>`，同一秒重复导出自动加 `_2`；`custom` 的 `outputPath` 仍是**完整文件路径**（不是目录），父目录必须存在。
- `failed[].code` 统一为任务级码（常见 `EXPORT_FAILED`），`skipped[].reason` 常见 `NOT_FOUND` / `FILTERED`；全部 id 都被跳过时 Job 仍可能 `succeeded`，用 `skipped` 说明原因。
- 取消：调用 `cancelJob` 后执行器协作退出，最终 `canceled`；已生成的文件不回滚。
- 进度：`getJobStatus` 轮询；`message` 用于展示阶段文案。

完整参数 / 错误码 / 字段校验见 [api_spec.md](./api_spec.md) 方法表和各方法的实现契约。
