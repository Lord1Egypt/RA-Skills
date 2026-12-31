# AlphaLoom 预设矩阵（12 套拟人化通用版 + DSH 专版 1:1）

本目录提供 **6 个通用交易角色 + 6 个著名交易员** 共 **12 套**拟人化复盘预设：
- 顶层 `presets/*.md`：通用版，适合 ChatGPT / Claude / Gemini / Cursor / Cherry Studio / LobeChat。
- 子目录 `presets/dsh/*.md`：DSH Agent 专版，包含标准 YAML frontmatter、`System Prompt`、**Few-shot 群聊示范** 与**按线上 34 工具契约核对的公开行情最小权限 MCP 工具及模式白名单**（排除 `trade_journal_summary` 与 `trade_journal_add`）。

## Guest 游客模式（服务上线后）

四个 Skill 支持轻量游客模式：大势温度计、板块轮动、龙虎榜、竞价复盘。纪律风控仅注册账户。所有12个交易角色仍可免费安装，但游客只能使用其角色权限和 Guest 白名单/模式交集，不足处需说明。完整功能保留现有 Free/Pro/Max 权益。

固定 Host 的原角色工具与合并模式权限不变；再与实时 Guest 工具清单及本地 Guest 白名单求交集。无 Key 请使用 `../configs/mcp-guest.json` 的无鉴权配置，或 CLI 不设 Key；Manifest 未声明启用 Guest 时须注册，不尝试其他公共 Key。

## 10 秒挂载指南

### 1. ChatGPT / Claude / Gemini（网页或桌面端）

1. 打开任意 `presets/<slug>.md`（如 `presets/zhao-laoge.md`）。
2. 复制 `System Prompt` 代码块全部内容。
3. 粘贴到自定义指令 / Project Instructions / Gem 指令中即可开始对话。
4. 如需实时取数，配合本地运行 `python3 scripts/alphaloom_client.py --preset <slug> call <tool> '<json>'` 后贴入 JSON 结果。

### 2. Cursor / Windsurf / Claude Code

1. 按 `configs/mcp.json` 配好 AlphaLoom 远程 Streamable HTTP MCP 并填入真实 `al_xxx` API Key。
2. 将需要的 `presets/<slug>.md` 中 `System Prompt` 写入 `.cursor/rules/`、`CLAUDE.md` 或当前会话上下文。
3. 按模块复用流程时，可同时加载 `skills/<skill-name>/SKILL.md`。

### 3. Cherry Studio / LobeChat

1. 在设置 → MCP 服务中添加 `https://alphaloom.yhspark.cn/api/mcp`（Streamable HTTP，请求头 `Authorization: Bearer al_xxx`）。
2. 新建助手，粘贴对应 `System Prompt` 保存即可。

### 4. DSH Agent 预设模式（推荐群聊场景）

1. 直接导入 `presets/dsh/<slug>.md`。
2. 宿主 Agent 解析 YAML frontmatter 中的 `tool_whitelist`，同时强制执行 `../configs/preset-permissions-v2.json` 的模式授权，并加载正文 `System Prompt`。Profile 仅筛选发现清单，不是权限控制。不得挂载未过滤的通用客户端；公开角色禁止个人计划、自选股、交割单与任何写入副作用。
3. **群聊体验建议**：所有预设已去除“每条消息结尾贴免责声明尾巴”和“生硬开场拒答”；请将下方集中合规说明**放在群公告里置顶一次即可**，让 Bot 在群内像真人一样利落复盘。

## 12 个预设一览表

| # | 分类 | 名称 | 通用版 | DSH 专版 | 白名单工具数 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | 通用交易角色 | **短线交易员** | [`short-term-trader.md`](short-term-trader.md) | [`dsh/short-term-trader.md`](dsh/short-term-trader.md) | 11 |
| 2 | 通用交易角色 | **波段交易员** | [`swing-trader.md`](swing-trader.md) | [`dsh/swing-trader.md`](dsh/swing-trader.md) | 10 |
| 3 | 通用交易角色 | **技术分析师** | [`technical-analyst.md`](technical-analyst.md) | [`dsh/technical-analyst.md`](dsh/technical-analyst.md) | 9 |
| 4 | 通用交易角色 | **风险审核官** | [`risk-auditor.md`](risk-auditor.md) | [`dsh/risk-auditor.md`](dsh/risk-auditor.md) | 8 |
| 5 | 通用交易角色 | **逆向潜伏交易员** | [`contrarian-trader.md`](contrarian-trader.md) | [`dsh/contrarian-trader.md`](dsh/contrarian-trader.md) | 10 |
| 6 | 通用交易角色 | **大势策略师** | [`macro-strategist.md`](macro-strategist.md) | [`dsh/macro-strategist.md`](dsh/macro-strategist.md) | 9 |
| 7 | 著名交易员 | **利佛摩尔** | [`livermore.md`](livermore.md) | [`dsh/livermore.md`](dsh/livermore.md) | 10 |
| 8 | 著名交易员 | **陈小群** | [`chen-xiaoqun.md`](chen-xiaoqun.md) | [`dsh/chen-xiaoqun.md`](dsh/chen-xiaoqun.md) | 9 |
| 9 | 著名交易员 | **赵老哥** | [`zhao-laoge.md`](zhao-laoge.md) | [`dsh/zhao-laoge.md`](dsh/zhao-laoge.md) | 11 |
| 10 | 著名交易员 | **欧奈尔** | [`oneil.md`](oneil.md) | [`dsh/oneil.md`](dsh/oneil.md) | 9 |
| 11 | 著名交易员 | **米勒维尼** | [`minervini.md`](minervini.md) | [`dsh/minervini.md`](dsh/minervini.md) | 10 |
| 12 | 著名交易员 | **达瓦斯** | [`darvas.md`](darvas.md) | [`dsh/darvas.md`](dsh/darvas.md) | 9 |

## 集中合规声明（群聊建议置顶到群公告）

- 全部 12 套预设仅用于 **A 股公开数据的客观统计、条件化复盘推演与历史规律讨论**，不构成证券投资建议或收益承诺。
- 6 位著名交易员预设仅整理自公开出版著作、公开访谈及市场广泛流传的方法论语录，**不代表或冒充本人发言**。
- 本仓库所有工作流与白名单均排除交割单工具（`trade_journal_summary`、`trade_journal_add`），且未硬编码任何未核实的 `inputSchema` 参数。

**可直接复制的群公告文本：**
> 本群复盘助手基于 AlphaLoom（织盘）公开行情统计与开源预设框架运行，所有讨论与条件剧本推演均仅作客观复盘交流参考，不构成投资建议；名人风格预设仅参考公开著作与语录，不冒充本人。股市有风险，决策请独立审慎。
