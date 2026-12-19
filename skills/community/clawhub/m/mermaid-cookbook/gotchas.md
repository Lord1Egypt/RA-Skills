# Traps that break diagrams

Measured while writing the examples in this cookbook — not copied from anywhere.

## On GitHub specifically

| Trap | What happens |
| --- | --- |
| `%%{init:{"theme":"forest"}}%%` | **Ignored** — your theme and fonts do not apply |
| `click` handlers and tooltips | **Stripped** — only interactive pages have them |
| `fontSize` / `fontFamily` in a classDef | **Stripped** |
| Code fence `mmd` | **Does not render** — the fence must be lowercase `mermaid` |
| `—>` (em dash arrow) | **Nothing happens** — Mermaid only knows `-->`, `-.->`, `--x`, `--o` |

## In Mermaid itself

| Trap | Note |
| --- | --- |
| `end` and `call` are reserved words in flowcharts | They cannot be node ids. `call[Call downstream]` parses; `wait --> call` does not |
| The line number in the error message is often wrong | It reports where the parser choked, not where you broke it. The structured `hash.loc.first_line` is the accurate one |
| `sankey-beta` / `xychart-beta` / `radar-beta` / `block-beta` / `packet-beta` | The `-beta` spelling is the one `x-cmd/draw` dispatches on |
| Square-bracket labels in a block diagram must be quoted | `a["Label"]` works, `a[Label]` does not |
| A task id in a Gantt chart cannot be `crit` | It is a status flag, not an id |
| A Gantt task name may not start with "Section" | It is read as a section declaration |
| EBNF uses `\|` for alternation, ABNF and PEG use `/` | Mixing them is a lexer error |
| `railroad-beta` is the IR form | It takes constructors (`sequence(...)`), not the `a <- b` grammar |
| An agentflow `flow` block needs `end` | And its edges cannot carry `\|label\|` |

## Layout

Since Mermaid 12.0.0 the default layout engine for flowcharts, state, class, ER and requirement
diagrams is **ELK** — diagrams written for v11 re-layout when they are upgraded.

## Versions

This cookbook renders with **Mermaid 12.4.1**. GitHub is on 12.3.x, so the layout can differ slightly.

Mermaid has **37** diagram types. draw can render the same source for **20** of them,
needs its own parameters for **6**, and has no equivalent for **11**.

The ones draw does not have yet: `flowchart-elk`, `treemap`, `venn-beta`, `ishikawa`, `info`, `railroad-beta`, `railroad-ebnf-beta`, `railroad-abnf-beta`, `railroad-peg-beta`, `wardley`, `cynefin`.
