---
name: 3gpp-scout
description: Semantic search over the full 3GPP TS/TR corpus (Rel-15 through Rel-21, 8,700+ document versions), plus a TDoc catalog for recent meetings of RAN1 to RAN4, SA1 to SA6, CT1, CT3, CT4 and the RAN, SA and CT plenaries (currently 60+ meetings, 55,000+ registered TDocs, 50,000+ parsed) with quoted proposals, hybrid TDoc text search, meeting decisions (pilot subset), and on-demand TDoc fetch. Company positions are quoted from the TDocs that state them. Cross-meeting stories are not built yet. Can also follow topics on the user's Scout account, after the user confirms; followed topics send update emails by default. The hosted index stays current as 3GPP publishes new and revised specs. Hosted MCP at https://api.3gppscout.com/mcp/.
version: 1.7.0
homepage: https://3gppscout.com
metadata:
  openclaw:
    requires:
      env:
        - SCOUT_API_KEY
    primaryEnv: SCOUT_API_KEY
---

# 3GPP Scout API: Agent Skill Guide

You have access to the 3GPP Scout API, a semantic search engine over
3GPP technical specifications. Use it to find specific information
in 3GPP standards documents (TS and TR series), and to look up TDocs
(meeting contributions, CRs, liaison statements, summaries) by ID,
company, meeting, agenda item, or the topics their text discusses.

## Provider & Pricing

**Provider:** [3GPP Scout](https://3gppscout.com)
**Homepage:** [3gppscout.com](https://3gppscout.com)
**Dashboard:** [dashboard.3gppscout.com](https://dashboard.3gppscout.com)
**API Docs:** [api.3gppscout.com/docs](https://api.3gppscout.com/docs)
**Terms of Service:** [3gppscout.com/terms](https://3gppscout.com/terms)
**Privacy Policy:** [3gppscout.com/privacy](https://3gppscout.com/privacy)
**Copyright / takedown:** [3gppscout.com/copyright](https://3gppscout.com/copyright)

3GPP Scout is an independent product and is not affiliated with, endorsed or sponsored by 3GPP, ETSI or any 3GPP Organizational Partner. 3GPP™ is a trade mark of ETSI registered for the benefit of its Members and of the 3GPP Organizational Partners. Excerpts are quoted for reference and the official documents govern. Copyright, correction or removal requests: contact@3gppscout.com.

Direct REST and MCP requests share a monthly request allowance. The
**Free** plan includes 300 requests per UTC calendar month.
**Pro** includes 5,000 requests per calendar month for **$8/month**.
Past the plan, prepaid credit pays 2 cents a request. View usage or upgrade at
[dashboard.3gppscout.com/dashboard/billing](https://dashboard.3gppscout.com/dashboard/billing).

## Base URL

```
https://api.3gppscout.com
```

## Authentication

All search and document endpoints require a Bearer token (API key).

**How to get an API key:**
1. Sign up or log in at [dashboard.3gppscout.com](https://dashboard.3gppscout.com)
2. Go to the **API Keys** page
3. Create a new key: it will start with `sk-`

**Set your API key** via environment variable:
```
export SCOUT_API_KEY="sk-your-key-here"
```
Or set `skills."3gpp-scout".apiKey` / `skills."3gpp-scout".env.SCOUT_API_KEY` in `~/.openclaw/openclaw.json`.

The key is included in every request as a Bearer token:
```
Authorization: Bearer $SCOUT_API_KEY
```

## MCP Agent Setup

The same data is available as a hosted Streamable HTTP MCP server:

```
https://api.3gppscout.com/mcp/
```

Set it up only when the user asks for it. Tell the user which file or command
changes their client, and keep their other MCP servers.

- **Cursor:** add the JSON below to `.cursor/mcp.json` (this project) or
  `~/.cursor/mcp.json` (all projects).
- **Claude Code:** `claude mcp add --transport http 3gpp-scout https://api.3gppscout.com/mcp/`,
  then connect it with `/mcp`.
- **Codex:** `codex mcp add 3gpp-scout --url https://api.3gppscout.com/mcp`,
  then `codex mcp login 3gpp-scout`.
- **Other clients:** add a remote Streamable HTTP server with that URL. Many
  accept the same JSON:

```json
{
  "mcpServers": {
    "3gpp-scout": {
      "url": "https://api.3gppscout.com/mcp/"
    }
  }
}
```

The server uses OAuth 2.1: the first connection or tool call opens a browser
for sign-in, and no API key goes in the configuration. A client without a
browser can send the header `Authorization: Bearer $SCOUT_API_KEY` instead,
read from an environment variable or secret store. To check the connection,
call `read_clause` with `spec="38.331"` and `clause="5.3.3"`.

### MCP tools

The server has 24 tools named for what an agent wants to do. Typical flow:
`search_specs` to find the clause that defines a behavior, `read_clause` to
quote it, `clause_history` to check later releases, then the meeting tools to
see what is still being discussed.

- Specifications: `search_specs`, `read_clause`, `clause_history`,
  `lookup_reference` (a cause code, timer, information element or message by
  name or number, or a term or abbreviation a spec defines), `get_procedure`
  (a whole signaling procedure in one request), `find_conformance_tests`.
- Meetings, TDocs and companies: `search_meeting_documents`, `find_meetings`,
  `get_meeting_decisions`, `get_tdoc`, `company_positions`.
- Simulation results: `find_simulation_results`.
- Message and IE structures: `explore_structure`.
- Trends (Pro, team plans and credit): `find_trends`, `get_trend`.
- Signaling traces: `check_signaling_trace`.
- Core-network tests: `run_core_test`.
- Formulas: `explore_formula`.
- Followed topics: `find_topics_to_follow`, `follow_topic`,
  `list_followed_topics`, `update_followed_topic`, `unfollow_topic`,
  `get_followed_topic_updates`.

The sections below describe the REST endpoints behind these tools. The MCP
tool that serves an endpoint is in parentheses; an endpoint without one is
REST only (images, IETF RFCs, news, organizations, TDoc fetch and batch reads).
Before 2026-10-26 MCP tools were named after REST routes; use the tool names
above.

## Monthly Quota Exhaustion

REST API keys and OAuth-authenticated MCP tools share the same request
allowance. Retrieval inside Scout's hosted chat never uses it, whether the
chat runs on Scout credits or the user's own model key. Over MCP, an exhausted allowance comes back as one plain
sentence with the plan, the reset date and the upgrade link: tell the user, and do not retry or switch to another
source without saying why. Near the limit, a tool result can end with a one-line notice of the requests left; pass
that on to the user too. If a REST endpoint returns HTTP `402`, inspect the error's
`detail` object. The stable machine-readable code is
`api_quota_exhausted`, and the response includes:

- `current_plan`
- `used`, `limit`, and `remaining`
- `reset_at` as a UTC timestamp
- `upgrade.plan` (`Pro`)
- `upgrade.price` (`8 USD` per month)
- `upgrade.requests_per_month` (`5000`)
- `upgrade.url` (`https://dashboard.3gppscout.com/dashboard/billing`)

Do not retry repeatedly while `remaining` is zero. Wait until `reset_at` or
present the absolute `upgrade.url` to the user. FastMCP-generated tools expose
the same FastAPI error payload.

Trends routes on Free without credit return `402` with code `trends_requires_plan`
instead, with `message`, `current_plan` and, where offered, `upgrade`: Trends
needs Pro, a team plan or credit, so waiting for the monthly reset does not
help.

## Excerpt Limits

Each call returns at most one clause (one TDoc section for TDocs) and 2,000
words of 3GPP spec or TDoc text. Quote short excerpts with the `citation`
line and link the user to `official_url` for the full text.

- `GET /sections`: `truncated`, `truncation_reason` (`word_limit` or
  `one_clause_per_call`), `returned_words`, `total_words`, `limit_words`,
  `citation`, `official_url`, `next_step`. All versions in one response share
  the 2,000 words. `prefix=true` lists sub-clauses without text; fetch each
  one separately.
- `GET /tdocs/{tdoc_id}` and `POST /tdocs/{tdoc_id}/fetch`: `units` and
  `text` share the 2,000 words. `excerpt` has `returned_words`,
  `limit_words`, `truncated` and `official_url`. `text` stops at the first
  section boundary; `next_step` says how to read any other part (`section`,
  `find` or `cursor`).

Do not try to rebuild a spec or TDoc from many calls. Daily volume per user
is monitored (more than 50 sections of one spec, 20 TDocs, or 40,000 words
in a day triggers a review).

## Rate Limits

Each user may make up to 1,000 requests per minute (rolling 60-second window)
and have up to 8 requests in flight at once, across REST and MCP. Over either
limit the API returns HTTP `429` with a `Retry-After` header and a `detail`
object; MCP tool errors include the same object in their text:

- `code`: `rate_limit_exceeded` or `concurrency_limit_exceeded`
- `limit`, and `window_seconds` for the per-minute limit
- `retry_after_seconds`
- `retryable`: `true`

Wait `retry_after_seconds`, then retry the same call. A 429 does not consume
the monthly allowance. Do not tell the user a search found nothing when it
was rate limited.

## Available Endpoints

### POST /search/text

Semantic search over specification text. This is your primary tool.

**Request body (JSON):**

| Parameter              | Type   | Default | Description                                     |
|------------------------|--------|---------|-------------------------------------------------|
| query                  | string |:       | **Required.** Natural language search query      |
| match_count            | int    | 30      | Candidate matches before reranking (1–200)       |
| match_threshold        | float  | 0.0     | Minimum similarity score (0–1)                   |
| rerank                 | bool   | true    | Rerank results for higher precision              |
| rerank_top_k           | int    | 10      | Results to keep after reranking (1–50)           |
| include_section_text   | bool   | true    | Include the full parent section text             |
| deduplicate            | bool   | true    | Collapse duplicates across releases/versions; see `also_in` |
| filter_release         | string | null    | e.g. "Rel-19", "Rel-15"                         |
| filter_doc_type        | string | null    | "TS" or "TR"                                     |
| filter_doc_number      | string | null    | e.g. "38.331", "23.501"                          |
| filter_series          | string | null    | e.g. "38" (NR/5G), "23" (system architecture)   |
| filter_section_number  | string | null    | e.g. "5.3.3"                                     |

**Response fields:**

| Field           | Type          | Description                                |
|-----------------|---------------|--------------------------------------------|
| query           | string        | Echo of the search query                   |
| results         | TextResult[]  | Matching text chunks                       |
| total           | int           | Number of results returned                 |
| reranked        | bool          | Whether reranking was applied              |
| elapsed_ms      | float         | Server processing time in ms               |

Each **TextResult** contains:
- `doc_number`, `doc_type`, `version`, `release`: document metadata
- `section_number`, `section_title`: which section the chunk is from
- `content`: the matched text chunk
- `similarity`: semantic similarity score (0–1)
- `relevance_score`: reranker score (0–1), present when reranked
- `section_text`: full parent section text (when include_section_text=true)
- `section_token_count`: token count of the parent section
- `also_in`: when deduplicate is true, other releases/versions that matched the same section (each entry has `release`, `version`, and scores)

### POST /search/images

Semantic search over figures, diagrams, and tables in specifications.

**Request body (JSON):**

| Parameter          | Type   | Default | Description                            |
|--------------------|--------|---------|----------------------------------------|
| query              | string |:       | **Required.** Natural language query   |
| match_count        | int    | 10      | Number of results (1–50)               |
| match_threshold    | float  | 0.3     | Minimum similarity (0–1)               |
| deduplicate        | bool   | true    | Collapse duplicates across releases/versions; see `also_in` |
| filter_release     | string | null    | e.g. "Rel-19"                          |
| filter_doc_number  | string | null    | e.g. "38.300"                          |
| filter_series      | string | null    | e.g. "38"                              |

Each **ImageResult** contains:
- `doc_number`, `doc_type`, `version`, `release`: document metadata
- `section_number`: which section the image is in
- `caption`: figure/table caption
- `context_before`, `context_after`: surrounding text
- `image_path`: path to the image file
- `similarity`: semantic similarity score
- `also_in`: when deduplicate is true, other releases/versions for the same figure (each entry has `release`, `version`, and `similarity`)

### POST /search/combined

Text + image search in a single request. Useful for broad questions where
both text passages and diagrams are relevant.

**Request body (JSON):**

| Parameter              | Type   | Default | Description                               |
|------------------------|--------|---------|-------------------------------------------|
| query                  | string |:       | **Required.** Natural language query       |
| text_match_count       | int    | 30      | Text candidates before reranking (1–200)   |
| text_match_threshold   | float  | 0.0     | Text similarity threshold (0–1)            |
| rerank                 | bool   | true    | Rerank text results                        |
| rerank_top_k           | int    | 10      | Text results after reranking (1–50)        |
| include_section_text   | bool   | true    | Include full parent section text           |
| image_match_count      | int    | 5       | Image results to return (1–50)             |
| image_match_threshold  | float  | 0.0     | Image similarity threshold (0–1)           |
| filter_release         | string | null    | Filter both searches by release            |
| filter_doc_type        | string | null    | Filter text search by doc type             |
| filter_doc_number      | string | null    | Filter both searches by document           |
| filter_series          | string | null    | Filter both searches by series             |
| filter_section_number  | string | null    | Filter text search by section              |

**Response** has `text_results` (TextResult[]) and `image_results` (ImageResult[]).

### GET /documents

List available 3GPP documents with metadata. Use filters to check if a specific
document or release is indexed: this is fast (1-2 lookups). Without filters
returns all ~3,200 documents which is slower.

**Query parameters:**

| Parameter   | Type   | Default | Description                                        |
|-------------|--------|---------|----------------------------------------------------|
| doc_number  | string | null    | Filter by document number, e.g. "38.811". **Recommended.** |
| release     | string | null    | Filter by release, e.g. "Rel-19"                   |
| series      | string | null    | Filter by series, e.g. "38"                         |
| doc_type    | string | null    | Filter by type: "TS" or "TR"                        |

**Example:** Check if TR 38.811 has a Rel-19 version:
```
GET /documents?doc_number=38.811&release=Rel-19
```

### GET /documents/{document_id}

Get a single document by its numeric ID.

### GET /sections

Fetch one clause's text by section number (up to 2,000 words, see Excerpt Limits).

**Query parameters:**

| Parameter       | Type   | Default | Description                                                                            |
|-----------------|--------|---------|----------------------------------------------------------------------------------------|
| section_number  | string |:       | **Required.** Numeric (`5.3.3`), trailing-letter (`5.3.1a`), or annex (`A.1`, `B.2.3`) |
| doc_number      | string |:       | **Required.** e.g. `38.331`, `23.501`                                                  |
| version         | string | null    | e.g. `19.1.0`                                                                          |
| release         | string | null    | e.g. `Rel-19`                                                                          |
| prefix          | bool   | false   | Also list sub-sections, titles only: numeric (`5.4` → `5.4.1`) and annex (`A` → `A.1`) |

**Behavior on no match:** Returns HTTP 200 with an empty list `[]`. If you get an empty
list, call `GET /sections/toc?doc_number=…` to see the document's actual section IDs -
your section number may use a different form (e.g. annex letter case, or the doc isn't indexed yet).

### POST /sections/batch

Read up to 10 clauses in one call, from one or several documents. Body:
`{"sections": [{"doc_number": "38.331", "section_number": "5.3.5"}, {"doc_number": "38.321", "section_number": "5.4.6"}]}`
(each item may add `version` or `release`). Each result has a `status` (`ok`, `section_not_found` with
`nearest_sections`, `document_not_found`, or `error`), the clause with its citation (up to 2,000 words
each), and its sub-clauses as numbers and titles (all up to 40, else the direct ones). Each clause read counts as one request toward the
monthly quota (`requests_counted`); a clause not found or with status `error` does not count. With fewer requests left than
clauses, the call returns 402 and reads nothing.

### GET /sections/toc

Table of contents for a document: section numbers and titles without full text.

**Query parameters:**

| Parameter   | Type   | Default | Description                      |
|-------------|--------|---------|----------------------------------|
| doc_number  | string |:       | **Required.** e.g. "38.321"      |
| version     | string | null    | e.g. "19.1.0"                    |

### GET /reference/procedure (`get_procedure`)

A whole signaling procedure in one request instead of one clause per call:
`?name=RRC connection establishment`, `?name=S6a attach&release=Rel-16`, or
`?name=registration&spec=24.501&clause=5.5.1.2`. Returns the steps in
signaling order (clause, nodes, messages sent and received, check excerpts,
result codes, timers), the messages with their direction and mandatory and
conditional fields, every cause value, Diameter result code or SIP response
with its number and name, and the timers. Spec text comes back only as check
excerpts of at most 50 words; read a step in full with `GET /sections`.

### GET /reference/structure (`explore_structure`)

The fields of a message, IE or data type as a tree, for one release:
`?name=RRCReconfiguration`, `?name=ULR&spec=29.272`, or `?spec=24.501&clause=9.11.3.7`.
Give `name`, or `spec` and `clause`; optional `family` (`rrc`, `nas` with SGsAP,
`diameter`, `sbi`, `ran` for NGAP, XnAP, F1AP, E1AP, S1AP, X2AP, NRPPa
and LPPa, or `tlv` for GTPv2-C and PFCP), `release` (for example `Rel-17`), `compare` (the
fields added, removed and changed against another release) and `export`
(`asn1` or `ccf` as the spec writes it, or a generated `c`, `python` or
`json_schema`). Each field has its type, range or size, presence with the
condition, and the defining clause, with `citation` and `official_url`. A
table Scout cannot read comes back unparsed with the clause text. Counts
as one request.

### GET /images/{doc_number}/{version}/{image_index}

Fetch an extracted image (PNG) from a specification. No authentication required.

The `image_path` field in image search results (e.g. `/images/38.300/19.1.0/5`)
maps directly to this endpoint. Construct the full URL as:

```
https://api.3gppscout.com/images/{doc_number}/{version}/{image_index}
```

Returns `image/png` on success, 404 if the image doesn't exist.
Unauthenticated and cacheable. Does not count toward the monthly request allowance.
Per-IP rate limits may return 429.

## TDoc Catalog

TDocs are the documents submitted to 3GPP working group meetings. The TDoc
catalog is separate from the TS/TR corpus. It holds the full registers of the
recent meetings of RAN1 to RAN4, SA1 to SA6, CT1, CT3, CT4 and the RAN, SA and CT
plenaries (currently 60+ meetings, 55,000+ registered TDocs, 50,000+ parsed and
searchable), TDocs linked
by revision, and any TDoc fetched on demand (usually within seconds). Meeting
decisions from chair notes and reports are extracted for a pilot subset so far.
Company positions are quoted from the TDocs that state them; cross-meeting
stories are not built yet. Each call is one metered request. The MCP tool that
serves an endpoint is in parentheses.

### POST /analyze/trace (`check_signaling_trace`)

Checks a signaling trace against the 3GPP specs. Send JSON with `flow` (the
tshark `-V` or Wireshark text view, tshark `-T json`, the Wireshark packet
list, or a ladder with one message per line such as
`UE -> AMF: Registration request`) or `capture_base64` (a pcap or pcapng
capture, at most 5 MB), or upload the capture itself with
`Content-Type: application/vnd.tcpdump.pcap`. Optional `release` (for example
`Rel-17`). Returns the call-flow ladder as text and Mermaid, the procedures
found with their outcome, and findings (error, warning or info) on message
order, mandatory fields, cause and result codes and timers, each with its
spec, version, clause and a short quote. Covers 5GS registration with
authentication and security mode control, PDU session establishment, NAS
integrity protection, NGAP responses and the S6a procedures of TS 29.272 (AIR,
ULR, PUR, NOR, CLR, IDR, DSR, RSR). `coverage` names the protocols in the input
that were not checked, such as RADIUS, EAP, SIP or another Diameter interface.
With `coverage.status` `none` nothing was checked, so an empty findings list is
not a pass. `clean_note` says what a result without errors means: the checks
that ran passed, not that the node is correct. A finding with `needs_check` is
a point the trace cannot settle. The input is not stored and subscriber
identities are masked. One check runs at a time per server: a 503 `check_busy`
means retry in a few seconds. Counts as one request.

### POST /lab/runs (`run_core_test`)

Runs a core-network test scenario on an Open5GS 5G core with a UERANSIM gNB
and UE (or the Open5GS HSS for S6a). `GET /lab/scenarios` lists the
scenarios and the choices for each parameter. Send JSON with `scenario`
(for example `registration_reject`), `params` with one value per parameter
(for example `{"cause": "no_allowed_slice"}`; omitted parameters take the
first choice) and optional `release` (for example `Rel-17`). Returns what
ran, what the spec expects for that case (spec and clause), the 5GMM, 5GSM
or Diameter causes the core sent, network function log highlights, and the
decoded trace checked against the specs as `POST /analyze/trace` does.
`GET /lab/runs/{run_id}` fetches a run again and
`GET /lab/runs/{run_id}/trace.pcapng` downloads its capture. Runs are
recorded runs of the real core, and each result says so. Counts as one
request.

### GET /reference/formula (`explore_formula`)

A formula from a 3GPP clause, checked against the indexed clause text:
`?formula=nr_max_data_rate` (TS 38.306 clause 4.1.2), `uma_los_pathloss` or
`uma_nlos_pathloss` (TR 38.901 clause 7.4.1) or `ota_min_range_length`
(TS 37.544 clause A.3.3), or `?spec=37.544&clause=A.3.3`. Optional `values`
computes your case, for example `values=F=1.6,D=0.3` (the symbol ids are in
the result), and `release` (for example `Rel-18`). Returns the formula as
the spec writes it, every symbol with the clause's definition, unit and
allowed values or range (and whether the range comes from the spec), and
one worked example, with `citation` and `official_url`. A clause that no
longer has the formula returns `found: false`. Counts as one request.

### GET /tdocs/{tdoc_id} (`get_tdoc`)

One TDoc: title, `doc_kind`, register `status`, `status_label`, meeting,
agenda item, `sources` (companies with `role`: submitter, co_submitter,
editor), revision links, and `official_url`.

| Parameter      | Type   | Default | Description                                               |
|----------------|--------|---------|-----------------------------------------------------------|
| include        | string | null    | Comma-separated: `units`, `text`, `revisions`             |
| section        | string | null    | One section: a name from `text.outline`, a number or heading words |
| find           | string | null    | The part about a topic; other matches in `find.sections`  |
| cursor         | string | null    | Read on from `text.cursor`; not with `section` or `find`  |
| text_offset    | int    | 0       | First text block, by position                             |
| max_text_chars | int    | 30000   | Character budget (max 150000); text is also capped at one section and 2,000 words |

A long TDoc (a meeting report, chair notes) comes one section at a time. Read
it once with `include=text`, then use `find` or a `section` from
`text.outline`. Each read is one request; an unknown section (404
`section_not_found`) and a `find` with no match are not counted.

`units` are the numbered "Proposal N" and "Observation N" blocks, each with a
verbatim `quote` and an `anchor` (`R1-2605951.docx#p21` is paragraph 21,
`#page4-p2` is page 4 paragraph 2). `content.status` is `complete`, `partial`
(see `partial_reasons`), or `not_retrieved`. Errors: 404 `tdoc_not_indexed`
(call fetch), 404 `tdoc_not_found`, 410 `tdoc_withdrawn` (metadata in
`detail.tdoc`).

### POST /tdocs/{tdoc_id}/fetch (REST only)

Downloads and parses a TDoc from the 3GPP server, usually within 60 seconds,
including TDoc IDs the catalog does not know yet. Same response shape as
`GET /tdocs/{tdoc_id}` plus a `fetch` block. Idempotent. Returns 202
`tdoc_fetch_in_progress` with `retry_after` if a fetch for the same TDoc is
still running. Legacy `.doc` results are `partial`; legacy `.ppt` returns
`content.status = "unavailable"` with a reason. When the 3GPP server refuses
the download or does not answer, it returns 503 `tdoc_source_unavailable`
with `retry_after` and `queued`: the TDoc is not missing, Scout downloads it in
the background, and a call after `retry_after` seconds returns it.

### GET /tdocs (REST only; over MCP use `search_meeting_documents` with `company`, `group` or `meeting`)

Filters: `source` (company name, alias, or org_id; misspellings such as
"Manevir" resolve to Mavenir), `role`, `meeting` (`R1-126` or `RAN1#126`),
`group` (`R1`, `RAN2`, `S2`), `agenda_item` (includes sub-items), `doc_kind`,
`status`, `work_item`, `spec`, `since`, `until` (meeting start date),
`posted_since`, `posted_until` (register upload date, newest upload first),
`q` (words in title or abstract), `limit`, `cursor`. Returns `tdocs`, `total`, `next_cursor`,
`source_resolution`, and `coverage` (the meetings searched). An ambiguous
company returns 409 `organization_ambiguous` with candidates. Matches titles
and metadata, not document text.

### POST /tdocs/search (`search_meeting_documents`)

Searches the text of indexed TDocs by meaning and by exact term, then reranks.
Exact identifiers in the query are matched literally and passages containing
them come first: TDoc IDs (`R2-2008188`), IE names (`ta-CommonDrift`), spec
numbers (`38.213`), and quoted phrases.

| Field        | Type     | Default | Description                                                  |
|--------------|----------|---------|--------------------------------------------------------------|
| query        | string   | -       | Topic or exact term. Required.                               |
| filters      | object   | {}      | Same fields as `GET /tdocs`: `source`, `meeting`, `group`, `agenda_item`, `doc_kind`, `status`, `work_item`, `spec`, `release`, `since`, `until` (meeting start date), `posted_since`, `posted_until` (upload date) |
| unit_types   | string[] | null    | `proposal`, `observation`, or `body`                         |
| rerank_top_k | int      | 10      | Passages to return (max 50)                                  |
| max_per_tdoc | int      | 2       | Passages per TDoc; 1 gives a list of distinct TDocs          |
| include_text | bool     | true    | Include passage text                                         |

Each result has the TDoc fields of `GET /tdocs` (kind, register status,
meeting, agenda item, sources with roles, `official_url`) plus the passage:
`unit_type`, `unit_labels`, `page`, `anchor`, `text`, `relevance_score`,
`matched_by`, and `identifier_hits`. `filters.source` matches submitters and
co-submitters, not editors. `coverage` lists the meetings whose TDoc text is
indexed and how many TDocs each has indexed; report it with an empty result.
Errors: 400 `invalid_parameter`, 409 `organization_ambiguous`, 502
`search_unavailable`.

### GET /meetings and GET /meetings/{meeting_id} (`find_meetings` lists meetings; detail is REST only)

Meetings with dates, TDoc number ranges, counts, and `coverage`
(`full_register` or `partial`). The detail adds agenda items with TDoc counts,
key documents (chair notes, reports, summaries), `decision_sources`, and
decision counts. `GET /meetings/{meeting_id}/decisions`
(`get_meeting_decisions`) returns the recorded decisions with quotes and
`recorded_at`; `recorded_since` and `recorded_until` keep those Scout recorded
in a window.

### GET /organizations and GET /organizations/{org_id} (REST only)

`/organizations?q=Manevir` resolves a company name (`exact`, `fuzzy`,
`ambiguous`, `not_found`). The detail returns aliases and TDoc activity by
role, meeting, and kind.

### GET /positions (`company_positions`)

Company positions from contributions: what each submitter and co-submitter
proposed, opposed, or observed, with `stance`, a one-sentence `claim`, the
verbatim `quote`, `unit_label`, `anchor`, `target`, and the TDoc (ID, title,
kind, status, meeting, agenda item, official URL). Summary editors never hold
positions. Filters: `org`, `topic` (matched by meaning), `meeting`, `group`,
`agenda_item`, `stance`.

Compare mode: pass several companies,
`/positions?orgs=lekha-wireless,mavenir&topic=NTN%20timing%20advance`. Each
company is retrieved on its own; `groups` puts their positions about the same
technical object side by side (`target_key`), each group lists related meeting
`decisions`, and `organizations` gives each company's coverage (contributions,
contributions read, meetings, groups). An empty list with coverage means the
company made no in-scope contribution on the topic.

### POST /positions/search (`company_positions`)

"Who proposed what about X" across every company: `{"query": "common TA
drift"}`, optional `orgs`, `group`, `meeting`, `stance`. Each result is one
claim with all its submitting `organizations`, stance, quote, and TDoc;
`companies` counts results per company.

### GET /trends, GET /trends/{entity}/{id} and GET /trends/meta (`find_trends`, `get_trend`; Pro, team plans and credit)

Which work items, agenda topics, specs, company groups, working groups and
releases gained or lost share of a meeting's contributions, against the same
group's previous four meetings: `?entity=topic&group=R1` for the rising list
at RAN1's latest meeting. `entity` is required (`work_item`, `topic`, `spec`,
`company`, `group`, `release`); optional `group`, `meeting` (`R1-127`) or
`cycle` (`RP-114`), `sort` (`growth_low`, the default, lists only subjects
whose interval is above zero and whose baseline expected at least one
contribution; `share` gives the top list), `hint`, `company`,
`min_contributions` (default 8), `min_growth_pct`, `min_p_up`,
`min_expected` (default 1 on the rising list, 0 turns it off),
`include_agenda_headings` (topics named after agenda headings such as
"Others", "Other WGs", "Any other business" or LS and CR items are left out by default), `status`,
`limit` (up to 50) and `cursor`. Each item has `share` (per 1,000
contributions), `growth_pct` with a 90% interval (`growth_pct_low`,
`growth_pct_high`), `p_up`, a derived `hint` (null unless the numbers clearly
support one), the companies and the meeting's `status`. Growth is null with
`reason: "insufficient_data"` when the counts are too small.

`GET /trends/{entity}/{id}` is one subject's history, meeting by meeting and
per group, with evidence TDocs. `GET /trends/meta` (free) lists the collected
groups, cycles and method versions.

Figures describe a meeting and are not a forecast: say so, give growth with
its interval, and cite TDocs rather than the numbers alone. Pro and team
plans include Trends at one request per call. Credit pays for trends calls from
the first call. Free without credit gets HTTP `402` with
`detail.code` `trends_requires_plan`.

### GET /simulation-results (`find_simulation_results`)

Which companies reported what gain for a RAN1 agenda item or topic, against
which baseline: `?agenda_item=10.3.1&baseline=BG1`, or
`?topic=near-field&metric=loss`. Give `agenda_item` or `topic`; optional
`meeting`, `company`, `metric`, `baseline`, `source` (`text`, `figures` or
`all`), `comparisons_only`, `per_company` (1 to 10) and `max_companies`.
Results are grouped by company. Each has the value, unit, metric, what was
proposed, the TDoc, its `official_url`, the location (clause, table or
figure) and a verbatim quote. Baseline, scenario, assumptions and channel
model sit under `context`: context from the document, which may be
incomplete, so check the TDoc before relying on them. Values read from a
figure carry `read_from_figure` (approximate when read from the axes).
`coverage` lists the meetings in the table.

### GET /news/search (REST only)

What a company files with regulators, tells investors, or what the news
reports: `?company=AST SpaceMobile&query=interference`, optional `source`
(`fcc_ecfs`, `sec_edgar`, `gdelt`), `topic` (for example `ntn`,
`interference`), `since`, `until`. Each item has source, published date,
link, Scout's summary, up to three short quotes checked word for word against
the source, and linked `entities`. FCC items are metadata only (no quotes).
Treat items as context, never as evidence of what 3GPP specified or agreed;
cite the TDoc and spec tools for that.

## Follow topics

Following a topic sends the user a short, cited update after each 3GPP
meeting that touches a topic, company, spec or meeting, by email by default
(or in the app only). Follow calls do not count against the monthly request
allowance. Up to 20 active followed topics per user (409
`follow_limit_reached`).

Always confirm with the user before following:

1. `POST /follows/resolve` (`find_topics_to_follow`) with `{"query": "NTN
   timing advance"}`. Each candidate target has `target_type`, `target_id`,
   `label`, a one-line `reason`, `confidence`, and `included` (the resolver's
   guess; it can be wrong for phrases that are not agenda titles).
2. Choose which candidates to keep from their labels and reasons and what the
   user asked. Tell the user in plain words what following it will cover and
   ask whether to follow it.
3. After they agree, `POST /follows` (`follow_topic`) with `confirmed: true`,
   a `label`, and the kept `targets`. Without `confirmed: true` and targets
   the response is 409 `confirmation_required` with the resolution to show.

Also: `GET /follows` (`list_followed_topics`, check it before following to
avoid duplicates), `PATCH /follows/{follow_id}` (`update_followed_topic`:
label, targets, delivery `default`, `email` or `dashboard`, status `active` or
`paused`), `DELETE /follows/{follow_id}` (`unfollow_topic`), and `GET
/follows/{follow_id}/updates?since=` (`get_followed_topic_updates`, poll
instead of webhooks). The old `/trackers` routes and tracker tool names are
deprecated; reconnect MCP to see the new tools.

### Comparing companies

1. Call `GET /positions` once with every company in `orgs` and the topic
   (over MCP, `company_positions` with `companies`).
2. Compare within each group, never across groups: the companies in one
   group wrote about the same technical object.
3. Quote both sides verbatim with the TDoc ID, unit label, and anchor.
4. Cite the group's `decisions` as what the meeting agreed. A position is a
   proposal, not an agreement.
5. State each company's coverage from `organizations`. If a company has no
   positions on the topic, say so with its coverage instead of offering its
   positions on other topics.

### TDoc evidence rules

- A company's position comes only from a TDoc where that company is a
  submitter or co_submitter, quoted from `units` or `text`.
- An `editor` (for example a summary moderator) did not necessarily propose
  the document's contents.
- Proposal text is not an agreement. Use the register `status` (agreed,
  approved, noted) or a meeting decision document.
- TS/TR text shows what was adopted, not who proposed it.
- Answer "what does the standard say" from the TS/TR endpoints only. Never
  cite a TDoc or proposal as normative text.
- A `POST /tdocs/search` (`search_meeting_documents`) passage is TDoc text; quote it with the TDoc ID, label, and
  anchor, and read the TDoc with `get_tdoc` before summarizing all it proposes.
- An empty `GET /tdocs` or `POST /tdocs/search` result is meaningful: report
  `coverage`.

## Corpus Coverage

The index covers **the full published TS/TR corpus for Rel-15 through Rel-21**.
Production currently serves 8,700+ document versions, 1.3M+ sections, 2.6M+ text
vectors, and 225K+ image vectors.

The corpus is **kept current** with the 3GPP source: new and bumped
specifications are discovered, processed, and merged into the live search
index (incremental apply for spec updates; full Vertex rebuilds on a monthly
cadence). Do not treat the index as frozen at an older release pair.

The `/sections` artifacts for the production corpus were refreshed after the
annex-heading parser fix, so annex sections such as `A.1` are available via
`GET /sections` when the caller provides `doc_number`.

Series 38 = NR/5G, 23 = system architecture, 24 = signaling protocols,
36 = LTE, 33 = security, 29 = core network protocols.

## Recommended Workflows

### Finding specific technical details

1. Use `POST /search/text` with a focused query and `rerank_top_k: 5`
2. Read the `content` field for the matched chunk
3. Read `section_text` for the full section context
4. If you need the broader document structure, call `GET /sections/toc`
   with the `doc_number` from the result

### Exploring a specific document

1. Get the table of contents: `GET /sections/toc?doc_number=38.331`
2. Fetch a specific section: `GET /sections?section_number=5.3.3&doc_number=38.331`
3. Annex sections work the same way: `GET /sections?section_number=A.1&doc_number=38.874`
4. Use `prefix=true` to list a section's sub-clauses, then fetch the ones you need

### Broad topic research

1. Use `POST /search/combined` to get both text and diagrams
2. Use `filter_series` to narrow to a domain (e.g. "38" for NR)
3. Increase `rerank_top_k` to 15–20 for more diverse results

### Reading a TDoc or a company's contributions

1. Named TDoc: `GET /tdocs/R1-2605951?include=units`. If `content.status` is
   `not_retrieved` (or the ID returns 404 `tdoc_not_indexed`), call
   `POST /tdocs/R1-2605951/fetch`.
2. Company activity: `GET /tdocs?source=Mavenir` (add `q`, `agenda_item`, or
   `meeting` for a topic), then `GET /tdocs/{tdoc_id}?include=units` (`get_tdoc`) on the results.
3. Topic: `POST /tdocs/search` with the topic (add `filters.source`,
   `filters.meeting`, or `filters.agenda_item` when known). For a list of
   TDocs, set `max_per_tdoc: 1` and `rerank_top_k: 20`, then list the rest of
   the agenda item with `GET /tdocs?meeting=...&agenda_item=...`.
4. Quote proposals verbatim with the TDoc ID, label, and anchor, and label the
   TDoc's kind and register status.

### Comparing across releases

1. Search with `filter_release: "Rel-15"` for an earlier release
2. Search again with `filter_release: "Rel-20"` (or another release) for a later version
3. Compare the section text to see what changed

## Tips for Best Results

- **Always use reranking** (enabled by default). The `relevance_score` from
  the reranker is a much better quality signal than raw `similarity`.
- **Use filters to narrow scope.** If you know which spec you're looking for,
  `filter_doc_number` dramatically improves result quality.
- **Use `include_section_text: true`** (the default) to get the full parent
  section. The `content` field is a chunk (~400-800 tokens), while
  `section_text` gives the complete section for full context.
- **Cite results precisely.** When presenting results to users, always include
  the document number, section number, and release. For example:
  "According to TS 38.331 Section 5.3.3 (Rel-19)..."
- **Use the TOC endpoint** before diving deep into a document. It helps you
  understand the document structure and find the right section numbers.
- **Prefer `/search/text` over `/search/combined`** when you only need text.
  Combined search is slower because it queries both indexes.
- **Don't set `match_threshold` too high.** The default of 0.0 with reranking
  gives the best results. The reranker handles quality filtering.
- **Render images from search results.** Image search results include
  `image_path` (e.g. `/images/38.300/19.1.0/5`). Construct the full URL:
  `https://api.3gppscout.com{image_path}`. No authentication required.

## Data & Privacy

What you send goes to the 3GPP Scout service, which uses search and embedding
providers to answer. Send only what the question needs: no passwords or keys,
no personal data and no unrelated files or workspace content.

- **Request records:** each request is logged with the account, the endpoint or
  tool, a limited summary of the query and its arguments, the first few result
  identifiers, the time, the status and client information. The records are
  kept while the account is open, and deleted or anonymized within 30 days of an
  account deletion request, subject to legal obligations.
- **Use:** metering, investigating failures and measuring result quality. For
  quality checks, an AI model provider may receive a sample of queries and
  their results. Queries are not used to train AI models and are not sold.
- **Followed topics:** the targets and delivery settings the user confirms are
  stored until the user removes them or deletes the account.
- **Search index:** it holds publicly available 3GPP specifications and TDocs,
  and nothing users send.

Full policy: [3gppscout.com/privacy](https://3gppscout.com/privacy).
