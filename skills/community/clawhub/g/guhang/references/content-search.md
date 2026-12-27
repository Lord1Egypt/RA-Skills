# 内容混合检索（新闻 / 公告 / 研报 / F10 / archive）

- REST：`GET https://guhang123.com/v1/search?q=...`；MCP：`search_content(q=..., ...)`。
- 模式：`mode=hybrid`（默认，关键词精确匹配 + 512 维向量语义召回，RRF 融合）或 `mode=lexical`（仅关键词）。
- 来源（`sources`，省略=当前 key 有权限的全部来源）与所需 scope：
  - `news`（news.item 标题+摘要）→ `read:news`
  - `archive`（market.archive_news 新闻正文分块）→ `read:market`
  - `f10`（market.company_profile F10 文本分块）→ `read:f10`
  - `research`（market.research_reports 最近 90 天研报标题/机构/行业 + 已抓取全文）→ `read:market`
  - `anns`（market.announcement_list 最近 14 天公告标题 + 已抓取全文前 8k 字）→ `read:market`
- 过滤：`date_from` / `date_to`（YYYYMMDD，按 `doc_date`）、`code`（6 位 A 股代码，仅对有 `security_code` 的来源生效：f10/research/anns）。
- 分页：`limit<=50`（默认 10，>20 消耗重查询额度）、`offset<=100`，`offset+limit<=120`；返回 `has_more`。
- 返回结果字段：`source`（news/announcement/research/f10/archive）、`source_table`、`doc_id`、`chunk_no`、`security_code`、`title`、`snippet`、`url`、`source_name`、`date`、`doc_ts`、`importance`、`score`（RRF）、`matched_by`（keyword/vector）、`keyword_rank`、`vector_rank`、`vector_score`。
- 降级与覆盖提示：向量模型未就绪/生成失败时 `mode_used=lexical`、`embedding.degraded=true` 且 `warnings` 说明；`embedding.index_coverage` 给出每个来源已索引文档数/最新日期/源最新日期，索引为空或落后源最新日期会写入 `warnings`，此时公告/研报自动改用源表关键词补充检索（`embedding.direct_fallback_sources`）并隐藏过期向量命中；语义相似不代表事实核验，必须核对原文、来源和日期。
- 公告/研报正文：`GET /v1/content/announcement|research?url=...` 或 MCP `get_content_text`（url/doc_id）读取已抓取的 PDF 全文；
  未抓取时返回 404+hint，用 `url` 访问原文兜底；`status=empty` 表示扫描件 PDF 无文本层；语义检索命中片段不等于事实核验。
- 索引覆盖与状态：服务器执行 `guhang embed run` 增量更新（`guhang embed status` 查看；批量回填后 `guhang embed reindex` 补建索引）；`get_selfcheck` 返回 `search_index` 检查。
