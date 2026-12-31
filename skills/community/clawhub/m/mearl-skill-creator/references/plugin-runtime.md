# 页面运行时与后台宿主能力

仅在需要隔离脚本注入、持续页面实例（`pageRuntime`）、大资源分块、后台模型（`context.model`）、状态存储（`stateStorage`）、跨插件子任务或检查点恢复（`taskRecovery`）时读取。

## `page_eval` 隔离环境与页面截图

- 动态脚本调用 `app.invoke('page_eval', { tabId, expression, executionWorld: 'isolated', worldId: 'my-plugin', args? })`：`worldId` ≤64 字符（小写字母/数字/连字符），同 Tab 同标识复用隔离环境；`expression` 须为 JS 表达式（多语句用 IIFE），可操作 DOM、不直接读网页 JS 变量、自动等 Promise；大体积 JSON 通过 `args` 传给页面函数，由宿主分块与清理。
- 扩展连接依赖 Chrome `userScripts` 与「允许用户脚本」开关，未开启时明确失败不回退 debugger；带 `handledByHost: true` 的错误工具页不重复提示。截图传 `captureMode: 'visible'` 仅截活动标签页（不支持 selector，模拟会话自动裁剪至业务 WebView），默认仍走 CDP。

## 持续页面实例（`pageRuntime`）

独立于 `toolbox` 导出 `export const pageRuntime = { version: 1, matches, code, initialize?, events? }`：

- `code` 在网页求值为自包含函数，接收 `{ identity, input, signal, emit }`，返回 `{ receive(message, { signal, requestId }), dispose() }`；修改 DOM 前须检查 `signal`。`matches` 仅支持 HTTP(S)，宿主固定会话/tab/frame/documentId，切文档自动取消后台事件任务并清理；同插件同文档共享实例。
- 插件调用 `app.page('attach'|'send'|'get'|'list'|'detach'|'events'|'activation', input)`（`frame: 'business'`），消息与结果 ≤24 MiB 由宿主双向分块。扩展连接需已授权域名与用户脚本权限，CDP 按对应浏览器权限检查。
- **后台事件**：`events: { changed: { command: 'save', schema, policy: 'serial'|'latest'|'parallel' } }`，处理器与 `initialize` 均用 `app.runtimeCommand(...)` 注册并自行校验负载。`context.page.send(msg, { timeoutSec })`（0–300s）仅访问绑定文档，普通页面 action/`run_actions` 不可用于运行时任务。页面 `emit` 负载 ≤32 KiB，须在页面合并高频变化。工具箱用 `window.mearl.subscribe('page', ...)` 接收 `received`/`running`/`success`/`error`/`navigation`/`invalidated`（`resync` 时重读状态）。
- **自动激活**：`app.page('activation', { enabled: true, matches, persistence: 'session'|'persistent', frame: 'business', input })`（匹配取用户规则与声明交集，导航后重建实例并调 `initialize`）；原子增删范围用 `matchPatch: { add?, remove? }`（与 `matches` 互斥，删空即关闭自动激活）。

## 高频交互与大资源

工具箱命令输入 ≤256 KiB、结果 ≤512 KiB（UTF-8 JSON）；持久任务输入 ≤256 KiB；`app.page('send')` ≤24 MiB。图片等长期资产存源码树外文件存储并按资源 ID 引用（后台任务固定 Skill 源码快照，Node 第三方依赖须先打包，状态/缓存存源码目录外）。

- 自定义分块须按文件偏移范围读取，保证累计读取量与文件大小成正比（禁止每块重读整文件）；UTF-8 文本按字节分块 Base64 传输（144 KiB 编码约 192 KiB 留信封余量），接收端重组后统一解码，校验分块长度/顺序/总量与归属。
- 按资源 ID/版本变化增量更新，高频事件合并或用 `latest`，短命令做查询/传输、持久任务做长耗时处理；验证大文件与多字节文本时须实测累计读取字节数与往返次数。

## 后台模型（`context.model`）

- 调用 `app.model(request)` / `context.model(request)`，显式传 `{ provider: 'codex', mode: 'agent', permissions: 'read-only', prompt, model?, reasoningEffort?, outputSchema? }`（先查模型能力，Codex 当前不支持无工具 `generate` 且不自动降级），返回 `{ text, output?, provider, mode, model? }`，插件负责校验结果。
- **流式进度**：JS 传 `{ onProgress }`、Python 传 `on_progress=callback`，按 `itemId`/消息隔离处理 `model.delta`（跳过 commentary，序号不连续回退终态），增量仅作临时展示，失败须撤回，最终校验通过才确认缓存。可选模型通过 `PluginModelClient.list` / `host.model.list` 查询（含 `reasoningEfforts`）。
- **连续会话**：显式传 `conversation`（1–80 字符 `[A-Za-z0-9:_-]`）在当前页面实例或宿主受管命令内复用内存会话（按插件/版本/模型/指令/环境/归属隔离；解绑/结束/取消/失败/超时或空闲 5 分钟释放，每 32 轮重建限历史增长）。

## 状态存储（`stateStorage`）

- 声明 `export const stateStorage = { version: 1, collections: { settings: { scope: 'installation', storage: 'persistent', schemaVersion: 1, schema: { type: 'object' } } } }`（Python 同名 dict）。
- 使用 `context.state(collection, 'get'|'get-many'|'list'|'transact', ...)`：批量读取用 `get-many`（含缺失键 CAS version），写入用 `{ transaction: { operations: [{ type: 'put', key, value, expectedVersion }] } }` 做 CAS（冲突重读合并）；跨版本迁移提升 `schemaVersion` 并带 `migrateFromVersion`/`expectedRevision`。浏览器会话/实例用 `cache`；勿把任务记录或大资源塞入状态集合。

## 跨插件子任务、检查点恢复与诊断

- **跨插件子任务**：受管任务内 `app.invoke(name, { command, input })` 建独立子任务，固定子插件自身版本与 state/model/page/checkpoint 归属；仅可调公开命令（不继承 toolbox/runtime 隐藏命令），循环或超 16 层失败；父任务结束/取消时级联取消子树；子插件不能换浏览器路由或借用父页面实例。
- **显式恢复（`taskRecovery`）**：导出 `taskRecovery = { version: 1, commands: { work: { checkpointVersion: 1, schema } } }` 并注册 `app.recoveryCommand('work', handler)`；正常执行用 `context.checkpoint(data, expectedSequence)`（≤64 KiB、序号从 0 递增 CAS，不与 state/外部写共享事务），恢复 handler 从 `context.recovery.checkpoint.data` 核对外部状态。仅支持 public/service 根命令；resume 建新任务不回放原 handler。跨版本恢复传 `revision: 'current'`，变更格式须声明 `migrateFrom` 并注册 `app.checkpointMigration`（纯 JSON 转换、无宿主 API、10s 时限）；`schemaHash` 漂移会拒绝恢复。完整契约见[宿主恢复能力](https://github.com/mearlhq/mearl/blob/main/docs/plugin-runtime.md#检查点与显式恢复)。
- **诊断**：SDK 用 `tasks.diagnose()`、工具页用 `host.task.diagnose`（限定当前插件）；默认仅导元数据（不含业务正文/提示词/环境/凭证），错误消息与本地路径须显式开启。
