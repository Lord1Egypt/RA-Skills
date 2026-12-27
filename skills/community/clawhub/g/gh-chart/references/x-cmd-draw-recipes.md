# x-cmd draw recipes — eight charts you can copy straight over

> All of them are built on x-cmd draw's public interface. The parameters and
> the URL are the same thing.
> The full reference: <https://github.com/x-cmd/draw/tree/main/skills/x-cmd-draw>

## Three things to keep in mind first

**1. The URL is the chart.** The data and the styling live in the query
string, so a diff shows a change in the data, and an agent can read the
numbers out of the link and change them.

**2. A hosted URL is public.** No passwords, tokens, personal data, internal
architecture or unapproved internal statistics. That data takes recipe 7.

**3. Encoding comes in two classes.**
- **URL-level characters** (space `+` `&` `#` `%` `<` `>`) — encode them. Use
  the encoding function your environment provides; do not hand-write percent
  signs, and do not encode twice.
- **Draw's structural characters** (`,` `;` `:` `=` `/` `@` `>`) — encoding
  does **not** help, because the URL is split *after* it is decoded. Use the
  repeated-parameter form for lists (`labels=A&labels=B`); keep `;` and `:`
  out of structure-diagram labels; switch to `?d=` with JSON for anything
  complicated.

---

## 1 · Category comparison (horizontal bars)

Use `hbar` for long labels, not `bar`.

```text
https://www.x-cmd.com/draw?type=hbar&labels=core,cli,docs,tests&values=10192,2044,3180,1420
```

## 2 · A trend (line, two series)

```text
https://www.x-cmd.com/draw?type=line&labels=Jan,Feb,Mar,Apr&series=downloads:900,1200,1050,1600&series=issues:120,90,140,110
```

Data that updates on a schedule does not refresh itself — re-fetch the numbers
and regenerate the URL.

## 3 · A benchmark (scatter, two measures and a bubble size)

Speed against size, with a third dimension as the bubble size.

```text
https://www.x-cmd.com/draw/echarts?d={"title":{"text":"Compression: speed vs ratio"},"xAxis":{"name":"Speed MB/s"},"yAxis":{"name":"Ratio"},"series":[{"type":"scatter","data":[{"name":"zstd","value":[510,2.896]},{"name":"brotli","value":[290,2.883]},{"name":"lz4","value":[675,2.101]}]}]}
```

`?d=` is for one-off data. Past 16,000 characters, render locally instead.

## 4 · System architecture (structure diagram)

The node format is `id;type;label;detail;position`, the edge format is
`from;to;label`. The type is one of `ext` `fe` `be` `db` `cloud` `sec` `bus`
`svc` — an unknown type is a 400, not a wrong-looking icon. Labels must not
contain `;` or `:` — use `%0A` for a line break.

```text
https://www.x-cmd.com/draw/arch2?n=cli;fe;The+gh+CLI;Your+terminal;r0c0&n=api;be;The+GitHub+API;Cloudflare+Worker;r0c1&n=db;db;The+Index;Postgres;r0c2&e=cli;api;GET+/repos&e=api;db;query
```

Do not draw service relationships that have no factual basis.

## 5 · A coverage table (the table chart type)

```text
https://www.x-cmd.com/draw?type=table&cols=Service,Errors,Coverage&rows=api:12:94.2&worker:9:88.7
```

## 6 · A chart in release notes

A release announcement should use charts to answer "what does this version
look like, is it healthy, what is still owed" — not just "what changed".

- **At the top, "how big is this release"** — files changed, lines added. Use
  `hbar`.
- **In the middle, "did performance move"** — a benchmark before and after.
  Use `combo` or `scatter`.
- **At the end, "what is still owed"** — open issues by label. Use `bar`.

Every chart gets a sentence of conclusion next to it. The reader takes the
conclusion first and then decides whether to look at the picture.

## 7 · Private data (render locally)

A hosted URL is public, so sensitive data is rendered locally and the SVG is
committed to the repository.

```console
$ npm i -g @x-cmd/draw
$ draw --type bar --labels Mon,Tue,Wed --values 120,180,90 --out reports/throughput.svg
$ npx @x-cmd/draw echarts '<option json>' --out reports/bench.svg
```

`--out x.png` writes a PNG instead. The ECharts layer accepts inline JSON, a
file or stdin, with no URL length limit. Deno users import the library from
JSR — `deno add jsr:@x-cmd/draw` — there is no Deno CLI.

Reference the local file afterwards:

```markdown
![Throughput](reports/throughput.svg)
```

## 8 · A share that never changes (short link)

Content-addressed and immutable. Good for an issue or a release, where you do
not want a new link every time the data moves.

```console
$ curl -s -X POST "https://www.x-cmd.com/draw?type=pie" \
    -H 'Content-Type: application/json' \
    -d '{"data":[{"label":"TS","value":4821},{"label":"Py","value":2312}]}' -i
```

The body wants a `data` array of `{"label":string,"value":number}` — not
parallel `labels`/`values` keys. The `location` header points at
`/draw/c/<hash>`.

**This endpoint returned 502 when it was measured in December 2026** (GET is
fine). Probe it before relying on it; if it is down, fall back to a GET URL —
longer, but always there. When the data changes, POST again and take the new
hash.

---

## Delivery forms

| Where | What to write |
|---|---|
| README | `[![alt](render URL)](explore URL)` |
| Explorer link | same parameters, `/draw` becomes `/draw/explore` |
| Markdown, web page | `![alt](render URL)` |
| Email, Slack, PowerPoint, Word | add `format=png&scale=2` |
| Private or long-lived | render locally and commit the file |
| A link that never changes | POST a short link |

The bare `https://x-cmd.com/draw` redirects to `https://www.x-cmd.com/draw`;
use the `www` form in image embeds so nothing has to follow a redirect.

`v=N` pins the renderer version parameter. It does not promise the output
stays byte-identical across a deployment.

## What usually goes wrong

| Symptom | Cause | What to do |
|---|---|---|
| The data is split in half | A value contains `,` `;` or `:` | Repeat the parameter, or switch to `?d=` with JSON |
| A 4xx comes back | A parameter is wrong | The body carries a correction example — follow it, and retry at most twice |
| The URL is too long | Too many parameters | Use a POST short link, or render locally |
| A label layer disappears | Too many categories | Aggregate first; `pie` merges anything past 9 categories into Other |
| Something unexpected is in the chart | A `sankey` is missing a flow | Check that every `links=` target is a defined node |
| The chart and the numbers disagree | Label count ≠ value count | Count them; do not pass an estimate off as a measurement |

## The semantic checks matter more than the 200

- A Sankey's direction matches the real business flow; do not draw a Sankey
  without real flow data.
- A sequence diagram's requests, responses and branches match the real calls.
- An ER diagram's keys and foreign keys actually exist.
- Time series use `line`/`area`, not `pie`.
- One chart answers one question, and units are not mixed.
