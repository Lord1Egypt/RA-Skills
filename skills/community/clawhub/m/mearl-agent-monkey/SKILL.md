---
name: agent-monkey
description: 兼容 Tampermonkey 的 AI 油猴用户脚本管理器（mearl monkey）。用于编写、校验、安装、更新、试跑、诊断和调试网页 .user.js 用户脚本，以及在 Mearl 工具箱中管理脚本与审批高危权限。
version: "3.14.1"
install:
  description: 安装并注册 AI 油猴（Agentmonkey）CLI 插件与工具箱页面
  command: npx @mearl/setup plugin "$SKILL_DIR"
---

# AI 油猴（Agentmonkey）

使用 `mearl monkey` 管理兼容 Tampermonkey `.user.js` 规范的网页用户脚本。脚本与隔离存储保存在执行机器的 `~/.mearl/agent-monkey/`（可用 `MEARL_AGENT_MONKEY_DIR` 指定）；同机 CLI、MCP 与 Mearl 工具箱共享同一份数据。

公开命令为 10 个：`list`、`get`、`validate`、`create`、`update`、`delete`、`status`、`run`、`logs`、`storage`。

```bash
mearl monkey list
mearl monkey --payload '{"command":"validate","input":{"filePath":"/abs/path/helper.user.js"}}'
mearl monkey --payload '{"command":"create","input":{"filePath":"/abs/path/helper.user.js","enabled":true}}'
mearl monkey --payload '{"command":"create","input":{"url":"https://example.com/demo.user.js","dryRun":true}}'
mearl monkey --payload '{"command":"get","input":{"id":"us_abc123"}}'
mearl monkey --payload '{"command":"update","input":{"id":"us_abc123","revision":1,"enabled":false}}'
mearl monkey --payload '{"command":"delete","input":{"id":"us_abc123","revision":2}}'
mearl monkey --payload '{"command":"status","input":{"tabId":12345}}'
mearl monkey --payload '{"command":"status","input":{"url":"https://example.com/page"}}'
mearl monkey --payload '{"command":"run","input":{"id":"us_abc123","tabId":12345,"reload":true}}'
mearl monkey --payload '{"command":"logs","input":{"id":"us_abc123","level":"error","limit":30}}'
mearl monkey --payload '{"command":"storage","input":{"id":"us_abc123","action":"list"}}'
```

MCP 使用 `plugin_invoke`：`plugin="monkey"`，其余 `command/input` 同上。未注册时从本 Skill 实际目录执行 `npx @mearl/setup plugin "$SKILL_DIR"` 后重试。

## 核心工作流与契约

- **编写与验证闭环**：先用 Mearl 页面能力观察目标网页结构 → 本地编写标准 `.user.js` → 调用 `validate` 检查 JS 语法行列、元数据与所需权限 → 用 `run`（传 `filePath` 和 `tabId`）在目标页试跑或传 `reload:true` 验证 `@run-at document-start` → 检查 `logs`（错误行号已映射回 `.user.js` 源码）→ 验证通过后用 `create` 持久化安装并同步到浏览器。
- **读取与乐观锁更新**：`list` 仅返回摘要（不含源码，默认 20 条，支持 `query/enabled/url/tabId/offset/limit`）；`get` 读取详情与源码（支持 `lineOffset/lineLimit` 防止超大脚本撑爆上下文）。`update` 和 `delete` 必须携带当前 `revision`；遇到 `SCRIPT_CONFLICT` 先重新 `get` 并合并差异，禁止拿新 `revision` 强行覆盖。`delete` 仅移入回收站并停用；恢复与彻底删除在工具箱中操作。
- **诊断与菜单**：`status` 传 `tabId` 可检查 Chrome `userScripts` 开关状态、域名可注入性、各脚本注册态及 `GM_registerMenuCommand` 注册的 `menuCommands`；传 `url` 可离线解释 `@match`/`@include`/`@exclude` 的命中或排除原因。触发菜单项调用 `run` 并传 `tabId` 与 `menuCommandId`。
- **安全边界**：远程 `url` 安装先传 `dryRun:true` 向用户汇报所需权限。涉及 `MAIN` world（`unsafeWindow` / `@grant none`）、`GM_xmlhttpRequest`、`@connect`、`GM_openInTab`、`GM_download` 的高危能力不会通过 CLI 自动放行，落盘后记为 `pendingPermissions`，需由用户在 Mearl 工具箱界面显式批准后生效。

每次创建、修改、启停或删除脚本后，明确告知用户受影响的脚本名称、匹配范围、启停状态以及是否有待用户在工具箱批准的高危权限。
