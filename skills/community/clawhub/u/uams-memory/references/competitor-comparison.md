# 竞品对照：为什么不直接用 Mem0 / MemoryLake / Muninn

2026 年「跨 AI 共享记忆」已经是明确痛点（切工具即失忆、厂商故意不开放导出），赛道里有几类玩家：

| 类别 | 代表 | 形态 | 本地优先 | 零依赖 | 工具无关 | 治理 | 记忆检索 |
|---|---|---|---|---|---|---|---|
| 云 API | Mem0 | 云端 REST/SDK（$249 图谱档） | ✗ | ✗ | ✗ | 弱 | 向量 |
| 托管 MCP | MemoryLake / pumaDB | 云端 MCP | ✗ | ✗ | ✓ | 弱 | 向量 |
| 本地 MCP（向量） | Muninn | 本地 MCP + ChromaDB/Ollama | ✓ | ✗（需 Ollama） | ✓ | 弱 | 向量 |
| 本地 MCP（混合） | local-memory-mcp | 本地 SQLite，25 工具 | ✓ | ~ | ✓ | 中（矛盾检测） | BM25+向量 |
| 本地 MCP（代码图） | MARM | 本地 SQLite WAL，子 20ms | ✓ | ~ | ✓ | 弱 | 语义+精确 |
| **UAMS（本工具）** | — | **CLI + MCP（纯标准库）** | **✓** | **✓（纯标准库）** | **✓** | **强（source/audit/supersedes）** | **关键词/JSON** |

## UAMS 的差异化优势

- **纯标准库零依赖**：丢到任意机器，`python scripts/init_uams.py` 即跑，不需要 `pip install`、不需要 Ollama/uv。Muninn/MARM 都逃不掉额外依赖。
- **工具无关路由**：`--ai-identity` 让 workbuddy 写的内容被 claude 搜到，这是「无缝切换」的核心，已实测。
- **治理不腐化**：`source` 必填、`supersedes` 替代旧条目、`audit/` 三层日志——竞品基本是「扁平堆记忆」，半年就成一锅粥。

## UAMS 的短板（诚实清单）

- **无语义/向量检索**：靠关键词+JSON 结构，长文语义召回不如向量方案。权衡点是零依赖 + 可审计。
- **无多机同步**：本地单机。要同步就把整个 uams-root 丢进 git 仓库（它本就是纯文件）。
- **检索范围有限**：`search` 不含归档/历史快照，读归档用 `read --scope project-archive`。

## 适合谁 / 不适合谁

- ✅ 适合：在意隐私/自托管、频繁切多个 AI、重项目要长期记忆、想自己掌控记忆结构的人。
- ❌ 不适合：想要「开箱即语义搜索」且不介意数据上云、或要团队分布式实时同步的人（那种直接上 Mem0/MARM 云版）。
