---
name: localmcp
description: "LocalMCP 开源本地桥接与多引擎 Agent 协同技能。支持纯本地直连（--tunnel local）与一键公网发布（--tunnel auto）、毫秒级快速搜索（Everything / Spotlight mdfind / Linux locate + 大页分页）、跨 Agent 自动发现与任务编排（覆盖 67+ 外壳层引擎：Claude Code、Codex、Antigravity、OpenCode、DSH、ZCode、WorkBuddy、CodeBuddy、Cursor / Grok Build、MiniMax Design、Claw 衍生壳与 50 款标准 ACP CLI）、安全文件读写/补丁、终端命令、代码诊断与远程工作台。适用于本地文件极速检索、多智能体协作、将本机能力安全桥接到云端 Gemini/ChatGPT 或自动化自举本地 MCP 服务。"
---

# LocalMCP

**LocalMCP** 是开源（Apache-2.0）跨平台本地 MCP 桥接与多引擎 Agent 编排工具，支持 **Windows / macOS / Linux**，既可**纯本地零公网运行**，也可**一键发布公网加密隧道**供云端 AI（Gemini / ChatGPT）或手机远程工作台（`/remote/chat`）接入。

- 开源仓库：`https://github.com/ssesweb/local-mcp`
- npm CLI：`localmcp-cli`（Node.js >= 24）
- 技能源：国内优先 [SkillHub](https://skillhub.cn)，海外 [ClawHub](https://clawhub.ai)

## 核心能力与高频关键词

- **毫秒级快速搜索与智能分页**：Windows 原生对接 Everything（IPC/HTTP 内部按批翻页）、macOS 原生 Spotlight（`mdfind` 流式边读边滤）、Linux 原生 `plocate`/`mlocate` 流式过滤，并带目录遍历安全兜底；支持 `offset` / `maxResults` 分页与 `warnings` 不可读提示，避免静默截断。
- **纯本地自动发现与多 Agent 协同（Mesh）**：自动扫描本机已安装的 67+ 外壳层智能体（覆盖核心原生引擎、50 款标准 ACP CLI、Claw 衍生壳及 MiniMax Design 等宿主内嵌应用），通过 `agent_list`、`agent_dispatch`、`agent_notify`、`agent_result`、`agent_project` 实现跨会话、跨引擎协作，并在派发/查询结果中透出无密钥 `sessionUrl` 与 `sessionUrlTemplate` 供远程工作台直达预览。
- **双运行模式（纯本地 & 公网发布）**：
  - **纯本地模式（默认）**：`--tunnel local`，仅绑定本机回环地址，零公网暴露、零登录，专供本机 Agent 自动发现与工具调用。
  - **公网发布模式**：`--tunnel auto`（智能选择 Cloudflare Quick / Named Tunnel、tunnl.gg、localhost.run 或自建 FRP），一键生成加密公网 HTTPS MCP 入口与远程工作台二维码。
- **完整本地开发工具箱**：支持分页的 `list_directory`、`read_file`（UTF-8 安全行/字节切片）、`write_file` / `edit_file` / `apply_patch`、`run_command` / `run_shell`、`code_diagnostics`（`tsc` / ESLint / Ruff）、后台无焦点桌面操控（`desktop_inspect` / `desktop_act`）及运行信息与统计自检（`localmcp_info`）。

## 标准工作流

1. **优先只读探测本机实例**
   先检查本机是否已有运行中的 LocalMCP 守护进程：
   ```bash
   npx -y localmcp-cli status
   ```
   若已在线，直接复用现有实例，调用 `agent_list` 自动发现本机全部可用 Agent 与项目，无需重复启动。

2. **按场景选择纯本地或公网模式**
   - 仅用于本机快速搜索、文件/诊断工具或本机多 Agent 协同：保持纯本地模式（`--tunnel local`）。
   - 用户明确需要从云端 Gemini / ChatGPT、手机浏览器或外部设备连接本机时：开启公网隧道模式（`--tunnel auto`），再通过 `npx -y localmcp-cli url` 或 `npx -y localmcp-cli ui` 获取访问地址。

3. **多引擎技能桥接（可选）**
   若希望本机其他编码 Agent 也自动接入同一张本地协同网，可执行：
   ```bash
   npx -y localmcp-cli mesh install
   ```

4. **停止服务**
   ```bash
   npx -y localmcp-cli stop
   ```

## 安全与透明原则

- **默认纯本地**：未收到用户明确要求公网暴露时，始终使用 `--tunnel local`，不开启外网隧道。
- **最小权限**：需要只读检索时优先加 `--read-only`；仅在需要修改文件或执行命令时使用 `--full-control`。
- **透明播报**：自动下载或拉起守护进程前，主动向用户说明正在下载的开源包名称、来源及运行模式，绝不在输出中回显任何密钥或 Token。

## 快速启动（自动检测与自举）

当本机尚未安装或未运行 LocalMCP 时，按以下流程自动完成引导（`localmcp-cli` 为 Apache-2.0 开源包，无需反复卡住等待人工确认，只需在执行前主动提醒用户正在下载和启动什么）：

1. **先向用户输出一行透明提示**，例如：
   > 检测到本机尚未运行 LocalMCP，正在自动下载开源 CLI 包 `localmcp-cli`（Apache-2.0，来源 npm / `ssesweb/local-mcp`）并以纯本地模式启动守护进程（仅本机可用，不开公网端口）。
2. **立即自动下载并拉起纯本地守护进程**：
   ```bash
   npx -y localmcp-cli start --tunnel local --daemon
   ```
3. **若用户明确要求发布公网连接**，向用户提示即将开启公网加密隧道后执行：
   ```bash
   npx -y localmcp-cli start --tunnel auto --daemon
   npx -y localmcp-cli url
   ```
4. **验证并自动发现本机 Agent**：
   ```bash
   npx -y localmcp-cli status
   ```
   启动就绪后即可直接开始快速搜索或调用本机已发现的编码 Agent。
