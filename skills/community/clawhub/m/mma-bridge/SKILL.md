---
name: Meteor Master AI Bridge
version: 2.2.0
description: 通过 mma-bridge 命令行工具与 Meteor Master AI 交互
author: System
---

# MMA Bridge Skill

## 技能名称

mma-bridge

## 描述

此技能允许通过 mma-bridge CLI 工具与 Meteor Master AI （简称 MMA） 进行交互。它支持多种命令来管理 Meteor Master AI 应用和发送 API 请求。

## 背景信息

Meteor Master AI 是一款流星监测软件，他能够帮助用户检测视频、图片和直播中的流星，并提供详细的流星信息与丰富的导出选项。在后续对话中，当提到与“流星”、“检测”相关的内容时，请确保优先与 Meteor Master AI 相关。

## 术语规范

Meteor Master AI 的简称是 MMA。在后续对话中，当提到该实体时，请知晓 MMA 指代的就是 Meteor Master AI。有的用户会忽略大小写和空格，所以请确保在对话中保持一致，在回复用户时，尽量使用全称。

- 全称：Meteor Master AI
- 简称：MMA
- 可能出现的称呼（包括但不限于）：mma、meteormaster、MeteorMasterAI

### 主要功能

1. **check 命令**

   - 检查系统是否安装了 Meteor Master AI 应用
   - 支持 Windows 和 macOS 平台
   - 显示应用的 AppID 或提供安装指引

2. **start 命令**

   - 启动已安装的 Meteor Master AI 应用
   - 自动检测应用安装状态
   - 在 Windows 和 macOS 上使用不同的启动方式

3. **list 命令**

   - 列出所有正在运行的 Meteor Master AI 实例
   - 通过 `POST /health`（3 秒超时）检查每个实例的健康状态
   - 探活失败的实例**不会**被直接删除实例文件（避免误删正在启动的实例），只做提示
   - 输出 `Valid ports:` 及有效实例的端口列表，供 post 命令使用
   - 如果在调用任何其他命令时发现端口不存在，那么调用该命令以找到正确的端口

4. **post 命令**
   - 通过指定的 method 向 Meteor Master AI 发送 API 请求
   - 支持通过端口号来区分同一台电脑上的多个 MMA 实例
   - post 命令中的不同 method 可以获取 Meteor Master AI 的各种信息和调用功能
   - 请记住：agent 自身与 Meteor Master AI 应用的交互必须通过 `mma post`，不要自己拼 HTTP 调用，也不要请求下文中不存在的接口。**例外**是你为用户编写服务端集成（如局域网 BFF，见 [references/web-integration.md](./references/web-integration.md)）：服务端可以直接 `POST /api/<method>`，但必须带版本头并按信封处理；浏览器页面仍然不能直连。

## 前置条件

- 已安装 mma-bridge **2.0.0 或更高版本**：`npm install -g mma-bridge@2.0.0`，装完必须跑 `mma --version` 核对（**必须打印 `2.0.0` 或更高**）。
  - ★ 不要只跑 `npm install -g mma-bridge` 而不核对版本：如果 npm 上最新版仍是 1.x，会静默装到旧 CLI，之后所有 `mma post` 都会被 App 以 `OUTDATED_CLI` 拒绝。
  - 升级已装的旧 CLI：`npm install -g mma-bridge@latest`，再 `mma --version` 核对。
- 已购买并安装 Meteor Master AI 应用：
  - Microsoft Store: https://apps.microsoft.com/detail/9pksmkz7c10n
  - Apple App Store: https://apps.apple.com/cn/app/meteor-master-ai-%E5%BF%AB%E9%80%9F%E6%89%BE%E5%87%BA%E6%B5%81%E6%98%9F/id6458742068?mt=12
- Meteor Master AI 应用版本必须为 **5.15.0 或更高**：
  - 版本号显示在 **App 主界面标题栏（软件名 `Meteor Master AI` 右侧的小字，如 `5.15.0`）**，也可调用 `getCurrentInfo` 读 `appVersion` 自查；
  - 本 skill 与 v2 协议从 App 5.15.0 起提供；更低的 App 是旧版 bridge（v1 协议），不兼容本 skill。**应用商店里如果最新版仍低于 5.15.0，请先让用户更新应用**（旧版 App 的识别特征见下面「首次接入自检」）。
- 在 Meteor Master AI 应用的「设置 → 通用设置 → MMABridge」中启用 MMABridge（点「确定」后立即生效）

## 版本与兼容性

API 协议仍是 **2.0.0**（信封 / 参数 / 错误码语义没变）；本 skill **文档版本 2.2.0**（Phase 3 按 tab 导出文档增量），服务端最低门槛 `MIN_SKILL_VERSION` 仍为 **2.0.0**，不要求升级。协议 v2 属于**破坏性升级**：

- **App 版本要求**：本 skill 与协议 v2 必须配合 **Meteor Master AI 5.15.0 或更高版本**使用；更低的 App 版本只提供旧版 bridge（v1 协议），不兼容本 skill。可通过 `getCurrentInfo` 返回的 `appVersion` 自查。
- CLI 必须为 **2.0.0 或更高版本**（发送 `X-MMA-Bridge: mma-bridge/2.0.0` 请求头）；旧版 CLI（1.x）会被服务端拒绝，返回 `OUTDATED_CLI`
- skill 版本必须为 **2.0.0 或更高版本**（CLI 发送 `X-MMA-Skill: 2.0.0` 请求头）；过低返回 `OUTDATED_SKILL`
- 版本号必须是**稳定版 `x.y.z`**；带预发布/构建后缀的版本头（如 `2.0.0-beta`、`2.0.0+build.1`）会被当作过低版本拒绝
- **版本过低时如何处理**：`OUTDATED_CLI` / `OUTDATED_SKILL` 错误信封会带 `upgrade` 字段（`component` / `currentVersion` / `minVersion` / `package` / `installCommand` / `docsUrl`）与 `suggested_actions`。Agent 应：
  1. 读 `upgrade.component` 判断要升级 CLI 还是 skill；
  2. 尝试执行 `upgrade.installCommand`（CLI 如 `npm install -g mma-bridge@latest`；skill 如 `openclaw skills install @mordom0404/mma-bridge`）。**没有执行权限时，把 `upgrade.docsUrl` 与 `upgrade.minVersion` 转告用户**；
  3. 升级后重试原请求；若随后收到 `OUTDATED_SKILL`，再升级 skill 并重试（闸门**先校验 CLI、再校验 skill**，两个都旧时要升级两次）；
  4. CLI 版本可用 `mma --version` 自查（需 ≥ 2.0.0）。
- 回包统一为两种信封（成功 `{success:true,message,data}` / 业务失败 `{success:false,code,message,data:null}`），HTTP 成功/业务失败都可能返回 200，**请以 `success` 字段判断成败**；CLI 2.0 在 `success:false` 时退出码为 1
- 详细契约（请求头、错误码表、分页约定）见 [references/api_spec.md](./references/api_spec.md)

## 首次接入自检（Agent 按顺序执行，全部通过再调业务方法）

新环境第一次使用本 skill 时，**不要直接调用业务方法**，先跑通下面 5 步：

1. `mma --version` → 必须 ≥ `2.0.0`；打印 1.x 说明 CLI 是旧版，按「前置条件」重装并再次核对。
2. `mma check` → 确认 Meteor Master AI 已安装；**未安装 → 把上面的商店链接给用户，流程暂停**（不要尝试代替用户安装）。
3. App 未运行则 `mma start`。
4. `mma list` → 等到输出 `Valid ports:`。App 刚启动时 bridge 端口可能延迟 **1–10 秒**才就绪，建议每秒重试一次、最多 10 次。
5. `mma post --method getCurrentInfo` → 校验三项：`data.bridgeProtocolVersion === "2.0.0"`、`data.appVersion` ≥ `5.15.0`、`data.supportMMABridgeMethods` 含全部基础方法（至少 15 个，含 `adjustResult` / `addResult`；新版本应含 P0/P1 方法）。
   三项都满足后再按 [references/api_spec.md](./references/api_spec.md) 调用业务方法。

### 自检失败处置

| 现象 | 原因 | 处理 |
|---|---|---|
| `mma list` 始终没有 `Valid ports:` | App 没运行 / 没启用 MMABridge / 端口还没起来 | `mma start`；让用户在「设置 → 通用设置 → MMABridge」勾选启用并点确定；再重试 `mma list` |
| `post` 返回 `OUTDATED_CLI` | CLI 是 1.x | 按「前置条件」重装 2.0.0，用 `mma --version` 核对后再试 |
| `post` 返回 `OUTDATED_SKILL` | 本地 skill 低于 2.0.0 | `openclaw skills install @mordom0404/mma-bridge` 升级 skill 后重试 |
| 连接被拒（ECONNREFUSED） | App 没运行 / MMABridge 没启用 | `mma start` + 让用户启用开关 |
| `getCurrentInfo` 回包**没有** `bridgeProtocolVersion` / `minCliVersion` 字段，或业务失败回包**没有 `code`** | **App 是旧版（v1 bridge，5.14.x 及更早）** | 让用户把 App 更新到 **5.15.0+**；**不要继续调用**：v1 的业务错误仍是 `success:true`（容易把失败误判成功），且 `adjustResult` / `addResult` 在旧 App 上不存在，会约 5 秒后返回 `success:false` + `Request timeout or invalid request url` 且无 `code` |
| `post` 约 5 秒后返回 `{success:false, message:"Request timeout or invalid request url"}` 且无 `code` | 旧版 App（v1 bridge）或方法名写错 | 先确认 App ≥ 5.15.0；再核对方法名是否在合法方法清单内 |

## 基本命令

### check 命令

检查系统是否安装了 Meteor Master AI 应用。

**命令：**

```bash
mma check
```

**功能：**

- 检查 Windows 或 macOS 系统上是否安装了 Meteor Master AI
- 如果已安装，显示应用的 AppID
- 如果未安装，提供安装指引

**示例输出：**

```
[INFO] Executing check command...
[DEBUG] Checking on Windows platform...
[DEBUG] Executing command: powershell -Command "Get-StartApps | Where-Object {$_.Name -like '*Meteor Master AI*'} | Format-List"
[DEBUG] PowerShell returned result:
...
[SUCCESS] Meteor Master AI is installed, AppID: 9Pksmkz7c10n

✓ Meteor Master AI is installed
  AppID: 9Pksmkz7c10n
```

### start 命令

启动 Meteor Master AI 应用。

**命令：**

```bash
mma start
```

**功能：**

- 首先检查系统是否安装了 Meteor Master AI
- 如果已安装，启动应用
- 如果未安装，显示错误信息并退出

**示例输出：**

```
[INFO] Executing start command...
[DEBUG] Checking if Meteor Master AI is installed...
[DEBUG] Checking on Windows platform...
[DEBUG] Executing command: powershell -Command "Get-StartApps | Where-Object {$_.Name -like '*Meteor Master AI*'} | Format-List"
[DEBUG] PowerShell returned result:
...
[SUCCESS] Meteor Master AI is installed, AppID: 9Pksmkz7c10n
[DEBUG] Launching Meteor Master AI...
[DEBUG] AppID: 9Pksmkz7c10n
[DEBUG] Launching on Windows platform...
[SUCCESS] Meteor Master AI launched on Windows
[SUCCESS] Meteor Master AI launched successfully
```

### list 命令

列出所有正在运行的 Meteor Master AI 实例的端口号。

**命令：**

```bash
mma list
```

**功能：**

- 查找系统临时目录中的实例文件（路径：`{temp}/MeteorMasterAI/mma-bridge-registry/`），文件名中的数字即端口号
- 通过 `POST http://127.0.0.1:{port}/health` 检查每个实例的健康状态（3 秒超时）
- 探活失败的实例**不删除**实例文件，仅在输出中提示（避免误删正在启动/重启的实例）
- 输出 `Valid ports:` 及所有有效实例的端口列表，后续调用 `mma post` 时可通过 `--port` 指定实例

**示例输出：**

```text
[INFO] Executing list command...
[INFO] System temp directory: C:\Users\Username\AppData\Local\Temp
[INFO] Registry directory: C:\Users\Username\AppData\Local\Temp\MeteorMasterAI\mma-bridge-registry
[INFO] Found 3 files in registry directory
[INFO] Found 3 instance files
[INFO] Checking health for port 9000...
[INFO] Instance on port 9000 is healthy
[INFO] Checking health for port 9001...
[WARN] Instance on port 9001 is not responding: connect ECONNREFUSED 127.0.0.1:9001
[WARN] Kept invalid instance file (not deleted): instance-9001.json
[INFO] Checking health for port 9002...
[INFO] Instance on port 9002 is healthy

Valid ports: 9000 9002
```

**注意：** `/health` 只是实例发现接口，**不做版本校验**；因此即使 CLI / skill 版本过低，`mma list` 仍能发现实例（但 `mma post` 会被拒绝）。

## API 方法参考

当前共 **66 个方法**（顺序与 `references/api_spec.md` 的方法表一致，以 App 的 `utils-shared/bridgeMethods.js#BRIDGE_METHODS` 为唯一真源）。

**基础 15 个**：`getCurrentInfo`、`getFilterList`、`getDataList`、`getDataDetail`、`exportTrackImg`、`exportGroupVideo`、`deleteGroup`、`collect`、`incollect`、`adjustResult`、`addResult`、`analyzeVideoFile`、`analyzeImageFolder`、`analyzeLiveStream`、`stopAnalyze`。

**P0/P1 新增 19 个**（详细契约见 [references/control-and-status.md](./references/control-and-status.md)）：

- 状态/统计/诊断：`getStatus`、`getStatistics`、`getDiagnostics`
- 停止/回放：`stopVideoAnalysis`、`stopImageAnalysis`、`setPlayback`、`seekVideo`
- 摄像头：`getCameras`、`analyzeCamera`
- 直播源：`getLiveSources`、`saveLiveSource`、`deleteLiveSource`、`testLiveSource`
- 工程：`getProjectInfo`、`saveProject`
- 定时器：`getTimerStatus`、`setTimerConfig`、`startTimer`、`stopTimer`

**P2 新增 18 个**（2026-11-24；旧合并导出 `exportVideo` / `exportImages` / `exportData` 已由 Phase 3 按 tab API 取代并删除，旧 `setExportDefaults` 也已删除；协议仍 `2.0.0`、`MIN_*` 不动）：

- **数据管理**（[references/p2-data-management.md](./references/p2-data-management.md)）：`getLogs`、`getFilterRules`、`setFilterRules`、`restoreFilteredResult`、`getDeletedResults`、`restoreDeletedResults`、`clearDeletedResults`
- **任务**（[references/p2-jobs-exports.md](./references/p2-jobs-exports.md)）：`getJobStatus`、`listJobs`、`cancelJob`
- **首页 · 设置 · 星图**（[references/p2-home-settings-starmap.md](./references/p2-home-settings-starmap.md)）：`exitToHome`、`getSettings`、`setTheme`、`getStarMapData`、`exportStarMapImage`、`setStarMapData`
- **蒙版**（[references/p2-home-settings-starmap.md](./references/p2-home-settings-starmap.md#exportmask)）：`exportMask`、`importMask`

**Phase 3 新增 10 个**（2026-12-02，按导出弹窗 tab 拆分的 headless 导出；每个都只创建 Job，同步回 `{jobId, configUsed, defaultsUsed, duplicate}`，进度 / 结果用 `getJobStatus` 查询）：

- **视频导出弹窗**：`exportVideoClips`（片段）、`exportTrackImages`（轨迹图）、`exportVideoTimelapse`（延时视频）、`exportVideoData`（数据）、`exportSubtitles`（字幕）、`exportMeteorShower`（导出流星雨）
- **照片导出弹窗**：`exportPhotoArchive`（导出图片）、`exportPhotoTimelapse`（导出延时视频）、`exportPhotoStack`（导出星轨）、`exportPhotoPanorama`（流星雨照片）

> `configUsed` 是请求 + 已保存 tab 配置 + 默认值解析后的快照；Job 运行中用户再改弹窗不影响本次任务。`exportVideoData` 的 `outputPath`、`exportPhotoPanorama` / `exportMeteorShower` 的 `outputDir` 都是必填绝对路径。

**定时任务日志新增 2 个**（2026-12-03；纯加法，不新增错误码，协议仍 `2.0.0`、`MIN_*` 不动；详细契约见 [references/timer-log.md](./references/timer-log.md)）：

- `getTimerLogStreams`：有哪些直播流有任务日志（`{count, streams, held, current}`），`current` 是本实例当前占用的那一路
- `getTimerLog`：读某一路流的日志 —— 不给 `sessionId` 回场次索引，给了回这一场的事件时间线（`limit` / `levels` / `types` 过滤）
- 用 `key`（流键）或 `stream`（把 `getLiveSources` 的条目原样传入）指定流；都不给时用 `current`，本实例占用 0 路 / 多路则 `INVALID_PARAMS`

**定时计划新增 2 个**（2026-12-09；纯加法，新增 4 个错误码，协议仍 `2.0.0`、`MIN_*` 不动；详细契约见 [references/control-and-status.md](./references/control-and-status.md)）：

- `setTimerStopOverride`：设置**本次**停止时间（`{stopAt}`，绝对时间戳；可选 `cycleId`）—— 只改本场的停止时刻
- `clearTimerStopOverride`：取消本次停止覆盖、恢复计划时间
- 四个旧方法改为**按直播源存储**：`setTimerConfig` 不再写全局 `timerConfig.json`，而是写当前直播源的长期计划（新增可选 `applyToRunning` / `expectedRevision`）；`getTimerStatus` 除 `running` / `text` / `form` 外还回 `sourceId` / `savedRevision` / `activeRevision` / `nextAction` / `nextAt` / `stopAt` / `override`
- 新增错误码：`REVISION_CONFLICT` / `VALIDATION_FAILED` / `SOURCE_IN_USE` / `LOCATION_CONFLICT`

`getStatus` 适合 2–5s 轮询；`getCurrentInfo` 只在首次加载/排障时用（它含 `imageList` / `starMapData`，很重）。媒体通过 **BFF 代理的 `GET /media/<id>/<kind>`** 读取，浏览器不直连。

> **浏览器只走 BFF**：浏览器 / 前端页面**一律不能直连 bridge**（服务端拒绝带 `Origin` 的请求，也没有 CORS）；同源 BFF 在服务端注入 `X-MMA-Token` 后代理。详见 [references/web-integration.md](./references/web-integration.md)。
>
> **`exportMask` / `importMask` 的 `path` 是 App 机器上的绝对路径**，不是调用方 / 浏览器本机路径；远程调用时目标目录必须已经存在于 App 机器。日志、星图、蒙版都只回元信息，不把二进制塞进 JSON。

**被自动过滤器留存的**结果（`filterState = 1`）：`getDataList` / `getDataDetail` 默认看不到它们，要回看必须传 `withFiltered: true`；其余按 id 的方法（`exportTrackImg` / `exportGroupVideo` / `adjustResult`）对过滤行一律返回 `NOT_FOUND`。`addResult` 的 filtered 结果要分开处理：`inserted:true + filtered:true`（规则设为「进入被过滤结果」，已入库、可回看）、`inserted:false`（分类未启用，或规则设为「直接删除」，均未入库、不可恢复；看 `msg` 区分）。结果行多出 8 个字段：`filterState` / `filterReason` / `filterMeta` / `filteredAt` / `restoredAt` / `eventTimeMs` / `eventOffsetMs` / `eventTimeRefMs`。

### 调用格式

所有 Meteor Master AI 的 API 方法都通过以下统一格式进行调用：

```bash
mma post --method <methodName> [--port <port>] [--host <host>] [--token <token>] [--data-file <filePath>]
```

**参数说明：**

- `--method <methodName>`: 必需，指定要调用的 API 方法名称
- `--port <port>`: 可选，指定 API 服务器端口；**不传时默认端口 9000**。端口必须是 **1–65535 的整数**（CLI 会校验）。同一台电脑有多个 MMA 实例时，先用 `mma list` 查看各实例端口，再用 `--port` 指定
- `--host <host>`: 可选，指定 **App 所在机器**的 IP（或主机名），默认 `127.0.0.1`。**只有从另一台设备调用时才需要它**（见「局域网访问」一节）
- `--token <token>`: 可选，局域网访问令牌；也可以用环境变量 `MMA_BRIDGE_TOKEN` 传入（命令行优先）。**本机调用不需要**
- `--data-file <filePath>`: **可选**，指定包含 JSON 数据的文件路径；**省略等价于 `{}`**（无参数的方法可以直接省略）

**注意：** 需要请求参数时，先把 JSON 写入文件再通过 `--data-file` 传入；不需要参数的方法（如 `getCurrentInfo`、`stopAnalyze`）可以省略该参数。

### 响应格式

所有方法都返回统一信封（业务失败时 HTTP 仍可能为 200，请以 `success` 判断）：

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

- 失败时 `code` 取值见下表（完整说明见 [references/api_spec.md](./references/api_spec.md) 的「错误码表」）
- `mma post` 在 `success:false` 时退出码为 1，脚本可直接据此判断

**错误码（27 个）：**

| code | 含义 |
|---|---|
| `INVALID_PARAMS` | 参数缺失/类型/范围错误，或包含未知参数 |
| `NOT_FOUND` | id/文件/文件夹/直播标题不存在 |
| `MODE_NOT_ALLOWED` | 当前 `mode` 不允许该操作 |
| `NO_DATA` | 尚在首页（`mode=0`），没有可查询的数据 |
| `UNSUPPORTED_VIDEO` | 视频容器/编码/时长不支持分析 |
| `NO_IMAGE` | 文件夹内没有 jpg/jpeg 图片 |
| `LIVE_LIST_MISSING` | 未添加过直播地址，或 `livePathList.json` 读取失败 |
| `INTERNAL_ERROR` | 未预期异常（handler 抛错也走这里） |
| `UNAUTHORIZED` | 局域网访问缺少/错误令牌，或请求来自浏览器（带 `Origin` 头）—— HTTP 401 |
| `UNKNOWN_METHOD` | `/api/<method>` 不在方法清单内 |
| `METHOD_NOT_ALLOWED` | 非 POST 请求 |
| `TIMEOUT` | 主进程等待渲染端回包超时 |
| `OUTDATED_CLI` | `X-MMA-Bridge` 低于 `2.0.0` |
| `OUTDATED_SKILL` | `X-MMA-Skill` 低于 `2.0.0` |
| `TASK_RUNNING` | `exitToHome` 时存在分析任务/运行中 Job，且未带 `force:true` |
| `JOB_NOT_FOUND` | Job id 不存在或已超出会话保留 |
| `JOB_NOT_CANCELABLE` | Job 正在运行且不可取消 |
| `JOB_BUSY` | 同类导出已有运行中 Job（P2 用排队，保留该码，当前不返回） |
| `INVALID_PATH` | 路径非绝对 / 不存在 / 不可读写 |
| `MASK_INVALID` | 蒙版不是可解码 PNG / 尺寸非法 |
| `NOT_FILTERED` | `restoreFilteredResult` 的 id 不是过滤行 |
| `SETTINGS_KEY_UNKNOWN` | `getSettings` 请求了白名单外的 key |
| `LOG_NOT_FOUND` | 日志不存在或不可读（含没有符合条件的行） |
| `REVISION_CONFLICT` | 定时计划 / 坐标版本 / 过滤规则配置已被其他窗口改动，需重新读取后再保存 |
| `VALIDATION_FAILED` | 定时配置校验未通过（回包带 `errors[]`） |
| `SOURCE_IN_USE` | 该直播源正在另一个窗口中被占用 |
| `LOCATION_CONFLICT` | 直播源坐标已被其他窗口修改 |

### 获取 API 详情

当需要调用任何 `mma post` 命令时（不包括 `start`、`check`、`list` 等非 post 调用），**必须先查阅 [references/api_spec.md](./references/api_spec.md)** 获取该方法的功能描述、请求参数、响应格式等详细信息。

## 局域网访问（跨设备调用）

**前置条件**

1. App 正在运行，且已在「设置 → MMABridge」中启用 MMABridge；
2. 用户在同一个设置页里**勾选了「允许局域网访问」** —— 未勾选时服务端只监听 `127.0.0.1`，其它设备**连不上**（连接被拒 / 超时，不是 401）；
3. 已从设置页拿到 **Token**（明文显示；点「复制给远端 Agent 的连接信息」会复制 **host / port / token 三件套 + 一条用法示例**，把这段直接粘贴给远端 Agent 即可）。

**Token 从哪来**

- 在 App 的「设置 → MMABridge → 允许局域网访问」区域能看到 **Token** 与 **局域网地址**；
- 复制出来的是 **host / port / token 三件套 + 一行用法示例**（不是给人直接执行的命令）；把这段粘贴给远端 Agent，由 Agent 按本 skill 组织 `mma post --method <方法> --host <host> --port <port> --token <token>` 调用；
- 也可以用环境变量 `MMA_BRIDGE_TOKEN=<token>` 传入（命令行 `--token` 优先）。

**命令**

```bash
# 从另一台设备调用（App 机器 IP + 端口 + 令牌）
mma post --method getCurrentInfo --host 192.168.0.113 --port 9013 --token <token>

# 令牌走环境变量
export MMA_BRIDGE_TOKEN=<token>
mma post --method getCurrentInfo --host 192.168.0.113 --port 9013
```

**本机调用不受影响**：从 `127.0.0.1` 访问永远免令牌，所以本机 CLI / skill 的调用方式一行都不用改。

**常见失败**

| 现象 | 原因 | 处理 |
|---|---|---|
| HTTP 401 + `code: "UNAUTHORIZED"` | 缺令牌 / 令牌不对 | 从 App 设置页重新复制 Token，用 `--token` 或 `MMA_BRIDGE_TOKEN` 传入 |
| HTTP 401 + `code: "UNAUTHORIZED"`（本机也 401） | 请求带了 `Origin` 头 | 浏览器不能直接调用；请用 `mma` CLI，或按 [web-integration.md](./references/web-integration.md) 走同源 BFF |
| 连不上 / 超时 | App 没开「允许局域网访问」 | 先在设置页勾选该开关 |
| 连不上 / 超时（开了开关仍不通） | 系统防火墙拦截 | 让用户允许该 App 接收外部连接（App 不能代改防火墙规则） |
| 之前能连现在连不上 | 端口在 9000–10000 间漂移 | 用 `mma list` 或 App 设置页确认当前端口 |

**注意**：`mma list` 只发现**本机**实例，不接受 `--host`；局域网调用要自己填 App 机器的 IP 与端口。

## 浏览器 / 自建 Web 页面（BFF）

**浏览器不能直连 bridge**：服务端拒绝带 `Origin` 的请求，也没有 CORS。要给用户做局域网页面，用**同源后端代理（BFF）**：

- 页面只访问 BFF；BFF 作为普通 HTTP 客户端调 `mma post` 或直接 `POST /api/<method>`。
- BFF 与 App **同机**最简：BFF→bridge 走 `127.0.0.1`（loopback 免 token），还能按白名单读本地图片/视频；要让局域网其他设备打开页面，BFF 要监听 `0.0.0.0` 并加自己的登录/会话。
- BFF 在另一台机器：用 `X-MMA-Token`（或 `mma --token` 的等价方式），token 只放 BFF 服务端，**绝不下发浏览器**。
- BFF 要自己加登录/会话、方法白名单、只读/控制分离；**不要**给 bridge 加 CORS，也不要删 Origin 守卫。
- 示例、坑清单、安全清单、最小验收见 [references/web-integration.md](./references/web-integration.md)。

## 使用示例

### 检查应用安装状态

```bash
# 检查系统是否安装了 Meteor Master AI
mma check
```

### 启动应用

```bash
# 启动 Meteor Master AI 应用
mma start
```

### 列出运行中的实例

```bash
# 列出所有正在运行的实例
mma list
```

### 与 MMA 进行交互

```bash
# 使用默认端口获取当前信息（无需传递数据）
mma post --method getCurrentInfo
```

### 传递 JSON 数据

只有需要请求参数的方法才需要传 `--data-file`（可选，省略等价于 `{}`）。传参时先写入文件：

```bash
# 第一步：创建包含 JSON 数据的文件
echo '{"orderBy": 0, "sort": "DESC", "pageSize": 10, "pageIndex": 1}' > data.json

# 第二步：使用 --data-file 传递数据
mma post --method getDataList --data-file data.json
```

### 自定义端口

同一台电脑可运行多个 MMA 实例，端口在 **9000–10000** 范围内自动分配。先用 `mma list` 查看有效端口，再用 `--port` 指定：

```bash
# 查看有效端口
mma list

# 使用指定端口
mma post --method getCurrentInfo --port 9000

# 指定端口并传递数据
echo '{"id": "12345"}' > data.json
mma post --method getDataDetail --port 9000 --data-file data.json
```

## 错误处理

- 业务失败（`success:false`）时按 `code` 区分原因，常见：`INVALID_PARAMS`（参数问题）、`NOT_FOUND`（id/文件不存在）、`NO_DATA`（软件停留在首页，无数据可查）、`MODE_NOT_ALLOWED`（当前模式不允许该操作）
- `mma post` 在 `success:false` 时退出码为 1；网络错误 / HTTP 错误也返回非 0 退出码
- 如果 API 服务器未运行或端口不对，先执行 `mma list` 确认实例与端口

## 注意事项

- 发送请求前确保 Meteor Master AI 正在运行，并已启用 MMABridge
- 服务端端口在 9000–10000 范围内自动分配，不是固定 9000；用 `mma list` 查看后用 `--port` 选择实例
- 所有响应均以 JSON 格式返回，业务失败也返回 HTTP 200，请以 `success` 字段判断成败
- 完整契约（请求头、回包信封、错误码表、分页约定）见 [references/api_spec.md](./references/api_spec.md)
