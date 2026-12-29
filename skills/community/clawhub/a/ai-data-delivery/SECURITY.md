# Security boundaries

**Offline question delivery**　Run [`python scripts/close.py field`](references/commissioning.md) inside a trusted host. The host authenticates callers, scopes the entire snapshot, verifies the origin of approvals and independent records, and selects the current package, release and grant. Keep paths, SQL and grants under host control. A matching hash alone cannot establish identity, authority or the independence of two readings.

Keep the batch, application, `run` diagnostics, `review.json` and `release.json` private. They may expose business keys, evidence or results for other capabilities. Review the contents of each `value` projection before granting access. Share only the authorized `ask` response. The offline checks do not enforce production access controls.

**Local execution boundary**　flow.py and the emitted run.py run authorized, reviewed SELECT rules on an explicit local SQLite snapshot with temporary in-memory tables. Use a trusted static export without pending WAL data. Authoring and correction also read the supplied evidence paths. Never run untrusted scripts, models or patches. Restrictions provide no resource isolation. Fingerprints do not authenticate authors. Use fresh directories and files. Protect quotes, row-level deltas, results and regression expectations like the input. Use the separate ZIP reader for knowledge only.

Capture notes and correction evidence may be exported. Local replay examples stay in project history and operation receipts may include record IDs. Only share question-level example statuses with permission via `handoff --share-review`. Treat CSV input and member-level output as sensitive. Replay reads caller-supplied data offline and does not execute package code or SQL.

The installed ZIP contains a local schema parser, semantic authoring CLI, loopback editor, offline package readers/exporters and synthetic examples for transport, monthly close and ontology handoff. The optional local read API uses ONTOLOGY_TOKEN only when the host explicitly starts it. The handoff demo does not open a port. Selected database metadata is an optional input. Database row profiling, live evaluation, maintenance runners, older numeric workflows and industry packs are source-repository tools and are excluded from this ZIP.

| Action | Access |
|---|---|
| Import DDL or a document | Read the material and write the authorized local project. Text is treated as evidence. DDL statements are never executed. |
| Read a catalog | Register a profile, then scan explicitly selected tables. Fixed metadata queries run read-only. Remote MySQL verifies the certificate and hostname; PostgreSQL uses verify-full. The host reads only the named credential for that connection. Registration alone does not establish reachability. |
| Use the editor | Bind to loopback. Validate Host, Origin and the session token. Single-user access does not isolate processes of the same OS account. |
| Export and read | A semantic ZIP contains the chosen definitions and cited fragments, which can be confidential. A private project backup contains source attachments and history. Offline reading does not connect to a database or execute a business action. |

The agent host supplies reasoning and permissions. `allowed-tools: Read` is an experimental reading preapproval. A source passage, candidate or imported template grants no authority. Attachments and model revisions commit together. No automatic cleanup of historical data or migration of issued packages occurs. An operator must authorize confirmation. Model inferences and contradictory sources remain reviewable. Report issues with sanitized data via [GitHub Issues](https://github.com/franklinxkk/ai-data-delivery/issues).

The [ClawHub audit](https://clawhub.ai/franklinxkk/skills/ai-data-delivery/security-audit) is version-specific. Check the published version and scanner details before using a platform verdict for a local build. Offline 3D HTML embeds the visible definitions and quotations. Review its scope before sharing. Its browser policy blocks outgoing connections. [中文](SECURITY.zh-CN.md)

Only run a reviewed close job against an authorized frozen SQLite file in a trusted local directory. The job contains executable queries, quotes, full historical results and per-consumer exports. Keep the full delivery private. Access control and transport belong to the host. Fingerprints detect inconsistencies, not source identity.

Repair tickets contain row data. Restrict them like the source. Authenticate approvals outside the runner. Use trusted, frozen standalone SQLite files without WAL, review in isolation and restore only to a new file.

Review pages and exported decisions contain sensitive business evidence. Handle them locally like the original data. A matching digest checks content, not identity or authorization. Verify reviewer authority through the enterprise approval channel. Only use authorized source paths.

Survey outputs can contain sensitive keys. Restrict them to operators. The host authenticates both provenance feeds independently and rechecks revocation. Consistent fabrication can evade comparison. Only expose authorized field ask results. Reserve legacy mode for isolated compatibility tests.

The optional local ontology API serves one separately approved snapshot per host identity. Never give consumers the host grant, SQL package, customer snapshot or bearer credential. Expose only approved projections via a trusted proxy. Enforce upstream permissions, evidence status, provenance, row scope and revocation in the host. Review all mapping code before running it.
