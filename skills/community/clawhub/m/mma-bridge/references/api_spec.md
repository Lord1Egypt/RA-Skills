# MMA Bridge API 规范索引

> 协议版本：**2.0.0** ｜ 最低 CLI 版本：**2.0.0** ｜ 最低 skill 版本：**2.0.0** ｜ 适用 App：Meteor Master AI **5.15.0+**
>
> 本版本是**破坏性升级**：旧版 CLI（1.x）不再被支持，回包统一为「成功 / 业务失败」两种信封。协议 v2 从 App **5.15.0** 起提供；更低的 App 版本为旧版 bridge，不兼容本 skill。
>
> **旧版 App 的识别（重要）**：v1 bridge（App < 5.15.0）的 `/api` 回包**没有 `code` 字段**、业务错误仍为 `success:true`、`getCurrentInfo.data` 没有 `bridgeProtocolVersion` / `minCliVersion` —— 出现任一即 App 版本不够，**不要继续调用**（会把失败误判成成功），先让用户把 App 更新到 5.15.0+。

本文档列出所有可用的 API 方法及其详细文档位置，并说明所有方法共用的调用约定（请求头、响应信封、错误码、分页）。

## API 方法列表

| 方法名 | 描述 | 详细文档 |
|--------|------|----------|
| getCurrentInfo | 获取 Meteor Master AI 的当前信息（模式、工作状态、视频路径等） | [getCurrentInfo.md](./getCurrentInfo.md) |
| getFilterList | 获取可用的筛选和排序选项列表 | [getFilterList.md](./getFilterList.md) |
| getDataList | 根据筛选和排序条件获取流星检测数据列表 | [getDataList.md](./getDataList.md) |
| getDataDetail | 根据数据ID获取单条流星检测数据的详细信息 | [getDataDetail.md](./getDataDetail.md) |
| exportTrackImg | 导出指定流星轨迹的轨迹图 | [exportTrackImg.md](./exportTrackImg.md) |
| exportGroupVideo | 导出指定流星轨迹的视频文件 | [exportGroupVideo.md](./exportGroupVideo.md) |
| deleteGroup | 删除单条或多条流星检测数据 | [deleteGroup.md](./deleteGroup.md) |
| collect | 收藏单条或多条流星检测数据 | [collect.md](./collect.md) |
| incollect | 取消收藏单条或多条流星检测数据 | [incollect.md](./incollect.md) |
| adjustResult | 调整单条结果的 target 类型与入/出点坐标（对应「调整结果」对话框） | [adjustResult.md](./adjustResult.md) |
| addResult | 手动添加结果（视频模式 / 图片模式，对应「添加结果」对话框） | [addResult.md](./addResult.md) |
| analyzeVideoFile | 分析单条视频文件 | [analyzeVideoFile.md](./analyzeVideoFile.md) |
| analyzeImageFolder | 分析图片文件夹中的jpg/jpeg图片 | [analyzeImageFolder.md](./analyzeImageFolder.md) |
| analyzeLiveStream | 分析直播流 | [analyzeLiveStream.md](./analyzeLiveStream.md) |
| stopAnalyze | 停止当前直播/摄像头/推流分析 | [stopAnalyze.md](./stopAnalyze.md) |
| getStatus | 轻量状态与进度（高频轮询用） | [control-and-status.md](./control-and-status.md#getstatus) |
| getStatistics | 结果统计（KPI / 分类 / 长度 / 方向 / 时间序列） | [control-and-status.md](./control-and-status.md#getstatistics) |
| getDiagnostics | 版本、引擎、磁盘、媒体与 bridge 诊断信息 | [control-and-status.md](./control-and-status.md#getdiagnostics) |
| stopVideoAnalysis | 停止视频分析（mode=1） | [control-and-status.md](./control-and-status.md#stopvideoanalysis) |
| stopImageAnalysis | 停止图片序列分析（mode=4） | [control-and-status.md](./control-and-status.md#stopimageanalysis) |
| setPlayback | 播放 / 暂停 / 静音 | [control-and-status.md](./control-and-status.md#setplayback) |
| seekVideo | 视频跳转 | [control-and-status.md](./control-and-status.md#seekvideo) |
| getCameras | 枚举摄像头设备 | [control-and-status.md](./control-and-status.md#getcameras) |
| analyzeCamera | 启动摄像头分析（mode=3） | [control-and-status.md](./control-and-status.md#analyzecamera) |
| getLiveSources | 读取直播源列表 | [control-and-status.md](./control-and-status.md#getlivesources) |
| saveLiveSource | 新增 / 更新直播源 | [control-and-status.md](./control-and-status.md#savelivesource) |
| deleteLiveSource | 删除直播源 | [control-and-status.md](./control-and-status.md#deletelivesource) |
| testLiveSource | 探测直播地址（ffprobe） | [control-and-status.md](./control-and-status.md#testlivesource) |
| getProjectInfo | 当前工程信息 | [control-and-status.md](./control-and-status.md#getprojectinfo) |
| saveProject | 保存 `.meteor` 工程 | [control-and-status.md](./control-and-status.md#saveproject) |
| getTimerStatus | 定时任务状态与配置 | [control-and-status.md](./control-and-status.md#gettimerstatus) |
| setTimerConfig | 写入定时任务配置 | [control-and-status.md](./control-and-status.md#settimerconfig) |
| startTimer | 启动定时任务 | [control-and-status.md](./control-and-status.md#starttimer) |
| stopTimer | 停止定时任务 | [control-and-status.md](./control-and-status.md#stoptimer) |
| getLogs | 读取 App 运行日志尾部（按级别/时间过滤，已脱敏） | [p2-data-management.md](./p2-data-management.md#getlogs) |
| getFilterRules | 读取自动过滤器规则与开关 | [p2-data-management.md](./p2-data-management.md#getfilterrules) |
| setFilterRules | 全量替换自动过滤器规则（可选 revision 乐观锁） | [p2-data-management.md](./p2-data-management.md#setfilterrules) |
| restoreFilteredResult | 把被自动过滤器留存的结果恢复为正常结果 | [p2-data-management.md](./p2-data-management.md#restorefilteredresult) |
| getDeletedResults | 查看会话级「最近删除」列表（只返回元信息） | [p2-data-management.md](./p2-data-management.md#getdeletedresults) |
| restoreDeletedResults | 从「最近删除」恢复结果 | [p2-data-management.md](./p2-data-management.md#restoredeletedresults) |
| clearDeletedResults | 清空「最近删除」列表 | [p2-data-management.md](./p2-data-management.md#cleardeletedresults) |
| getJobStatus | 查询单个导出 Job 的状态 / 进度 / 结果 | [p2-jobs-exports.md](./p2-jobs-exports.md#getjobstatus) |
| listJobs | 列出当前会话的 Job（按创建时间倒序） | [p2-jobs-exports.md](./p2-jobs-exports.md#listjobs) |
| cancelJob | 取消排队 / 运行中的导出 Job | [p2-jobs-exports.md](./p2-jobs-exports.md#canceljob) |
| exitToHome | 返回首页并重启 renderer（分析中必须 `force:true`） | [p2-home-settings-starmap.md](./p2-home-settings-starmap.md#exittohome) |
| getSettings | 读取主题 / 过滤 / 存储 / bridge 设置（不含 token） | [p2-home-settings-starmap.md](./p2-home-settings-starmap.md#getsettings) |
| setTheme | 应用星图主题，或 App 的 4 个颜色 token | [p2-home-settings-starmap.md](./p2-home-settings-starmap.md#settheme) |
| getStarMapData | 读取星图配置 / 标定 / 蒙版元信息 | [p2-home-settings-starmap.md](./p2-home-settings-starmap.md#getstarmapdata) |
| exportStarMapImage | 把当前星图画面导出为 PNG | [p2-home-settings-starmap.md](./p2-home-settings-starmap.md#exportstarmapimage) |
| setStarMapData | 写入星图配置 / 标定（仅已有分析上下文） | [p2-home-settings-starmap.md](./p2-home-settings-starmap.md#setstarmapdata) |
| exportMask | 把当前蒙版导出为 PNG（App 机器绝对路径） | [p2-home-settings-starmap.md](./p2-home-settings-starmap.md#exportmask) |
| importMask | 校验 / 导入蒙版 PNG（`apply:true` 才替换） | [p2-home-settings-starmap.md](./p2-home-settings-starmap.md#importmask) |
| exportVideoClips | 视频弹窗「片段」tab：`{ids, outputDir?, options?, beforeSec?, afterSec?}`（ids 1–500；options = watermark / rectangle / arrows / constellationArt / sequence / collection / saveToDateSubFolder）；创建 Job 并回 `{jobId, configUsed, defaultsUsed, duplicate}` | [p2-jobs-exports.md](./p2-jobs-exports.md#job-模型p21) |
| exportTrackImages | 视频弹窗「轨迹图」tab：`{ids, outputDir?, options?}`（ids 1–500；options = rectangle / constellationArt / stacked / sequence / saveToDateSubFolder）；创建 Job 并回 `{jobId, configUsed, defaultsUsed, duplicate}` | [p2-jobs-exports.md](./p2-jobs-exports.md#job-模型p21) |
| exportVideoTimelapse | 视频弹窗「延时视频」tab：`{outputDir?, speed?, fps?, width?, height?, ratioLock?, recordFiles?}`（无 ids；`recordFiles` 可选，按顺序只导出这些录像；省略时按当前模式录像文件；width / height 0 = 原始尺寸）；创建 Job 并回 `{jobId, configUsed, defaultsUsed, duplicate}` | [p2-jobs-exports.md](./p2-jobs-exports.md#job-模型p21) |
| exportPhotoArchive | 照片弹窗「导出图片」tab：`{ids, outputDir?, options?}`（ids 1–500；options = action move/copy、conflict overwrite/rename、withCompanion）；mode 4；创建 Job 并回 `{jobId, configUsed, defaultsUsed, duplicate}` | [p2-jobs-exports.md](./p2-jobs-exports.md#job-模型p21) |
| exportPhotoTimelapse | 照片弹窗「导出延时视频」tab：`{ids?, outputDir?, duration?, fps?, width?, height?, ratioLock?, style?, freezeDuration?, freezeScope?, clientRequestId?}`（ids 省略 = 当前 imageList；`duration` 为整数秒，0 / 省略 = 按照片数自动；fps 只控制输出帧率；`style` = `plain` 完整延时视频 / `freeze` 带定格的延时视频（流星那一帧停 `freezeDuration` 秒）；`freezeDuration` 0.1–10 秒、最多一位小数，默认 0.5；`freezeScope` = `filtered` 当前筛选出的结果（默认）/ `all` 全部结果，忽略工具栏筛选）；mode 4；创建 Job 并回 `{jobId, configUsed, defaultsUsed, duplicate}` | [p2-jobs-exports.md](./p2-jobs-exports.md#job-模型p21) |
| exportPhotoStack | 照片弹窗「导出星轨」tab：`{ids?, outputDir?, range?, timeRangeEnabled?, timeStart?, timeEnd?, fadeMode?, fadeStrength?, fadeCurve?}`（range all/withResult/filtered；timeRangeEnabled 为独立时间开关，与 range 取交集；timeStart/timeEnd 为 epoch ms；range='timeRange' 仅兼容旧请求；fadeStrength 0–100）；mode 4；创建 Job 并回 `{jobId, configUsed, defaultsUsed, duplicate}` | [p2-jobs-exports.md](./p2-jobs-exports.md#job-模型p21) |
| exportVideoData | 视频弹窗「数据」tab：`{ids, format, outputPath, fields?}`（ids 1–5000；format xlsx/json；outputPath 必填绝对路径）；创建 Job 并回 `{jobId, configUsed, defaultsUsed, duplicate}`（Job result 也带 configUsed） | [p2-jobs-exports.md](./p2-jobs-exports.md#job-模型p21) |
| exportSubtitles | 视频弹窗「字幕」tab：`{ids, outputPath?, format?, minDuration?, location?}`（format srt/ass；location source/custom，custom 时 outputPath 必填）；创建 Job 并回 `{jobId, configUsed, defaultsUsed, duplicate}` | [p2-jobs-exports.md](./p2-jobs-exports.md#job-模型p21) |
| exportPhotoPanorama | 照片弹窗「导出流星雨照片」tab：`{outputDir, baseName?, projection?, fov?, raOffset?, blendMode?, starMap?}`（outputDir 必填绝对目录）；mode 4；创建 Job 并回 `{jobId, configUsed, defaultsUsed, duplicate}` | [p2-jobs-exports.md](./p2-jobs-exports.md#job-模型p21) |
| exportMeteorShower | 视频弹窗「导出流星雨」tab：`{outputDir, baseName?, options?, renderType?, randomTimeRange?, baseTime?, recordFile?}`（outputDir 必填绝对目录；renderType 1/2）；创建 Job 并回 `{jobId, configUsed, defaultsUsed, duplicate}` | [p2-jobs-exports.md](./p2-jobs-exports.md#job-模型p21) |
| getTimerLogStreams | 有任务日志的直播流列表 + 本实例当前占用哪一路：`{}` | [timer-log.md](./timer-log.md#gettimerlogstreams) |
| getTimerLog | 读某一路直播流的定时任务日志：`{key?, stream?, sessionId?, limit?, levels?, types?}`（不给 sessionId 回场次索引，给了回事件时间线） | [timer-log.md](./timer-log.md#gettimerlog) |
| setTimerStopOverride | 设置**本次**停止时间（绝对时间戳，只覆盖本场）：`{stopAt, cycleId?}` | [control-and-status.md](./control-and-status.md#settimerstopoverride) |
| clearTimerStopOverride | 取消本次停止覆盖、恢复计划时间：`{}` | [control-and-status.md](./control-and-status.md#cleartimerstopoverride) |

方法名**大小写敏感**，且必须在上表全部方法内（当前 **66 个**）；未知方法返回 `UNKNOWN_METHOD`。

> **2026-12-09 定时计划「按直播源保存」增量（2 个方法 + 4 个错误码，共 66 个）**：`setTimerStopOverride` / `clearTimerStopOverride` —— 设置 / 取消**本次**停止时间（只改本场的停止时刻，收尾选项仍来自当前生效计划）。**纯加法**：协议仍 `2.0.0`、`MIN_*` 不动；新增 `REVISION_CONFLICT` / `VALIDATION_FAILED` / `SOURCE_IN_USE` / `LOCATION_CONFLICT` 四个错误码。四个旧方法（`getTimerStatus` / `setTimerConfig` / `startTimer` / `stopTimer`）改为**按直播源存储**，语义见 [control-and-status.md](./control-and-status.md)。

> **2026-12-03 定时任务日志增量（2 个，共 64 个）**：`getTimerLogStreams` / `getTimerLog` —— 只读定时任务日志（`userData/timer-logs/<流键>/`，每路直播流一个目录）。**纯加法**：不新增错误码、不改既有方法，协议仍 `2.0.0`、`MIN_*` 不动。详细文档见 [timer-log.md](./timer-log.md)。

> **2026-12-02 Phase 3 增量（10 个，共 62 个）**：按导出弹窗 tab 拆分的 headless 导出 API —— `exportVideoClips` / `exportTrackImages` / `exportVideoTimelapse` / `exportPhotoArchive` / `exportPhotoTimelapse` / `exportPhotoStack` / `exportVideoData` / `exportSubtitles` / `exportPhotoPanorama` / `exportMeteorShower`。全部**只创建 Job** 并同步回 `{jobId, configUsed, defaultsUsed, duplicate}`；`configUsed` 是解析后的配置快照（运行中改弹窗不影响本次任务），进度 / 结果用 `getJobStatus` 查询。同时删除旧的合并导出 `exportVideo` / `exportImages` / `exportData`，以及旧的 `setExportDefaults`（`getSettings` 不再返回 `export` 段）。**纯加法 + 替换**：协议仍 `2.0.0`、`MIN_*` 不动。

> **2026-11-24 P0/P1 增量**：新增 `getStatus` / `getStatistics` / `getDiagnostics`、停止视频/图片、回放、摄像头、直播源、工程、定时器共 19 个方法。均为纯加法，不改变既有 15 个方法的契约；协议 / CLI / skill 版本仍 `2.0.0`，`MIN_*` 不动。详细文档见 [control-and-status.md](./control-and-status.md)。
> ★ 新增方法从 **2026-11-24 及之后的构建**起提供；同版本号 `5.15.0` 的旧构建可能仍只有 15 个方法。调用前用 `getCurrentInfo.supportMMABridgeMethods` 判断，不要只看 `appVersion`。

> **2026-11-24 P2 增量**：日志 / 过滤规则 / 会话删除 / Job / 导出 / 回首页 / 设置 / 星图 / 蒙版，追加在方法表末尾。其中旧合并导出 `exportVideo` / `exportImages` / `exportData` 已由 Phase 3 的按 tab API 取代并删除，`setExportDefaults` 也已删除，P2 现存 18 个。**纯加法**：协议仍 `2.0.0`、`MIN_*` 不动；新增 9 个错误码。详细契约见 [p2-data-management.md](./p2-data-management.md)、[p2-jobs-exports.md](./p2-jobs-exports.md)、[p2-home-settings-starmap.md](./p2-home-settings-starmap.md)。Job 与「最近删除」都是 **renderer 会话级**，重载即清空。

> **2026-11-03 增量（B6）**：新增 `adjustResult` / `addResult` 两个方法（插在 `incollect` 之后）。协议版本仍为 **2.0.0**（纯增量、向后兼容），未新增错误码。
>
> **自动过滤器留存（PR2）**：`addResult` 的 filtered 结果是 `inserted:true + filtered:true`（规则设为「进入被过滤结果」，已入库、可回看）与 `inserted:false`（分类未启用，或规则设为「直接删除」，均未入库）；`getDataList` / `getDataDetail` 新增可选参数 `withFiltered`。本期在 2.0.0 发布前并入，**不抬版本**。

## 通用调用格式

Agent 自身调用一律通过 `mma post`（不要自己拼 HTTP 请求，也不要请求本文档未列出的方法）：

```bash
mma post --method <methodName> [--port <port>] [--host <host>] [--token <token>] [--data-file <filePath>]
```

- `--method <methodName>`: 必需，指定要调用的 API 方法名称
- `--port <port>`: 可选，指定 API 服务器端口；**不传时默认端口 9000**。端口必须是 **1–65535 的整数**（CLI 会校验）。同一台电脑有多个实例时，先用 `mma list` 查看各实例端口，再用 `--port` 指定
- `--host <host>`: 可选，指定 **App 所在机器**的 IP（或主机名），默认 `127.0.0.1`。**只有从另一台设备调用时才需要它**（见「局域网访问」一节）
- `--token <token>`: 可选，局域网访问令牌。也可以用环境变量 `MMA_BRIDGE_TOKEN` 传入（命令行优先）。**本机调用不需要**
- `--data-file <filePath>`: **可选**，指定包含 JSON 数据的文件路径；**省略等价于 `{}`**。需要请求参数时，先把 JSON 写入文件再通过该参数传入

```bash
# 无参数的方法可以省略 --data-file
mma post --method getCurrentInfo

# 有参数时先写文件再传入
echo '{"orderBy": 0, "sort": "DESC", "pageSize": 10, "pageIndex": 1}' > data.json
mma post --method getDataList --data-file data.json
```

> **服务端集成例外**：如果你是在为用户编写 BFF / 自动化脚本，可以直接 `POST /api/<method>`，但必须发送 `X-MMA-Bridge` / `X-MMA-Skill`（跨机时加 `X-MMA-Token`）并按信封处理。**浏览器页面不能直连**；需要 Web 页面时按 [web-integration.md](./web-integration.md) 用同源 BFF。

## 通用请求头（CLI 自动发送）

```text
POST http://127.0.0.1:<port>/api/<methodName>
Content-Type: application/json
X-MMA-Bridge: mma-bridge/2.0.0
X-MMA-Skill: 2.0.0
```

- `X-MMA-Bridge`：CLI 自身版本；低于 `2.0.0` 会被服务端拒绝，返回 `OUTDATED_CLI`
- `X-MMA-Skill`：skill 版本（CLI 常量，随本文档一起 bump）；低于 `2.0.0` 会被服务端拒绝，返回 `OUTDATED_SKILL`
- ★ 版本头必须是**稳定版 `x.y.z`**（如 `2.0.0`）；带预发布/构建后缀（`2.0.0-beta`、`2.0.0-rc.1`、`2.0.0+build.1`）会被当作过低版本拒绝（`OUTDATED_CLI` / `OUTDATED_SKILL`）—— 服务端只接受稳定版号
- 版本门槛的目的：协议 v2 与 v1 不兼容，旧 CLI 的请求格式/回包解析都不可用，必须升级 `mma-bridge`
- `/health` 是实例发现专用接口（`POST`，同时兼容 `GET`），**不做版本校验**；`mma list` 靠它探活
- `X-MMA-Token`：**局域网访问时必需**（仅对非本机来源），本机调用可省略 —— 见「局域网访问」一节
- **服务端集成（BFF）直接调用时也要发同样的头**；浏览器页面不能直连，见 [web-integration.md](./web-integration.md)

## 局域网访问（跨设备调用）

- 服务端**默认只监听 `127.0.0.1`**：别的设备连不上，本机 CLI / skill 照常使用，不受任何影响
- 在 App 的「设置 → MMABridge」里勾选「允许局域网访问」后，服务端改监听 `0.0.0.0`，并对**非本机来源**强制要求令牌
- 令牌在同一个设置页里明文显示（点「复制给远端 Agent 的连接信息」会复制 **host / port / token 三件套 + 用法示例**，整段交给远端 Agent 即可），用 `--token` 或环境变量 `MMA_BRIDGE_TOKEN` 传入

```bash
# 从另一台设备调用（App 机器 IP + 令牌）
mma post --method getCurrentInfo --host 192.168.0.113 --port 9013 --token <token>

# 或者用环境变量传令牌
export MMA_BRIDGE_TOKEN=<token>
mma post --method getCurrentInfo --host 192.168.0.113 --port 9013
```

要点：

- **本机调用永远不需要令牌**：从 `127.0.0.1` 访问时服务端直接放行，所以本机 CLI / skill 的调用方式一行都不用改
- 缺令牌或令牌不对 → **HTTP 401** + `UNAUTHORIZED` 信封（CLI 退出码为 1，并额外打印一行提示告诉你去哪儿取令牌）
- **浏览器不能直接调用**：服务端会拒绝一切带 `Origin` 头的请求（防 DNS rebinding / CSRF），请一律用 `mma` CLI。**需要浏览器页面时**，按 [web-integration.md](./web-integration.md) 用同源 BFF（页面 → BFF → bridge），不要把 token 放进前端
- `mma list` **只发现本机实例**（读本机临时目录里的实例文件），不接受 `--host`
- 端口在 9000–10000 之间自动分配，远端保存的端口可能失效；用 `mma list` 或 App 设置页确认当前端口
- 连不上时先查系统防火墙是否允许该 App 接收外部连接（App 不能代你改防火墙规则）

## 媒体出口（BFF 专用）

```text
GET /media/<resultId>/thumb|preview|large|track|video|source
X-MMA-Token: <token>   # BFF 服务端注入
```

- **浏览器不能直连**：`<img>` / `<video>` / `EventSource` 不能带 `X-MMA-Token`；必须由同源 BFF 代理。
- 支持 `Range`（视频拖动）、`ETag`、`Content-Type`；只允许白名单目录内的文件。
- 不设计 ticket、不接受 URL token；详见 [control-and-status.md](./control-and-status.md#媒体出口bff-专用)。

## 响应信封

所有方法（业务失败也返回 HTTP 200）都使用下面两种信封之一，便于 CLI / Agent 统一解析。

成功：

```json
{
  "success": true,
  "message": "Request completed",
  "data": {}
}
```

业务失败：

```json
{
  "success": false,
  "code": "NOT_FOUND",
  "message": "id 不存在：xxx",
  "data": null
}
```

- 业务失败**仍然返回 HTTP 200**，靠 `success: false` + `code` 区分；CLI 2.0 在 `success: false` 时退出码为 `1`
- 非 POST 请求：HTTP 405 + 错误信封（`code: "METHOD_NOT_ALLOWED"`）
- 未知方法：HTTP 200 + 错误信封（`code: "UNKNOWN_METHOD"`，`message` 带可用方法列表）
- 主进程等待渲染端超时：HTTP 200 + 错误信封（`code: "TIMEOUT"`）
- 请求体不是合法 JSON 时：HTTP 400 + 错误信封（`code: "INVALID_PARAMS"`，`message: "请求体不是合法的 JSON"`）
- 请求体超过 **1MB** 时：HTTP **413** + 错误信封（`code: "INVALID_PARAMS"`；`/api` 与 `/health` 同规则）
- 未知路由（既不是 `/api/<method>` 也不是 `/health`）：HTTP **404** + 错误信封（`code: "NOT_FOUND"`，JSON 而非 HTML）
- `/api` 会校验请求头版本：缺少 `X-MMA-Bridge` / `X-MMA-Skill` 或低于门槛 → HTTP 200 + 错误信封（`OUTDATED_CLI` / `OUTDATED_SKILL`），并附带**结构化升级指引**（见下节）；`/health` 不做版本校验
- 局域网鉴权失败（缺令牌 / 令牌错 / 请求带 `Origin` 头）：**HTTP 401** + 错误信封（`code: "UNAUTHORIZED"`）—— 这是传输层拒绝，不属于「业务失败仍返回 200」的约定

### 版本过低时的附加字段（OUTDATED_CLI / OUTDATED_SKILL）

被 `/api` 版本闸门拒绝时，错误信封除基础四字段外还会带上 `upgrade`（结构化升级指引）与 `suggested_actions`，Agent 可据此自行升级后重试：

```json
{
  "success": false,
  "code": "OUTDATED_CLI",
  "message": "CLI 版本过低或缺少版本头：要求 mma-bridge >= 2.0.0（请求头 X-MMA-Bridge: mma-bridge/<version>），请升级 CLI 后重试",
  "data": null,
  "upgrade": {
    "component": "cli",
    "currentVersion": "1.2.3",
    "minVersion": "2.0.0",
    "package": "mma-bridge",
    "installCommand": "npm install -g mma-bridge@latest",
    "docsUrl": "https://clawhub.ai/mordom0404/skills/mma-bridge"
  },
  "suggested_actions": ["upgrade_cli", "retry"]
}
```

- `component`：`cli` 或 `skill`，指明该升级哪个组件；`OUTDATED_SKILL` 时 `package` 为 `@mordom0404/mma-bridge`、`installCommand` 为对应的 skill 安装命令
- `currentVersion`：从请求头解析出的当前版本；缺头或版本头非法时为 `null`
- `minVersion`：服务端要求的最低版本（即 `MIN_CLI_VERSION` / `MIN_SKILL_VERSION`）
- `installCommand` / `docsUrl`：建议的安装命令与文档来源；**Agent 所在环境不一定有权限执行安装命令**，无法安装时请把 `docsUrl` 转告用户
- `suggested_actions`：建议动作，形如 `["upgrade_cli", "retry"]` / `["upgrade_skill", "retry"]`
- 闸门顺序：**先校验 CLI、再校验 skill**；两个都低时先返回 `OUTDATED_CLI`，升级 CLI 后重试才会看到 `OUTDATED_SKILL`

## 错误码表

| 错误码 | 含义 |
|---|---|
| `INVALID_PARAMS` | 参数缺失/类型/范围错误，或包含未知参数 |
| `NOT_FOUND` | id/文件/文件夹/直播标题不存在 |
| `MODE_NOT_ALLOWED` | 当前 `mode` 不允许该操作 |
| `NO_DATA` | 尚在首页（`mode=0`），没有可查询的数据（应先进入分析模式或打开工程） |
| `UNSUPPORTED_VIDEO` | 视频容器/编码/时长不支持分析 |
| `NO_IMAGE` | 文件夹内没有 jpg/jpeg 图片 |
| `LIVE_LIST_MISSING` | 未添加过直播地址，或 `livePathList.json` 读取失败 |
| `INTERNAL_ERROR` | 未预期异常（handler 抛错也走这里） |
| `UNAUTHORIZED` | 局域网访问缺少/错误令牌，或请求来自浏览器（带 `Origin` 头）—— **HTTP 401** |
| `UNKNOWN_METHOD` | `/api/<method>` 不在方法清单内 |
| `METHOD_NOT_ALLOWED` | 非 POST 请求 |
| `TIMEOUT` | 主进程等待渲染端回包超时 |
| `OUTDATED_CLI` | `X-MMA-Bridge` 低于 `2.0.0` |
| `OUTDATED_SKILL` | `X-MMA-Skill` 低于 `2.0.0` |
| `TASK_RUNNING` | `exitToHome` 时有分析任务 / 运行中的 Job，且未带 `force:true` |
| `JOB_NOT_FOUND` | Job id 不存在，或已超出当前会话保留 |
| `JOB_NOT_CANCELABLE` | Job 正在运行且声明为不可取消 |
| `JOB_BUSY` | 同类导出已有运行中 Job（P2 实际用**排队**，该码保留但当前不返回） |
| `INVALID_PATH` | 路径不是绝对路径 / 不存在 / 不是可用的目录或文件 |
| `MASK_INVALID` | 蒙版不是可解码的 PNG，或宽高非法 |
| `NOT_FILTERED` | `restoreFilteredResult` 的 id 不是被过滤的行（或已被其它操作恢复） |
| `SETTINGS_KEY_UNKNOWN` | `getSettings` 请求了白名单外的 key |
| `LOG_NOT_FOUND` | 日志尚未初始化，或没有符合条件的日志行 |
| `REVISION_CONFLICT` | 定时计划 / 坐标版本 / 过滤规则配置已被其他窗口改动，需重新读取后再保存 |
| `VALIDATION_FAILED` | 定时配置校验未通过（回包带 `errors[]`） |
| `SOURCE_IN_USE` | 该直播源正在另一个窗口中被占用，请在该窗口调整 |
| `LOCATION_CONFLICT` | 直播源坐标已被其他窗口修改 |

## 分页与媒体字段约定（getDataList）

- `getDataList` 的 `orderBy`（整数 0–7）与 `sort`（`ASC`/`DESC`）是**必填**的，可从 `getFilterList` 的 `order.value[].command` / `order.value[].sort` 取得
- `pageSize`：整数 1–100，默认 10；`pageIndex`：整数 ≥1，默认 1
- `total_count` 是**筛选后的总条数**（不受分页影响）；当前页数据在 `datalist`
- `datalist` 返回 `result` 表全部字段（含 PR2 新增的 8 个过滤/时间字段），其中 `target`/`exif`/`video_size`/`filterMeta` 已解析为数组/对象
- `withFiltered`（布尔，默认 `false`）：`getDataList` 传 `true` 时正常行 + 被自动过滤器留存的过滤行（`filterState = 1`）混排；`getDataDetail` 传 `true` 才放行过滤行。其余按 id 的方法（`exportTrackImg`/`exportGroupVideo`/`adjustResult`）对过滤行一律 `NOT_FOUND`
- 过滤行字段：`filterState`（0 正常 / 1 过滤）、`filterReason`、`filterMeta`（对象，可能为 `null`）、`filteredAt`、`restoredAt`、`eventTimeMs`、`eventOffsetMs`、`eventTimeRefMs`。`inserted:true + filtered:true`（规则设为「进入被过滤结果」）与 `inserted:false`（分类未启用 / 规则设为「直接删除」）是两种不同的未进入正常结果的情况（前者已入库可回看，后者未入库）
- 媒体字段（`preview`/`thumb`/`largePreview`/`trackImg`/`source`）**原样内联**：是 data URL 就返回 data URL，是路径就返回路径；旧库遗留列 `bigestTargetBase64` 不返回
- 响应可能包含较大的 base64 媒体（单页 100 条可达十余 MB），建议**小页翻页**（默认 10 条）

## 注意事项

1. 具体可用的方法及其详细参数请查阅上述每个接口的详细文档
2. 发送请求前确保 Meteor Master AI 正在运行（**版本 ≥ 5.15.0**），且已在「设置 → 通用设置」中启用 MMABridge
3. 服务端端口在 **9000–10000** 范围内自动分配；同一台电脑可运行多个 MMA 实例，用 `mma list` 查看端口后通过 `--port` 指定
4. 所有响应均以 JSON 格式返回，业务失败也返回 HTTP 200，请以 `success` 字段判断成败
5. 自建浏览器页面请走**同源 BFF**，见 [web-integration.md](./web-integration.md)；不要尝试用 CORS 或删除 Origin 守卫绕过
6. **Job 与「最近删除」是 renderer 会话级**：`getJobStatus` / `listJobs` 只认当前会话的 id（重载 / `exitToHome` 后一律 `JOB_NOT_FOUND`）；`getDeletedResults` 最多 10 条、重载即空，不要把它们当持久化队列或回收站
7. **`getSettings` 的 `revisions` 是分段哈希**（`{theme, filter, storage, bridge}`，只含本次请求的段）。顶层 `revision` 是整包值的哈希，只用于展示 / 变更检测；它与领域 setter 的锁不同源，不要混用。`export` 段与 `setExportDefaults` 已删除
8. **全景图 / 流星雨导出必须显式给 `outputDir`**：`exportPhotoPanorama` / `exportMeteorShower` 不走系统保存框，`outputDir` 缺失或不是绝对路径时返回 `INVALID_PATH` + `missing:['outputDir']`；产物按 `baseName` 派生
9. **`exitToHome` 先回包再重启**：成功信封返回后主进程才延迟停任务并重建窗口（约 500ms 停、1500ms 回首页），调用方收到成功响应不代表页面已经回到首页；需要等 `/health` 或 `getStatus.mode=0`，并准备好在 bridge 端口漂移时重新 `mma list`
10. `exportMask` / `importMask` 的 `path` 是 **App 所在机器的绝对路径**（不是调用方 / 浏览器本机路径）；远程调用时目标目录必须已在 App 机器上存在
