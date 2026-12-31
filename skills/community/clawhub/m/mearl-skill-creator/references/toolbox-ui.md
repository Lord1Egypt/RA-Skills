# 工具箱页面规范

仅在需要在浏览器扩展中提供独立界面时读取（普通命令插件不声明 `toolbox`）。Python 入口使用同结构模块级 `toolbox` dict，共享相同页面 RPC 与 JSON 协议。

## `toolbox` 声明与命令白名单

页面文件置于 Skill 目录内，注册时由 Mearl 打包并通过 sandbox iframe 加载（无需本地 HTTP 服务；入口 HTML 引用的本地样式/脚本/媒体自动内联，框架工程先产出静态 HTML 设为 `entry`）。

```js
export const toolbox = {
  version: 1,
  displayMode: 'both', // 'popup' | 'tab' | 'both'（默认）
  title: '工作区笔记',
  description: '整理工作区笔记',
  icon: 'notebook-pen',
  locales: { en: { title: 'Workspace Notes', description: 'Organize notes for a workspace' } },
  agent: { skill: 'notebook-skill', layout: 'workspace' }, // 可选
  page: { type: 'sandbox', runtime: 'preact', entry: 'assets/toolbox/index.html', commands: ['list', 'create', 'delete'] },
  order: 100, // 可选 0-10000，默认 100
};
```

- **元信息**：`title` 1–80 字符、`description` ≤240 字符（`locales` 按 `en`/`zh_CN` 覆盖）；`icon` 支持内置短横线名（≤40 字符）、SVG 源码（推荐 `currentColor` 单色 SVG 以继承主题色）、Data URL 或 HTTP(S) 图片（≤32768 字符，不支持相对路径与带凭据 URL）。
- **展示模式、URL 拦截与运行时**：`displayMode` 为 `popup`（隐藏全屏按钮）、`tab`（直开独立页）或 `both`。非 `popup` 工具可声明 `urlHandlers`（最多 4 条 `{ pathSuffix, queryParam? }`），打开匹配复合后缀（如 `.user.js`）的 `http(s)` 链接时自动跳至该工具独立页并传目标地址（默认参数 `url`，用户可用 `mearl_raw=1` 绕过）。复杂无构建页面可声明 `page.runtime: 'preact'`，宿主注入固定 Preact/Hooks/HTM 到 `window.mearl.ui`（`ui.version` 仅只读诊断）。
- **宿主重型交互组件（`page.components`）**：按需声明（不依赖 `preact`，单页最多同时挂 8 个实例），由宿主覆盖至 `anchor` 并复用滚动透传与 `<dialog>` 避让：
  - `'request-inspector'`：请求列表/详情/Mock 面板（动作 `upsertRequests`［`responseOverride: null` 清除单条、省略保留］/`setRequests`/`clearRequests`/`selectRequest`/`setFilterText`，回调 `setResponseOverride`/`removeResponseOverride`/`removeOverrideByApiName`/`removeAllOverrides`）；
  - `'json-tree'`：可搜索/编辑/Pin JSON 树（动作 `setData`）；
  - `'code-editor'`：语法高亮编辑器（动作 `setCode`/`openSearch`/`closeSearch`）。
  ```js
  const inspector = await window.mearl.mountComponent('request-inspector', {
    anchor: document.getElementById('inspector-slot'),
    key: 'main-inspector',
    props: { modificationEnabled: true, modifiedApis: [] },
    async onEvent(event) {
      if (event.type === 'setResponseOverride') {
        await window.mearl.invoke('mock-set', { requestId: event.requestId, modifiedData: event.modifiedData });
      }
    },
  });
  await inspector.dispatch({ type: 'upsertRequests', requests: batch });
  await inspector.update({ modifiedApis });
  await inspector.unmount();
  ```
- **`app.toolboxCommand` 与白名单**：仅页面内部使用的命令（如分块上传/读取、临时资源释放）用 `app.toolboxCommand(...)` 注册（不暴露给 CLI/SDK/MCP/跨插件 `app.invoke`），对 Agent 有独立业务价值的命令用 `app.command(...)`。**页面可调用的所有命令均须列在 `toolbox.page.commands` 白名单中**（`toolboxCommand` 未入白名单会导致加载失败）。
- **打包与热更新**：`entry` 须为相对 Skill 根目录的 HTML 路径；源文件 ≤16 MiB、打包后 ≤24 MiB（模块脚本须为无 `import` 的单文件）。打开/刷新工具页时按资源元数据增量重打包，改完页面直接刷新即可；仅首次新增插件或改入口路径需重新注册。

## 宿主桥接与 RPC 能力

页面先 `await window.mearl.ready()` 取 `{ locale, theme, title, query }`，并通过 `window.mearl.onContextChange(cb)` 响应语言/主题变化（切语言保留表单与进行中任务，不重载页面）。默认 CSP 禁止联网、表单提交、嵌套页与远程资源；业务命令用 `window.mearl.invoke(command, input)`，宿主能力统一走 `window.mearl.invoke('host.<能力>', input)`：

| 宿主能力 | 输入与约束 |
| --- | --- |
| `host.tab.active` | 无；返回当前窗口 HTTP(S) 活动页 `{ tabId, title, url }` 或 `null`（命令仍须校验并显式绑定 `tabId`） |
| `host.clipboard.read` | 无；仅用户触发时调用，返回 `{ type: 'image'\|'text', data }`（≤16 MiB） |
| `host.clipboard.writeText` / `writeImage` | `{ text }` 或 `{ data }`（PNG/JPEG/WebP data URL ≤16 MiB，JPEG/WebP 转原尺寸 PNG ≤1600 万像素，仅用户触发） |
| `host.directory.select` | 无；返回规范化绝对路径，取消返回 `null`（勿用浏览器 file input 模拟） |
| `host.link.open` | `{ url }`（HTTP(S) 链接） |
| `host.toast` | `{ message, type?: 'success'\|'error'\|'info', duration?: 1000..30000 }`（默认 3000ms；表单错误仍就近显示） |
| `host.task.start` / `get` / `cancel` / `list` / `events` / `result` / `diagnose` | `start`: `{ command, input, executionTimeoutMs?, idempotencyKey? }`；`get`/`cancel`: `{ taskId }`；`list`: `{ activeOnly?, cursor?, limit? }`；`events`: `{ taskId, cursor?, waitMs? }`；`result`: `{ taskId, index }`；`diagnose`: `{ taskId?, instanceId?, includeErrorMessages?, includeLocalPaths? }`（页面关闭继续执行，超时/退订不终止，取消调 `cancel`，可用 `window.mearl.waitTask`/`readTaskResult`/`listTasks`；服务重启将未完成标为 `interrupted` 不重放） |
| `host.model.capabilities` / `list` / `start` | `list`: `{ provider: 'codex' }`；`start`: `{ request, taskOptions? }` 并配合 `waitTask` |
| `host.state.get` / `getMany` / `list` / `transact` | `{ collection, ... }`（限已声明集合；`getMany` 传 `keys` 最多 128 键且 ≤1 MiB；实例/会话作用域传 `instanceId`） |
| `host.page.attach/get/list/send/detach/events/activation` | 页面实例操作，限定当前插件；订阅事件用 `window.mearl.subscribe('page', { instanceId, cursor? }, listener)` |

- **Agent 面板与 URL 状态**：仅声明 `toolbox.agent`（`skill`、默认 `layout: 'drawer'` 或 `'workspace'`，可选 `pageElementActions: false` 隐藏页面元素选择/评论入口）的插件可调用 `window.mearl.runAgentTask(prompt, { cwd, layout, anchor, key })`（≤16000 字符、仅用户明确触发，不随加载自动触发；`inline` 必传占位 `anchor` 与 ≤128 字符 `key`）、`setAgentPanelVisible(visible, { layout, anchor, key, cwd, context })` 和 `setAgentGuides(guides)`（1–6 项，每项含 `title`/`description`/`prompt` 与可选 `icon`，点击仅填入输入框不自动提交）。视图筛选状态用 `window.mearl.setQueryParam(name, value)`（短横线键名，`null` 删除，不写令牌/隐私/大数据）。

## 视觉与交互一致性

开始前参考当前环境 1–2 个同类工具页，沿用其密度、层级与反馈，不做成营销页或原生未调表单：

- **主题变量**：宿主注入 `data-mearl-theme="light|dark"`、根字号及 `--mearl-bg-primary`、`--mearl-bg-secondary`、`--mearl-toolbar`、`--mearl-text-primary`、`--mearl-text-secondary`、`--mearl-border`、`--mearl-bg-hover`、`--mearl-accent`、`--mearl-action-primary`、`--mearl-action-primary-hover`、`--mearl-action-primary-text`，优先使用；图标用 `currentColor`。
- **尺寸与布局**：保留根字号（正文 `0.75rem`、小标题 `0.875rem`），控件高 28–32 px、圆角 4–6 px、间距 8–12 px。分别设计 Popup（短表单默认一屏完成，外边距 12 px、不重复宿主标题、编辑区/列表 flex 内部滚动、主操作可见）与独立页（限制内容宽度），验收须覆盖短视口。
- **状态与验收**：表单带占位示例与就近错误提示；提交中防重复并显进度，失败保输入给下一步，原始诊断折叠展示。按真实规模验证分块上传与输入上限。**交付前须查看 Popup 窄窗与独立页在浅/深主题下的实际截图**（核对溢出、裁切、对比度与空/加载/错/成功态，DOM 测试不能替代；无浏览器时明确说明）。
