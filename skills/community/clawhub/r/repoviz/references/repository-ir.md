# Repository IR & Evidence Protocol

Read this file when the analysis produces **more than one diagram**, when the user
asks how trustworthy the diagram is, or when wiring architecture diff / reports on
top of an analysis. It defines the lightweight intermediate representation (IR) that
decouples *code analysis* from *URL rendering*, plus the evidence and validation
discipline that makes diagrams verifiable assets instead of AI sketches.

Core principle: **a diagram that renders is not necessarily a diagram that is true.**
Every node and edge should trace back to source code, or carry an explicit
confidence flag.

## The IR Format

One IR document per diagram. Reuse the same node inventory across the suite.

```json
{
  "version": 1,
  "repo": "qiakai/repoviz",
  "commit": "a1b2c3d",
  "scan_mode": "architecture",
  "nodes": [
    {
      "id": "api",
      "label": "API Server",
      "kind": "service",
      "sub": "Express routes",
      "pos": "r0c1",
      "evidence": [
        {"file": "src/api/index.ts", "symbol": "createServer", "lines": "12-40", "level": "verified"}
      ]
    }
  ],
  "edges": [
    {
      "from": "web",
      "to": "api",
      "label": "HTTP",
      "style": "main",
      "evidence": [
        {"file": "src/web/client.ts", "symbol": "fetch", "lines": "8", "level": "inferred"}
      ]
    }
  ],
  "boundaries": [
    {"label": "Edge", "nodes": ["web", "api"]}
  ]
}
```

Field rules:

- `id` — short ASCII slug; stable across the suite (used in URLs, anchors, diffs).
- `kind` — one of: `app service db queue ext person process store source sink
  table view class iface enum actor uc feature milestone`. The Draw adapter maps
  kinds to shapes/colors per diagram type; the IR itself stays renderer-agnostic.
- `evidence` — optional on the object, but a `verified` level is only allowed with
  a real `file` (and `symbol`/`lines` when known). Never fabricate evidence.
- Keep render-only concerns (`t=`, `scheme=`, `w=`, `h=`) **out** of the IR — the
  adapter adds them when encoding the URL.

## Evidence Levels

| Level | Meaning | Bar |
|---|---|---|
| `verified` | Directly seen in source | `file` recorded; open it and the symbol is there |
| `inferred` | Derived from code relationships | naming, config files, import structure, conventions |
| `unknown` | Assumed from common patterns | no code basis yet — must be flagged to the user |

Upgrade/downgrade during validation: an edge left `inferred` must be re-grounded in
code before delivery — either find its `file:symbol` and upgrade to `verified`, or
downgrade to `unknown` and say so. Honest `unknown` beats confident fiction.

## IR → Draw URL Mapping

Map only at encode time; grammar details live in the per-type references.

- **Architecture maps** (`archmap`, `arch2`): node → `n=id;type;label[;sub][;pos][;icon]`,
  edge → `e=from;to[;label][;main|dash]`, boundary → `b=label;ids` — see
  `references/architecture.md`. Note: `b=` id lists join with spaces, and **spaces
  must be `%20`** (raw spaces drop the request).
  **Never put IR `kind` verbatim into Draw `type`.** `archmap`/`arch2` accept only
  `ext fe be db cloud sec bus svc`; passing `service` or `store` returns a 400
  `unknown type`. Map `kind` to a Draw type at encode time:

  | IR `kind` | archmap / arch2 `type` | Notes |
  |---|---|---|
  | `app` | `fe` or `be` | `fe` for browser/client apps; `be` for backend services/daemons |
  | `service`, `process` | `be` | Use `svc` for internal library/helper modules |
  | `source`, `sink` | `be` or `ext` | `be` for in-repo code modules; `ext` for external systems |
  | `db`, `store`, `table` | `db` | Data stores and storage-backed tables |
  | `queue` | `bus` | Message buses, topics, streams |
  | `ext`, `person`, `actor` | `ext` | External actors, users, third-party systems |
  | `view` | `fe` | UI views / presentation layers |
  | `class`, `iface`, `enum`, `uc`, `feature`, `milestone` | `svc` | Generic service/module color in arch maps; prefer dedicated endpoints below for modeling diagrams |

  For modeling endpoints (`/draw/uc`, `/draw/dataflow`, `/draw/erd`, `/draw/class`),
  use their own `n=` type vocabularies in `references/technical-diagrams.md` (for
  example ERD uses `type=table`) rather than the archmap/arch2 table above. Keep
  `pos` from IR (`r<row>c<col>` grid or `p<x>,<y>` pixels) and `label`/`sub` percent-encoded.
- **Sankey** (`?type=sankey`): nodes → `labels=`, edges → `links=From>To:weight`
  (weight from real quantities — file sizes, import counts); see `references/sankey.md`.
- **Sequence / flowchart / lifecycle** (`/draw/seq`, `/draw/mermaid`, `/draw/lifecycle`):
  actors/participants from `person`/`service` nodes, flow from edges; see
  `references/flowchart.md`.
- **Mind map / Gantt** (`/draw/mindmap`, `/draw/gantt`): `feature`/`milestone`
  trees and schedules; see `references/general-charts.md`.
- **Data charts** (`?type=pie|hbar|gauge|combo`): aggregates computed from IR
  quantities (file sizes, module counts), not hand-typed numbers.

## Three-Layer Validation

| Layer | Checks | Tool |
|---|---|---|
| L1 Render (network — opt-in) | URL reachable, renders as SVG/PNG, encoding legal | `bash scripts/validate.sh <url>...` (network GET to x-cmd.com; only with permission — see below) |
| L2 Structure (local — offline) | IR: duplicate ids, dangling edge refs, label collisions, node budget | `bash scripts/validate.sh --ir <file.json>` (runs locally; no network) |
| L3 Fact (local) | Every `inferred`/`unknown` item re-grounded in source, or flagged | Agent re-reads the cited files (no network) |

**L2 and L3 run locally and are always performed before delivering a suite. L1 is
never mandatory.** L1 fetches the diagram URL and therefore **sends its labels to
`x-cmd.com`**; run L1 only when external rendering is permitted (for confidential
repositories, warn the user and get **explicit approval** first — otherwise report
`L1 skipped (privacy)`). Offline URL checks (legal percent-encoding, no raw spaces
or unescaped `&`) can always be done locally without network calls. If L1 was
permitted and returns a 4xx, the response body is plain text with a correction
example — fix the offending parameter and retry once.

## Quality Report

Append after the diagram suite (default mode, no file writes):

```text
Repository Analysis — <repo> (<scan_mode>, <commit>)
Files inspected: 128 | Modules identified: 12 | Relationships: 34
Evidence: verified 28 · inferred 5 · unknown 1
Validation: L1 pass|skipped (privacy) · L2 pass · L3: 1 unresolved (flagged below)
```

2–5 bullets may follow on the most interesting findings (heaviest coupling, lone
`unknown` nodes, single points of failure).

## Anti-Patterns

- Don't stuff every subsystem into one IR — split at the same boundary you split
  diagrams (15–20 nodes each).
- Don't merge unrelated diagram types into one IR document.
- Don't store render parameters or style choices in the IR.
- Don't emit a quality report with fabricated counts — count what you actually saw.
