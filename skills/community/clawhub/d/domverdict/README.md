# domverdict

**One command. One page. One verdict.**

domverdict loads a web page in a Chromium based browser that is already
installed on the machine, then returns a JSON verdict with findings and
desktop and mobile screenshots when capture succeeds. The intended reader
of the output is an AI agent or a CI step that needs a pass or fail
answer, with the evidence attached.

```sh
npx domverdict https://example.com out/example
```

No browser download, no npm dependencies. Three Node files,
59,543 bytes total: `check.mjs` (40,615), `diff.mjs` (8,963), and
`mcp-server.mjs` (9,965), measured 2026-12-16. If no browser is found,
the run ends with a `fail` verdict and a finding that says so.

Also usable as an agent skill (`skill/domverdict/SKILL.md`) and as an MCP
server (`npx domverdict-mcp`, one tool: `check_page`).

## Requirements

- Node. Tested on Node v24.22.1. Older versions were not tested.
- An installed Chromium, Chrome, Edge, or Brave. The checker looks in the
  usual system paths, then in the Playwright and Puppeteer browser caches.
  Set `CHROME_BIN` to point at a specific binary. `BROWSER_PATH` and
  `PUPPETEER_EXECUTABLE_PATH` are also read.

## Usage

```sh
npx domverdict https://example.com out/example
```

The report is printed to stdout and written to `out/example/report.json`.
For a page that loads, the same folder gets `screenshot.png` (desktop) and
`screenshot-mobile.png` (390x844 CSS pixels, captured at device scale
factor 2), unless a capture times out, which is reported as a warning
finding. The output folder defaults to `out` when the second argument is
left out.

Verdicts:

| Verdict | Meaning | Exit code |
|---|---|---|
| `pass` | Page loaded, no findings | 0 |
| `warn` | Page loaded, warning level findings only | 0 |
| `fail` | At least one fail level finding, or the checker itself could not run | 1 |
| `unreachable` | The main document did not load. Content checks are skipped, so the report makes no claims about title, headings, or anything else on a page that never arrived | 1 |

A usage error, such as a missing URL or an unreadable baseline file, exits
with code 2 before any browser starts.

### Baseline diff

Save a report, change the site, then run again against the old report:

```sh
npx domverdict https://example.com out/example --baseline out/example/report.json
```

The baseline is read before the new run overwrites it, so reusing the same
output folder works. The new report gains a `baselineDiff` section: verdict
movement, findings added and removed, page field changes, timing changes
beyond normal jitter, whether the desktop screenshot bytes changed, and
`changed`, `regression`, and `improvement` flags. A regression means the
verdict got worse or a new fail level finding appeared.

Two saved reports can also be compared without loading anything:

```sh
npx domverdict-diff old/report.json new/report.json
npx domverdict-diff old/report.json new/report.json --json
```

Exit code is 0 when there is no regression, 1 on regression, and 2 when an
input cannot be read.

Screenshot comparison is a byte exact hash. A page with animation, ads, or
a clock will show a changed screenshot on every run. The findings and
verdict comparison is not affected by that.

### Form submit test (localhost only)

```sh
npx domverdict http://127.0.0.1:8080/contact out/contact --submit-test
```

With `--submit-test`, the checker fills the first form on the page with
synthetic values, clicks the form's real submit button, and reports in a
`formSubmitTest` section whether a request reached the server, with the
method, URL, payload keys, and response status. It runs after the
screenshots and content checks, since a real submit navigates away.

This only runs against `localhost`, `127.0.0.1`, or `::1`. A non-local
target is refused with exit code 2 before any browser starts. A form whose
action points off the machine is skipped and never clicked. During the
submit phase, every non-local request from the page is blocked at the
network layer, so a JavaScript handler cannot send anything to a real site.
Without the flag, the checker never submits a form.

Only the first form is tested. Synthetic values can be rejected by real
validation rules, and that is reported as validation blocked. The checker
cannot tell a correct rejection from a broken form without site specific
data. File inputs are skipped, so upload forms are untested. A form that
sends through WebSocket or `sendBeacon` is not counted as reached.

### MCP server

```sh
npx domverdict-mcp
```

This starts a stdio MCP server with one tool, `check_page`. It takes a
required `url` and optional `outDir`, `baseline`, `submitTest` (localhost
only, same rules as the CLI flag), and `includeScreenshots`. The result
carries the full report as text and as structured content, plus the two
PNGs as image content unless screenshots are turned off. A `fail` verdict
comes back as a normal result. Only bad input or a checker failure is a
tool error.

Each call starts a fresh checker and browser. There is no warm browser
reuse. The server was tested with a raw JSON-RPC client and with the
official MCP TypeScript SDK client (1.32.2). No third party MCP host such
as Claude Code or Cursor was tested.

## What gets checked

Fail level findings:

- `content`: the page body is nearly empty
- `broken-image`: an image finished loading with no pixels
- `console-error`: console errors and uncaught exceptions
- `http-error`: a response with HTTP status 400 or above (a missing
  favicon is a warning instead)
- `form-submit`: no submit button, and more than one text-like field, so
  pressing Enter cannot submit either
- `form-submit-test`: with `--submit-test`, the submit reached the server
  and got HTTP 400 or above, or got no response

Warning level findings:

- `title`, `meta-description`, `h1`: missing title, meta description, or
  heading
- `content-hidden`: text is in the DOM but not visible
- `empty-links`: links with an empty or `#` href
- `html-lang`, `img-alt`, `input-label`: missing `lang` attribute, images
  without an `alt` attribute, inputs without a label. This is a small set
  of basic checks. It is not an accessibility audit.
- `slow-page`: document load over 2,500 ms, or the page did not finish
  loading inside the wait window
- `page-weight`: over 2 MB decoded, document plus resources
- `form-action`: no form action and no JavaScript submit handler
- `form-submit`: no submit button, but Enter still submits (single field
  search forms work this way)
- `form-inputs`: inputs without a `name`, whose values will not be sent
- `network-failed`: a request failed at the network layer
- `favicon`: favicon returned an error status
- `screenshot`, `screenshot-mobile`: a screenshot could not be captured
  within 6 seconds

The 2,500 ms and 2 MB thresholds are heuristics chosen during validation.
They have not been tuned against a large set of real sites.

## Measured results

All numbers below come from runs on 2026-12-15 and 2026-12-16 on one Linux
VM, They describe this tool in that environment. They are not
benchmarks for other machines.

Local fixtures: 23 runnable cases with planted defects, each run 3 times,
69 runs total. The verdict matched the expected verdict in 69 of 69 runs.
All 108 planted defects were caught across the repeats, with 0 unexpected
findings and 0 false positives on the 18 runs of healthy cases. Average
wall time was 2,575 ms per run, worst 5,403 ms. One more fixture, mixed
content, is documented but not runnable, because it needs an HTTPS page
with a trusted certificate.

The fixture set was designed around this check list, so the catch rate is a
home field number. It shows the checks fire when the defects are present.
It does not show how the checker does on defect types nobody planted.

Real sites: 10 public sites, 3 runs each, read-only navigation, 30 runs.
All 30 runs reached the site. Verdicts were 26 warn, 3 fail, and 1 pass.
Nine of the ten sites gave the same verdict on all three runs. Median wall
time was 7,485 ms, fastest 3,134 ms, slowest 19,957 ms.

That run went through this VM's proxy, which hung some subresources on two
sites and inflated load times on most of them. The slow page warnings from
that run say more about the proxy than about the sites. The content
findings, such as missing meta descriptions and images without alt text,
were not affected. No console error or HTTP error false failures appeared
on any of the ten sites.

Form submit test: 14 local cases, 3 rounds, 42 runs, all green, average
wall time 2,755 ms. The fixture server recorded what it actually received,
so each result was checked from both sides. Cases covered POST and GET
forms, a submit that returned HTTP 500, JavaScript fetch forms, unnamed
inputs arriving with an empty body, an external form action that was
skipped, and a JavaScript fetch to an external site that was blocked.

Baseline diff: 3 rounds against one mutable local page. An unchanged page
reported no change and an identical screenshot. Removing the meta
description and heading, breaking an image, adding a dead link, and adding
a console error produced a pass to fail move with exactly the 6 planted
findings added and `regression: true`. Restoring the page reported the
reverse.

MCP wrapper: 3 rounds of 26 checks against local fixtures, all green,
including the handshake, a pass with both screenshots, a fail verdict
returned as a normal result, a baseline diff, and a submit test where the
fixture server recorded exactly one submission. The official SDK client
connected and ran the same checks 3 times with exit code 0.

Comparison on the same 23 fixtures, 3 repeats each, run 2026-12-16: this
checker caught 108 of 108 planted defects with a median wall time of
2,337 ms per page, starting a fresh browser each time. Sniff
(`sniff-qa@0.9.5`, one page walk) caught 48 of 108, median 4,798 ms, with
45 extra findings across the 69 runs, mostly small tap target warnings
from its accessibility engine. Playwright MCP (`@playwright/mcp@0.0.87`)
surfaced evidence for 66 of 108 through five fixed tool calls, median
151 ms per page with a warm reused browser, and returns raw evidence with
no verdict. An agent using it can get the rest through `browser_evaluate`,
which means writing the checks itself each time.

Install sizes measured in that comparison: domverdict was one file of
25,746 bytes at that point, before the baseline, submit test, and MCP work
added the rest of the current 59,543 bytes. Playwright MCP's
`node_modules` measured 19.4 MB, browser not included. Sniff with its
engine measured 106.7 MB of `node_modules`, and a normal first run also
downloads a browser. Sniff is a multi-page flow tool, and a one page walk
of single fixture pages does not exercise its clicking and form flows,
where it may catch things domverdict cannot.

## Limits

- One page per run. There is no crawling, no clicking through flows, and
  no login handling. Pages behind authentication were not tested.
- No interaction beyond the optional localhost form submit. Hover states,
  menus, and multi-step flows are out of scope.
- The accessibility checks cover three things. A page can pass all of them
  and still be hard to use with a screen reader.
- Slow and heavy page warnings use fixed thresholds. On a slow network
  they will fire on healthy pages.
- Each run starts a fresh browser, so a local page takes about 2 to 3
  seconds in the measured environment. Under heavy machine load, browser
  startup alone has taken over 30 seconds, and the report says so instead
  of hanging.
- Mixed content pages were not tested.
- The proxy handling in the checker exists because the validation VM sits
  behind an authenticated proxy. It reads proxy settings from the
  environment and relays through localhost so the browser can connect. On
  a machine with direct internet access that code path does nothing.

## Who this is for

- AI coding agents that build or change a page and need proof it works
  before reporting done, without downloading a browser or writing a
  Playwright script each time.
- Developers shipping a landing page, portfolio, or small business site
  who want one command that catches broken images, console errors, dead
  links, and forms that cannot be submitted.
- CI pipelines that need an exit code plus screenshot evidence attached
  to the build.

## domverdict vs Playwright MCP vs Sniff

Measured 2026-12-16 on the same 23 fixture pages, 3 repeats each, 108
planted defects. Full method and caveats are in Measured results above.

| | domverdict | Sniff (`sniff-qa@0.9.5`) | Playwright MCP (`@playwright/mcp@0.0.87`) |
|---|---|---|---|
| Planted defects caught | 108/108 | 48/108 | 66/108 evidence surfaced, no verdict |
| Extra findings, 69 runs | 0 | 45 | n/a, raw evidence |
| Median time per page | 2,337 ms, fresh browser | 4,798 ms | 151 ms, warm browser |
| Install size | 59,543 bytes, zero dependencies | 106.7 MB plus a browser download | 19.4 MB, browser not included |
| Output | JSON verdict, findings, 2 screenshots, exit code | JSON findings, screenshots | Raw tool output the agent must interpret |

Sniff walks multi-page flows, which a one-page fixture run does not
exercise. Playwright MCP is a platform: an agent can write its own checks
with it, which is exactly the repeated work domverdict removes.

## FAQ

### What is domverdict?

domverdict is a zero-dependency website checker for AI agents and CI. One
command loads one page in an already-installed Chromium or Chrome and
returns a pass, warn, fail, or unreachable verdict with findings, desktop
and mobile screenshots, and an exit code.

### Does domverdict download a browser?

No. It finds an installed Chromium, Chrome, Edge, or Brave, including the
Playwright and Puppeteer browser caches, and downloads nothing. On a
machine with no browser installed it fails with a clear finding instead
of downloading one.

### How is this different from Playwright or Puppeteer?

Playwright and Puppeteer are automation libraries: you write the checks.
domverdict is the finished check: verdict, findings, screenshots, and
exit code from one command, in 59,543 bytes with no dependencies, using
raw Chrome DevTools Protocol.

### Can an AI agent use domverdict through MCP?

Yes. `npx domverdict-mcp` starts a stdio MCP server with one tool,
`check_page`, which returns the report as structured content plus the
screenshots as image content. There is also an agent skill in
`skill/domverdict/SKILL.md`.

### Does it submit forms on real websites?

No. The optional form submit test runs against localhost only. Non-local
targets are refused before any browser starts, and without the
`--submit-test` flag no form is ever submitted.

### What does it not do?

One page per run. No crawling, no login, no clicking through flows, and
the accessibility coverage is three basic checks, not an audit. A pass
proves that page loaded cleanly, not that the whole site works.

## License

MIT. Built by Md Nazmul Haque, Naz Neural Labs.
