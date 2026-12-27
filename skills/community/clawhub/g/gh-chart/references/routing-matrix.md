# Support matrix — what each GitHub surface renders

> Measured against GitHub, December 2026. **This table is the authority, not a
> memory** — when a row turns out to be wrong, the fix is the table, and the
> fix is a measurement, not an opinion.

## The whole matrix at a glance

| Surface | Mermaid block | `<img>` / Markdown image | Unicode text | Trap |
|---|---|---|---|---|
| README.md, `docs/` | yes | yes | yes | A relative path only works on the default branch |
| Wiki page | yes | yes | yes | Same renderer as the README |
| Issue body / comment | yes | yes | yes | **A relative path does not resolve** — use an absolute URL |
| PR description | yes | yes | yes | Same as an issue |
| PR review comment | yes | yes | yes | Renders on the web; the `gh` CLI shows the source |
| Discussion post / comment | yes | yes | yes | Same renderer as an issue |
| Release notes | yes | yes | yes | It is Markdown, rendered as Markdown |
| Gist | **unreliable** | yes | yes | A gist has no Mermaid renderer |
| **Commit message** | **no** | no | **yes** | A fenced block is shown verbatim, as source |
| **Actions job summary** | **no** | yes, absolute URL only | **yes** | A relative path does not resolve |
| **Actions log line** | **no** | no | **yes** | Monospace; 80 columns is the safe width |
| **`gh` CLI output** | **no** | no | **yes** | You are reading text |
| Plain-text email, Slack without unfurl | **no** | no | **yes** | Use the terminal rules |

## Three rules that follow from the table

**1. A `mermaid` fence in a commit message is a code block.**

It is not a picture, and it never will be. If a commit message needs a
structure, the structure is a text chart — a few lines of box drawing, under
80 columns:

```text
add cache layer

  cli ──► api ──► cache
              └──► db
```

**2. Images in issues and PR comments need absolute URLs.**

`![chart](./chart.svg)` resolves against the default branch in a README, and
against nothing in an issue comment. Point at `raw.githubusercontent.com`, or at
a hosted chart URL.

**3. The job summary is Markdown with the Mermaid renderer missing.**

It takes HTML, tables, links, fenced code blocks and images **from absolute
URLs**. It does not take a `mermaid` block. There are exactly three ways to
put a chart in a job summary:

| Approach | How | Cost |
|---|---|---|
| Text chart | append a fenced code block of characters | Monospace only, but it always works and it needs no upload |
| Hosted image | `![alt](https://www.x-cmd.com/draw?type=…)` | The URL is public, and the data is frozen at render time |
| Committed SVG | render the SVG in the job, commit or upload it, link the raw URL | The most work, the most control, and the only option for private data |

## Which image format

| Format | When |
|---|---|
| SVG from a draw URL | READMEs, docs, issues, PRs — the crispest, and the data is still readable from the URL |
| PNG (`format=png&scale=2`) | Job summary, email, Slack, PowerPoint, Word — anywhere SVG is not guaranteed |
| Committed SVG in the repository | Long-lived charts, or charts of data you cannot publish. Relative paths work in the README only |

## Mermaid's hard edges on GitHub

GitHub runs Mermaid **12.3.0** (npm's `latest` is 13.0.0 — GitHub is three
months behind).

| Constraint | What it means |
|---|---|
| Source length | 50,000 characters. Past that: "Maximum text size in diagram exceeded" |
| Types | All 37 types Mermaid 12 registers work; `zenuml`, `json`, `yaml`, `c4-beta` arrived in 13 and fail |
| Beta spellings | `sankey-beta`, `xychart-beta`, `radar-beta`, `block-beta`, `packet-beta` — the detectors match these |
| Locked configuration | `securityLevel`, `startOnLoad`, `maxTextSize` — an init directive cannot change them; only `theme` can |
| Layout | ELK decides where the nodes go, and you cannot pin it |
| Sanitising | The SVG goes through DOMPurify with a fixed allow-list; `click` handlers do not survive, only `href` links work |
| External resources | The render frame fetches no fonts, icon packs or images |
| The line in an error | It is where the parser choked, not where you broke it. The accurate one is `hash.loc.first_line`, which GitHub does not show you |

The theme is the one thing you can change:

````markdown
```mermaid
%%{init: {"theme":"forest"}}%%
flowchart LR
  A --> B
```
````

## The 37 types, by what they are for

**Data and comparison** — `pie`, `xychart`, `radar-beta`, `quadrantChart`, `treemap`, `venn-beta`, `ishikawa`

**Relation and dependency** — `erDiagram`, `classDiagram`, `requirementDiagram`, `sankey-beta`, `gitGraph`, `info`, `treeView-beta`, `railroad-beta`, `railroad-ebnf-beta`, `railroad-abnf-beta`, `railroad-peg-beta`

**Flow and structure** — `graph` (flowchart), `flowchart-elk`, `sequenceDiagram`, `stateDiagram`, `C4Context`, `architecture-beta`, `block-beta`, `packet-beta`, `usecase`, `swimlane`, `agentflow`, `eventmodeling`, `kanban`

**Time and rhythm** — `gantt`, `timeline`, `journey`

**Thinking and framing** — `mindmap`, `wardley`, `cynefin`

## A self-check before you ship a chart

Three questions:

1. Does this surface really render the format I used? (Check the table above.)
2. Are the numbers in the chart numbers I measured?
3. Would a table say this better?
