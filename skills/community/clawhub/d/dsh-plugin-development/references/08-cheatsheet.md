> **文件来源**：本文件由 DSH 插件开发手册套件整合生成。直接编辑会在下次整合时被覆盖，因此维护性改动记录在工作区源文档中。

> **本文件用途**：速查卡，三部分：① 三种插件形态对照表（最容易搞混，放最前）② 完整 API 速查——服务名（inject 字符串）、事件名（含 waterfall 全套）、UI 插槽名、官方斜杠命令、CLI 命令、目录与路径、工具参数 DSL 类型（全部由源码 grep 提取，带实证来源列）③ 主手册的插件骨架、四类注册、真实范本清单、判断口诀，以及带 core/seam/bundle 角色的 ctx 键速查表。写代码时随手查这一份就够。
> **合成来源**：DSH插件开发实战补充-模板与踩坑.md（仅第六篇 6.5） + I-quickref.md + DSH插件开发指导手册.md（附录 A/B/C）
> **快照警告**：本文件是 DSH 插件知识的**冻结快照**（基线 `dsh-v0.4.0-alpha.2` / commit `22f5e5ba5f`，2026-12-26），其中的**接口名级事实可能已过时**。
> **写代码前先核验**：`bash scripts/dsh-api-probe.sh <DSH 仓库路径>`（退出码 1 = 有 STALE，**不要直接照抄**）。
> **分级与核验规则**：`references/00-version-gate.md`、逐条登记 `references/api-claims.md`。
> **素材名约定**：正文里出现的 `Xxx-yyy.md`（如 `E-official-templates.md`、`B-tools-external.md`）是**生成时的源调研笔记名**，其内容在生成时已合并进本文件——**不是 skill 内的文件**，不必去别处找。

> **本文件导航 —— 不写死行数（现取 `wc -l references/08-cheatsheet.md`），不要整读。** 先 `grep` 定位小节，再只读需要的那一节。
> - **上游素材原文**：约 192 行（46%），起点：`I-quickref.md`（文件开头）。**不是本技能重写的整理稿**；性质不一——**有的是官方文档逐字摘录（属权威原文），有的是调研期粗笔记（仅备查）**。读某一段前，务必连带读**该段开头的取材说明**。
> - **其余部分 = 面向任务的整理稿**，可直接照做；但它同样是基线快照，写代码前先过版本闸门。
> - 常用检索：`grep -n '^## '`、`grep -n '^# I\.'`（档案起点）

---

<!-- ↓ 源：DSH插件开发实战补充-模板与踩坑.md 区间 1913-1924 -->

## 6.5 三种插件形态对照（**最容易搞混的一张表**）

| | 函数式插件 | 服务插件 | 组合包 |
|---|---|---|---|
| 导出 | `export const name/inject/Config` + `export function apply` | `export default class extends Service` | `export {}`（或什么都不导） |
| **不能有** | ❌ `export default` | ❌ `export function apply` | — |
| `package.json` 的 `dsh` | **无**（工具/命令类）或 `dsh.client`（UI 类） | 无 | `dsh.bundle.patch` |
| 干什么 | 注册工具/命令/监听事件/加 UI | 给别的插件提供能力 | 组装插件栈 |
| 典型范本 | `tool-ask-user` | `storage` | `bundle/base`、`ouroboros` |

---


---

<!-- ↓ 源：I-quickref.md （全文） -->

# I. 速查表 —— 服务 / 事件 / 插槽 / 命令 / 扩展点（全部实测）

> 来源：`deepseek-harness`（commit `86a402200d`）。全部由源码 grep 提取，**不是文档复述**。
> 使用方法：写插件时先在这张表里找"我要挂到哪"。

---

## 1. 服务名（写 `inject` 用的字符串）

| 服务名 | 用途 | 实证来源 |
|---|---|---|
| `tools` | 工具注册表 + **根注册表挂载点**。🔴 **`0.2.3-alpha.3` 起表面收窄**：只余 `register(tool)` / `include(registry)` / `get(name, scope?)` / `getAll(scope?)` / **`setRoot(registry)`** / **`setHosts(registry)`**（🔴 `0.3.0-rc.1` 新增，旧名 `setEnvironments`：为当前作用域选定「执行主机工具注册表」）/ `execute(batch)`（`packages/core/tools/src/index.ts:168,224,376,390,438,559`，类 `:113` `ToolsService extends Service implements ToolRegistry`）。**已移除**：`setExecutor()`、`resolve()`、`executable()`、`schemas()`、`definitions()`，以及 `register(tool, { when })` 的 `when` 第二参。⚠️ **执行仍由独立插件承担**：`Config` 的 `mode` / `maxParallelSubCalls` 是 `z.never()` 占位（写了就被拒），必须挂 `@deepseek-ai/dsh-tool-registry-native` 或 `-ptc`（旧名 `tool-executor-*` 已不存在）；没挂根注册表时抛 **`ToolRegistryUnavailableError` / 码 `TOOL_REGISTRY_UNAVAILABLE`**（`packages/core/tools/src/registry.ts:106-108`）。🔴 根注册表**不得** `include` 或读取 `ctx.tools` 自身，否则 `ToolCompositionError`（`index.ts:402`） | `interaction/tool-ask-user` |
| `commands` | 斜杠命令注册表 | `feedback/command-feedback` |
| `agents` | agent 注册表 | `context/time-context` |
| `sessions` | 会话存储。🔴 **`0.2.3-alpha.4` 起由 `@deepseek-ai/dsh-session-store` 提供**（该包默认导出 `SessionStore` 服务类）—— `@deepseek-ai/dsh-session` 已**不再是插件**（只是库，无 `apply`），组合行仍写旧包会让 loader 报 `invalid plugin, expect function or object with an "apply" method`，注入 `sessions` 的插件也不会启动；配套清单见 `13-version-history.md` §2 本轮区间 | `feedback/command-feedback` |
| `sessionData` | **会话数据层（`0.2.3-alpha.4` 新增）**：`SessionDataService`（抽象类，`packages/core/session-data/src/data.ts:399`）经 `ctx.sessionData` 暴露 `create` / `open` / `flush`，是**构造 Session 的唯一入口**（旧的 `Session.create` / `fromRestore` / `SessionStore.create(id,…)` / `prepare(id,…)` / `fork` 全已移除）。provider 插件是 `@deepseek-ai/dsh-session-data-persisted`（base 补丁已挂 `session-data-persisted` 行）。🔴 **没有 provider 时 AgentLoop 保持未加载、创建失败** | 声明 `packages/core/session-data/src/data.ts:405`（`super(ctx, 'sessionData')`）；provider `packages/session/session-data-persisted/src/index.ts` |
| `desktopFiles` | **桌面文件动作（`0.2.3-alpha.4` 新增，宿主侧）**：`ctx.desktopFiles.hostDesktop()` 取代 `ctx.sessionController.workspaceDesktop()`；对应的 Remote 命令面同批从 `session/*` 迁到 `desktopFiles/*`（`canOpen` / `open` / `applications`），配置键 `nativeOpen` 从 `session-controller` 行迁到 `workspace-files` 行 —— **旧行残留 `nativeOpen` 会让配置加载失败** | `packages/api/workspace-files/src/desktop-files.ts:48`（`super(ctx, 'desktopFiles')`） |
| `sessionProjections` | 会话投影 | `context/time-context` |
| `userQuestions` | 向用户提问的能力 | `interaction/tool-ask-user` |
| `settings` | 用户设置存储（宿主侧） | `client/ui-theme` |
| `slots` | UI 插槽注册表（客户端） | `client/ui-brand-official` |
| `locale` | 文案（客户端） | `client/ui-theme` |
| `remote` | 宿主↔客户端转发 | `client/ui-theme` |
| `configForms` | 客户端设置表单的读 / 写面（`get<T>(entryId)` → `getSnapshot` / `subscribe` / `set` / `unset` / `mutate`；自 `0.1.7-rc.1` 起取代已移除的 `settingsScope`） | `client/ui-theme/src/client/index.ts:536`（`inject`）、`:548`（`ctx.configForms.get<T>(ns)`） |
| `approval` | 审批分发服务 | `docs/subsystems/approval.zh.md` |
| `tokenMeter` | token 计量 | `docs/subsystems/compaction.zh.md` |
| `toolResultPruner` | 工具结果裁剪 | `docs/subsystems/compaction.zh.md` |
| `sessionQuery` | 会话读取 / 追踪 / 过滤（⚠️ **`0.4.0-alpha.2` 起内容搜索改走 `sessionSearch`**，见下一行） | `docs/subsystems/core.zh.md` |
| `sessionSearch` | **会话搜索服务（`0.4.0-alpha.2` 新增）**：统一内容搜索（大小写折叠后的子串匹配；索引在 `<DSH home>/cache/session-search/`），provider 为 `session-search-sqlite`（base 与 Web 组合都挂 `session-search-sqlite` 行、`warmup: false`）；`session_search` / `session_event_search` 经它执行（去掉 `availability` / `event_types` / `event_surfaces` / `surfaces`，新增可选 `fields`） | `packages/session-search/session-search/src/index.ts:76`；provider `packages/session-search/session-search-sqlite/src/index.ts` |
| `std:timer` | **定时器服务（`0.4.0-alpha.2` 起服务键改名，旧 `timer` 不再存在）**：`ctx.timeout` / `ctx.interval` / `ctx.throttle` / `ctx.debounce` 仍挂在 `ctx` 上（`ctx.mixin`），但**必须 `inject: ['std:timer']`**（写 `'timer'` 会静默 pending）；Loader 行 `id` 仍叫 `timer` | `vendor/timer/src/index.ts:5,14,15`；base 行 `packages/bundle/base/cordis.patch.yml:24-25` |
| `ptcRuntime` | PTC 执行后端注册表（**0.1.6-alpha.1 起，原名 `codeRuntime`，无兼容别名**；⚠️ **`0.2.1-alpha.2` 起 `ptc` 模式下带 Agent 的 `run_code` 还需 `ctx.workingDirectory` 在册**，缺失即抛 `dsh-tools: run_code with an Agent requires workingDirectory` —— 官方 base 补丁已补该行，自建组合须自查；**`0.2.2-alpha.2` 起 `maxParallelSubCalls` 只存在于 PTC 执行器的 `Config`，且该执行器把本服务声明为必需注入**） | `packages/ptc-runtime/ptc-runtime/src/index.ts` |
| `ssh` | POSIX SSH 执行后端（0.1.6-alpha.1 新增，替代被移除的 `e2b`） | `packages/ssh/ssh/src/index.ts` |
| `browserUse` | 浏览器自动化后端注册（**只登记名字与 disposer**，不含浏览器对象/操作方法；同名二次注册必失败） | `packages/browser-use/browser-use/src/index.ts` |
| `computerUse` | 桌面自动化后端注册（同上，独立于 `browserUse`） | `packages/computer-use/computer-use/src/index.ts` |
| `mcpResources` | MCP 资源面：`register(server, provider)`，暴露「列资源 / 列模板 / 读 URI」三个共享工具 | `packages/mcp/mcp-resources/src/index.ts` |
| `mcpManager` | **MCP server 生命周期管理（`0.2.2-rc.2` 新增）**：按 `Config.servers` 托管子进程 / 连接，暴露状态并与状态事件 `mcp-manager/status`（`parallel`）联动。`Config` = `servers`，`packages/mcp/mcp-manager/src/index.ts` | 声明 `packages/mcp/mcp-manager/src/index.ts:553`（派发处）；类型 `…/types.ts:46` |
| `officeKit` | **文档工具包（`0.2.2-rc.2` 新增，取代已移除的 `officeToPdf`）**：转换 / 重算 / 渲染三类能力。🔴 **`0.2.3-alpha.3` 起包与工具都改名**：包 `@deepseek-ai/dsh-tool-office` → **`@deepseek-ai/dsh-tool-document`**，Loader 行 `tool-office` → **`tool-document`**，工具 `office_convert` / `office_recalculate` / `office_render` → **`document_convert` / `document_recalculate` / `document_render`**（服务名 `officeKit` 与参数 / 错误码 / `office` 技能**不变**）。`Config` 含 `outputDirectory` / `outputRetentionMs` / `maxConcurrentConversions` 等 | `packages/document/office-kit/src/index.ts`；工具声明 `packages/document/tool-document/src/index.ts:91`（`DOCUMENT_TOOL_NAMES`）、`:255`（`ctx.get('officeKit')`） |
| `terminalController` | 会话级终端进程的远程控制面（含 `webTerminals` 客户端侧） | `packages/api/terminal-controller/src/index.ts` |
| `schedule` | 定时任务域（宿主侧）：任务表持久化（`ctx.storageDomain.open(scheduleDomain)`）、投递、会话恢复、保留策略（`deliveryHistoryDays` / `deliveryHistoryRecords`）。**`0.1.7-rc.2` 新增** | `packages/schedule/schedule/src/index.ts:269` |
| `shortcuts` | 键盘快捷键注册表（**客户端侧**）：绑定 / 配置 / 持久化 + 目录（`catalog` / `fixedCatalog`）。**`0.1.7-rc.2` 新增**；desktop 运行时必须有 `dshDesktop.keyboard` 桥，缺了构造函数**直接抛** | `packages/client/shortcuts/src/client/index.ts:55` |
| `otel` | 共享遥测传输 provider（宿主侧）：`createEventReporter(options)` / `createSessionLogReporter(options)` 各建**互相独立**的通道；**挂载本身不建队列、不建身份、不连网**，消费方自己负责排空与关闭截止。**`0.2.0-rc.1` 新增** | `packages/telemetry/otel/src/index.ts:29`（类）/ `:49` / `:57`；调用点 `packages/host/product-telemetry-otel/src/index.ts:85`、`packages/session/session-telemetry-otel/src/index.ts:344` |
| `productAnalytics` | 产品分析事件接收（**宿主侧 `ProductAnalytics` 与客户端侧 `DesktopAnalytics` 用同一个键名**）：`enabled()`、`watchPolicy(signal)`（`@Remote` 流式，随配置热更新）、`report(event)`。**禁用态不读身份、不接新事件**。**`0.2.0-rc.1` 新增** | `packages/client/product-analytics/src/index.ts:47`、`packages/client/product-analytics/src/client/index.ts:23` |
| `pluginMarket` | **插件市场索引读取器（宿主侧）**：按用户在设置里配的索引源拉取 / 校验 / 缓存市场清单，供 Web 端 **Discover** 标签页与 `plugin_market` 工具消费；`static inject = ['pluginManager']`。`Config` = `indexes`（`Volatile<string[]>`，默认 `[]`，**写入不重挂服务**）/ `fetchTimeoutMs`（默认 15000）/ `maxBytes`（默认 128 MiB）/ `cacheTtlMs`（默认 600000 ≈ 10 分钟）。🔴 **`0.2.1-alpha.4` 新增，且不在 base 补丁里** —— 不装组合包 `@deepseek-ai/dsh-experimental-plugin-market-bundle` 就没有这个服务；`plugin_market` 工具也**只在服务挂载期间**才注册 | 声明 `packages/boot/plugin-market/src/index.ts:37-42`、类 `:110`、`super(ctx, 'pluginMarket')` `:137`、`static inject`/`static Config` `:111`/`:113-126`；组合补丁 `packages/experimental/plugin-market-bundle/cordis.patch.yml` |
| `contextMenus` | **右键菜单注册面（客户端侧）**：`register(input)` / `resolve(target)` / `notify` / `close`。🔴 **`0.2.2-alpha.3` 由 `menus` 改名而来**，目标类型同批由 `menuTargets` / `MenuTarget` 改为 `contextMenuTarget` / `ContextMenuTarget`（见 `13` §2 第 ① 条）→ 按旧名 `inject: ['menus']` 的插件**必然拿不到服务**。`Config` = `resolutionTimeoutMs`（默认 `1000` ms，`z.natural().min(1)`）；配套插槽 `contextMenu.content`（keyed，owner `{ target, dismiss }`）/ `contextMenu.icon`（keyed，inline） | `packages/client/ui-context-menu/src/client/index.ts:28`（`interface Context`）、`:43`（插槽声明）、`:108`（注册面）、`:138`（`ctx.provide('contextMenus', …)`）；`inject` 在 `:52`；`Config` 在 `packages/client/ui-context-menu/src/index.ts:11`（`z.natural().min(1).default(1000).volatile()`） |
| `fileActions` | **文件动作注册面（客户端侧）**：原始文件另存 / 图片剪贴板一类动作，与右键菜单条目同批挂载（`registerFileMenus`）。**`0.2.2-alpha.3` 新增**，`inject` 为空数组（纯客户端能力，不依赖其它服务） | `packages/client/ui-file-actions/src/client/index.ts:13`（`interface Context`）、`:22`（`inject`）、`:27`（`ctx.provide('fileActions', …)`）、`:35`（占用 `contextMenu.icon`）、`:37`（`registerFileMenus`） |
| `sessionLogDeepSeek` | **会话日志上报面（宿主侧）**：把本会话的 `dsh_session_log` 作为字段带给**官方 DeepSeek 请求**；按「最长的待上报事件前缀能塞进配额」逐请求推进，被接受后从该位置继续。**`0.2.2-alpha.3` 新增**，`inject = ['deepseekLlmApiExtensions', 'sessions']`，**不在 base 补丁里**（不装 `@deepseek-ai/dsh-session-log-deepseek` 即无此面）。`Config` = `enabled`（`Volatile<boolean>`，默认 `true`）/ `maxBytes`（单请求该字段的 UTF-8 字节上限，默认 `8 MiB`） | `packages/session/session-log-deepseek/src/index.ts:42-44`（`interface Context`）、`:48`（`name`）、`:50`（`inject`）、`:53-66`（`Config`）、`:69-74`（`Config` 校验器）、`:204`（`static inject`）、`:212`（`super(ctx, 'sessionLogDeepSeek')`） |
| `execHosts` | 🔴 **执行主机注册表（`0.3.0-rc.1` 由 `environments` 改名，无兼容别名）**：注册 / 列出 / 运行远程执行主机，无载荷事件 **`exec-hosts/change`** 在每次注册与生效注销后各触发一次（监听器同步、可再注册）。组合行仍写旧包 `@deepseek-ai/dsh-environment` → loader 直接报找不到插件（见坑 P31） | `super(ctx, 'execHosts')` `packages/experimental/exec-host/src/index.ts:249`；事件声明 `:213`；语义 `README.zh.md:58` |
| （已移除）`toolExecHosts` | ⚠️ **`0.4.0-alpha.1` 随 `@deepseek-ai/dsh-tool-exec-host` 整包移除**（`list_host` 工具同批消失；服务名与 `ctx.tools.setHosts` 的按主机挂表路径不再存在）。仍在 `inject` 里写旧名 → 静默 pending，见 `05` 坑 P35；`0.3.0-rc.1` 曾由 `toolEnvironments` 改名而来 | —（不再存在） |
| `deviceHub` / `deviceInfo` / `deviceRecognition` | **设备配对与识别（`0.3.0-rc.1` 新增，实验）**：`deviceHub` 在宿主侧管理已配对设备，`deviceInfo` 给客户端读设备信息，`deviceRecognition` 是客户端侧的识别面。**不装对应实验包就不存在** | `packages/host/device-hub/src/index.ts`、`packages/client/ui-device-info/src/client/index.ts`、`packages/host/device-hub/src/client/index.ts` |
| `sessionPanelActivities` | **会话面板活动注册面（客户端侧；`0.3.0-rc.1` 由 `sessionActivities` 改名）**：`register(activity)`（`activity = { id, title, order?, uncounted?, showOnIsland?, observe(sessionId) }`，返回 disposer）驱动面板活动分栏与会话岛；**按旧名 `inject: ['sessionActivities']` 会静默 pending**（见坑 P32） | 声明 `packages/client/ui-session-panel/src/client/index.ts:69-73`；类型 `…/activities.ts:125-174` |
| `cuaEnabled` | **计算机使用开关的反映式服务（`0.3.0-rc.2` 新增）**：`ctx.reflect.provide('cuaEnabled', true, () => config.enabled.get())`，随 `ui-cua.enabled`（`0.3.0-rc.2` 默认 `false`；**`0.3.0-rc.3` 起默认 `true`**，见 `05` 坑 P34）变化并 `ctx.reflect.notify(['cuaEnabled'])`；`cua.patch.yml` 里 `ui-cua` 与 `cua-runtime` 组下 6 子行全部 `inject: [cuaEnabled]`。**不装 `@deepseek-ai/dsh-web-app`（或未启用 `ui-cua`）时它不存在** | 声明 `packages/computer-use/cua/src/index.ts:638`；提供 `:701`、通知 `:702` |
| `appCastOverlays` | **应用预览叠加层注册面（宿主侧，`0.3.0-rc.3` 新增，纯加法）**：`register(source)` 按注册顺序托管独立叠加层源（`AppCastOverlaySource`，`packages/computer-use/app-cast/src/index.ts:33` / `register` 在 `:52`），客户端在 keyed 插槽 `app-cast.overlay`（`packages/computer-use/app-cast/src/client/mount.ts:32`）渲染。**不装 `@deepseek-ai/dsh-app-cast` 就没有该服务** | `ctx.provide('appCastOverlays', …)` `packages/computer-use/app-cast/src/index.ts:125`；目录条目 `packages/extensions/cordis-host-runner/src/api-catalog.ts:403` |
| `auxiliaryModel` | **辅助模型服务（宿主侧，`0.4.0-alpha.1` 新增）**：统一接管会话标题 / 时间线报告 / 翻译 / 自动评审四类辅助调用；base 补丁 `:67-77` 共 5 行（`auxiliary-model` + 4 个 `auxiliary-model-<slot>`，name 均为 `@deepseek-ai/dsh-auxiliary-model/slot`） | `super(ctx, 'auxiliaryModel')` `packages/llm/auxiliary-model/src/index.ts:113` |
| `execHostPolicy` | **执行主机策略（宿主侧，`0.4.0-alpha.1` 新增）**：给上下文 / 指令插件判断能否切主机（`canSwitchHosts(session)`）；不装 `@deepseek-ai/dsh-exec-host-policy` 就不存在，调用前用 `ctx.get()` | `super(ctx, 'execHostPolicy')` `packages/experimental/exec-host-policy/src/service.ts:50` |
| `pluginSections` | **插件分区注册面（客户端侧，`0.4.0-alpha.1` 新增）**：插件页分区账本，配套 keyed 插槽 `plugins.section.detail`（`packages/extensions/cordis-client-runner/src/client/slot-catalog.ts:5053`） | `ctx.provide('pluginSections', sectionLedger.registry)` `packages/client/ui-plugin-manager/src/client/index.ts:139` |
| `worktreeUi` | **worktree 界面服务（客户端侧，`0.4.0-alpha.1` 新增）**：随新包 `@deepseek-ai/dsh-client-ui-worktree`（locale NS = `worktreeUi`） | `super(ctx, 'worktreeUi')` `packages/experimental/client-ui-worktree/src/index.ts:66` |
| *（实验 / 组合包内部）* | **`0.2.2-alpha.2` 新增的 8 个服务全部落在实验包或组合包内**：`actionCards`（`packages/interaction/action-cards/src/index.ts:163`；`0.2.3-alpha.1` 起去 `experimental-` 前缀搬入 `interaction/`）、`cuaAccess`（`packages/computer-use/cua/src/access.ts:82`）、`forge` / `forgeSession` / `forgePanel`（`experimental/forge` / `forge-session` / `client-ui-forge`）、`liveshareShares`（`experimental/liveshare/src/host/share-remote.ts:48`）、`pluginRecommendations`（`experimental/plugin-recommendations/src/index.ts:55`）、`headlessStartup`（**只在 headless 组合包内**，`packages/bundle/headless/src/startup.ts:26`）。**不装对应实验组合包就不存在** —— 写 `inject` 前先用 `ctx.get()` 探测 | 见各条括注 |
| *（实验包内部，`0.2.2-rc.3` 新增）* | **`deepseekChatImport`**：DeepSeek 官网对话导出（zip）导入器 —— 只有 `@Remote limits(signal)` 一个方法，**owner-only**（非 owner 抛 `deepseekChatImport/owner-only`），服务的是「浏览器先问上限再上传」链路，**不是通用导入 API**。不装 `@deepseek-ai/dsh-deepseek-chat-import` 就没有这个服务。⚠️ **`0.3.0-rc.1` 起该包不再是可选 bundle**：`@deepseek-ai/dsh-web-app` 在每个 Web / 桌面 profile 里以**同一个 id** 挂载这一行（默认提供导入），入口从「新建会话」旁的按钮移到 **设置 → 通用设置 → 数据管理**；包不再导出 `./cordis.patch.yml`，加载 profile 时会把它从 `dsh.profile.bundles` 里删掉并重写 `package.json`。**行 id、上传路由、`config` 字段都不变**，新增 `stagingDirectory`（`dsh-web-app` 设为 `$DSH_HOME/cache/deepseek-chat-import`）并改暂存到磁盘（可接收上限 512 MiB → 5 GiB） | 声明 `packages/account/deepseek-chat-import/src/index.ts:80-85`（键 `:83`）、`super(ctx, 'deepseekChatImport', …)` `:115`、`static inject` `:89`、`Config` `:45-63`/`:90`、报错 `:175`。🔴 **包目录已搬家**：`0.3.0-alpha.1` 起由 `packages/experimental/deepseek-chat-import/`（46 文件）搬到 **`packages/account/deepseek-chat-import/`**（49 文件），按旧路径 grep 会一无所获（`git ls-tree` 三个 tag 实测） |

> ⚠️ **服务名大小写敏感**（`sessionProjections` 不是 `session-projection`）。
> 💡 探测可选服务：`ctx.get('settings')`；**只有 `inject` 里声明过的**才能写 `ctx.settings`。
> 🔴 **反例（不要照抄老教程）**：`inject: ['settingsScope']` 在 `0.1.7-rc.1` 起**必然失败** —— 该服务随「设置机制重做」整体移除，改用 `Config` schema 派生表单 + 配置编辑器写 profile 补丁；旧→新逐条对照见 `04-ui-and-slots.md` §10.9。

---

## 2. 事件名

### 2.1 生命周期 / 状态事件（`ctx.on('x', fn)` 监听，无返回值语义）

| 事件名 | 时机 |
|---|---|
| `agent/created` | agent 创建。**⚠️ 0.1.6-alpha.1 起由 `emit` 改为 `serial`** —— 监听器按序被 `await`，**抛错会让 agent 创建失败**；浏览器/桌面类后端就靠它做「会话创建前的启动等待」 |
| `agent/disposed` | agent 销毁 |
| `agent/status` | agent 状态变化 |
| `agent/turn-stopping` | 轮次即将结束（在最后一次 steering 排空之前） |
| `agent/error` | agent 出错 |
| `agent/assistant-stream` | 助手流式输出 |
| `session/created` / `session/disposed` | 会话生命周期 |
| `session/event` | 会话日志追加 |
| `session/fork` | 会话分叉 |
| `subagent/start` / `subagent/end` | 子 agent 生命周期 |
| `subagent/provider-added` / `subagent/provider-removed` | 子 agent provider 注册变化 |
| `tools/change` | 工具注册表变化 |
| `skills/change` | 技能变化 |
| `slots/changed` | **插槽变化**（UI） |
| `theme/change` | 主题变化（UI，**自定义事件范例**） |
| `locale/change` | 语言变化（UI） |
| `system-prompt/change` | system prompt 变化 |
| `goal/change` / `goal/changed` / `goal/activation-changed` | 目标状态 |
| `compaction/start` / `compaction/end` / `compaction/summary` / `compaction/prune` | 上下文压缩 |
| `llm/retry` / `llm/retry-started` | LLM 重试 |
| `llm/adapters-updated` | LLM 适配器变化 |
| `compaction/summary-error` | 摘要请求失败后的恢复（**waterfall**，0.1.6-alpha.1 新增） |
| `permission-presets/catalog-changed` | 可选权限预设目录变化（0.1.6-alpha.1 新增） |
| `session-telemetry/record` | 遥测（**脱敏 waterfall**） |
| `webserver/index-inject` | **往页面 HTML 注入**（UI 首屏，避免闪烁） |
| `deepseek-account/session-expired` | 账号会话过期（**`0.1.7-rc.2` 新增**）。emit 处 `packages/account/deepseek-account/src/index.ts:439`（`0.2.3-alpha.1` 起包由 `packages/credentials/` 迁到 `packages/account/`，行号 +1）；客户端经 `ctx.remote.$on` 订阅（`packages/client/ui-settings-account/src/client/index.ts:197`） |
| `deepseek-account/model-sign-in-required` | 某个模型要求重新登录（**`0.1.7-rc.2` 新增**）。emit 处 `packages/llm/llm-deepseek-account/src/account-tasks.ts:39`（`0.2.3-alpha.1` 起从 `credentials/deepseek-account` 搬到 `llm/llm-deepseek-account`） |
| `deepseek-account/signed-out` | 已登出（**`0.1.7-rc.2` 新增**）。监听处 `packages/llm/llm-deepseek-account/src/account-tasks.ts:42`；发出点 `packages/account/deepseek-account/src/index.ts:762` |
| `schedule/changed` | 定时任务变化（**`0.1.7-rc.2` 新增**，客户端经 `ctx.remote.$on`）；由新服务 `schedule` 驱动 |
| `plugin-market/changed` | 插件市场的索引源 / 清单变化（**`0.2.1-alpha.4` 新增**）。由新服务 `pluginMarket` 在**索引源配置变化或缓存项被清后**发出（`packages/boot/plugin-market/src/index.ts:169`，在 `loader/volatile-update` 处理里）；客户端转发已登记（`packages/api/remotes/src/remote-events.ts:56`，`mode: 'emit'`）。⚠️ 该服务**不在 base 补丁里** —— 不装组合包时该事件永不发出，`ctx.on` 只会静默挂着 |
| `llm/models-updated` | 模型目录已刷新（**`0.2.2-alpha.2` 新增，`emit`**）。由 `packages/llm` 的模型列表自动刷新驱动：DeepSeek 账号 / API key 路由在首次取到列表后即安排后台刷新，成功时替换角标元数据并通知已打开的 Web 选择器。**自定义 `ModelListingCache` 持有方** 必须同时提供 `settings: () => ListingSettings \| undefined` 与 `changed: () => void`，且 `dispose()` 现在返回 promise（`docs/upgrade-guide/v0.2.1-rc.4/model-listing-refresh/guide.zh.md`）；客户端转发已登记（`packages/api/remotes/src/remote-events.ts:51`） |
| `schedule/resolve-agent` | 定时任务开工前决定「用哪个 agent」（**`0.2.2-alpha.2` 新增，`waterfall`**）：`(sessionId, next) => Promise<Agent>`，`packages/schedule/schedule/src/index.ts:78`；派发点 `packages/schedule/schedule/src/runtime.ts:114`。**想给定时任务换 agent 装配就看这里** |
| `plugin-manager/operation` | 插件管理器执行了一次操作（**`0.2.2-alpha.2` 新增，`parallel`**）：`(operation: PluginOperation) => void \| Promise<void>`，`packages/boot/plugin-manager/src/types.ts:433`；派发点 `…/src/index.ts:1305` |
| `plugin-manager/update-state` | 插件升级进度（**`0.2.2-alpha.2` 新增，`emit`**）：`(progress: PluginUpdateProgress) => void`，`packages/boot/plugin-manager/src/types.ts:360`；派发点 `…/src/index.ts:716`，客户端经 `ctx.remote.$on` 订阅（`packages/api/remotes/src/remote-events.ts:57`） |
| `forge/providers-changed` | Forge（实验包）的 provider 变化（**`0.2.2-alpha.2` 新增，`parallel`**）。**只在装 `dsh-experimental-forge` 时存在** |
| `mcp-manager/status` | 托管的 MCP server 状态变化（**`0.2.2-rc.2` 新增，`parallel`**）：`(name, status: McpManagedServerStatus) => void \| Promise<void>`，类型 `packages/mcp/mcp-manager/src/types.ts:49`；派发 `packages/mcp/mcp-manager/src/index.ts:553`（监听器抛错只记日志，不影响状态机） |
| `web/providers-changed` | Web 搜索 / 抓取的 provider 集合变化（**`0.2.2-rc.2` 新增，`emit`**）。客户端转发已登记 `packages/api/remotes/src/remote-events.ts:60`，设置卡片据此刷新下拉（`packages/client/ui-settings-web-search/src/client/index.ts:67`） |
| `working-directory/access` | **waterfall**：`(request, next)` 决定本次能否访问某工作目录（**`0.2.2-rc.2` 新增**）。声明 `packages/session/working-directory/src/index.ts:36`；现成监听方 `packages/experimental/worktree/src/archive.ts:84` |
| `workspace/session-archived` | 会话已归档（**`0.2.2-rc.2` 新增，`parallel`**）：`packages/workspace/workspace/src/index.ts:268`（类型）/ `:946`（派发）。⚠️ **归档现在会连带清理它创建且干净的 worktree**，见 `05` 与 `upgrade-guide/.../archive-worktrees` |
| `workspace/session-unarchiving` | 会话正在取消归档（**`0.2.2-rc.2` 新增，`parallel`**）：`:275`（类型）/ `:670`（派发）；worktree 侧用它把保留的分支重新检出（`test-support` 之外的唯一用法在 `experimental/worktree/src/archive.ts:87`） |
| `worktree/cleanup` | worktree 清理事件（**`0.2.2-rc.2` 新增，`emit`**）：`packages/experimental/worktree/src/archive.ts:152,166` |

### 2.2 ⭐ waterfall 事件 —— **Agent 会话流程的扩展点**（重要）

**语义**：`ctx.on('事件名', async (payload, next) => {...})`。
- 调 `await next()` → **保持原样**（继续走后面的监听器/默认逻辑）
- **返回替换值** → **改变流程**
- **不调 `next()` 就返回** → **短路**（官方原文用词：reject a proposed step）

| 事件名 | 能改什么（官方原文摘要） |
|---|---|
| **`agent/pre-step`** | **请求推导前唯一的 waterfall 监听器链**。可以**拒绝一个拟定的 step、或替换进入该 step 的消息**。`next()` 保持当前消息。payload：`{ agent, messages, turn, step, signal }` |
| **`agent/request`** | **替换冻结的调用配置**。`await next()` 拿到机器本会用的配置，返回替代品即可切换。在 assembly 与 `step/start` 之后、system prompt 与已接受用户批次提交之前运行。**此 waterfall 不能改消息** |
| `agent/request-finish` | **每次模型请求结束后的裁决**（**`0.4.0-alpha.1` 取代 `agent/request-error`**）：waterfall，返回 `RequestFinishAction`（`{ kind: 'retry'; beforeResend?: () => Promise<void> }` 或 `undefined`）决定是否重试 —— `packages/core/agent/src/runtime-types.ts:158-184`（类型）/ `:459`（声明） |
| `system-prompt/assemble` | 组装 system prompt |
| `llm/stream` | LLM 输出流 |
| `llm/discoverModels` / `llm/listProviders` / `llm/listConfigurableProviders` | 模型/提供商发现 |
| `approval/request` | 审批决策（第一个应答者占唯一决策槽，其余 `next()` 委托） |
| `session-telemetry/record` | 遥测记录（脱敏） |

> 🔥 **做"Agent 流程定制"就靠两个**：`agent/pre-step`（改消息/拦步骤）与 `agent/request`（改调用配置）。
> ⚠️ **官方硬规则**：waterfall 监听器**必须** `await next()` 或 `return next()`，否则会**静默吃掉**后续所有处理。

### 2.3 官方原文对 waterfall 的关键约束（逐字）

> `agent/pre-step`：
> ```
> Reject a proposed step or replace the messages that enter it. Calling `next()` preserves the current messages.
> ```

> `agent/request`：
> ```
> Replace the frozen call configuration. `await next()` yields the config the machine would use (agent options on the first request, the logged header afterwards); return a replacement to switch. On step admission, this runs after assembly and `step/start`, before the system prompt and accepted user batch are committed. Cancellation here or during subsequent `prepareCall()` resolution commits neither. The prepared call capability governs prompt admission. Model-visible content must use logged channels; this waterfall cannot mutate messages.
> ```

> `docs/subsystems/core.zh.md:490`（逐字）：
> ```
> `agent/pre-step` 是请求推导前唯一的 waterfall（瀑布式）监听器链。`agent/turn-stopping` 在轮次没有工具或 steering（中途引导）后续时运行，先于最后一次 steering 排空。
> ```

> `docs/subsystems/core.zh.md:418`（逐字）：
> ```
> [事件分类](../architecture.zh.md#events)负责 `agent/*` 生命周期、检查点与 waterfall（瀑布式事件）约定。轮次和步骤边界是持久会话事件，而不是 agent emit。
> ```

---

## 3. UI 插槽名（**最常用的几个**；权威全量约 **163** 个公开键 —— 对基线 `dsh-v0.4.0-alpha.2` 抽取：声明侧 **223**、并集 **229**、剔除 **66** 个测试专用键后 **163** 个公开可用。用 `scripts/extract_slots.py` 复现（**2026-09-23 修好抽取器两处漏抽后重抽**；**2026-09-25 随 rc.2 推进 +3 / −0**；**2026-09-29 随 0.2.0-rc.1 推进 +0 / −0**；**2026-09-30 随 0.2.0-rc.2 推进 +1 / −0**（客户端权威目录 `slot-catalog.ts` **89 → 90**；新增键 = `sidebar.right.tab.files.actions`）；**2026-10-04 随 0.2.1-alpha.1 推进 +2 / −0**（`slot-catalog.ts` **90 → 92**；新增键 = `plugins.add.actions` / `shell.bottom`）；**2026-10-09 随 0.2.1-alpha.2 推进 +2 / −0**（`slot-catalog.ts` **92 → 94**；新增键 = `conversation.chat.flow` / `conversation.chat.reasoning.body`，另见 `04-ui-and-slots.md` 的登记）；**2026-10-15 随 0.2.1-alpha.3 推进 +5 / −1**（`slot-catalog.ts` **94 → 98**；新增键 = `conversation.chat.message.images` / `conversation.chat.user.images` / `conversation.hero.options` / `conversation.user.text.node` / `workspace.toast`，**移除键 = `conversation.message.images`**）；**2026-10-16 随 0.2.1-alpha.4 推进 +1 / −0**（`slot-catalog.ts` **98 → 99**；新增键 = `plugins.tab`，`kind: 'list'` / `scope: 'root'`，宿主 `ui-plugin-manager`）；**2026-10-17 随 0.2.1-rc.2 推进 +1 / −0**（`slot-catalog.ts` **99 → 100**；新增键 = `conversation.input.model.label`，`kind: 'single'` / `scope: 'session'`，宿主 `ui-model-selection`）；**2026-10-24 随 0.2.1-rc.3 推进 +3 / −0**（`slot-catalog.ts` **100 → 103**；新增键 = `conversation.session.header.views.actions` / `sidebar.panellist.actions` / `sidebar.right.tab.guide.actions`，三者均 `kind: 'list'` / `scope: 'root'`，是三个区域的 **More 菜单行**，宿主分别是 `ui-sidebar` / `ui-conversation` / `ui-sidebar-right`）；此前公布的 96/99/约81 系低估）；**2026-10-29 随 0.2.2-alpha.2 推进 +3 / −0**（`slot-catalog.ts` **103 → 106**；新增键 = `conversation.chat.text-interaction` / `conversation.chat.user.before` / `sidebar.session.row.trailing`，三个都在 `ui-chat` / `ui-sidebar` 的 `contract/slots.ts` 里，`single` / `session`；本轮口径：声明侧 **144 → 148**、并集 **146 → 150**、公开约 **103 → 106**，多出的第 4 个声明键 `quote-probe` 只出现在测试夹具里）；**2026-11-04 随 0.2.2-alpha.3 推进 +3 / −0**（`slot-catalog.ts` **106 → 109**；新增键 = `contextMenu.content` / `contextMenu.icon`（均在新包 `ui-context-menu`，`keyed`，后者 `inline`）/ `settings.section.icon`（`ui-settings`，`list` + `inline`）；本轮口径：声明侧 **148 → 151**、并集 **150 → 153**、公开约 **106 → 109**，测试专用键 **44 → 44**）；**2026-11-12 随 0.2.2-rc.2 推进 +13 / −0**（声明侧 **151 → 164**、并集 **153 → 166**、公开约 **109 → 114**；客户端权威目录 `slot-catalog.ts` **109 → 114**；新增公开键 = `conversation.chat.markdown.fence`（`hoc` / session，按语言给单条围栏加层）/ `conversation.hero.frame`（`hoc` / root，包住会话滚动体）/ `conversation.input.model.options`（`list` / session，追加在模型与推理控件之后）/ `conversation.session.header.actions.subagent.footer`（`list` / session，根会话的子 agent 树下方）/ `settings.launcher.notifications`（`single` / root，账号菜单里的通知位，owner = `AccountNotificationsOwnerProps`）；测试专用键 **44 → 52**）；**2026-11-13 随 0.2.2-rc.3 推进 +2 / −0**（`slot-catalog.ts` **114 → 116**；新增键 = `sidebar.session.action`（`hoc` / root）/ `workspace.picker.directoryFlow`（`single` / root）；**2026-11-18 随 `0.2.2-rc.4` → `-rc.5` 连续两轮推进 +0 / −0**（两棵树重抽：声明侧 **166**、并集 **168**、`slot-catalog.ts` **116**，三项全部不变）；**2026-11-22 随 `0.2.3-alpha.1` → `-alpha.2` 推进 +17 / −2**（`slot-catalog.ts` **116 → 131**；新增键 = `conversation.session.panel.section` / `.section.actions` / `.indicator` / `.environment.row` / `conversation.chat.aside` / `conversation.input.model.pane` / `conversation.input.placeholder` / `settings.notice` / `settings.remoteConnection.content` / `.extensions` / `sidebar.panellist.trailing` + `forge.*` 六键；**移除键 = `settings.plugins.tab`、`conversation.session.header.actions.subagent.footer`**；重抽口径：声明侧 **181**、并集 **186**、测试专用 **55**）；**2026-11-28 随 `0.2.3-alpha.3` 推进 +12 / −0**（`slot-catalog.ts` **131 → 143**；新增公开键 = `settings.general.group` 及 `.display.item` / `.interaction.item` / `.data.item` / `.updates.item` / `.notifications.item` / `.custom.item`（**通用设置分组行**，旧 `settings.general.item` 的「按内置行 id 遮蔽」写法在移走的行上失效，见 `04-ui-and-slots.md`）/ `connectors.actions` / `connectors.custom` / `sidebar.right.tab.document.office.native`（+ `.action`）/ `sidebar.right.tab.document.office.spreadsheet` / `sidechat.conversation`；重抽口径：声明侧 **181 → 201**、并集 **186 → 207**、测试专用 **55 → 62**；**2026-12-06 随 `0.2.3-alpha.4` 推进 +2 / −1**（`slot-catalog.ts` **143 → 144**；新增公开键 = `conversation.chat.user-actions`（`ui-chat`，会话气泡上的用户侧动作行）、`conversation.session.panel.activity.icon`（`ui-session-panel`，**keyed**，16px 活动图标，取代角标）；**移除键 = `conversation.session.panel.indicator`**（会话面板开关不再声明角标插槽，`SessionPanelIndicatorOwnerProps` 同批不再导出 → 见 `05-pitfalls.md` 坑 P22c）；重抽口径：声明侧 **201 → 202**、并集 **207 → 208**、测试专用 **62 → 62**）；**移除 1**）；**2026-12-13 随 `0.3.0-alpha.1` / `0.3.0-rc.1` 两轮推进**（`slot-catalog.ts` **144 → 150**；声明侧 **202 → 212**、并集 **208 → 218**、测试专用 **62 → 66**、公开 **152**）；**2026-12-15 随 `0.3.0-rc.2` 推进 +1 / −0**（`slot-catalog.ts` **150 → 151**；新增公开键 = `plugins.item.control`（`keyed` / `root`，宿主 `ui-plugin-manager`）；声明侧 **212 → 213**、并集 **218 → 219**、测试专用 **66 → 66**、公开 **152 → 153**）；**2026-12-16 随 `0.3.0-rc.3` 推进 +1 / −0**（`slot-catalog.ts` **151 → 152**；新增公开键 = `app-cast.overlay`（`keyed` / `root`，`keyDomain: 'cua-pointer'`，宿主 `app-cast` 的 `shell.overlay` 条目下；声明 `packages/computer-use/app-cast/src/client/mount.ts:32`）；声明侧 **213 → 214**、并集 **219 → 220**、测试专用 **66 → 66**、公开 **153 → 154**、`SlotMap` **158 → 159**）；**2026-12-26 随 `0.3.0-rc.4` → `-rc.5` 推进 +0 / −0**（两棵树重抽三项不变）；**2026-12-24 随 `0.4.0-alpha.1` 推进 +9 / −1**（`slot-catalog.ts` **152 → 160**；声明侧 **214 → 222**、并集 **220 → 228**、测试专用 **66 → 66**、公开 **154 → 162**、`SlotMap` **159 → 165**；新增 9 键 = `conversation.hero.headline` / `conversation.hero.workspace.mark` / `conversation.input.model.teamIcon` / `plugins.bundle.settings` / `plugins.item.preview` / `plugins.section.detail` / `sidebar.workspaces.header.action` / `workspace.dialogs.directoryFlow` / `sidebar.right.tab.document.office.pdf.action`，**移除 `connectors.actions`**）；**2026-12-26 随 `0.4.0-alpha.2` 推进 +1 / −0**（`slot-catalog.ts` **160 → 161**；声明侧 **222 → 223**、并集 **228 → 229**、公开 **162 → 163**、测试专用 **66 → 66**、`SlotMap` **165 → 166**；新增键 = `conversation.input.reference.icon`，`keyed` / `session` / `inline: true`，声明 `packages/client/ui-conversation/src/client/contract/slots.ts:354`））

**最常用的几个**（下表是**高频子集，不是全量** —— 全量约 163 个公开键，计数链见本节标题）：

| 插槽名 | 用途 |
|---|---|
| `settings.section` | **加一整段设置页** |
| `conversation.chat.markdown.fence` | **改写某语言的代码块渲染（0.2.2-rc.2 新增，`hoc`）** —— 按语言 key 包住单条 Markdown 围栏，`children` 就是原始代码块；做图表 / 数学 / 高亮扩展的入口（`packages/client/ui-chat/src/client/contract/slots.ts:442`） |
| `conversation.input.model.options` | 在输入区的模型 / 推理菜单里追加**本会话级**选项（`0.2.2-rc.2` 新增，`list`，`packages/client/ui-model-selection/src/client/slots.ts:60`） |
| `sidebar.right.tab.guide.entry` | 右侧栏「指引」页里的入口条目（0.1.6-alpha.1 新增） |
| `conversation.input.permission` | 输入区权限选择位（0.1.6-alpha.1 新增） |
| `settings.general.item` | **通用设置里加一行/一项**（⚠️ **`0.2.3-alpha.3` 起只对仍留在此 slot 的行有效** —— 语言 / 外观 / 字体偏好仍在；`permission`、`action-cards`、`transcript-view`、`developer-tools`、`performance-usage` 等已移到分组 slot，按旧法「用内置行 id 遮蔽」会变成**多出一行**而不是替换，见 `04-ui-and-slots.md` §10.9） |
| `conversation.view` | 替换对话主视图（最激进） |
| `sidebar.brand.mark` / `sidebar.brand.name` | 侧栏品牌位（最小 UI 插件范例用的） |
| `tool.call.toolview` | 工具调用的自定义卡片 |
| `plugins.tab` | **插件页（`main.plugins`）在自带「已安装」页签之后的贡献页签**（**`0.2.1-alpha.4` 新增**，`list` / `scope: 'root'`）；官方首个占用方是市场页 Discover。⚠️ **别和设置面板那个 `settings.plugins.tab` 搞混**（带 `settings.` 前缀 = 设置面板；无前缀 = 插件页），详见 `04-ui-and-slots.md` §9.4.3 |
| `conversation.input.model.label` | **输入区模型选择器里的非交互式行内标签**（**`0.2.1-rc.2` 新增**，`single` / `scope: 'session'`）；owner 给 `{ provider, model, placement, selected }`，`placement` 区分「输入按钮 / 菜单当前值 / 可选模型行」三处。宿主是 `ui-model-selection`（声明 `packages/client/ui-model-selection/src/client/slots.ts:90`），**选择控件仍归宿主**，你只挂展示。「**装饰既有 UI 而不接管它**」的写法见声明处的 JSDoc 示例：`ctx.slots.inject(key, () => ctx.slots.register(...))`，宿主 entry 卸载后装饰自动消失（`packages/client/ui-model-selection/src/client/slots.ts:81-94`）。⚠️ 该插槽原先的官方占用方 `dsh-client-ui-deepseek-model-label-1017` **已在 `0.2.2-alpha.2` 移除**，别再去找那个包 |
| `sidebar.panellist.actions` | **左侧面板列表的 More 菜单行**（**`0.2.1-rc.3` 新增**，`list` / `scope: 'root'`）；owner 给 `{ entries, onOpen, onPinnedChange, onDismiss }`，`entries` 项为 `{ id, label, pinned, active? }`。**没有登记时整个 More 按钮都不显示**（不占位）。声明 `packages/client/ui-sidebar/src/client/contract/slots.ts:63` |
| `conversation.session.header.views.actions` | **Conversation 顶部 View 标签行的 More 菜单行**（**`0.2.1-rc.3` 新增**，`list` / `scope: 'root'`）；形状与上面同族（`onOpen` / `onPinnedChange` / `onDismiss`）。🔴 `pinned`（在不在主区域显示）与 `active`（是不是当前选中）**是两件事**。声明 `packages/client/ui-conversation/src/client/contract/slots.ts:283` |
| `sidebar.right.tab.guide.actions` | **右侧栏 Guide 卡片的 More 菜单行**（**`0.2.1-rc.3` 新增**，`list` / `scope: 'root'`）；`entries` 只列可定制的 Guide 卡片（`kind` 为 `files` 的卡片**永不出现**）。声明 `packages/client/ui-sidebar-right/src/client/contract/slots.ts:75` |
| `conversation.chat.user.before` | **用户消息「源装饰」位**（**`0.2.2-alpha.2` 新增**，`chain` / `session`）——由 user Node entry 拥有并渲染，按「durable source + row kind」选择器选一个组件；**无匹配则不渲染任何内容**，steering 行与 pending 行不渲染。声明 `packages/client/ui-chat/src/client/contract/slots.ts:485` |
| `conversation.chat.text-interaction` | **助手文本段落内的局部交互面**（**`0.2.2-alpha.2` 新增**，`keyed` / `session`）——每个消费方自己注册同步准入。声明 `…/contract/slots.ts:379` 引用族 |
| `sidebar.session.row.trailing` | **侧栏会话行尾部的非交互图标**（**`0.2.2-alpha.2` 新增**，`list` / `root`，`inline: true`）——位于时间标签之后、pin 标记之前，按 `order` 升序；可 hover 的设备上，行被 hover / 获得键盘焦点 / 菜单展开时**隐藏**；**空白会话不渲染该插槽**；占用方须按 Session id 自取数据，**不得持有 Session**。声明 `packages/client/ui-workspace/src/client/contract/slots.ts:215` |
| `sidebar.session.action` | **新会话行的内层包装（`0.2.2-rc.3` 新增，`hoc` / `root`）** —— 宿主把 Tooltip + 新建按钮作为 `children` 传入，**只在 Peer 可创建会话时渲染**；贡献者必须原样传回 `children`（不加包裹元素）。`packages/client/ui-sidebar/src/client/contract/slots.ts:99` |
| `workspace.picker.directoryFlow` | **`workspace.picker` Factory 下的目录选择洞（`0.2.2-rc.3` 新增，`single` / `root`）** —— 目录选择器包把同一 occupant 注册到三个同义洞（另两个 = `conversation.hero.workspace.directoryFlow` / `sidebar.workspaces.directoryFlow`）；**洞空着时 Factory 不提供「Add workspace…」**。`packages/client/ui-workspace/src/client/contract/slots.ts:188` |

---

## 4. 官方内置斜杠命令

| 命令 | 来源包 |
|---|---|
| `/compact` | `packages/compaction/command-compact` |
| `/feedback` | `packages/feedback/command-feedback` |
| `/goal` | `packages/goal/command-goal` |
| `/permission` | `packages/interaction/permission-presets` |
| `/plan` | `packages/plan/plan-mode` |
| `/export` | `packages/session-query/session-log-export` |

---

## 5. CLI 命令速查（`apps/cli/src/args.ts` 原文）

```bash
dsh --profile web                          # 启动 web profile（= dsh web）
dsh --profile headless "跑一下测试"          # 单任务模式，答完即退
dsh --profile tui --patch ./extra.yml      # 启动并叠一层补丁
dsh --profile web --dump-config            # 打印组装后的完整配置树（调试神器）
dsh --profile web --dump-default-config    # 只打印 bundle 层
dsh --profile web --dump-config-schema     # 🆕 0.1.7-rc.1：打印配置的 JSON Schema（接受 --patch）
dsh --profile <名字> --from-default-profile web   # 从官方模板复制出新 profile
dsh plugin --profile web add <包>           # 装插件
dsh plugin --profile tui add <package>     # 官方帮助里的原文示例
```

**硬约束**：
- `--profile` 对 `plugin` 子命令是 **required**（省略直接报错）
- `web` = `--profile web` 的硬编码别名
- `desktop` profile 禁止手动操作（`error: profile "desktop" is managed exclusively by the Electron application`）
- 🔴 `--dump-config` / `--dump-default-config` / `--dump-config-schema` **三者互斥**（`0.1.7-rc.1` 起由「两者互斥」扩为三种）；`--dump-default-config` 不接受 `--patch`

---

## 6. 目录与路径速查

| 项 | 位置 |
|---|---|
| `$DSH_HOME` 默认 | `~/.dsh`（Windows：`C:\Users\<你>\.dsh`） |
| profile 目录 | `$DSH_HOME/profiles/<名字>/` |
| 已安装插件 | `$DSH_HOME/profiles/node_modules/` |
| **用户自己的补丁层** | `$DSH_HOME/profiles/<名字>/cordis.patch.yml` |
| 用户设置落点 | ⚠️ **`settings.yaml` 已移除**（`0.1.7-rc.1` 起）—— 设置改为写进上一行的 profile 补丁 `cordis.patch.yml`（`ctx.settings.prepareDocument()` 返回该路径）；历史遗留的 `settings.yaml` 会在启动时被**一次性迁移**并改名 `.imported` |
| 凭据存储 | `$DSH_HOME` 下的隐藏文件（由 DSH 自身管理；本技能只标注它在这个位置，不读取其内容） |
| 匿名用户 id | `$DSH_HOME/.anonymous-user-id`（删掉即重置） |

---

## 7. 工具参数 DSL 支持的类型（`schema.ts:412` 原文报错信息反推）

```
parameters.<字段>.type 允许：
  'string' | 'number' | 'integer' | 'boolean' | 'null' | 'array' | 'object' | 'json'
或者用 oneOf（但要 ≥2 个分支，且不能与 type 同时声明）
```

官方报错原文（`schema.ts:412`）：
```
${path}.type must be string/number/integer/boolean/null/array/object/json, or use oneOf
```

**必填写法**：`required: true`（**属性级**，走 `defineTool` 时）。写别的值会报（`schema.ts:294`）：
```
${path}.required must be true when present
```

---

<!-- ↓ 源：DSH插件开发指导手册.md 区间 2786-2976 -->

# 附录 A 速查卡（打印这张就够了）

## A.1 插件骨架

```ts
import type { Context } from '@deepseek-ai/cordis'

export const name = 'my-plugin'          // 可选，用于诊断
export const inject = ['tools']          // 需要哪些服务；不写就用不到 ctx.xxx
export const Config = /* schema */       // 可选，可配置插件才需要

export function apply(ctx: Context, config: Config) {
  // 在这里注册。注册即 effect，自动回收。
}
// ⚠️ 不要加 export default
```

## A.2 四类注册

```ts
// 1) 工具（给模型用）
ctx.tools.register(defineTool({ name, description, parameters, output, execute }))

// 2) 命令（给人用，/xxx）
ctx.commands.register({ name, description, input, handler })

// 3) 事件（听 / 截）
ctx.on('tools/result', (exec, result) => {})           // 只观察
ctx.on('tools/pre-execute', async (exec, next) => {}) // 拦截（必须 return next() 或决策对象）

// 4) UI 插槽（客户端半侧）
ctx.slots.inject('插槽名', () => ctx.slots.register({ name: '插槽名', id, order }, Component))
```

## A.3 必备命令

| 目的 | 命令 |
|---|---|
| 从源码启动 Web | `pnpm dsh web` |
| 带本地插件启动 | `pnpm dsh web --patch ./scratch-plugin/cordis.yml` |
| 看组合树 | `dsh --profile <name> --dump-config` |
| 装插件 | `dsh plugin --profile <name> add <包名/路径>` |
| 卸插件 | `dsh plugin --profile <name> remove <包名>` |
| 跑测试 | `pnpm run test` |
| 覆盖率门禁 | `pnpm run test:coverage` |
| 质量门禁 | `pnpm run constraints && pnpm run typecheck && pnpm run lint` |

## A.4 判断口诀

| 我要做的事 | 用什么 |
|---|---|
| 让模型能做某事 | 工具 `ctx.tools.register` |
| 让用户能做某事 | 命令 `ctx.commands.register` |
| 改/拦别人的行为 | 事件 `ctx.on`（waterfall） |
| 观察/审计 | 事件 `ctx.on`（emit） |
| 给别人复用我的能力 | 服务 `Service` 子类 |
| 在界面上显示 | 插槽 `ctx.slots.register` |
| 让用户改我的配置 | Config + 设置卡片 |
| 管理外部资源 | `ctx.effect(() => { ...; return () => 清理 })` |

## A.5 三条最容易忘的

1. ⚠️ 插件没反应 → 日志里找 `pending (waiting for service: ...)`
2. ⚠️ 函数插件**绝不能**有 `export default`
3. ⚠️ 未声明的服务用 `ctx.get('name')`，**不要** `ctx.name`

---

# 附录 B 真实范本清单（照着抄最快）

> 全部路径相对于仓库根。主文件行数为主 `src/index.ts` 的行数，「src 总量」为该包 `src/` 下所有 `.ts/.tsx` 行数之和。（行数对基线 `dsh-v0.2.2-alpha.2` 逐个实测，**四个数在 rc.3 上重测未变**。复现：`wc -l <仓库>/<路径>/src/index.ts`，总量用 `find <仓库>/<路径>/src -type f \( -name '*.ts' -o -name '*.tsx' \) | xargs wc -l | tail -1`。）

## B.1 最小可运行（学习包骨架）

| 包 | 路径 | 主文件 | src 总量 | 用途 |
|---|---|---|---|---|
| `@deepseek-ai/dsh-brand` | `packages/util/brand` | 39 | 39 | 最小非 UI 包 |
| `@deepseek-ai/dsh-client-ui-brand-official` | `packages/client/ui-brand-official` | 7 | **49** | **最小 UI 插件**（首选范本） |
| `@deepseek-ai/dsh-subagent-spawn-in-process` | `packages/subagent/subagent-spawn-in-process` | 59 | 59 | 最小能力 Provider（⚠️ `0.2.1-alpha.2` 的 subagent 重构使其由 70 缩到 61；**`0.2.1-alpha.4` 再缩到 59**，故上表两个数已由 61/61 更正为 **59/59**） |
| `@deepseek-ai/dsh-agent-tool-presentation` | `packages/core/agent-tool-presentation` | 72 | 72 | 最小 `apply` + config（⚠️ **`0.4.0-alpha.1` 已整包移除**，见 `05` 坑 P35） |

## B.2 工具插件

| 包 | 路径 | 教什么 |
|---|---|---|
| `@deepseek-ai/dsh-tool-ask-user` | `packages/interaction/tool-ask-user` | **最小工具 + 对象输出 schema**（首选） |
| `@deepseek-ai/dsh-tool-todo` | `packages/todo/tool-todo` | 工具 + **必填** Config 字段 |
| `@deepseek-ai/dsh-tool-bash` | `packages/shell/tool-bash` | 工具 + Config + 卡片 + 审批升级（**进阶首选**） |
| `@deepseek-ai/dsh-tool-fs` | `packages/fs/tool-fs` | diff 卡片 |

## B.3 命令插件

| 包 | 路径 | 教什么 |
|---|---|---|
| `@deepseek-ai/dsh-command-compact` | `packages/compaction/command-compact` | **全生命周期最清晰的命令插件**（首选） |
| `@deepseek-ai/dsh-command-feedback` | `packages/feedback/command-feedback` | 命令 + 反馈通道 |
| `@deepseek-ai/dsh-command-goal` | `packages/goal/command-goal` | 命令 + 会话目标 |

## B.4 配置 / 设置

| 包 | 路径 | 教什么 |
|---|---|---|
| `@deepseek-ai/dsh-tool-terminal` | `packages/terminal/tool-terminal` | 数值范围校验（`.min/.max/.step`） |
| `@deepseek-ai/dsh-web-search-deepseek` | `packages/web/web-search-deepseek` | **Config 与设置卡 Host 半侧打通**（首选） |
| `@deepseek-ai/dsh-client-ui-theme` | `packages/client/ui-theme` | 长驻设置命名空间 + schema |

## B.5 UI 插件

| 包 | 路径 | 教什么 |
|---|---|---|
| `@deepseek-ai/dsh-client-ui-brand-official` | `packages/client/ui-brand-official` | **最小 UI 插件**（首选） |
| `@deepseek-ai/dsh-client-ui-plan` | `packages/client/ui-plan` | 单一功能 UI 插件 |
| `@deepseek-ai/dsh-client-ui-jobs` | `packages/client/ui-jobs` | 后台任务卡片 |
| `@deepseek-ai/dsh-client-ui-theme` | `packages/client/ui-theme` | UI + 设置行 + locale + store + CSS |
| ~~`@deepseek-ai/dsh-client-ui-settings-plugins`~~ | ~~`packages/client/ui-settings-plugins`~~ | **✅ 2026-11-22：`0.2.3-alpha.1` 起该包与 `dsh-client-ui-settings-plugin-inventory` 一并移除**，插件页与配置卡片统一由下面的 `ui-plugin-manager` 承担；旧插槽 `settings.plugins.tab` 同时消失（新键为 `plugins.tab`） |
| `@deepseek-ai/dsh-client-ui-plugin-manager` | `packages/client/ui-plugin-manager` | **插件页 + 配置插槽宿主**（`plugins.item` / `plugins.bundle.config` / `plugins.row.config`）（首选） |
| `@deepseek-ai/dsh-client-ui-slots` | `packages/client/ui-slots` | 插槽注册表核心（非 React） |
| `@deepseek-ai/dsh-client-ui-renderer` | `packages/client/ui-renderer` | React 渲染器（唯一的 `useSyncExternalStore` 宿主） |
| `@deepseek-ai/dsh-client-modules` | `packages/client/modules` | `dsh.client` 扫描与 boot 图 |

## B.6 终端家族（capability seam 三角色标准范本）

| 包 | 路径 | 角色 |
|---|---|---|
| `@deepseek-ai/dsh-terminal` | `packages/terminal/terminal` | Service Definition（`ctx.terminals`） |
| `@deepseek-ai/dsh-terminal-bash` | `packages/terminal/terminal-bash` | Service Provider（PTY 后端） |
| `@deepseek-ai/dsh-tool-terminal` | `packages/terminal/tool-terminal` | Consumer（6 个工具） |

## B.7 新增包的整体模板

| 包 | 路径 | 说明 |
|---|---|---|
| `@deepseek-ai/dsh-tools` | `packages/core/tools` | 官方指定的 "copy from" 模板（`adding-a-package.zh.md:9-21`） |
| `@deepseek-ai/dsh-web-app` | `packages/bundle/web-app` | **客户端登记模板**（`dsh.bundle.patch` + 浏览器 roster） |

---

# 附录 C 核心服务名速查表

> **完整清单**：`docs/capability-seams.zh.md`（含每个服务的所属包、实现、消费方、配套插件）。官方明确要求**不要维护另一份静态清单**，以生成的区块为准。
> **角色**：`seam` = 可替换能力（有 Provider）；`core` = 主干服务；`bundle` = 由组合包提供的唯一实例。

## C.1 插件作者最常用的 12 个

| ctx 键 | 角色 | 用途 |
|---|---|---|
| `ctx.tools` | core | 工具注册表与**根注册表挂载点**（`register` / `include` / `get` / `getAll` / `setRoot` / `execute`；**执行本体在 `dsh-tool-registry-native` / `-ptc` 插件里**，`0.2.2-alpha.2` 起 `dsh-tools` 不再自带执行配置；`0.2.3-alpha.3` 起 `setExecutor` / `resolve` / `schemas` / `definitions` 已删除） |
| `ctx.commands` | core | 人类命令注册表 |
| `ctx.systemPrompt` | core | 系统提示词组装注册表 |
| `ctx.llm` | **seam** | LLM 适配器注册表 |
| `ctx.shell` | **seam** | Bash 执行器 |
| `ctx.fs` | **seam** | 文件系统提供方 |
| `ctx.subprocess` | **seam** | 子进程 |
| `ctx.terminals` | **seam** | 持久 PTY 会话注册表 |
| `ctx.settings` | **seam** | 用户设置 |
| `ctx.storage` | **seam** | 非会话存储枢纽 |
| `ctx.jobs` | **seam** | 后台作业注册表 |
| `ctx.approval` | **seam** | 审批 |

## C.2 会话与 agent 相关

| ctx 键 | 角色 | 用途 |
|---|---|---|
| `ctx.agents` | core | Agent 服务 |
| `ctx.agentLoop` | bundle | 唯一的具体循环插件（⚠️ **`0.4.0-alpha.2` 起不再暴露 `ctx.agentLoop.create()`**：建 / 恢复 / 导入会话改用 `ctx.agents.create({ sessionId, agentOptions, meta })` / `resume(...)` / `createFromData(...)`，返回 `AgentHandle`（`handle.agent` / `await handle.dispose()`）—— `packages/core/agent/src/index.ts:374,390,406`；本插件只保留 `setFactory` 注册默认 factory（`:207`），且须在 `inject` 里加 `agents`） |
| `ctx.agentPresets` | core | 按会话的 agent 组合 |
| `ctx.sessions` | core | 内存会话存储 |
| `ctx.sessionPersistence` | **seam** | 持久会话持久化 |
| `ctx.sessionQuery` | **seam** | 会话读取、追踪与过滤（⚠️ **`0.4.0-alpha.2` 起搜索改走 `ctx.sessionSearch`**） |
| `ctx.sessionSearch` | **seam** | **会话搜索（`0.4.0-alpha.2` 新增）**：内容搜索统一入口（`packages/session-search/session-search/src/index.ts:76`）；一元 `session/search` Remote 已移除，改 `searchStream`（`packages/api/session-controller/src/client/contract/sessions.ts:137`） |
| `ctx.sessionProjections` | core | 会话投影单元 |
| `ctx.compaction` | **seam** | 压缩 |
| `ctx.skills` | **seam** | Skill 提供方注册表 |
| `ctx.subagents` | **seam** | Subagent 提供方与延续服务（⚠️ **`0.2.1-alpha.2` 起方法名收窄**：`startActivation()` 取代 `start()` / `startContinuable()`；`drainChildren()` / `drainDescendants()` 取代 `drainContinuable*`；新增 `waitForChildren()`，6 个 `Continuable*` / `*Descriptor*` 类型删除 —— 详见 `13-version-history.md` §2） |
| `ctx.userQuestions` | **seam** | 人类问答 |
| `ctx.workflowEngine` | **seam** | 工作流脚本引擎（⚠️ **`0.4.0-alpha.1` 已随 `dsh-workflow` 家族整包移除**，见 `05` 坑 P35） |

## C.3 Web / UI 相关

| ctx 键 | 角色 | 用途 |
|---|---|---|
| `ctx.web` | **seam** | Web 访问提供方注册表 |
| `ctx.webServer` | core | HTTP 路由注册 |
| `ctx.clientModules` | core | 客户端插件图宿主 |
| `ctx.sandbox` | **seam** | 进程沙箱 |
| `ctx.credentials` | **seam** | 凭据 |
| `ctx.attachments` | **seam** | 持久二进制附件存储 |
| `ctx.webhookRuntime` | core | Webhook 规则运行时 |
| `ctx.remoteAccess` | core | 远端访问（浏览器 Peer 连接）。**`0.2.1-alpha.3` 新增**，随新官方包 `@deepseek-ai/dsh-api-remote-access`；声明处为 `super(ctx, 'remoteAccess')` —— 宿主侧 `packages/api/remote-access/src/index.ts:135`、客户端侧 `packages/api/remote-access/src/client/mount.ts:92`。⚠️ 本区间服务面**只增不减**（移除数 0） |

**怎么选**：要「替换实现」→ 找 `seam` 行；要「新增能力」→ 自建三件套；要「消费」→ 直接 `inject` 已存在的服务。

---


---

