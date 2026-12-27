# Infoseek

> 端到端内容智能采集与调研工作流。**v2.8.0 发布版**。

[![Status](https://img.shields.io/badge/status-GA%20stable-brightgreen)](#)
[![Version](https://img.shields.io/badge/version-2.8.0-blue)](#)
[![Tests](https://img.shields.io/badge/tests-118%20suites%20green-success)](#)
[![MCP](https://img.shields.io/badge/MCP-23%20tools-blueviolet)](#)

---

## 5 秒看懂

```python
import sys; sys.path.insert(0, "scripts")
from infoseek_core_v2 import streaming_research

# sources 由调用方先用平台 search 召回并注入；research() 不自动搜索
async for partial in streaming_research("GPT-5", sources, lite=True):
    print(partial["step"], "...")
```

```bash
python scripts/infoseek_mcp_server.py     # stdio MCP server，23 规范工具 + 12 兼容
```

**最容易踩的坑**：`research(subject, sources=None)` 只返回空报告骨架，不会自动搜索。完整链路是「平台 search 召回 → 注入 sources → research 融合」。

---

## 能力概览

| 能力 | 说明 |
|---|---|
| 调研融合 | 四维评分门控 + 多源融合 + 结构化 Markdown 报告 |
| 深度抓取 | 静态 → 渲染 → 凭证 → 多媒体，四级降级 |
| 矛盾检测 | 共享事实槽 + 否定词典 + 极性放大，B 层 LLM 可选 |
| 实体识别 | 95+ 实体、多语种、别名归并、人名消歧 |
| 搜索链 | 按语言分流，中文 6 层 / 英文 3 层，并行合并 + 质量门控 |
| 类型分类 | 加权关键词 + 语境排除 + L1 语义层，真实语料 100% |
| 长期知识库 | 调研指令加 `[归档]` 自动落盘并生成主题 README |

**当前基线**：473 条真实语料分类 100%，200 条金标 100%，全量回归 117 PASS / 0 FAIL。

---

## 快速上手

### 安装

```bash
pip install jieba pypinyin            # 环境重置后需重装
# scripts/ 与 core/ 不在 site-packages，需 sys.path.insert(0, "scripts")
```

### Python SDK

```python
from infoseek_core_v2 import research
from anchor_score_v2 import score_source

score = score_source({"url": "...", "title": "...", "snippet": "..."}, query="...")
report = research("行业主题", sources=[...], lite=True)
```

`score` 入参可为 0–1（自动 ×100）或 0–100，返回含 `classification` / `base_origin`。

### MCP 集成

23 个规范工具，12 个兼容并存工具（附 `deprecated: true` + `migrate_to`）。规范工具包括：

- 研究核心：`research_v3` / `research_stream`
- 异步工具（11）：`*_async` 系列
- Key 管理：`manage_keys` / `key_usage`
- 跨 skill：`qcm_query`
- 身份与取证：`identity_attribution` / `account_forensics`
- 发现入口：`discover_engines` / `engine_candidates` / `recheck_engines` / `promote_engine`
- 审批：`approve_engine_candidates`

---

## 搜索链与分类（v2.7.19 / v2.7.20）

| 语言 | 引擎顺序 |
|---|---|
| 中文 | DuckDuckGo → Bing-RSS → Jina → Wikipedia → **AnySearch** → WorkBuddy(sim) → CN-AI-Web(长尾) |
| 英文 | **AnySearch** → **Mwmbl** → WorkBuddy(sim) |

- Bing-RSS 对英文查询召回失效，已移出英文层。
- AnySearch 免 key，匿名约 1000 次/天，`content` 字段带正文；429 冷却 300s，402 冷却 3600s。
- Mwmbl 仅作英文降级备用，3s 超时，不进类型白名单。

**类型分类**：

- L1 语义层（v2.7.18）：同义 / 繁简 / 否定 / 跨类冲突，v2.7.23 起默认 on（数据支持，=0 回退）。
- 核心实体子串剥离（v2.7.20）：修复四字短语粘连漏过，开关 `INFOSEEK_CORE_SPLIT` 默认 on。
- `type_enable` **保持 off**：误剔率实验判 hold，当前只有 3 个独立源，类型路由无筛选空间。

### 关键开关

| 开关 | 默认 | 作用 |
|---|---|---|
| `INFOSEEK_LEX_SEMANTIC` | on | L1 词典语义层（v2.7.23 默认开启，=0 回退） |
| `INFOSEEK_CORE_SPLIT` | on | 实体词子串剥离 |
| `INFOSEEK_SEARCH_LANG_ROUTE` | on | 中英文搜索链分流 |
| `INFOSEEK_TYPE_ENABLE` | off | 类型路由（勿开） |
| `INFOSEEK_INTENT_GATE` | on | 意图槽门控（勿关，关闭噪音率 0%→75%） |
| `INFOSEEK_ENGINE_WHITELIST` | 空 | 引擎白名单，空 = 全放行 |

---

## 可选扩展（默认关闭）

| 扩展 | 状态 |
|---|---|
| 搜索层引擎请求缓存 | 预留接口，未启用 |
| 知识库（KB）接线 | 预留接口，未接线 |
| 低置信样本闭环 G1–G5 | 只读导出 + 人工审核 + 按日归档 |
| 候选审批 P5b | A 人工 / B 阈值≥70 待审 / C 自动≥80，C 档默认关 |
| 白名单自适应 | 远景方向，未立项（见 ROADMAP） |

---

## 文档导航

| 文档 | 用途 |
|---|---|
| `SKILL.md` | 技能入口：触发词、工作流、开关、MCP 工具 |
| `references/ROADMAP.md` | 当前基线 · 待办 · 远景方向（纯净版） |
| `references/ROADMAP_archive_20260917.md` | v1.0.0→v2.0.0 历史实施记录归档 |
| `CHANGELOG.md` | 近期 10 版完整明细 + 历史索引（57 版） |
| `references/CHANGELOG_archive.md` | 更新日志完整原文归档 |
| `dist/perf_baseline_v101.json` · `dist/perf_profile_v101.json` | 性能基线与热点 profile |

---

## 版本路线

| 阶段 | 版本 | 关键内容 |
|---|---|---|
| 基础能力 | v2.0–2.4 | OSINT 契约、长尾中文召回、意图槽门控、性能热点 |
| 治理体系 | v2.5–2.7.4 | NER 性能优化、引擎分级、发现入口、审批分档 |
| 数据地基 | v2.7.5–2.7.14 | 样表工具、真实语料复验、473 条审核 |
| 规则收口 | v2.7.15–2.7.18 | 采集三态、类型词典、金标 v2、L1 语义层 |
| 搜索链更新 | v2.7.19 | AnySearch / Mwmbl 接入、中英文分流 |
| 实体边界 | **v2.7.20** | 核心实体词子串剥离 |

完整明细见 `CHANGELOG.md`。

---

## 测试

当前共 **123 个测试文件**，标准入口 `python tests/run_tests.py` 为 **123 标准套件**（v2.7.23 起深度测试已纳入）。

```bash
pip install jieba pypinyin       # 环境重置会丢失
python tests/run_tests.py        # 标准回归
python tests/test_deep_v101.py   # 深度套件（不纳入标准回归）
```

跑测试前需清除 `INFOSEEK_ENABLE_*` 旁路变量（否则「能力默认 OFF」语义被绕过），并对 wikidata 域名做 hosts 映射以避免 SSL 黑洞超时。

绿基线：**117 PASS / 0 SKIP / 0 FAIL / 0 TIMEOUT**。

---

## 项目结构

```
scripts/            # 入口与引擎（pipeline / router / 评分 / 审计）
core/               # 无状态核心模块
references/         # 契约、词典、路线图、风险表
tests/              # 123 个测试文件
dist/               # 性能基线与 profile
infoseek-archives/  # 调研归档（按需生成）
```

---

## 贡献与反馈

- 变更必须有守护测试；文档与版本真源由 `test_doc_state_sync_d6` 与 `test_version_single_source` 自动校验。
- 新增引擎需同步 `KNOWN_ENGINES`、类型白名单评估、健康探测与守护测试。
- 不破坏默认 off 语义；任何新能力先影子运行，再决定是否启用。
