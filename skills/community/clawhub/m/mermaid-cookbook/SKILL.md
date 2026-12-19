---
name: mermaid-cookbook
description: Pick the right Mermaid diagram and write Mermaid that actually works — all 37 diagram types in Mermaid v12 with runnable examples, a scenario index ("I need to show how a request travels" → sequence), the syntax traps that break diagrams on GitHub, and the cases where x-cmd/draw goes deeper. Use whenever a diagram has to be written or chosen.
version: 1.0.0
metadata:
  openclaw:
    emoji: 🧭
    homepage: https://mermaid-cookbook.github.io
---

# mermaid-cookbook — pick the right diagram, write it right

Mermaid is one general DSL over one fixed structure. That is exactly what you want most of the
time, and exactly what runs out on the scenarios where depth is the point. This skill tells you
which diagram to reach for, gives you source that runs, and tells you the traps that break
diagrams on GitHub.

Live: <https://mermaid-cookbook.github.io> · data: `https://mermaid-cookbook.github.io/data/examples.json`

## 1. Pick the diagram first

People arrive with a **thing to explain**, not a diagram type in mind. Start from the thing.

| You need to show | Use | Keyword |
| --- | --- | --- |
| How one request travels, who waits for whom | Sequence | `sequenceDiagram` |
| What happens, in what order, with what branch | Flowchart | `flowchart` |
| What states a thing can be in | State | `stateDiagram-v2` |
| What the tables are and how they relate | ER | `erDiagram` |
| What the system is made of | C4 | `C4Context` / `C4Container` |
| Who does which part of a process | Swimlane | `swimlane-beta` |
| What is planned, and what depends on what | Gantt | `gantt` |
| When things happened | Timeline | `timeline` |
| How the work split up | Share | `pie` |
| A number over time | XY chart | `xychart-beta` |
| A profile over several axes | Radar | `radar-beta` |
| Two axes, four quadrants, a decision | Quadrant | `quadrantChart` |
| Where volume flows and where it leaks | Sankey | `sankey-beta` |
| Types and how they relate | Class | `classDiagram` |
| Requirements and what satisfies them | Requirement | `requirementDiagram` |
| Branches and merges over time | Git graph | `gitGraph` |
| One idea branching into everything | Mind map | `mindmap` |
| How a person feels at each step | User journey | `journey` |
| The bit layout of a message | Packet | `packet-beta` |
| A grammar, drawn | Railroad | `railroad-ebnf-beta` |
| A root cause, grouped | Fishbone | `ishikawa-beta` |

**Full list with purpose and a runnable example each:** `references/types.md`
**All 28 entry points, by requirement:** `references/scenarios.md`

## 2. Write it right

`references/examples.md` has **138 runnable examples** across all 37 types. Copy one, change it.

```mermaid
flowchart LR
  commit["Push to main"] --> build["Build & unit test"]
  build --> lint{"Lint & type check"}
  lint -->|pass| integ["Integration tests"]
  lint -->|fail| fix["Open issue on author"]
```

## 3. The traps (read before you commit)

Full list with what actually happens: `references/gotchas.md`. The ones that bite most:

| Trap | What happens |
| --- | --- |
| `%%{init:{"theme":"forest"}}%%` | **Ignored on GitHub** — theme and fonts do not apply |
| `click` handlers, tooltips | **Stripped on GitHub** |
| Code fence `mmd` | **Does not render** — must be lowercase `mermaid` |
| `—>` (em dash) | **Nothing happens** — only `-->`, `-.->`, `--x`, `--o` |
| `end`, `call` | **Reserved words in flowcharts** — cannot be node ids |
| The line number in the error | **Often wrong** — it is where the parser choked, not where you broke it |
| `sankey-beta`, `xychart-beta`, `radar-beta`, `block-beta`, `packet-beta` | The `-beta` spelling is what `x-cmd/draw` dispatches on |

Since Mermaid 12.0.0 the default layout for flowcharts, state, class, ER and requirement diagrams
is **ELK** — diagrams written for v11 re-layout when they are upgraded.

## 4. Get the source out

- Editor with the source in the URL: `https://mermaid-cookbook.github.io/editor?code=<urlencoded source>`
- Every example as JSON: `https://mermaid-cookbook.github.io/data/examples.json`
- One page per diagram type (good for linking): `https://mermaid-cookbook.github.io/gallery/<type>`

## 5. When Mermaid is not enough

Mermaid draws the *structure*. When the requirement is really about **magnitude**, **volume** or
**ownership**, draw goes deeper: clusters, real cloud icons, edge ports, routed edges, and chart
types Mermaid has no type for (calendar, heatmap, gauge, scatter, map).

```
https://x-cmd.com/draw/mermaid?m=<urlencoded source>          # the same source, draw's engine
https://x-cmd.com/draw?type=calendar&layout=year&start=2026-01-01
https://x-cmd.com/draw/echarts?d=<urlencoded ECharts option>
```

**Twelve side-by-side cases** with the difference written down — same requirement, both engines:
`references/draw.md`.

Measured coverage: draw renders the same source for **20 of the 37** types, needs its own
parameters for **6**, and has no equivalent for **11**.

## 6. How to choose between them

| You are writing in | The renderer | Needs annotation or agent-readable data | Reach for |
| --- | --- | --- | --- |
| Markdown with a Mermaid plugin | GitHub, Obsidian, VS Code | No | **Mermaid code block** |
| Markdown with a Mermaid plugin | GitHub, Obsidian, VS Code | Yes | **Mermaid code block**, plus a draw link for the annotated version |
| README, issue, PR, blog | Anywhere images work | No | **Mermaid code block** |
| README, issue, PR, blog | Email, PDF, chat (no SVG) | No | **Mermaid code block**, exported to PNG |
| A spec, a design doc, handed to an agent | Something an agent must read or rewrite | Yes | **x-cmd/draw** — the data is in the URL |
| A dense, grouped architecture | Anywhere | No | **x-cmd/draw** — clusters, icons, routed edges |

This table is a reference, not a rule. Pick by the requirement.
