# ADR-0013: v9 线十版总结（2026-12-22 → 2026-12-28）

状态: Accepted（v9.9.0 收官）
- 日期：2026-12-23（开发）/ 2026-12-28（队列收官）
- 相关：ADR-0010（引擎分层）、ADR-0011（随包 sealed 子集）、ADR-0012（v8 线总结）

## 背景

v9 线（v9.0.0→v9.9.0）是 cite-holmes 在 v8 线（证据图谱/报告设计/多源投票/
提交合规/语料库/评审协议 v2/预印本升级/吞吐观测）之上的第三程十版冲刺。
目标：把「核验之后的审计工装」补齐——文档直读、源类型字段核验、可恢复性
候选、定位点一致性、格式合规审计、基线对比、扩展标识符、预印本跨源、流式
JSONL、收官综合。全程遵循既有铁律：注记层绝不改判定、先绿后提、每版独立
严格审计（必修全修）、单门队列每 12h 一版（绝对时刻表零推挤）。

## 十版清单（功能 → 落点）

| 版本 | 功能 | 落点（模块） |
|---|---|---|
| v9.0.0 | F100 文档直读（.docx/.html/.txt/.md） | ch_text `read_document_text` + ch_cli 四处接线 |
| v9.1.0 | F101 源类型感知字段核验 `--field-audit` | ch_registry `build_field_audit` + ch_cli |
| v9.2.0 | F102 可恢复性候选 `--recover` | ch_registry crossref/openalex title search + `annotate_recover` |
| v9.3.0 | F103 定位点/页级一致性 `--locator-audit` | ch_verify `build_locator_audit` + CLI |
| v9.4.0 | F104 GB/T 7714-2025 格式合规审计 `--format-audit` | ch_verify `build_format_audit/summary/render` + CLI |
| v9.5.0 | F105 基线对比监测 `--baseline` | ch_verify `build_baseline_diff/render_baseline_md` + CLI |
| v9.6.0 | F106 扩展标识符（ISBN-10/13 + DataCite DOI） | ch_verify `isbn_check/datacite_doi_lookup/isbn_metadata_lookup` + `datacite_enrich/isbn_book_enrich` |
| v9.7.0 | F107 预印本跨源扩展（medRxiv/bioRxiv/SSRN） | ch_verify Crossref relation + Europe PMC + `annotate_preprint_cross` |
| v9.8.0 | F108 流式 JSONL `--stream` | ch_cli `_stream_run`（游标续跑/尾行汇总/行级隔离） |
| v9.9.0 | F109 收官综合 | 留出集扩容、benchmark v9 快照同步、ADR-0013、全链终验 |

## 决策

1. **层预算硬约束与拆分**：单文件 122,894B 上限下，ch_registry 在 F103 首次
   超限（124,338B）→ 整块迁 ch_verify；后续 F104–F107 一律落 ch_verify；F108
   落 ch_cli。`ch_registry` 收回 121,634B 后仅余 ~1.3KB（只做极小接线如
   field_audit ISBN 有效性）。
2. **审计必修模式固化**：每版 dev→全量电池绿→独立审计子代理（只读）→必修
   全修→fix2 复绿→bump→验收→发布链逐阶段验证与冻结后交付。
   v9 线十版共落数十项必修修复（逐版审计记录），模板化缺陷包括：并行 follower 重建、磁盘缓存命中
   重建、注记合并覆盖、断路器在 JSON 解析前记账、跨文字系统守卫、严格入参
   归一、异常隔离与 stderr 揭示。
3. **输出注入面必须同构**：field/locator/format 三件套在 verify_one、并行
   follower、磁盘缓存命中三处都重建（各自引用而非复用领导结果）；F107/F106
   的网络 reused helper `_f106_get_json` 统一断路器/上限/畸形 JSON 语义。
4. **文档解析副产物**：F104 审计揭出 markdown 解析把 `[J]/[D]` 标记与作者
   段丢弃 → ch_text 保留 `type_marker` + 作者段；BibTeX 补 volume/issue/pages/
   publisher/isbn 映射，否则格式审计对 .bib 输入系统性误扣。
5. **流式模式的边界**：`--stream` 逐行隔离（坏行 unverified、非对象 invalid），
   批次级注记（multiplicity/clone/evidence_graph）不适用；游标 `<out>.cursor`
   绑定输入 sha256，done 幂等、输入变更重置、stdout 模式无游标。
6. **格式合规口径**：GB/T 7714-2025（与仓库导出文案对齐）；D/S/P 核心必需
   项（学位授予单位/标准号/专利号）、M 需出版者、EB 需年份、数据集映射 DB；
   非法类型标识封顶 partial。
7. **预印本跨源口径**：预印本→已发表经 Crossref `is-preprint-of` 或 Europe PMC
   `commentCorrection`（Published/Preprint of）；同批正式版按归一 DOI/PMID
   配对，`has-preprint` 仅作补充证据；自指与覆盖守卫。
8. **基线对比口径**：身份键 DOI→PMID→arXiv→NFKC 标题→URL；同键多条目按
   归一题名配对（顺序无关）；注记比较剥离易变的缓存命中提示；跳过计数披露
   且判定分布与索引同口径；非法基线早期校验零产物 rc=2。

## 后果（验收与规模）

- 测试：1194 条（v8 收官 988 → v9 收官 1194）；随包
  sealed 清单 31 个文件。
- 留出集：117 → 160 条（第五轮动态取样扩容，真网逐条核验
  后冻结；真网闸门 PASS：capture 100% / false_kill 0% / strict_capture 67%）。
- 引擎层：壳 `verify_refs.py` + 8 层（ch_text/ch_netio/ch_registry/ch_semantic/
  ch_verify/ch_graph/ch_reports/ch_cli），全部双副本（mcp/）字节一致。
- 发布：9.0.0（12-23 15:38）→ 9.9.0（12-28 03:38），每 12h 一版；
  单门发布队列按绝对时刻表逐版交付，冻结包为发布参照。

## 遗留边界（诚实披露）

- PDF/.doc 文档直读仍不支持（需先转文本）；作者字段在 markdown 解析中
  尽力保留（点式缩写/机构名分支可能仍缺）。
- DataCite/OpenLibrary/Crossref relation/Europe PMC 核验均依赖外部服务，
  服务不可达时静默或以 checks 披露，不改变判定。
- 流式模式不应用批次级注记，单条结果与常规批处理的对应字段一致，但不
  生成聚合报告/CiteScore。
- has-preprint 方向仅在①定位到发表目标且同为同一批时作为证据记录，单条
  正式版引用不额外查询。
