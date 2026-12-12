# AI 工具规范注册表（69 条来源 · 68 工具 · 四层矩阵 · 分层检测方式）

> 口径说明：**69 条注册记录 = 68 个工具**，差额来自 Kimi 一家登记 3 条（kimi / kimi-work / kimi-code，覆盖桌面/办公/CLI 三形态）。与 registry.mjs 的 `id` 计数一致。

> 权威来源文档，供「AI任务项目管理专家」「Token用量优化专家」与「Token看板」SKILL 共用同步。
> 收录判据：**该工具是否在本机留下可读的工作记录 / 用量日志**（云端为主但无本地落盘的仅登记不采集）。
> 状态约定：`ready`（字段已验证参与采集）/ `probe`（路径与格式已登记、字段待 doctor 核对）/ `cloud-only`（云端为主，本地无数据）。

## 分层检测方式（核心方法论）

| 层 | 工具形态 | 数据存储 | 检测方式 |
|----|---------|---------|---------|
| A 国外 CLI/Agent | 终端运行时 | 本地 JSONL/历史文件 | 直接只读扫描 JSONL，字段规整 |
| B 国外 IDE/编辑器 | IDE 插件/独立编辑器 | 部分加密存储 | 探测目录 + 确认可读方式，必要时降级 |
| C 国产工具 | Electron/Chromium 客户端 | sqlite + IndexedDB LevelDB + 特殊路径 | sqlite 只读直查（mode=ro）；LevelDB 需解压（Snappy，strings 读不到中文）；按"元数据 + 行为痕迹"两层采集 |
| D 云端/垂直 | 云端平台 | 云端为主 | 登记路径占位，标注 cloud-only，不误判无数据 |

**三条铁律**：
1. 拿不到正文的工具不判定"无数据"——正文在服务端时按元数据 + 行为痕迹采集。
2. sqlite 库（千问 agents.db、Trae database.db 等）客户端运行中也可只读查询。
3. 登记 ≠ 实现：probe 状态只登记路径/格式，doctor 全量核对后再升 ready，不写死解析。

## A. 国外 CLI/Agent 类（13 个）

| 工具 | 记录目录（只读） | 检测要点 | 状态 |
|------|-----------------|---------|------|
| Claude Code | `~/.claude/projects/**/*.jsonl` | 会话 ID = 文件名；message.usage 四类 Token | ready |
| OpenAI Codex CLI | `~/.codex/sessions/`、`~/.codex/history.jsonl` | 含 Desktop/CLI 会话与归档 | probe |
| Gemini CLI | `~/.gemini/`、`~/.gemini/tmp/` | 会话历史、checkpoint | probe |
| Aider | `~/.aider.chat.history.md` | git 提交关联 | probe |
| Cline | 项目内 `.cline/`、`~/.cline/` | VS Code 插件任务计划 | probe |
| Roo Code | 项目内 `.roo/`、`~/.roo/` | Cline 分支多模式 | probe |
| Kilo Code | 项目内 `.kilo/`、`~/.kilo/` | VS Code 开源 Agent | probe |
| OpenCode | `~/.local/share/opencode/`、`~/.opencode/` | 开源终端 Agent（sst/opencode） | probe |
| OpenHands | `~/.openhands/`、`.openhands/` | 开源可自托管 | probe |
| SWE-agent | `~/.swe-agent/` | Princeton 工单式 | probe |
| Warp 终端 Agent | `~/.warp/` | 终端 IDE | probe |
| Codeium CLI / Windsurf | `~/.codeium/`、`~/.windsurf/` | Agent 清单式编辑器 | probe |
| DeepSeek Harness（dsh） | `~/.dsh/`、`~/.config/dsh/` | DeepSeek 开源 Agent harness（2026-08 MIT，Cordis"一切皆插件"），桌面端+CLI 双形态 | probe |

## B. 国外 IDE/编辑器类（8 个）

| 工具 | 记录目录（只读） | 检测要点 | 状态 |
|------|-----------------|---------|------|
| Cursor | `~/.cursor/` | 部分数据在 VS Code 加密存储，需确认可读方式 | probe |
| GitHub Copilot | `~/.config/github-copilot/`、`~/.copilot/` | 待确认本地明细 | probe |
| JetBrains AI Assistant | JetBrains 配置目录 | IDE 全家桶原生 AI | probe |
| Tabnine | `~/.tabnine/` | 企业私有化 | probe |
| Amazon Q Developer | `~/.aws/amazonq/`、`~/.aws-q/` | AWS 生态 | probe |
| Zed 编辑器 | `%LOCALAPPDATA%\Zed\`、`~/.local/share/zed/` | Rust 原生 | probe |
| Continue（VS Code 插件） | `~/.continue/` | 开源 AI 结对 | probe |
| Sourcegraph Cody | 云端为主，本地仅缓存 | 大型仓库理解 | cloud-only |

## C. 国产工具类（30 个）

| 工具 | 记录目录（只读） | 检测要点 | 状态 |
|------|-----------------|---------|------|
| WorkBuddy | `~/.workbuddy/`、工作区 `.workbuddy/memory/` | sqlite + JSON 索引直接读 | ready |
| CodeBuddy（CLI/IDE） | `~/.codebuddy/projects/<工作区>/*.jsonl` | 与 WorkBuddy 同源 CLI | probe |
| 豆包（桌面版） | `%LOCALAPPDATA%\Doubao\...\agent_mode\workspace\.sessions\<雪花号>\agents\*\system\` | trajectory.jsonl + assignment.md；**普通聊天正文不在本地** | probe（实测命中） |
| 豆包工作（DoubaoWork） | `%LOCALAPPDATA%\Doubao\...\Default\.doubaowork\` | 工作模式采集目录 | probe（实测命中） |
| 千问办公（QwenWorkCN） | `%USERPROFILE%\.qwenworkcn\`；`%APPDATA%\QwenWorkCN\data\agents.db`（38 表） | sqlite 直读，信息量最大 | probe（实测命中） |
| 千问桌面（通义改版） | `%APPDATA%\tongyi`、`%APPDATA%\Qianwen` | 正文在服务端，本地仅元数据 | probe |
| Trae（Trae CN / TRAE SOLO） | `%APPDATA%\Trae CN\ModularData\ai-agent\database.db`；`~\.trae-cn\memory\projects\<路径编码>\` | SQLite 只读查询；项目记忆按绝对路径编码隔离 | probe（实测命中） |
| 通义灵码（Qoder） | IDE 插件数据目录 | 阿里 10 万+文件索引 | probe |
| QoderWork CN | `%APPDATA%\QoderWorkCN`（待实测） | Qoder 办公形态 | probe |
| 文心快码 Comate | `~/.comate/`、IDE 插件目录 | 百度智能云集成 | probe |
| CodeGeeX | `~/.codegeex/`、IDE 插件目录 | 智谱开源 | probe |
| MarsCode（豆包） | 云端 IDE + 本地插件缓存 | 字节跳动 | cloud-only |
| Kimi Code / Work | CLI + VS Code 插件本地目录 | 月之暗面，国内直连 | probe |
| Cherry Studio | `%APPDATA%\CherryStudio`（Chromium 客户端） | IndexedDB LevelDB，需解压 | probe |
| 秒哒（百度） | 云端为主 | 无代码平台 | cloud-only |
| ZCode | `~/.zcode/`（待实测） | 智谱系 CLI | probe |
| WPS 灵犀 | `%APPDATA%\Kingsoft\`（待实测） | WPS AI 办公协同 | probe |
| 飞书 aily | `%APPDATA%\LarkShell\` 或飞书数据目录（待实测） | 字节飞书 AI 助手 | probe |
| 纳米 Work | 路径待实测（probe） | 360 系办公 Agent | probe |
| 库库 AI | 路径待实测（probe） | 国产办公 Agent | probe |
| Skywork | 路径待实测（probe） | 天工系 Agent | probe |
| 商汤小浣熊 | 路径待实测（probe） | 商汤办公 Agent | probe |
| MiniMax Code | `~/.minimax/` 或 CLI 数据目录（待实测） | MiniMax 编程 Agent | probe |
| Marvis | 路径待实测（probe） | 国产 Agent 工具 | probe |
| AutoClaw | 路径待实测（probe） | 国产 Agent 工具 | probe |
| TeleAgent | 路径待实测（probe） | 国产 Agent 工具 | probe |
| 有道龙虾 | 路径待实测（probe） | 网易有道系 Agent | probe |
| EasyClaw | 路径待实测（probe） | 国产 Agent 工具 | probe |
| AiPy | 路径待实测（probe） | 国产 Agent 工具 | probe |
| Loomy | 路径待实测（probe） | 国产 Agent 工具 | probe |

## D. 云端/垂直类（17 个，cloud-only 为主）

| 工具 | 厂商 | 类型 | 本地数据情况 | 状态 |
|------|------|------|-------------|------|
| Devin / Devin Desktop | Cognition | 自主 AI 工程师 | 云端执行为主，本地仅任务同步缓存 | probe |
| Augment Code | Augment | 千亿级代码库上下文 | 本地索引 + 云端执行 | probe |
| Replit Agent | Replit | 云端一句话生成应用 | 云端为主 | cloud-only |
| Factory AI | Factory | 企业级虚拟研发团队 | 云端平台 | cloud-only |
| Bolt.new | StackBlitz | 浏览器内全栈生成 | 云端为主 | cloud-only |
| v0 | Vercel | UI 组件/前端生成 | 云端为主 | cloud-only |
| Lovable | Lovable | 含后端产品级生成 | 云端为主 | cloud-only |
| CodeRabbit | CodeRabbit | PR 自动化审查 | PR 元数据可读 | probe |
| Qodo | Qodo | AI 测试生成 | 云端为主 | cloud-only |
| Sourcery | Sourcery | 实时重构建议 | IDE 插件本地缓存 | probe |
| Snyk Code | Snyk | 语义级安全扫描 | 本地扫描缓存 | probe |
| Semgrep Assistant | Semgrep | 规则库 + AI 修复 | 本地规则 + 云端分析 | probe |
| SonarQube | SonarSource | 质量门禁 | **本地服务，数据最全** | probe |
| Gemini Code Assist | Google | IDE 编码助手（区别于 Gemini CLI） | IDE 插件本地缓存 | probe |
| Codestral | Mistral | 代码生成模型/API | 云端 API | cloud-only |
| Framer AI | Framer | 设计稿转网站 | 云端为主 | cloud-only |
| Durable | Durable | 对话式小商业站点 | 云端为主 | cloud-only |

## 汇总

| 层 | 数量 | ready | probe | cloud-only |
|----|------|-------|-------|-----------|
| A 国外 CLI/Agent | 13 | 1 | 12 | 0 |
| B 国外 IDE/编辑器 | 8 | 0 | 7 | 1 |
| C 国产工具 | 30 | 1 | 24 | 5 |
| D 云端/垂直 | 17 | 0 | 6 | 11 |
| **合计** | **69 条（68 工具）** | **2** | **49** | **17** |

## 参考实现

- 豆包工作采集器：`github.com/alibaba/loongsuite-pilot`
- 公开技术资料：豆包/千问/Trae 数据路径实测见 skillmd.com（桌面 AI 客户端取证技能文档，2026-11 收录）
- 豆包 UI 只读读取：`github.com/wenboqiu/AgentHub`
- Trae 数据库路径：Trae 官方论坛（ModularData/ai-agent）
- 用量统计参考：tokenrank（18 adapter）、TokenTracker（国内工具 SQLite 单库）
