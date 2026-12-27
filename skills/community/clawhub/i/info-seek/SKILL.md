---
name: infoseek
version: 2.8.0
description: 端到端内容智能采集与调研工作流。从行业/主题/人名/公司输入开始，自动嗅探信息源、按可信度+主题一致性+互动深度+LLM可读性四维评分门控、深度抓取（4级降级：静态/渲染/凭证/多媒体）、搜索引擎全生命周期管理（健康/配额/新鲜度自愈）、QVeris 能力路由、统一能力注册表（consent 闸控）、语义矛盾检测（共享事实槽+否定词典+极性放大）、实体识别（95+实体+多语种+别名归并+人名消歧动态注册）、召回增强（别名扩展/多样性合并/自适应门槛/跨语言别名桥接）、跨源融合分析，最终输出结构化 Markdown 报告，可选自动归档。适用：行业调研、趋势分析、竞品分析、市场研究、技术研究、内容采集、报告生成、长期知识库建设。不适用：实时新闻监控、学术文献综述、浏览器自动化爬取、即时聊天对话
license: MIT
---

# Infoseek

> 端到端内容智能采集与调研工作流。把「信息发现 + 内容采集 + 智能融合」封装成可复用的调研流水线。
> 当前版本 **v2.8.0**。完整变更见 `CHANGELOG.md`，路线图见 `references/ROADMAP.md`。

---

## 目录

1. [定位与边界](#1-定位与边界)
2. [快速上手](#2-快速上手)
3. [工作流](#3-工作流)
4. [核心能力](#4-核心能力)
5. [关键开关](#5-关键开关)
6. [MCP 工具面](#6-mcp-工具面)
7. [路线图与触发词](#7-路线图与触发词)
8. [配套文档](#8-配套文档)
9. [测试与质量](#9-测试与质量)

---

## 1. 定位与边界

**做什么**：行业/主题/人名/公司调研 → 信息源嗅探 → 四维评分门控 → 四级抓取降级 → 矛盾检测与实体归并 → 结构化 Markdown 报告 → 可选归档。

**不做什么**：实时新闻监控、学术文献综述、浏览器自动化爬取、即时聊天对话——交由专用工具。

**当前能力基线（v2.7.20）**：

| 维度 | 状态 |
|---|---|
| 类型分类 | 真实语料 473 条 100%、金标 v2 100%，低置信 7.2%（L1 开启） |
| 搜索链 | 中文 6 层、英文 3 层，按 `_has_cjk` 自动分流 |
| 独立引擎 | 3 个（Bing-RSS / AnySearch / Mwmbl），WorkBuddy sim 与 Bing 同源 |
| 类型路由 | `type_enable=off`——误剔率实验判 hold，不具备开启条件 |
| 白名单 | 静态声明 + mtime 热加载，当前为空（全放行），不做自适应 |
| 全量回归 | 117 PASS / 0 FAIL |

---

## 2. 快速上手

### 2.1 Python SDK

```python
import sys; sys.path.insert(0, "scripts")
from infoseek_core_v2 import streaming_research

# sources 必须由调用方先用平台 search 召回并注入；research() 不自动搜索
sources = [...]  # [{url, title, snippet, score}, ...]
async for partial in streaming_research("GPT-5", sources, lite=True):
    print(partial["step"], "...")
```

**重要陷阱**：`research(subject, sources=None)` 只返回空报告骨架，**不会自动搜索**。完整链路是「平台 search 召回 → 注入 sources → research 融合」。

### 2.2 MCP server

```bash
python scripts/infoseek_mcp_server.py        # stdio（本地默认）
# 或按平台配置挂载为 HTTP MCP
```

### 2.3 归档

调研指令末尾加 `[归档]`，自动落盘 `infoseek-archives/<主题>/` 并生成主题 README。

---

## 3. 工作流

```
输入（行业/主题/人名/公司）
  → 信息源嗅探（搜索引擎 + 平台通道 + 知识库）
  → 四维评分门控（可信度 / 主题一致性 / 互动深度 / LLM 可读性）
  → 四级抓取降级（静态 → 渲染 → 凭证 → 多媒体）
  → 实体识别 + 矛盾检测 + 跨源融合
  → 结构化 Markdown 报告（可选归档）
```

**搜索链（v2.7.19 起按语言分流）**：

| 语言 | 顺序 |
|---|---|
| 中文 | DuckDuckGo → Bing-RSS → Jina → Wikipedia → AnySearch → WorkBuddy(sim) → CN-AI-Web(长尾) |
| 英文 | AnySearch → Mwmbl → WorkBuddy(sim) |

Bing-RSS 对英文查询召回已失效，已从英文层移除；`INFOSEEK_SEARCH_LANG_ROUTE=0` 可回旧行为。

---

## 4. 核心能力

| 模块 | 入口 | 说明 |
|---|---|---|
| 调研融合 | `infoseek_core_v2.streaming_research` / `research` | 流式 7 步 / 同步融合，需注入 sources |
| 评分门控 | `anchor_score_v2` | 四维 0–100 打分，base_origin 可追溯 |
| 矛盾检测 | `conflict_v3` → `contradiction_scorer` | 事实槽 + 极性放大，B 层 LLM 默认关 |
| 实体管理 | `entity_graph` / `person_ner` / `xling_bridge` | 95+ 实体、多语种、别名归并、人名消歧 |
| LLM 路由 | `llm_router` / `manage_keys` | 多 provider 优先级、配额、成本、脱敏 |
| 搜索链 | `infoseek_pipeline._default_layer` | 按语言分流、并行合并、质量门控、提前收敛 |
| 类型分类 | `type_router.classify` | 加权关键词 + suppress 语境排除 + L1 语义层 |
| 召回增强 | 别名扩展 / 多样性合并 / 自适应门槛 / 意图门控 | 意图门控默认 ON，关闭会使噪音率 0%→75% |

---

## 5. 关键开关

| 开关 | 默认 | 作用 |
|---|---|---|
| `INFOSEEK_LEX_SEMANTIC` | on | L1 同义/繁简/否定/跨类冲突语义层（v2.7.18；v2.7.23 数据支持默认开启，=0 回退） |
| `INFOSEEK_CORE_SPLIT` | on | 实体词子串剥离（v2.7.20），=0 回退 |
| `INFOSEEK_SEARCH_LANG_ROUTE` | on | 中英文搜索链分流（v2.7.19），=0 回退 |
| `INFOSEEK_ANYSEARCH_DAY_CAP` | 900 | AnySearch 匿名层日配额上限 |
| `INFOSEEK_TYPE_ENABLE` | off | 类型路由（误剔率实验判 hold，勿开） |
| `INFOSEEK_INTENT_GATE` | on | 意图槽门控，长尾精度主闸门，勿关 |
| `INFOSEEK_ENGINE_WHITELIST` | 空 | 引擎白名单（env 优先，空 = 全放行） |
| `INFOSEEK_ENGINE_PROBE` | off | 运行时可达性探测（TTL 600s） |
| `INFOSEEK_RECALL_ADAPTIVE` | on | 自适应评分门槛 |
| `INFOSEEK_CN_AI_RENDER` | on | CN-AI-Web 渲染层（全失败后 60s 快速失败） |

> 测试依赖「能力默认 OFF」语义时必须显式 `pop` 相关 `INFOSEEK_ENABLE_*`，禁止依赖环境偶然性。

---

## 6. MCP 工具面

**23 个规范工具 + 12 个兼容并存工具**（兼容工具附 `deprecated: true` + `migrate_to`）。

| 类别 | 工具 |
|---|---|
| 研究核心（2） | `research_v3` / `research_stream` |
| 异步工具（11） | `search_anchors_async` / `fetch_content_async` / `save_archive_async` / `check_dedup_async` / `dedup_stats_async` / `fuse_analysis_async` / `cross_subject_analysis_async` / `summarize_content_async` / `conflict_detection_async` / `score_source_async` / `score_contradiction_async` |
| Key 管理（2） | `manage_keys` / `key_usage` |
| 跨 skill 协同（1） | `qcm_query` |
| 身份与取证（2） | `identity_attribution` / `account_forensics`（均需 consent 闸控） |
| 发现入口（4） | `discover_engines` / `engine_candidates` / `recheck_engines` / `promote_engine` |
| 审批（1） | `approve_engine_candidates` |
| 兼容并存（12） | 11 个同步工具 + `research` |

---

## 7. 路线图与触发词

**路线图**：见 `references/ROADMAP.md`（当前基线 · 待办 · 远景方向）；历史实施记录见 `references/ROADMAP_archive_20260917.md`。

**远景方向（未立项）**：白名单自适应自动化、词典语义层 L2。均需引擎生态补齐后重评。

**触发词**

- 场景类：行业调研、趋势分析、竞品分析、市场研究、技术研究、内容采集、报告生成、知识库建设、信息嗅探、锚点治理、关键词策略
- 技术类：深度调研、多源融合、评分门控、矛盾检测、实体识别、人名消歧、跨语言别名、research、锚点评分、可信度评估、长尾召回、意图门控

---

## 8. 配套文档

| 文档 | 用途 |
|---|---|
| `references/ROADMAP.md` | 当前基线 · 待办 · 远景方向 |
| `references/engine-type-map.json` | 类型词典与 suppress 语境排除 |
| `references/lexicon-synonyms.json` | L1 同义/繁简/否定数据真源 |
| `references/lexicon-conflicts.json` | 跨类同词显式声明 |
| `references/type-goldset-v2.jsonl` | 200 条校正金标 |
| `dist/perf_baseline_v101.json` · `dist/perf_profile_v101.json` | 性能基线与热点 profile |

---

## 9. 测试与质量

```bash
python tests/run_tests.py          # 标准聚合入口
python tests/test_deep_v101.py     # 深度套件（不纳入标准回归）
```

当前共 **123 个测试文件**，标准入口为 **123 标准套件**（v2.7.23 起深度测试已纳入），绿基线为 123 PASS / 0 SKIP / 0 FAIL / 0 TIMEOUT。

守护套件：`test_doc_state_sync_d6`（文档与版本一致性）、`test_version_single_source`（版本单源）、`test_type_router_p1` / `test_type_preflight_a3`（分类门禁）、`test_search_chain_lang_route`（语言路由）、`test_l1_lexicon_semantic`（L1）、`test_core_entity_split`（子串剥离）。

> 跑测试前需 `pip install jieba pypinyin`（环境重置会丢失），并显式清除 `INFOSEEK_ENABLE_*` 旁路变量。
