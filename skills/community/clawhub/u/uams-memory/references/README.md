# UAMS —— 统一 AI 记忆系统（Universal AI Memory System）

> 一份工具包，教你怎么把"记忆"从「每个 AI 各写各的私有笔记」升级成「所有 AI 共享、可治理、可移植的公地」。
> 开箱即用：`scripts/init_uams.py` 一键初始化，`uams/` 是纯标准库引擎，各 AI 接入片段直接复制即用，也可用 MCP 一键接入主流 AI 客户端。

---

## 0. 这东西解决什么痛点

你频繁在多个 AI 之间切着干活（WorkBuddy / Claude / Codex / Trae / Kiro / DSH …）。原生记忆的坑：

| 痛点 | 原生记忆 | UAMS |
|---|---|---|
| 切到另一个 AI，要重喂背景和进度 | 必重喂 | 共享公地，需要时定向检索即可 |
| 切完"习惯/规矩"变了 | 各 AI 各记各的 | 全局偏好写进 UAMS，谁都读得到 |
| 记忆越写越脏、互相矛盾 | 无治理 | `supersedes` 替代、`source` 必填、审计日志 |
| 换机器/换人没法带走 | 绑死在某 AI 账号 | 本地文件 + 零依赖，clone 即跑 |

**一句话**：UAMS 把记忆从"某 AI 的私产"变成"所有 AI 共享的公地"，且自带治理，不会半年成一锅粥。

---

## 1. 核心概念（30 秒看懂）

- **工具无关**：靠 `--ai-identity` 路由。workbuddy 写的内容，换 claude 身份 `search` 照样读回。
- **三层记忆**：`global`（跨项目通用）/ `project-active`（当前项目）/ `project-archive`（归档，默认不检索）。
- **零依赖可移植**：引擎是纯 Python 标准库，无第三方包；记忆是本地 Markdown/JSON 文件。
- **人机双入口**：`UAMS_ENTRY.json`（机器读）+ `UAMS_ENTRY.md`（人/AI 读）定位根。
- **治理不腐化**：写入有硬校验 + `audit/` 日志（迁移/拒绝/策略决策）。

目录结构（初始化后）：入口文件 `UAMS_ENTRY.*` 放在 uams-root 的**上一级**（与引擎 `discover` 报告的位置一致），其余都在 uams-root 内。

```
<父目录>/                       # 这一层放"记忆地图"入口文件
├── UAMS_ENTRY.json / .md      # 记忆地图入口（discover 也报告这里）
└── <uams-root>/               # --uams-root 指向这里
    ├── uams/                  # 记忆引擎（纯标准库，零依赖）
    │   └── uams_memory.py   # 主 CLI 入口
    ├── memory/                # 实际记忆内容
    │   ├── global/            #   跨项目通用（偏好/规矩）
    │   └── workbuddy|claude|codex|trae|kiro|dsh/   # 各身份记忆
    ├── migration/             # 写源权威状态 + 迁移验收记录（勿手改）
    ├── index/                 # 检索索引（派生产物，可重建）
    ├── audit/                 # 治理审计日志
    └── .uams-write.lock       # 跨进程写锁（MCP 并发时用，自动清理）
```

---

## 2. 工具包内容

```
uams-memory/                  # 解压/安装后的根
├── SKILL.md                  # 技能入口（WorkBuddy 用）
├── scripts/
│   ├── init_uams.py          # 一键初始化：生成开箱即用的 uams-root
│   ├── mcp_server.py         # MCP stdio server（纯标准库，让 Claude Code/Cursor/Codex 一行接入）
│   └── selftest.py           # 沙盒自检，证明包可用
├── uams/                     # 记忆引擎（纯标准库，模块直接平铺在包下）
│   └── uams_memory.py        # 主 CLI 入口
├── assets/
│   ├── icon.png              # 市场头像（512×512）
│   ├── cover.png             # 市场封面图
│   ├── claude_claude_md.md   #   Claude 的 CLAUDE.md 片段
│   ├── generic_prompt.md     #   Codex/Trae/Kiro/DSH 通用指令
│   └── global_preferences.template.md  # 通用偏好模板（不含任何个人印记）
└── references/
    ├── README.md             # 本文件（主指南）
    ├── faq.md                # 常见问题 / 接已有根的安全性 / 已知边界
    ├── write-spec.md         # 写入规范速查（命令表+硬规则+示例）
    ├── competitor-comparison.md  # 竞品对照与选型
    └── MARKETPLACE.md        # 市场详情文案（维护者用）
```

> 引擎是纯 Python 标准库、已验证可用；工具包把它打包成"别人下载解压即可初始化使用"的形态。

---

## 3. 快速开始（3 步）

### 第 1 步：初始化（生成你的 uams-root）

```bash
# 用任意 Python 3（标准库即可，无需 pip install）
python scripts/init_uams.py --uams-root "D:/my-uams/uams-root"
```

脚本会：① 部署 `uams/` 引擎 ② **预置写源权威状态**（新用户无需迁移即可写入）③ 生成目录骨架与入口文件。
验证：

```bash
python "D:/my-uams/uams-root/uams/uams_memory.py" \
  --ai-identity workbuddy --uams-root "D:/my-uams/uams-root" status
# 应看到： "uamsAuthoritative": true
```

> **为什么不用先"迁移"也能写？** 引擎为"从旧记忆迁过来"设计了验收闸门，纯新用户反而卡死在 write。
> 工具包在初始化时**预置一条 bootstrap 验收记录 + 写源状态**，让新用户开箱即权威——这是预置数据，不是改引擎。

### 第 2 步：给你的 AI 接钩子（关键，少一个就不"无缝"）

把 `assets/` 里对应文件的内容，复制到该 AI 的入口配置：

| AI | 复制到哪 | 文件 |
|---|---|---|
| WorkBuddy | 安装本技能即自动生效 | （见 SKILL.md） |
| Claude | `CLAUDE.md`（追加） | `assets/claude_claude_md.md` |
| Codex/Trae/Kiro/DSH | 各自的入口记忆/项目规则文件 | `assets/generic_prompt.md` |

**头号坑**：只接了自己常用的一个 AI，就以为"无缝"了——切到没接的 AI 照样断档。**每个 AI 都要接。**

### 第 3 步：正常用

之后每个 AI **在任务需要历史上下文时**按第 5 节做定向检索，你切来切去，背景/进度/偏好都在（不做每次会话的自动全局检索）。

---

## 3.5 用 MCP 接入（Claude Code / Cursor / Codex —— 最省事）

如果你用的是**支持 MCP 的 AI 客户端**（Claude Code、Cursor、Codex、VS Code + MCP、Windsurf、Cline 等），
不用给每个 AI 单独贴钩子——直接跑一个 MCP server，客户端自动拿到 `uams_discover / uams_status / uams_search / uams_write` 四个工具。
这就是"直接能用"的那一步。

> MCP server 是**纯标准库**（`scripts/mcp_server.py`），没有任何 pip 依赖；底层仍调用 UAMS CLI。

### 启动 server

```bash
# 先初始化（见第 1 步），然后：
python scripts/mcp_server.py --uams-root "D:/my-uams/uams-root"
# 或指定默认身份（写记忆时用的身份，可被每次调用覆盖）
python scripts/mcp_server.py --uams-root "D:/my-uams/uams-root" --ai-identity claude
```

### 客户端配置（各加一段 mcpServers）

**Claude Desktop**（`%APPDATA%\Claude\claude_desktop_config.json`）：
```json
{
  "mcpServers": {
    "uams": {
      "command": "python",
      "args": ["D:/uams-memory/scripts/mcp_server.py", "--uams-root", "D:/my-uams/uams-root"]
    }
  }
}
```

**Cursor**（Settings → MCP → Add）：Name `uams`，Type `stdio`，Command `python D:/uams-memory/scripts/mcp_server.py --uams-root D:/my-uams/uams-root`

**Codex / 通用 MCP 客户端**：同上 JSON 结构，command 换成你环境的 python 绝对路径即可。
重启客户端后，应能在工具列表里看到 `uams_*` 四个工具。

### 四个工具说明

| 工具 | 作用 | 关键参数 |
|---|---|---|
| `uams_discover` | 定位根、列身份 | `ai_identity` |
| `uams_status` | 看权威状态/版本 | `ai_identity` |
| `uams_search` | 检索（工具无关） | `query` / `scope` / `project_path` / `ai_identity` |
| `uams_write` | 写入 | `title` / `body` / `type` / `source` / `confidence` / `subject` / `project_path` / `supersedes` / `ai_identity` |

> MCP server 对 write/search 加了**跨进程写锁**，多个 agent 同时调也不会写坏 JSON。
> 纯 CLI 方式（第 5/6 节）仍是官方入口；MCP 只是给 MCP 客户端包的一层皮。

---

## 3.6 接你已有的 UAMS —— 会破坏吗？能撤销吗？

结论：**不会破坏结构，可以干净撤销；唯一要清醒的是「写入会新增条目」。**
MCP server 用的引擎就是 `--uams-root` 目录**自己内部的** `uams/`，接已有根时自动用你已有的引擎，不复制不覆盖。
只读接入（只调 discover/status/search，从不调 write）**零内容风险**；撤销只需删掉客户端配置里的 `mcpServers.uams` 段，零残留。
两种接法的安全性对比、撤销被写入条目的完整步骤与建议，见 `references/faq.md`。

---

## 4. 初始化详解

`scripts/init_uams.py` 参数：

| 参数 | 必填 | 说明 |
|---|---|---|
| `--uams-root` | 是 | 目标 UAMS 根目录（将在此创建全部结构） |
| `--identity` | 否 | 默认 AI 身份（仅写入入口提示，默认 `workbuddy`） |
| `--force` | 否 | 目标已存在 `uams/` 包时强制覆盖 |
| `--no-copy-pkg` | 否 | 仅生成配置/状态/骨架，不复制引擎（高级） |

特性：不联网、不依赖第三方包、只写 `--uams-root` 指定目录、幂等可重跑。

---

## 5. 按需检索（任务需要历史上下文时才执行，不要每次会话自动跑）

把 `<uams-root>` 换成你的根，身份换成你的（如 `claude`）：

```bash
CLI="<uams-root>/uams/uams_memory.py"
# 1. discover
python "$CLI" --ai-identity workbuddy --uams-root <uams-root> discover
# 2. status  —— 必须见 uamsAuthoritative: true
python "$CLI" --ai-identity workbuddy --uams-root <uams-root> status
# 3. 任务定向 search：具体关键词 + 对应项目/scope，禁止全量读
python "$CLI" --ai-identity workbuddy --uams-root <uams-root> search "关键词" --scope project-active --project-path "<项目根>"
```

---

## 6. 命令与写入规范

命令表、写入硬规则（`--subject` / `--source` / `--supersedes`）、参数说明与完整示例已移至 **`references/write-spec.md`**（任何写入前先读它）。要点速记：

- 写前必 `status` 确认权威（`uamsAuthoritative: true`）。
- 非 `note` 类型必填稳定 `--subject`；`confirmed` 必填 `--source`。
- 同主题更新必 `--supersedes <旧entryId>` 替代旧条目，禁止堆叠矛盾结论。
- 禁止写凭据/令牌/私钥；禁止写未验证的推测。
- 项目记忆：先 `register-project --project-path <根>` 再用 `--project-path` 写。

---

## 7. 各 AI 接入（复制即用，详见 assets/）

- **WorkBuddy**：安装本技能即自动生效（SKILL.md 已包含接入逻辑）。
- **Claude**：`assets/claude_claude_md.md` 追加进 `CLAUDE.md`。
- **Codex / Trae / Kiro / DSH**：`assets/generic_prompt.md` 放进各自入口记忆/项目规则。

> 通用指令核心是"按需定向检索 + 写入硬规则 + 安全建议（含隐私提示）"。任何 AI 只要把这段注入入口配置，就能接上同一份记忆。

---

## 8. 端到端 demo（实测结果，证明工具无关性）

按顺序执行（初始化后）：

```
# ① workbuddy 写入一条全局记忆
python "$CLI" --ai-identity workbuddy --uams-root <uams-root> write \
  --title "第一条记忆" --body "UAMS 初始化验证成功" --type note --source bootstrap --confidence confirmed

# ② workbuddy 搜得到
python "$CLI" --ai-identity workbuddy --uams-root <uams-root> search "UAMS" --scope global
# → 返回刚写的条目

# ③ 换 claude 身份搜 —— 照样读回同一条！
python "$CLI" --ai-identity claude --uams-root <uams-root> search "UAMS" --scope global
# → 同样返回 workbuddy 写的条目（工具无关性成立）
```

`status` 输出示例：

```json
{
  "uamsRoot": "D:\\my-uams\\uams-root",
  "uamsVersion": "0.2.0",
  "aiIdentity": "workbuddy",
  "uamsAuthoritative": true,
  "registeredProjects": []
}
```

---

## 9. 已知短板与边界

完整短板清单、可靠性保障说明与「搜索不到怎么办」已移至 **`references/faq.md`**。速记：检索是整词元匹配（别用片段搜）；无多机同步（靠 git 自行管理）；纯 CLI 多进程并发写建议串行（MCP 已带跨进程写锁）。

---

## 10. 通用偏好模板怎么用

`assets/global_preferences.template.md` 是**通用版（不含任何个人印记）**。填入你自己的偏好/规矩，
写进 `memory/global/` 即可。这样切到任意 AI，它都能读到你的习惯，不会"换个人格"。

---

## 11. 一页速查（贴进钩子或书签）

```
初始化：  python scripts/init_uams.py --uams-root <根>
状态：    python <根>/uams/uams_memory.py --ai-identity <身份> --uams-root <根> status
检索：    ... search "词" --scope project-active --project-path <项目根>
写入：    ... write --title .. --body .. --type .. --subject .. --source .. --confidence confirmed
注册项目：... register-project --project-path <项目根>
修索引：  ... health --repair
身份：    workbuddy | claude | codex | trae | kiro | dsh
铁律：    写前必 status；同主题必 --supersedes；不写凭据；切 AI 不断档
```

---

## 12. 竞品对照：为什么不直接用 Mem0 / MemoryLake / Muninn

完整对照表、差异化优势、诚实短板与适合/不适合人群已移至 **`references/competitor-comparison.md`**。一句话：要零依赖 + 本地隐私 + 可审计治理，选 UAMS；要开箱即用的语义搜索且不介意数据上云，选 Mem0 云版。
