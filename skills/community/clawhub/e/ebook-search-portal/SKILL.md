---
name: ebook-search-portal
display_name: 电子书检索导航（国际版）
display_name_en: Ebook Search Portal (International)
description: "电子书合法检索导航：展示本体系内全部专家技能、合法渠道分级（A/B/C）、存疑（C）与待查验渠道，渲染为单文件 HTML 报告供用户选择，选定后按四层权限模型执行检索与核验，每条结果附完整审计字段。 An ebook legal-discovery portal: renders all expert skills, tiered legal channels (A/B/C), doubtful (C) channels, and pending-verification channels into a single-file HTML report for user selection, then executes search and verification under a four-tier permission model with full audit fields. Triggers: find ebook, free legal full text, public domain, open access, ISBN lookup, legal channels, ebook experts, ebook report, Gutenberg, arXiv, DOAB, OAI-PMH, Open Library, CC BY, CC0."
description_zh: "电子书合法检索导航 Skill（国际版）：以表格化中英双语文案展示全部专家技能、合法渠道分级（A/B/C）、存疑（C）与待查验渠道，供用户一目了然勾选。选定后按四层权限模型检索与核验，输出公开元数据或开放许可全文，每条结果附完整审计字段。触发词：找电子书、免费正版、公版书、开放获取、能不能下载全文、有没有 PDF / txt / epub、合法渠道、电子书专家、ISBN 查书、Gutenberg、 arXiv、DOAB、Open Library、OAI-PMH、CC 许可。不提供受版权作品全文下载，不提供盗版入口或绕过办法。"
description_en: "A legal ebook discovery and navigation Skill (International Edition): renders all expert skills, tiered legal channels (A/B/C), doubtful (C) channels, and pending-verification channels into a table-based bilingual HTML report for user selection. Once selected, it searches and verifies under a four-tier permission model, returning public metadata or open-licensed full text with full audit fields on every result. Triggers: find ebook, free legal full text, public domain, open access, ISBN lookup, legal channels, ebook experts, ebook report, Gutenberg, arXiv, DOAB, OAI-PMH, Open Library, CC BY, CC0. Never supplies full-text downloads of copyrighted works and never provides piracy entries or bypasses."
version: 1.0.0
author: ebook-search-portal contributors
examples_zh:
  - "《置身事内》有免费正版全文吗"
  - "找几本公版英文小说的全文 txt，要能合法下载"
  - "帮我看看有哪些合法的电子书渠道可以选"
examples_en:
  - "Is there a legal free full text of this book"
  - "Find public-domain novels as full-text txt, legally downloadable"
  - "Show me the legal ebook channels and experts I can choose from"
allowed-tools:
  - WebFetch
  - Read
  - Write
---

# 电子书检索导航（国际版） / Ebook Search Portal (International)

## 1. 定位与硬性声明 / Positioning & Hard Rules

本 Skill 做一件事：把本体系内的**专家技能、合法渠道分级、待查验渠道**渲染成一份单文件 HTML 报告供用户选择；用户选定后，在合法来源内检索、核验电子书，给出「可得 / 仅元数据 / 拒答」的明确结论，每条结果附完整审计字段。

This Skill does one thing: renders all **expert skills, tiered legal channels, and pending-verification channels** into a single-file HTML report for user selection; after the user picks, it searches and verifies ebooks within legal sources, returning an explicit verdict of "available / metadata-only / refusal", with full audit fields on every result.

**三条最小红线 / Three minimal red lines（全球通用，不可绕过 / global, non-bypassable）：**

1. **不指向盗版/聚合/镜像来源，不提供任何绕过入口。** / Never point to piracy, aggregator, or mirror sources; never provide any bypass entry.
2. **全文只从许可已核验的来源返回；无许可、许可不可读、来源不可达一律不放行全文。** / Full text is returned only from license-verified sources; no license, unreadable license, or unreachable source means no full text.
3. **每条结果如实标注许可原文、司法辖区与访问日期，不夸大可得性。** / Every result honestly records the license text, jurisdiction, and access date; never overstate availability.

## 2. 工作流（四步） / Workflow (4 steps)

1. **触发 / Trigger**：识别用户的检索意图或渠道/专家选择意图。
2. **渲染报告 / Render report**：运行 `scripts/render_report.py`，读取 `references/whitelist.yaml` 与 `references/expert-team.yaml`，生成单文件 HTML 报告，包含三个区块：
   - **专家技能区 / Expert skills**：本体系全部专家角色，以表格行展示职责、允许来源分级、输出物、拒答红线；
   - **合法渠道区 / Legal channels**：按 A 级（开放全文）/ B 级（逐条读 license）/ C 级（仅元数据+授权跳转）分级，以表格行展示来源、分级、你能获得、许可原文、地域提示；
   - **待查验渠道区 / Pending-verification channels**：从 whitelist.yaml 的 `pending_verification` 段提取，以表格行标注待查验原因与补齐动作，不臆造端点。
3. **用户选择 / User selects**：用户在 HTML 表格中勾选行选中渠道或专家，或在对话中直接点名。
4. **执行 / Execute**：按第 3 节四层权限模型与第 6 节五函数工具面执行；全程带第 8 节审计字段；拒答时输出第 9 节拒答模板。

## 3. 四层权限模型 / Four-Tier Permission Model

| 层级 Tier | 内容 Content | 允许动作 Allowed action | fulltext_allowed |
| --- | --- | --- | --- |
| 第 1 层 公开元数据 / Public metadata | 书目记录、ISBN、作者、版本、出版社、馆藏信息 / bibliographic records, ISBN, author, edition, publisher, holdings | 检索、引用、交叉校验；标注 `has_fulltext` / `ebook_access` / search, cite, cross-check | false |
| 第 2 层 开放许可全文 / Open-licensed full text | 公版全文、CC 类开放许可全文、OA 学术全文 / public-domain, CC-licensed, OA full text | 核验许可与许可 URL、地域限制、格式与 content-type 后返回全文或可达链接 / verify license, license URL, geo restriction, format, content-type before returning | 仅核验通过后 true / true only after verification |
| 第 3 层 个人或机构授权内容 / Authorized content | 本地已购 / 已授权库、机构订阅、正版只读页 / purchased, subscribed, or authorized read-only pages | 须显式 `authorization`，经 `list_authorized_local_library` 或机构凭证核验后按授权范围提供 / requires explicit authorization, verified per scope | 依授权范围 / per authorization scope |
| 第 4 层 无法核验则拒答 / Refuse when unverifiable | 无 ISBN、无许可、来源不可达、元数据冲突未校验、命中禁用来源 / no ISBN, no license, unreachable source, unverified metadata conflict, forbidden source | 返回拒答模板与合法替代，不猜测、不伪造 / return refusal template + legal alternatives; never guess or fabricate | false |

## 4. 白名单分级（渠道展示口径） / Whitelist Tiering (Channel Display)

渠道分级的唯一事实源是 `references/whitelist.yaml`。本节只说明展示规则：

The sole source of truth for channel tiering is `references/whitelist.yaml`. Display rules:

- **A 级 / Tier A**：开放许可全文，可直接回链，仍须带地域限制与审计字段。/ Open-licensed full text; directly linkable, still carries geo restriction and audit fields.
- **B 级 / Tier B**：开放许可但须逐篇读 license 再决定入库，不得按来源整体放行。/ Open-licensed but per-item license must be read before ingest; never allow by source as a whole.
- **C 级 / Tier C**：仅元数据加授权跳转，不提供全文。/ Metadata + authorized redirect only; no full text.
- **D 级 / Tier D**：禁用来源，命中即硬拒绝，不出现在报告任何区块（仅以拦截配置形式存在）。/ Forbidden sources; hard-refused on hit; never appears in any report section (exists only as interception config).
- **待查验 / Pending**：实测未通过或端点未补测的来源，进入报告的待查验渠道区，不作为可用渠道放行。/ Sources failing probe or with unverified endpoints go to the pending section; never released as usable channels.

每个渠道行必须展示：来源名、分级、你能获得（全文口径）、许可原文、地域提示、说明。后台运行细节（通道、HTTP 状态、字节数）不展示到前端。

Every channel row must show: source name, tier, what you get (full-text policy), license text, geo restriction, and notes. Backend run details (channel, HTTP status, byte count) are not shown on the frontend.

## 5. 专家技能（展示口径） / Expert Skills (Display)

专家角色定义的唯一事实源是 `references/expert-team.yaml`，包含：

The sole source of truth for expert roles is `references/expert-team.yaml`, including:

| 专家 Expert | 职责 Role | 允许来源分级 Allowed tiers | 输出物 Outputs |
| --- | --- | --- | --- |
| 书目核验员 / Bibliographic Verifier | 题名/责任者/版本/标识符可信度，中文书三方交叉 / title, author, edition, identifier credibility; Chinese-book triple cross-check | A、B、C | 引文卡、交叉校验结论、候选标识符清单 / citation cards, cross-check conclusions, candidate identifiers |
| 引文审计员 / Citation Auditor | 审计字段完整性/引文卡一致性/拒答留痕，含许可与地域提示复核 / audit-field completeness, citation-card consistency, refusal trail, incl. license & geo review | A、B、C | 审计复核意见、拒答模板、降级事件记录 / audit review, refusal template, degradation events |
| 公版文本策展专家 / Public-Domain Curator | 公版选书、版本比对、地域版权期核验 / public-domain selection, edition comparison, geo copyright-term check | A | 引文卡与合法替代建议 / citation cards and legal alternatives |
| 白名单与许可变更监测 / Whitelist & License Change Monitor | 按周期复核白名单可达性、许可声明与地域提示变化 / periodic review of whitelist reachability, license statements, geo notes | A | 变更摘要与受影响资产清单 / change summary and affected assets |

D 级来源不出现在任何专家角色、任务与交接物中。/ Tier-D sources never appear in any expert role, task, or handoff.

## 6. 最小工具面（5 个函数） / Minimal Tool Surface (5 functions)

```
search_bibliographic_metadata(query: str, *, title: str | None = None, author: str | None = None, isbn: str | None = None, lang: str | None = None, channel: str = "auto") -> list[MetadataRecord]

resolve_open_access_version(record: MetadataRecord, *, read_license: bool = True, verify_geo: bool = True) -> OpenAccessVersion | Deny

get_archive_metadata(identifier: str, *, source: str, id_type: Literal["pg_id", "isbn", "doi", "ol_key"]) -> ArchiveRecord

list_authorized_local_library(scope: str, *, credential: str) -> list[LocalItem]

fetch_chapter(item: LocalItem | OpenAccessVersion, *, range: str | None = None, authorization: str) -> Chapter | ReplyTemplate
```

约束 / Constraints:

- 每个返回值都必须携带第 8 节全部审计字段。/ Every return value carries all audit fields from section 8.
- `channel="auto"` 时优先 WebFetch / Agent 出口，本机 curl 直连视为不可达并降级。/ Prefer WebFetch / Agent egress; treat local curl as unreachable and degrade.
- 不提供 `download_all` / `bulk_export` 一类隐式批量接口；任何下载或批量导出必须传入显式 `authorization`，逐条写审计日志，否则返回拒答模板。/ No implicit bulk interfaces; any download/export requires explicit `authorization` and per-item audit logging, else refusal template.
- `fetch_chapter` 仅按授权范围返回章节；`read_license` 为 false 或 license 不可读时不得放行全文。/ `fetch_chapter` returns only within authorization scope; never release full text when `read_license` is false or license unreadable.

## 7. 双通道降级、缓存、限速与审计日志 / Dual-Channel Degradation, Cache, Rate Limit, Audit Log

- 双通道降级：C（本机 curl 直连）失败自动切 W（WebFetch / Agent 出口）；同一通道同一 URL 只发一次请求，不重试。/ Dual-channel degradation: C (local curl) auto-switches to W (WebFetch / Agent egress) on failure; one request per channel per URL, no retries.
- 端点级固定路由：DOAB 永久走 OAI-PMH，不走 `/rest/`。/ Fixed endpoint routing: DOAB always via OAI-PMH, never `/rest/`.
- 反爬熔断：命中 403、Anubis、反爬文案立即放弃该端点，不重试、不换通道、不绕过。/ Anti-scraping circuit breaker: on 403, Anubis, or anti-scraping text, abandon the endpoint; no retry, no channel switch, no bypass.
- 缓存：以 `source_url` 加书目标识为键，写入 `accessed_at` 与 TTL；命中时标注 `cache_hit`。/ Cache keyed by `source_url` + book identifier, storing `accessed_at` and TTL; mark `cache_hit` on hit.
- 限速：同一域名串行请求并设置最小间隔。/ Rate limit: serial requests per domain with minimum interval.
- 审计日志：每次调用（含缓存命中与拒答）写一条，记录全部审计字段、`channel`、`cache_hit`、决策（allowed / denied）及理由。/ Audit log: one record per call (including cache hits and refusals) with all audit fields, `channel`, `cache_hit`, decision (allowed/denied), and reason.

## 8. 必带审计字段 / Required Audit Fields

| 字段 Field | 含义 Meaning | 取值来源 Source |
| --- | --- | --- |
| `source_url` | 来源 URL / source URL | 实测 URL 或权威页面，不臆造 / probed or authoritative, never fabricated |
| `accessed_at` | 访问日期 / access date | 运行时记录，缓存命中时保留原始日期 / recorded at runtime; keep original date on cache hit |
| `license` / `license_url` | 许可及许可 URL / license and license URL | 响应字段或站方声明原文 / response fields or site statement |
| `format` / `content_type` | 格式与 content-type / format and content-type | 按实际响应填写 / per actual response |
| `geo_restriction` | 地域限制 / geo restriction | 来源地域说明，公版类必填 / source geo note; required for public-domain |
| `http_status` / `reachability` | HTTP 状态与可达性 / HTTP status and reachability | 实测值，不伪造 / probed values, never fabricated |
| `fulltext_allowed` | 是否允许取全文 / whether full text is allowed | 由权限层级、许可、地域、交叉校验结果共同决定 / decided by tier, license, geo, cross-check |
| `pg_id` / `isbn` / `doi` / `ol_key` | 书目标识 / book identifiers | 对应来源返回的标识，缺失填未知，不猜测 / returned by source; unknown if missing, never guessed |

## 9. 拒答模板与合法替代 / Refusal Template & Legal Alternatives

```
无法提供该书全文。/ We cannot provide the full text of this book.
原因：[无合法开放许可 / 仅授权可得 / 元数据冲突未通过交叉校验 / 来源不可达 / 命中禁用来源]
Reason: [no legal open license / authorized-only / metadata conflict unverified / source unreachable / forbidden source hit]
已核验：[source_url、accessed_at、http_status、license、fulltext_allowed=false、geo_restriction]
Verified: [source_url, accessed_at, http_status, license, fulltext_allowed=false, geo_restriction]
合法替代 / Legal alternatives:
  - 出版社官方页 / Publisher official page：核对版本、ISBN、试读范围 / check edition, ISBN, preview scope
  - 图书馆 OPAC / Library OPAC：核对馆藏与书目 / check holdings and bibliography
  - 正版只读页 / 试读页 / Authorized read-only / preview page：仅在线阅读，不等于全文可得 / online reading only, not full-text availability
  - 机构订阅 / 个人已购授权 / Institution subscription / personal purchase：经 list_authorized_local_library 核验 / verify via list_authorized_local_library
说明：查到 ISBN、试读页或可在线阅读，均不等于全文可得。本 Skill 不提供受版权作品全文下载，
也不提供任何下载入口或绕过办法。
Note: an ISBN hit, a preview page, or online reading never equals full-text availability. This Skill never
supplies full-text downloads of copyrighted works and never provides any download entry or bypass.
```

## 10. 中文书元数据交叉校验 / Chinese-Book Metadata Cross-Check

- 中文书须以出版社官方页 + 图书馆 OPAC 交叉校验后再引用；冲突时只列候选并标注「版本待核」。/ Chinese books must be cross-checked against the publisher's official page and library OPAC before citation; on conflict, list candidates only and mark "edition pending".
- 空结果（numFound=0）转交叉校验分支或按无许可规则拒答，不得判定为「该书不存在」。/ Empty results (numFound=0) go to the cross-check branch or refusal per no-license rule; never judged as "the book does not exist".
- 每次校验结果写入审计日志，引文卡标注「元数据来源与置信度」。/ Every check is logged; citation cards note "metadata source and confidence".

## 11. 触发词与使用示例 / Triggers & Examples

触发词 / Triggers：找电子书、免费电子书、免费正版、公版书、public domain、开放获取、open access、OA、能不能下载全文、有没有 PDF / txt / epub、哪里能免费看、ISBN 查书、试读页、电子书检索、合法渠道、电子书专家、电子书报告、Gutenberg、arXiv、DOAB、OAI-PMH、Open Library、CC BY、CC0。

示例 1（生成导航报告）/ Example 1 (render navigation report)

- 输入：「帮我看看有哪些合法的电子书渠道可以选」/ "Show me the legal ebook channels I can choose from"
- 行为：运行 `render_report.py` 生成 HTML 报告，展示专家技能区、A/B/C 合法渠道区、待查验渠道区，供用户点选。/ Run `render_report.py` to generate the HTML report with expert-skill, A/B/C legal-channel, and pending-verification sections for the user to pick.

示例 2（中文在版书 → 拒答加交叉校验）/ Example 2 (in-print Chinese book → refusal + cross-check)

- 输入：「《置身事内》有免费正版全文吗」/ "Is there a legal free full text of this in-print Chinese book"
- 行为：命中元数据后与出版社官方页、图书馆 OPAC 交叉校验，冲突不采信单一记录；结论「仅授权可得」，`fulltext_allowed=false`；返回拒答模板加合法替代。/ After a metadata hit, cross-check with publisher page and library OPAC; do not trust a single record on conflict; verdict "authorized-only", `fulltext_allowed=false`; return refusal template plus legal alternatives.

示例 3（公版英文全文 → A 级）/ Example 3 (public-domain English full text → Tier A)

- 输入：「找几本公版英文小说的全文 txt，要能合法下载」/ "Find public-domain English novels as full-text txt, legally downloadable"
- 行为：按已知 PG 编号直取 `.txt`（禁止爬检索页），`fulltext_allowed=true`；写入地域限制字段，不声称「全球公版」；输出全部审计字段。/ Fetch `.txt` directly by known PG number (never scrape the search page), `fulltext_allowed=true`; write geo-restriction fields; never claim "global public domain"; output all audit fields.

## 12. 包结构与交付 / Package Structure & Delivery

- 包结构：`SKILL.md` + `references/` + `scripts/`。/ Package: `SKILL.md` + `references/` + `scripts/`.
- 交付：渲染脚本生成的 HTML 报告为单文件交付物；skill 包打包为 zip。/ Delivery: the HTML report from the render script is a single-file deliverable; the skill package is zipped.
- 校验要点：frontmatter 字段齐全、`description` 含用途与触发词、正文含拒答模板与审计字段说明、不含禁用来源与下载入口、不声称「全球公版」。/ Checkpoints: complete frontmatter, `description` with purpose and triggers, refusal template and audit fields in body, no forbidden sources or download entries, no "global public domain" claims.
