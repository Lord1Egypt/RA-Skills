# M1/M2 implementation contract

This contract defines how the workbench stores semantic assets, validates changes and exports packages for independent readers. Pre-1.0 formats have no compatibility guarantee.

Canonical semantic assets live in `document.model.semantic = {schema_version: "1.0", assets: [...]}`. No parallel graph truth. Existing numeric tools remain available separately; no old-project migration is required.

An asset has `id, kind, name, definition, domain, scope, aliases: [], status: draft|confirmed|needs_review|retired, properties: {}, refs: [], evidence: [], effective_from, effective_to` (missing dates mean unspecified). Kinds: entity, term, attribute, relation, metric, rule, dataset, field, mapping. IDs are immutable and project-wide unique. A relation/mapping also has `from, to, predicate, relation_type`; core relation types: business, is_a, denotes, has_attribute, measures, applies_to, depends_on, maps_to, physical_fk. Physical FK keys live in properties.from_fields / to_fields; business predicate is not inferred from FK. `refs` is the list of explicit required dependencies. Merge redirects live in `semantic.redirects`.

Evidence: `{source_id, revision: integer, extraction_id, fragment_id, quote}`. Bind the returned extraction identity; a fragment appearing in several extractions must not be guessed. Manual assertions use `{type:"manual", quote, actor, created}`. Evidence is attached per asset/assertion, not merely to the project. An attribute or relation can be a separate asset to preserve its own evidence.

A confirmed outgoing `depends_on` relation with the same domain and scope as both endpoints declares a necessary dependency once. Checks, impact and delivery use it automatically. Delivery projects the relation ID into the origin's `refs`. See [modeling](modeling.md) for descriptive links, cross-scope dependencies and prior packages.

### Required properties when confirming / 确认时必需的属性

Use these exact keys inside `properties`; descriptive synonyms are not aliases. Draft proposals may omit them, but confirmation reports missing fields and leaves the group unchanged. Common required confirmation fields are nonempty `definition`, `domain`, `scope` and valid evidence.

| Kind / 类型 | Exact keys / 准确字段名 | Meaning / 含义 |
|---|---|---|
| `metric` | `unit`, `grain`, `inclusions`, `exclusions`, `time_scope` | Unit, distinct/counting grain, included records, excluded records, data window or cutoff / 单位、去重或统计粒度、包含项、排除项、数据窗口或取数截点 |
| `rule` | `condition`, `requirement` | When applicable; required or prohibited behavior / 成立前提；要求或禁止行为。Use singular keys, not `conditions` or `requirements`. |
| `attribute`, `field` | `value_type` | Value type / 值类型 |

For example: `"properties": {"condition": "Greenhouse H1, active plant with a known latest moisture value", "requirement": "Below 30 percent requires human review; missing readings remain unknown and do not authorize watering"}`. Other kinds have no additional required property keys; relation endpoint/type checks still apply. This example is fictional, not a default business policy.

`effective_from/effective_to` describe a definition's validity interval. Scenario/reader `as_of` asks whether definitions (including dependencies) apply on that date; absent validity bounds remain unknown. It is **not** the data cutoff. Put a data cutoff/latest-record rule in `metric.properties.time_scope` and its reviewed rule/evidence. Leave `as_of` unspecified when no definition-applicability date was requested; never invent validity dates to clear a check. / 定义有效期与取数时间分开保存；不得为了通过检查虚构有效期。

Business scope from introductions, section qualifiers and exceptions must be represented in the applicable asset `scope` and supported by its evidence. Shared scope can be an evidence-linked rule required through `refs`; do not substitute a draft/simulation label for business restrictions. Preserve negative requirements in the rule's normative fields. `properties.knowledge_gaps` is an optional unique list of nonempty strings describing explicitly unknown business information, not inferred defaults. These gaps are returned by the consumer context endpoint; their presence does not mean the stored definition is structurally invalid or authorize a business answer.

Knowledge state lives in `document.knowledge = {sources:[], batches:[], groups:[], separations:[]}`. Source `{id,name,format,domain,scope,current_revision,revisions:[]}`; source revision `{revision,sha256,attachment_id,created,parsed,current_extraction,extractions:[{id,parsed,created}]}`. Re-extracting unchanged bytes with different options preserves the content revision and adds an extraction; existing evidence keeps its original extraction. Parser returns `{format,status:complete|partial|failed|needs_conversion,fragments:[{id,location,text}],warnings:[],structure:{...}}`. Text fragments have line/paragraph locations, DDL fragments statement locations, Office cell/paragraph and PDF page locations. Parser does not mutate project or call LLM/network. Source import returns deterministic DDL/structured suggestions via backend and can create host jobs for unstructured semantics.

Batch `{id,status:pending|running|review|partial|failed|cancelled,sources:[{source_id,revision,extraction_id}],base_revision,created}`. Group `{id,batch_id,summary,status:pending|accepted|rejected|deferred|stale,base_revision,candidates:[],reason}`. Candidate `{id,op:upsert|retire,target_id,asset,evidence,reason,target_fingerprint,dependency_fingerprints}`; upsert asset is a full proposed asset. Existing targets and dependencies compare fingerprints captured at submission. Put newly introduced dependencies and their consumers in the same group, or propose consumers after their dependencies are confirmed. For a new candidate asset missing ID, backend allocates one. Host supplies IDs to refer between candidates. Group application is atomic. Reject/defer persists; same proposal replay preserves dispositions. Identity merge is an explicit workbench action, not a host candidate operation.

Authoring dependencies include `refs`, relation `from/to`, and optional `properties.execution.refs/data_refs`. These participate in deletion guards, merge rewrites, candidate staleness and execution invalidation. Semantic-only publication omits optional execution declarations; explicit semantic dependencies still close normally. Same-name identity decisions apply to the actual closed publication scope; draft packages retain unresolved identity issues without changing workspace definitions.

All mutation requests carry `revision` and `operation_id` (UUID generated client-side; reuse on network retry). Query an existing operation before checking revision. Different payload under same operation_id is rejected. Response `{revision,result}`. Validation failures use HTTP 400, stale revision 409, no partial graph writes. UI preserves form state on errors.

## Review a changed document / 修订后沿用未变定义

For an existing text or Markdown source, read `result.result.source_diff` after `import --source-id`. Each side (`removed`, `added`) identifies the content revision and extraction, counts unmatched paragraphs and locates up to 12 by ID and lines. Inspect the actual old and new text in `state` → `sources` → `revisions`, especially if `truncated` is true. Use the **project** revision of that reviewed state for writes.

The comparison preserves duplicate occurrences and Markdown heading paths. An increase in unmatched paragraphs after the same retained paragraph (or at the beginning) flags `additional_context` even when other passages changed or disappeared. This puts confirmed citations on review. A changed cited passage or validity also triggers review. Replacing a passage in place can change other rules without increasing the count. Read the changes even when `affected` is empty. A new document with a separate identity needs its own relevance check.

If the authorized reviewer determines that selected definitions still apply, re-cite their unchanged paragraphs together. Replace N, S, A and B with the reviewed project revision, source ID and applicable asset IDs.

```bash
python -X utf8 scripts/knowledge.py --project DIR --revision N review-source --source-id S --id A --id B --reason "本次只增补办公楼维护，车辆维护期限和适用范围均未变"
```

只对已核实适用范围、例外及生效时间的对象使用。按同一理由可重复传入 `--id`。命令保留业务定义，仅更新紧邻上版的原文引用，记录理由到项目内的 `source_reviews`。两版均须完整解析，原段落正文、标题路径和有效期未变，且段落在两版都唯一。任何一项不符、其他来源待核或项目已改变时整批不写入。若条款、适用范围或定义改变，按原身份用 `edit` 更新完整资产和当前依据，再复算受影响问题。重引成功不证明计算正确。

The local review reason stays out of the semantic package. The package carries the selected current citations. Previously issued snapshots retain their original evidence. This shortcut differs from the editor’s explicit “retain original evidence” choice, which keeps the earlier citation visible as such.

## HTTP API
- GET `/api/knowledge/state`: `{revision,document,layout,history,assets,sources,batches,groups,problems,snapshots}`; source parsed fragments included.
- POST `/api/knowledge/import` accepts `{filename,content_base64}` or `{filename,text}` with optional `source_id,source_key,distinct_source,domain,scope,options`. The registered domain and scope apply to all revisions of that source. Updates and same-content reuse reject incompatible values. Omitted fields retain the existing values. The editor uses blank fields for omission. On the CLI omit unused options. Use `--distinct-source` without an ID or DDL key for a different origin, then review bindings separately. An exact duplicate can return its source ID without creating a new batch.
- POST `/api/knowledge/task`: `{batch_id,action:prepare|cancel|resume}`. Prepare returns the source fragments, bounded asset discovery or an explicit selection, and instructions for proposals. In the CLI, `task --batch B --question TEXT` finds names and roles; repeat `--id ID` for chosen objects and their dependencies, or explicitly use `--all-assets` for whole-model consumers. Use `--compare-source SOURCE_ID` for another registered source. A recommendation invites comparison of the two excerpts. Cancel does not admit late results.
- POST `/api/knowledge/propose`: `{batch_id,groups:[{id?,summary,candidates:[...]}],complete:true|false}`. Host CLI invokes same service.
- POST `/api/knowledge/review`: `{group_id,action:accept|reject|defer,reason,assets?:[edited asset...]}`. Accept confirms after validation. Reject/defer reasons persisted.
- POST `/api/knowledge/edit`: `{asset,confirm:boolean}`. Manual new/changed content can add manual evidence through UI; source evidence is preserved unless explicitly changed. Draft does not require all semantic fields.
- POST `/api/knowledge/merge`: `{survivor_id,merged_id,resolved_asset,reason}`. Retains redirect, rewrites references atomically; unresolved differing definitions need explicit resolved_asset.
- POST `/api/knowledge/separate`: `{left_id,right_id,reason}`.
- POST `/api/knowledge/retire`: `{asset_id,reason}`; delete only unreferenced unpublished draft via action:delete.
- POST `/api/knowledge/review-source`: `{asset_id,action:retain|adopt,reason,asset?}`; explicit source change review, preserve old evidence if retained.
- POST `/api/knowledge/undo`: `{target_revision}` only safely reversible semantic operation, creates new revision.
- POST `/api/knowledge/publish`: `{asset_ids:[] (empty means all business semantics),draft:false,include_execution:false}`. Uses common reader/export library. Returns snapshot_id, filename, download_url and manifest with actual scope/issues; persisted immutable bytes on success.
- GET `/api/knowledge/download/<snapshot_id>` returns ZIP. Direct browser downloads accept a short-lived server-session HttpOnly, SameSite=Strict cookie scoped only to that path; other APIs still require the session header and origin checks. GET `/api/knowledge/source/<attachment_id>` returns original attachment after session guard.
- POST `/api/layout` existing persistence, keys `semantic:<view>:<asset_id>`; layout changes do not change semantic revision.

The [standalone package](semantic-package.md) is a ZIP or extracted directory with model.json, sources.json, manifest.json, README.md and human-review.html. It excludes the project SQLite database and original attachments. `build_package(assets,sources,*,project_id,revision,asset_ids=None,draft=False,include_execution=False,snapshot_id=None) -> (bytes,manifest)` may raise ValueError on invalid dependencies, status or evidence. Use `package_preview(...)` for a preview. The [reader](agent-reader.md) accepts an explicit package path and returns JSON with the snapshot and scope. `compare` also requires an explicit baseline. Corrupt or unsupported packages produce a structured error and a nonzero exit. No LLM or original project access is required.

Delivery: import -> evidence-linked authoring/review -> fixed package -> independent read. Existing confirmation authorization may be exercised by the operator/host; do not insert another approval solely because the change contains several assets. `knowledge.py edit --file` accepts a single complete asset or an array, using one guarded transaction; same-batch references are valid, and any failed validation rolls back all changes. Without `--confirm`, retain the existing edit status behavior; newly authored work is draft by default. Candidate `propose/review` remains an alternative when a recorded candidate disposition is needed. `inspect --id` only suggests relevant declared links and evidence to review; it never mutates or confirms knowledge. Text does not magically become confirmed semantics. Native structured extraction only reports explicit structure; the host handles JSON for the user. See [modeling](modeling.md).
