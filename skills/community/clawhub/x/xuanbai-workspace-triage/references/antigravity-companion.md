# Google Antigravity 原生侧边栏联动指南（Companion MCP App）

本技能可独立离线运行于任意支持 Agent Skills 的客户端；如果你同时使用 **Google Antigravity**，可进一步安装由 **玄白工坊（Xuanbai Studio）** 开源的原生 MCP App 插件 **Sidebar Colors (`antigravity-sidebar-colors`)**，把这套色标工作台直接嵌入 Antigravity 左右侧边栏。

## 原生插件核心特性
- **双断点原生工作台**：
  - 右侧边栏 (`aux_pane`)：44px 紧凑单行列表 + 悬浮选色微面板 + 一键写入并回读核验；
  - 左侧全屏 (`global`)：左分类预设导航 + 中间任务列表 + 右侧实时变更预览与任务检视器三栏布局。
- **零依赖单文件运行**：仅需 Node.js 18+，无需安装外部依赖包，支持 Windows / macOS / Linux。
- **安全合规官方通道**：全程使用 Antigravity 官方 `ConversationService` Connect-RPC，不注入客户端、不篡改程序文件、支持 50 步撤销与安全条件还原。

## 快速安装步骤
1. 从开源仓库获取发布包：`https://github.com/liyong1994221-collab/antigravity-sidebar-colors`
2. 解压至 Antigravity 插件目录 `~/.gemini/config/plugins/sidebar-colors/`；
3. 确认 `mcp_config.json` 指向 `${PLUGIN_ROOT}/dist/server.mjs`，重启或刷新 MCP 服务后，即可在侧边栏点击 **「任务色标」** 直接鼠标点选使用。

更多玄白工坊原创工具与文档：https://xuanbaislide.com
