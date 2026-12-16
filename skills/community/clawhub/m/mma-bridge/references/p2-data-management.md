# P2 数据管理 API（日志 / 过滤规则 / 最近删除）

> 适用于 mma-bridge **2.0.0 / App 5.15.0+**（P2 增量，2026-11-24）。本文件覆盖 7 个数据管理方法；公共请求头、信封、错误码见 [api_spec.md](./api_spec.md)。
> 所有方法都走 `POST /api/<method>`，请求头 `X-MMA-Bridge` / `X-MMA-Skill` 必填；跨机需 `X-MMA-Token`。业务失败仍是 HTTP 200 + `success:false` + `code`；鉴权失败是 HTTP 401。

## 公共约定

- 本组方法都是**纯加法**，不改变既有方法的契约；协议仍 `2.0.0`、`MIN_*` 不动。
- Job 与「最近删除」都是 **renderer 会话级**（内存），renderer 重载 / `exitToHome` 后清空；不写磁盘、不跨进程恢复。
- 所有响应都**不返回二进制**：日志只回文本行，删除列表只回元信息。
- 数据类方法（`restoreFilteredResult` 除外）不要求进入分析模式；`clearDeletedResults` 的缓存清理分支才看 `mode`。

---

## getLogs

读取 App **自己的**运行日志尾部。日志来源固定为主进程日志文件，**不接受任意路径**。

```json
// 请求
{ "tail": 200, "level": "all", "since": 0 }
// data
{
  "lines": [{ "time": "2026-11-24T16:00:00.000Z", "level": "error", "message": "…" }],
  "total": 200,
  "truncated": false,
  "file": "app.log"
}
```

- `tail`：整数 **1–2000**，默认 **200**。
- `level`：`all` / `error` / `warn` / `info`，默认 `all`。
- `since`：可选 epoch 毫秒（≥0），只返回该时刻之后的行。
- `lines[].level` 只有 `error` / `warn` / `info` 三种（主进程接管 `console.error/warn/log`）。
- `total` 是**过滤后、截断前**的行数；`truncated:true` 表示 `total > tail`。
- `file` 恒为 `app.log`。

错误码：

| code | 场景 |
|---|---|
| `INVALID_PARAMS` | `tail` / `level` / `since` 类型或范围错误、含未知参数 |
| `LOG_NOT_FOUND` | 日志尚未初始化，或当前过滤条件下**一行都没有** |
| `INTERNAL_ERROR` | 当前实例没有可用的 IPC invoke / 读取日志抛错 |

注意事项：

- **固定来源**：只读 `userData/logs/app.log`（>5MB 轮转为 `app.log.1`，只留一份旧文件），内存另保留最近 2000 行；读取时合并「文件尾部 + 未落盘的 ring」并按 time+level+message 去重，所以刚打出的日志**不需要等落盘**。
- **脱敏在服务端完成**：绝对路径（盘符 / UNC / `Users|home|var|tmp|opt|private`）、`X-MMA-Token`、`token/password/pwd=`、`rtsp://user:pass@` 等 URL 凭据统一替换成 `<path>` / `<token>` / `<redacted>` / `***@`。调用方拿到的就是脱敏后的文本，不要再假设能从中还原路径或凭据。
- 这是**排障接口**，不要用它做审计或日志采集；高频轮询请用 `getStatus`。

---

## getFilterRules

读取自动过滤器（`settings.editableFilters`）与总开关（`settings.openFilter`）。

```json
// 请求：{}
// data
{
  "rules": [
    {
      "filterName": "丢弃飞机和精灵",
      "filterColor": "warning",
      "filterAction": "quarantine",
      "filterApply": [1, 2],
      "filterConditions": 1,
      "filterDurationMin": 0,
      "filterDurationMax": 99999,
      "filterLengthMin": 1,
      "filterLengthMax": 9999
    }
  ],
  "enabled": true,
  "revision": "1a2b3c4d",
  "updatedAt": 1730000000000
}
```

- `rules`：数组，最多 20 条；无规则时为 `[]`。每条规则固定 **9 个字段**（见上），字段语义与 App「自动过滤器」弹窗一致。
- `enabled`：`settings.openFilter !== false`，即默认 `true`。
- `revision`：对 `{rules, enabled}` 做稳定哈希（djb2，8 位十六进制）；同一值永远同一 revision。
- `updatedAt`：`userData/config.json` 的最后修改时间（毫秒）；取不到为 `0`。

错误码：

| code | 场景 |
|---|---|
| `INVALID_PARAMS` | 含未知参数（只允许 `uuid`） |

注意事项：

- 只读；不会触发任何写盘或过滤行为。
- `revision` 应原样保存，作为 `setFilterRules` 的乐观锁。

---

## setFilterRules

**全量替换**自动过滤器规则与开关。不提供「追加单条规则」的接口。

```json
// 请求
{ "rules": [], "enabled": true, "revision": "1a2b3c4d" }
// data
{ "rules": [], "enabled": true, "revision": "1a2b3c4d", "updatedAt": 1730000000000 }
```

- `rules`：**必填数组**，0–20 条；每条必须**恰好包含**下面 9 个字段，未知字段直接 `INVALID_PARAMS`（不静默丢弃）：
  - `filterName`：字符串，≤40 字符。
  - `filterColor`：`''` / `success` / `warning` / `danger`。
  - `filterAction`：`quarantine`（进入被过滤结果） / `delete`（直接删除）。
  - `filterApply`：整数数组，元素 0–2，不能重复。
  - `filterConditions`：`1` 或 `2`（全部条件 / 任一条件）。
  - `filterDurationMin` / `filterDurationMax`：数字 0–99999，且 `Min ≤ Max`。
  - `filterLengthMin` / `filterLengthMax`：数字 0–9999，且 `Min ≤ Max`。
- `enabled`：可选布尔，默认 `true`；`false` 只**关闭自动过滤**，不删除规则。
- `revision`：可选字符串。传了就与当前 `{rules, enabled}` 的哈希比对，不一致 → `REVISION_CONFLICT` 且**不写入**（与定时计划 / 星图版本冲突同一个码）。

错误码：

| code | 场景 |
|---|---|
| `INVALID_PARAMS` | 规则字段缺失/类型/范围/枚举错误、超 20 条、未知字段、`revision` 类型不是字符串 |
| `REVISION_CONFLICT` | `revision` 与当前 `{rules, enabled}` 不一致（配置已被外部修改，需重新读取后再写入；**不写入**） |
| `INTERNAL_ERROR` | 写入配置失败（`updateSettings` commit 抛错） |

注意事项：

- **写前保留内存备份**：`commit` 失败时用备份回滚，配置不落盘；失败回包是 `INTERNAL_ERROR`（不是 `INVALID_PARAMS`）。
- 冲突语义：`revision` 只做乐观锁，不做「自动合并」；收到冲突应重新 `getFilterRules` 再改。
- 修改后 App 的自动过滤器**立即使用新规则**处理后续结果；已经入库的过滤行不受影响（要恢复请用 `restoreFilteredResult`）。

---

## restoreFilteredResult

把一条**被自动过滤器留存**的结果（`filterState = 1`）恢复为正常结果（`filterState = 0`）。

```json
// 请求
{ "id": "result-id" }
// data
{ "id": "result-id", "filterState": 0, "restoredAt": 1730000000000 }
```

错误码：

| code | 场景 |
|---|---|
| `INVALID_PARAMS` | 缺 `id` / `id` 不是非空字符串 / 含未知参数 |
| `NOT_FOUND` | `result` 表里没有该 id |
| `NOT_FILTERED` | 该行 `filterState !== 1`，或更新时发现已被其它操作恢复（`changes = 0`） |
| `INTERNAL_ERROR` | 查询/更新数据库抛错 |

注意事项：

- 只改 `filterState` 与 `restoredAt`；**保留** `filteredAt` / `filterReason` / `filterMeta` 作为审计记录，不重新分析、不重算 target。
- 恢复后正常列表 / 导出 / 上报重新可见；调用成功会尽力刷新界面列表与过滤计数（刷新失败只记日志，不影响成功回包）。
- `UPDATE … WHERE id=? AND filterState=1` 明确防竞态：与其它恢复/过滤操作并发时，后到的一次会拿到 `NOT_FILTERED`。
- 只接受单条 id；批量恢复由调用方逐条调用。

---

## getDeletedResults

查看**会话级「最近删除」**（App 的 `deleteList`，不是持久化回收站）。

```json
// 请求
{ "limit": 10, "withMedia": false }
// data
{
  "sessionOnly": true,
  "maxItems": 10,
  "count": 2,
  "items": [
    {
      "id": "result-id",
      "deleteTime": 1730000000000,
      "groupIndex": 3,
      "recordFilePath": "D:/record/xxx.mp4",
      "hasVideoFile": true,
      "hasTrackImgFile": false
    }
  ]
}
```

- `limit`：整数 **1–10**，默认 **10**；取**最后 limit 条**（最新在后，与 App 回收站下拉顺序一致）。
- `withMedia`：可选布尔，默认 `false`；当前只做参数兼容，**始终不返回 `videoFile` / `trackImgFile` 的二进制**。
- `items[].id` 取 `deleteList[].groupData.id`；`hasVideoFile` / `hasTrackImgFile` 只表示内存里是否缓存了对应文件内容。
- `sessionOnly:true` / `maxItems:10` 是固定值。

错误码：

| code | 场景 |
|---|---|
| `INVALID_PARAMS` | `limit` / `withMedia` 类型或范围错误、含未知参数 |

注意事项：

- **10 条上限**：超过后按 App 现有行为移出最旧一条；重载 renderer / `exitToHome` 后列表为空，旧 id 全部失效。
- 不返回二进制；需要文件请让用户从 App 界面操作，或走 `/media` 的 `video` / `track` 出口（BFF 专用）。
- 「最近删除」不是回收站：不写数据库、不跨会话，不要把 id 长期保存后再恢复。

---

## restoreDeletedResults

从「最近删除」恢复结果（重放 App `recoverDeletedGroup` 的**无确认**逻辑）。

```json
// 请求
{ "ids": ["result-id-1", "result-id-2"] }
// data
{
  "restored": ["result-id-1"],
  "failed": [{ "id": "result-id-2", "code": "NOT_FOUND", "message": "回收站中不存在该结果：result-id-2" }]
}
```

- `ids`：**必填数组**，1–10 个非空字符串。
- 逐条处理：成功进 `restored`，失败进 `failed`（带 `code` / `message`）；整体仍是 `success:true`。

错误码（整体）：

| code | 场景 |
|---|---|
| `INVALID_PARAMS` | `ids` 缺失/类型错/数量不在 1–10、含未知参数 |

单项失败码（`failed[].code`）：

| code | 场景 |
|---|---|
| `NOT_FOUND` | 该 id 已不在 `deleteList`（被恢复过 / 已被挤出 10 条 / 会话已重载） |
| `INTERNAL_ERROR` | 写回数据库或媒体文件失败 |

注意事项：

- 恢复动作：`splice` 出列表 → `$method.insert(groupData)` → 必要时把缓存的 `videoFile` / `trackImgFile` 写回原路径 → 刷新可见列表。
- 失败的条目会被**放回原位置**（保持下拉顺序），可以修复后重试。
- 恢复不产生新的 `id`；不持久化，重载后 id 全部失效。

---

## clearDeletedResults

清空「最近删除」列表。

```json
// 请求：{}
// data：{ "cleared": true, "count": 2 }
```

错误码：

| code | 场景 |
|---|---|
| `INVALID_PARAMS` | 含未知参数（只允许 `uuid`） |

注意事项：

- 只清内存列表，**不删除数据库中的正常结果**。
- 当 `mode=2/3/5` 且 `settings.autoDeleteEmptyTemp=true` 时，会对每条记录的 `recordFilePath` 调 `checkAndDeleteTemp`，清掉没有任何结果行占用的临时缓存；单个清理失败只记日志，不影响 `cleared:true`。
- `count` 是清空前的条目数。
