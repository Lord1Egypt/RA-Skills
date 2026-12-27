---
name: gh-chart
description: >-
  Draw charts, diagrams and graphs on GitHub — README, issue, PR, PR comment,
  commit message, GitHub Actions summary, Gist, release notes, terminal — and
  route each one to the tool that fits. Use when the user asks for a chart, a
  graph, a plot, a diagram, a benchmark chart, a trend, an architecture diagram
  or a picture in a GitHub surface, or asks "how do I draw X on GitHub".
  Covers github chart, github charting, gh-chart, mermaid diagrams, mermaid
  code blocks, textchart, ASCII art charts, terminal charts, x-cmd draw, URL
  charts, PR comments, READMEs, Actions summaries and CI output.
metadata:
  related: "mermaid-cookbook, x-cmd draw, textchart"
---

# gh-chart — charting on GitHub

The same request — "draw me a chart" — has a different right answer depending
on where the chart lands. This skill routes each request first to the
**surface that can render it**, then to the **shape that fits the data**.

**Surface first, shape second. The other order wastes the work.**

---

## Step 1 — what is the target surface?

Ask this first. The surface decides what can render at all. The right chart in
the wrong place is still a block of source code.

| Target surface | Use | Why |
|---|---|---|
| Commit message, CI log, terminal, `gh` CLI output, plain-text email | **Tier 1 text chart** | The only thing that survives plain text. Keep it under 80 columns. |
| README, `docs/`, wiki, issue body, PR description, PR comment, discussion, release notes | **Tier 2 Mermaid** | Renders in the browser, diffable as source, theme-aware, free. |
| Job summary (`$GITHUB_STEP_SUMMARY`) | **Tier 1 text chart**, or **Tier 3 draw → PNG** | The summary has no Mermaid renderer, and only resolves images from absolute URLs. |
| The same diagram also has to work in a terminal, an email or a PDF | **Tier 3 x-cmd draw** | One URL, one SVG, every surface — and the data stays readable. |
| Anywhere that needs a real chart of numbers | **Tier 3 x-cmd draw** | Mermaid's chart types are a curiosity; draw has fifteen proper ones. |

The full support matrix, including the traps in each surface, is in
[references/routing-matrix.md](references/routing-matrix.md).
**That matrix is the authority, not a guess** — it is written from measurements
against GitHub.

## Step 2 — what shape is the data?

Once the surface is known, the data shape picks between Mermaid and draw.

| The data is | Use | Because |
|---|---|---|
| A process, a state machine, a sequence, a schema, a class hierarchy | **Mermaid** | It is logic, not numbers. Mermaid 12 covers all of it. |
| A few numbers, one comparison | **Mermaid** `xychart-beta`, or a **table** | A table often says it better. Do not draw what a table says better. |
| Ten points or more, several series, a trend | **x-cmd draw** | `line` / `area`; Mermaid's chart types cannot carry it. |
| A benchmark: speed against size, coverage by package | **x-cmd draw** | `scatter` — two measures, a third as the bubble size. |
| Downloads, stars, issue counts over time | **x-cmd draw** | `line` / `area`, regenerated on a schedule. |
| A system layout with clusters, icons and crossing links | **x-cmd draw** | `/draw/arch2` handles grouping and routing. |
| Data you cannot publish | **x-cmd draw, rendered locally** | A hosted chart URL is a public URL. Render the SVG and commit it. |

---

## Tier 1 — text chart

**Trigger**: commit message, CI log, terminal output, `gh` CLI preview, a
minimal status display.

**Do it**: print a monospace, aligned character chart.

The rules — these decide whether the reader can read it at all:

1. **Under 80 columns.** Terminals wrap at 80; GitHub does not scroll sideways
   on a phone.
2. **One cell per glyph.** A bar of `█` is one column per cell. Never use a
   character wider than one cell.
3. **Block glyphs in code blocks, emoji in table cells.** `█ ▉ ▊ ▋ ▌ ▍ ▎ ▏ ░ ▒ ▓`
   are one cell wide and safe everywhere. Emoji are two cells wide in most
   terminals — use them only where a cell has room, and never to encode a number
   by eye.
4. **The numbers travel with the picture.** A bar has no scale. Put the exact
   value and the share next to it.
5. **Colour is never the only encoding.** Every glyph set carries a legend; a
   state carries a symbol as well as a shade.
6. **Discrete data is not connected.** A scatter is dots, not a line through them.
7. **A share too small to see is still a share.** A non-zero value gets a cell —
   half a cell if that is what it takes.

Shapes: horizontal bars / stacked bar / sparkline / line / dots / heatmap grid /
pictogram / state matrix / block gantt / bullet / diverging bar / funnel /
box-drawing structure.

```text
bench  crate            time      Δ vs base
────  ────────────────  ────────  ──────────
base  parser               412ms
tweak parser               388ms   -5.8%

▁▂▃▅▆▇█  parser over 8 runs (ms): 380 388 395 401 405 409 412 430
```

A tool that does this properly: `textchart` (`cargo install textchart`) renders
fourteen shapes from one JSON document, and the same document renders as SVG
through draw — so the terminal version and the browser version never drift apart.

## Tier 2 — Mermaid

**Trigger**: logic diagrams on the GitHub web side — README, issue body, PR
description, wiki, release notes, discussions.

**Do it**: emit a Mermaid block that GitHub can actually render.

The hard constraints (GitHub runs Mermaid **12.3.0**; all of these are
measured):

- **Keep the source under 50,000 characters.** Past that GitHub does not
  render it at all — it shows "Maximum text size in diagram exceeded".
- **Use only the 37 types Mermaid 12 has.** `zenuml`, `json`, `yaml` and
  `c4-beta` arrived in 13 and fail with "No diagram type detected".
- **Beta types need the `-beta` spelling**: `sankey-beta`, `xychart-beta`,
  `radar-beta`, `block-beta`, `packet-beta`.
- **`securityLevel`, `startOnLoad` and `maxTextSize` are locked.** An init
  directive can change `theme` and nothing else.
- **The layout is ELK's and you cannot pin it.** If the exact arrangement
  matters, render the SVG yourself and commit it.
- **`click` handlers do not survive.** Only `href` links work.

```mermaid
flowchart LR
  CLI[gh CLI] --> API[GitHub API]
  API --> DB[(Index)]
  API --> CACHE[(Cache)]
```

**Hand off** when the diagram type or the Mermaid syntax is the hard part —
which type expresses this, and how to write it so it parses — to
[mermaid-cookbook](https://x-cmd.com/mermaid/gallery). It carries 72 diagrams
known to render and a list of the gotchas that turn into error cards. Say what
is hard (the choice of type, or the syntax) and what the diagram has to
explain.

## Tier 3 — x-cmd draw

**Trigger**:

1. **Data and statistics**: bar, line, pie, benchmark comparison, coverage,
   download trends, Actions reports.
2. **Mermaid's blind spots**: the diagram has to be previewed in a terminal
   through the `gh` CLI, or shown in an email or anywhere Mermaid does not
   render; or you need an external, high-resolution SVG to embed.
3. **One source, many surfaces**: the same data goes to developers in the CLI
   and to reviewers in a PR or issue.
4. **Dense topology**: an architecture diagram past what hand-aligned ASCII can
   hold together.

**Do it**: put the data and the styling in a URL. GET it, get SVG.

```text
https://www.x-cmd.com/draw?type=pie&labels=TS,Py,Go&values=4821,2312,980
```

Eight ready-to-copy recipes — bar, line, architecture, coverage table, a
release-notes chart, a CI summary PNG, a local render for private data, and a
short link — are in
[references/x-cmd-draw-recipes.md](references/x-cmd-draw-recipes.md).

**If the environment has the x CLI, call it. If not, give a runnable command
and a fallback.**

```console
$ npx @x-cmd/draw --type bar --labels Mon,Tue --values 120,180 --out bar.svg
```

**Delivery**:

| Where | What to write |
|---|---|
| README | `[![alt](render URL)](explore URL)` — the image links to the explorer, where the reader can hover for numbers and change them |
| Markdown, web page | `![alt](render URL)` |
| Email, Slack, PowerPoint, Word | add `format=png&scale=2` |
| Important documents, private data | render the SVG yourself, store it in the repository, reference the local file |
| A share that never changes | POST a short link — `/draw/c/<hash>`, content-addressed and immutable (the POST endpoint was down when this was measured; probe it first, and fall back to a GET URL) |

**Hand off**: x-cmd draw is the rendering endpoint; there is nothing past it.
But it does not replace Mermaid — logic diagrams are still Mermaid's job.

---

## Before you hand it over

- **Render it.** If you can reach the network, fetch the URL, check it returned
  200, that it contains `<svg`, and that the number of labels matches the
  number of values. If you cannot, say "the rendering is unverified" — do not
  pretend you looked.
- **One measure per chart.** A chart that mixes seconds and megabytes says
  nothing.
- **The data is real.** Keep the original values, units, time range and source.
  Do not pass an estimate off as a measurement.
- **No private data in a hosted URL.** That URL is public. Render locally.
- **Regenerate, do not reuse.** A hosted URL freezes the data at render time.
  If the number changes next week, the URL has to be regenerated.

## When to say "this should not be a chart"

- A table says it better.
- Three points — a list says it better.
- Nobody will ever see it — a script that runs once on your machine.

Restraint is half of this skill. **Not needing a chart is a result too.**

---

## Reference files

| Need | Read |
|---|---|
| What each GitHub surface renders, and where it breaks | [references/routing-matrix.md](references/routing-matrix.md) |
| Eight x-cmd draw recipes, encoding rules and failure modes | [references/x-cmd-draw-recipes.md](references/x-cmd-draw-recipes.md) |
| Ready YAML for a chart in a job summary | [examples/actions-summary.yml](examples/actions-summary.yml) |
| Ready YAML for a chart in a PR | [examples/pr-comment.yml](examples/pr-comment.yml) |

Guides (English and 中文): <https://gh-chart.github.io>
Mermaid gallery: <https://x-cmd.com/mermaid/gallery>
x-cmd draw explorer: <https://www.x-cmd.com/draw/explore>
