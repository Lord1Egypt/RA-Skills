# P2 首页 / 设置 / 星图 / 蒙版 API

> 适用于 mma-bridge **2.0.0 / App 5.15.0+**（P2 增量，2026-11-24）。本文件覆盖 `exitToHome`、`getSettings`、`setTheme`、`getStarMapData`、`exportStarMapImage`、`setStarMapData`、`exportMask`、`importMask`；公共请求头、信封、错误码见 [api_spec.md](./api_spec.md)。
> 所有方法都走 `POST /api/<method>`；业务失败仍是 HTTP 200 + `success:false` + `code`。

## 公共约定

- `mode`：0 首页 / 1 视频 / 2 直播 / 3 摄像头 / 4 图片序列 / 5 推流；`workingStatus`：0 无任务、3 分析中、5 运行中（直播/摄像头/推流）。
- 本组方法都是**纯加法**；协议仍 `2.0.0`、`MIN_*` 不动。
- 设置类只做**领域 setter**，没有通用 `setSettings`；`getSettings` 也**绝不返回 token / 密码 / 相机凭据**。
- `exportMask` / `importMask` 的 `path` 是 **App 所在机器的绝对路径**；远程调用时目标目录必须已在 App 机器上存在。

---

## exitToHome

返回首页，并让主进程**关闭并重建 renderer 窗口**（等价于界面「回首页」）。

```json
// 请求
{ "force": false }
// data
{
  "accepted": true,
  "reloading": true,
  "alreadyHome": false,
  "willDiscard": true,
  "previousMode": 1,
  "previousStatus": 4
}
```

- 已在首页（`mode=0`）→ 幂等返回，不触发重启：

  ```json
  { "accepted": false, "alreadyHome": true, "reloading": false, "willDiscard": false, "previousMode": 0, "previousStatus": 0 }
  ```

- `workingStatus=3/5`（分析中 / 运行中）**或存在运行中的 Job** 时：
  - `force=false`（默认）→ `TASK_RUNNING`，**不**执行任何动作；
  - `force=true` → 允许，丢弃当前任务。
- 其它非首页状态 → 允许，`willDiscard:true`（不要求 `force`）。
- `force` 只影响门禁，不影响时序。

错误码：

| code | 场景 |
|---|---|
| `INVALID_PARAMS` | `force` 不是布尔 / 含未知参数 |
| `TASK_RUNNING` | 分析中或运行中 Job 且未带 `force:true` |
| `INTERNAL_ERROR` | 当前实例没有可用的 IPC invoke / 调度失败 |

**执行时序（关键）**：

1. renderer 快照 `previousMode` / `previousStatus`；
2. renderer 先算好 `deleteList`（仅 `mode=2/3/5` 且 `settings.autoDeleteEmptyTemp=true` 时，按 `Header.gotoHome` 的 SQL 逻辑挑出「没有任何结果行占用」的录制缓存；查库失败按空列表处理，不阻塞）；
3. **先返回成功信封**（本文的 `data`）；
4. 主进程在 **500ms** 后执行 `stopEverything`（停分析 / 直播 / 摄像头 / 媒体服务）；
5. 在 **1500ms** 后执行 `goHome({deleteList})`（删临时缓存 → 关窗口 → 重建 renderer，相对调度时刻计算，保证晚于 stop）。

注意事项：

- **收到成功回包 ≠ 已经回到首页**。1500ms 后开始关窗、主进程约再 500ms 重建 renderer（总计约 2s）；期间连接会先断开，客户端应轮询 `/health` 或 `getStatus` 直到 `mode=0`（`/health` 不做版本校验）。
- **bridge 端口可能变化**：服务端随窗口重启时端口可能漂移，调用方要重新读注册表 / `mma list`，不要死守旧端口。
- 分析中被强制回首页会丢弃当前任务与未保存进度；UI 侧应先二次确认再带 `force:true`。
- 该操作**不清空数据库**；Job / 最近删除是会话级，重建 renderer 后自然清空（旧 `jobId` 查不到）。
- 不提供 `confirm` 字段：调用方要退出就显式调用，确认弹窗属于 UI。

---

## getSettings

读取 App 设置的四段投影（只读）。

```json
// 请求
{ "keys": ["theme", "filter", "storage", "bridge"] }
// data
{
  "values": {
    "theme": { "app": {}, "starMap": {} },
    "filter": { "enabled": true, "count": 2 },
    "storage": { "userData": "", "temp": "", "recordTempPath": "", "customResultPath": "" },
    "bridge": { "enableMMABridge": true, "lanAccess": false, "port": 9000 }
  },
  "revisions": { "theme": "…", "filter": "…", "storage": "…", "bridge": "…" },
  "revision": "9f8e7d6c",
  "updatedAt": 1730000000000
}
```

- `keys`：**必填数组**，1–10 个字符串，自动去重；白名单只有 **4 段**：`theme` / `filter` / `storage` / `bridge`。任何白名单外的 key（包括已删除的 `export`）→ `SETTINGS_KEY_UNKNOWN`（message 带可用 key）。
- `values` 只含本次请求的段；`revisions` 同样**只含本次请求的段**。

四段字段：

| 段 | 字段 |
|---|---|
| `theme` | `{ app, starMap }`（`settings.appTheme` / `settings.starMapTheme`，缺省空对象） |
| `filter` | `{ enabled: settings.openFilter !== false, count: 规则条数 }` |
| `storage` | `{ userData, temp, recordTempPath, customResultPath }` |
| `bridge` | `{ enableMMABridge, lanAccess, port }`（**不含 token**；`port` 实时取自 App 主进程，取不到才为 `null`） |

`revision` 语义（**别混用**）：

- `revisions.<段>`：**分段哈希**，只对本次请求的段计算。领域 setter 的乐观锁用对应段的 revision。
- 顶层 `revision`：对本次请求的整个 `values` 再哈希一次，**只用于展示 / 变更检测**；它与领域 setter 的锁不同源，不要拿它当乐观锁。
- `updatedAt`：`userData/config.json` 的 mtime（毫秒），取不到为 `0`。

错误码：

| code | 场景 |
|---|---|
| `SETTINGS_KEY_UNKNOWN` | 请求了白名单外的 key（含已删除的 `export`） |
| `INVALID_PARAMS` | `keys` 缺失/不是数组/元素不是字符串/数量不在 1–10、含未知参数 |

---

## setTheme

应用主题。`target` 决定走哪条管线。

```json
// 请求（starMap）
{ "target": "starMap", "theme": { } }
// 请求（app）
{ "target": "app", "theme": { "accent": "#409EFF", "panel": "#16181d" } }
// data
{ "target": "starMap", "applied": true, "revision": "1a2b3c4d" }
```

**`target=starMap`**：

- `theme` 是星图视觉配置对象（任意键，交给引擎归一化/校验）。
- 要求当前有已初始化的星图引擎（`this.starMap.setTheme` 可用），否则 `MODE_NOT_ALLOWED`；引擎的 async 事务失败（`{ok:false, errors}`）或抛错 → `INVALID_PARAMS`，旧画面保留。
- 成功后同时写 `settings.starMapTheme = theme`；配置写盘失败 → `INTERNAL_ERROR`（画面已应用，提示配置未持久化）。
- `revision` 是对 `theme` 值的哈希。

**`target=app`**：

- `theme` 只允许 **4 个颜色 token**：`accent` / `canvas` / `panel` / `text`；未知 token → `INVALID_PARAMS`。
- 值必须是 `#rrggbb`（6 位十六进制，大小写不限），否则 `INVALID_PARAMS`。
- 应用到 `document.documentElement.style` 的 CSS 变量 `--mma-accent` / `--mma-canvas` / `--mma-panel` / `--mma-text`，并写 `settings.appTheme`。
- 写盘失败 → `INTERNAL_ERROR`（CSS 已应用，message 会说明）。

错误码：

| code | 场景 |
|---|---|
| `INVALID_PARAMS` | `target` 非 `starMap`/`app`、`theme` 不是对象、未知 token、颜色格式错、星图主题校验失败 |
| `MODE_NOT_ALLOWED` | `target=starMap` 但当前没有可用的星图引擎（未进入分析 / 未初始化星图） |
| `INTERNAL_ERROR` | 主题已应用但写配置失败 / 引擎抛错 |

> 已知偏差：`target=app` 只支持这 4 个颜色 token —— App 没有独立的主题配置文件，`--mma-*` CSS 变量是现有唯一主题真源。

---

## getStarMapData

读取星图配置 / 标定 / 蒙版**元信息**（不返回星表、不返回二进制）。

```json
// 请求
{ "sections": ["config", "calibration"] }
// data
{
  "haveStarMap": true,
  "config": { },
  "calibration": {
    "longitude": 100.3,
    "latitude": 29.0,
    "azimuth": 180,
    "elevation": 45,
    "focalLength": 14.5,
    "cameraRotationZ": 0,
    "cameraType": "normal",
    "fisheyeStrength": 0,
    "shootTime": 1730000000000
  },
  "mask": { "path": "…\\<uuid>-mask.png", "width": 1920, "height": 1080 }
}
```

- `sections`：可选数组，元素只能是 `config` / `calibration` / `mask`，默认 `["config", "calibration"]`；去重保序。
- `haveStarMap`：始终返回；`starMapData.longitude` 已定义且非空为 `true`。
- `config`：完整 `starMapData` 的深拷贝（含 calibration 字段与蒙版相关字段，但**不含** `imageList` / 星表）。
- `calibration`：只挑 9 个字段（`longitude` / `latitude` / `azimuth` / `elevation` / `focalLength` / `cameraRotationZ` / `cameraType` / `fisheyeStrength` / `shootTime`），存在才返回。
- `mask`：`{ path, width, height }`；文件不存在 / 不是合法 PNG → `null`。**不返回 PNG 二进制**。

错误码：

| code | 场景 |
|---|---|
| `INVALID_PARAMS` | `sections` 不是数组 / 元素非法 / 含未知参数 |

---

## exportStarMapImage

把当前星图画面导出为 PNG。

```json
// 请求
{ "path": "D:/export/star-map.png", "width": 1920 }
// data
{ "path": "D:/export/star-map.png", "width": 1920, "height": 1080, "size": 123456 }
```

- `path`：**必填绝对路径**；父目录必须已存在，否则 `INVALID_PATH`。文件会被**覆盖**。
- `width`：整数 **320–7680**，默认 **1920**；`height` 按当前渲染画布宽高比等比算（拿不到尺寸时退 16:9）。
- 优先复制正在渲染的星图 canvas（导出前在同一任务里补画一帧，避免 `preserveDrawingBuffer:false` 拿到空白）；没有渲染器时退用星座图叠加层；两者都没有 → `NOT_FOUND`。
- 写文件走「临时文件 + rename」，失败会清理临时文件，不留半成品。

错误码：

| code | 场景 |
|---|---|
| `INVALID_PARAMS` | `path` 缺失/相对路径、`width` 越界、含未知参数 |
| `INVALID_PATH` | 父目录不存在 |
| `MODE_NOT_ALLOWED` | 当前没有可用的星图引擎（未进入分析 / 未初始化星图） |
| `NOT_FOUND` | 既没有渲染器也不能生成星座图叠加层 |
| `INTERNAL_ERROR` | 创建画布 / 生成图像 / 写文件失败 |

注意事项：只读导出，**不修改**工程状态（补画的那一帧不改变相机 / 时间）。

---

## setStarMapData

写入星图配置 / 标定。**B 门禁**：只有已有分析上下文才允许写。

```json
// 请求
{
  "sections": ["config", "calibration"],
  "data": { "longitude": 100.3, "latitude": 29.0 },
  "revision": "optional"
}
// data
{ "updated": ["config", "calibration"], "revision": "1a2b3c4d" }
```

- **门禁**：`mode=0`（首页）→ `MODE_NOT_ALLOWED`；`workingStatus=0`（没有分析任务）→ `MODE_NOT_ALLOWED`。必须在已有分析上下文里调用。
- `sections`：可选，元素只能是 `config` / `calibration`，默认两者；`[]` 表示不写，直接返回当前 `revision`。
- `data`：必填对象。
  - `sections` 含 `config`：按**完整 `starMapData`** 合并（`data` 的所有键都写入，不限制字段）。
  - 只含 `calibration`：只允许 9 个标定字段，**未知字段直接 `INVALID_PARAMS`**（不静默丢弃）。
  - `shootTime`：接受字符串 / 数字（转 `Date`）或原样值；非法时间 → `INVALID_PARAMS`。
- `revision`：可选字符串；与当前整份 `starMapData` 的哈希比对，不一致 → `REVISION_CONFLICT`（与定时计划 / 坐标版本冲突同一个码）。

注意事项：

- 写前深拷贝备份；合并后若 `longitude` 存在且宿主有 `startStarMapEngine`，会按 `shootTime`（缺省当前时间）立即刷新星图；刷新抛错 → 回滚 `starMapData` 并返回 `INTERNAL_ERROR`。
- 不修改蒙版（蒙版走 `importMask`）。
- 成功后 App 现有 watcher 负责刷新界面 / 工程状态；返回的 `revision` 是写入后的新值。

错误码：

| code | 场景 |
|---|---|
| `MODE_NOT_ALLOWED` | `mode=0` 或 `workingStatus=0` |
| `INVALID_PARAMS` | `sections` / `data` 结构错、calibration 未知字段、`shootTime` 非法 |
| `REVISION_CONFLICT` | `revision` 与当前星图数据不一致（已被其他窗口改动，需重新读取后再写入） |
| `INTERNAL_ERROR` | 刷新星图失败（已回滚） |

---

## exportMask

把当前蒙版 PNG 复制到指定路径。

```json
// 请求
{ "path": "D:/export/mask.png" }
// data
{ "path": "D:/export/mask.png", "width": 1920, "height": 1080, "size": 123456 }
```

- `path`：**必填绝对路径**；父目录必须已存在。
- 蒙版文件固定为 `tempPath/<UUID>-mask.png`（与 App `saveMask` / 引擎 `--mask` 同一份）。
- 按字节复制（不重新编码）；`width` / `height` 从 PNG IHDR 读，读不出为 `0`。

错误码：

| code | 场景 |
|---|---|
| `INVALID_PARAMS` | `path` 缺失 / 相对路径 / 含未知参数 |
| `INVALID_PATH` | 父目录不存在 |
| `NOT_FOUND` | 当前没有蒙版，或蒙版文件不存在 / 不可读 |
| `INTERNAL_ERROR` | 写目标文件失败 |

注意事项：只读取并复制，**不改**当前蒙版；响应不包含二进制。

---

## importMask

校验 PNG，并可选替换当前蒙版。

```json
// 请求
{ "path": "D:/import/mask.png", "apply": true }
// data
{ "valid": true, "width": 1920, "height": 1080, "applied": true, "path": "…\\<uuid>-mask.png" }
```

- `path`：**必填绝对路径**（App 机器）。
- `apply`：可选布尔，默认 **`false`**。`false` 只校验并返回元信息，不改工程、不覆盖蒙版文件；`true` 才替换。
- 校验内容：文件可读 + PNG 签名（`89 50 4E 47 0D 0A 1A 0A`）+ `IHDR` 魔数 + 宽高均为 1–100000 的整数。
- `apply:true` 时：把字节写到 `tempPath/<UUID>-mask.png` → `haveMask = true` → `await applyMaskFromFile(path)`。

错误码：

| code | 场景 |
|---|---|
| `INVALID_PARAMS` | `path` 缺失 / 相对路径、`apply` 不是布尔、含未知参数 |
| `INVALID_PATH` | 源文件不存在 / 不可读，或无法创建蒙版临时目录 |
| `NOT_FOUND` | 文件不存在或不可读 |
| `MASK_INVALID` | 不是可解码 PNG / 宽高非法 |
| `INTERNAL_ERROR` | 写入蒙版文件失败 |

注意事项：

- **`applied` 可能为 `false`**：文件已替换、但当前实例没有蒙版画布（或画布跳过应用）时，返回 `applied:false` + `warning`，此时 `path` 指向**新的蒙版临时文件**；调用方应提示「文件已替换，但界面未应用」。
- `apply:false` 是 **dry-run**：适合先确认尺寸再决定是否替换。
- **路径不可用统一归 `INVALID_PATH`**（相对路径、文件不存在、不可读、临时目录建不出来）；`MASK_INVALID` 只表示「读到了内容，但不是可解码 PNG / 宽高非法」。
- 只接受 PNG；JPEG / 损坏文件 / 伪造签名都返回 `MASK_INVALID`。
- 响应不包含二进制；蒙版内容始终只存在于 App 机器磁盘上。
