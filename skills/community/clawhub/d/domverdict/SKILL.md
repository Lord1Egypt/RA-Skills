---
name: domverdict
description: Check one web page in an already-installed Chromium/Chrome and get a pass/warn/fail/unreachable verdict with findings, desktop and mobile screenshots, and an exit code. Zero dependencies, downloads nothing. Use after building or deploying a page, before telling a user it works, or in CI. Includes baseline diff (what changed since the last report) and a localhost-only form submit test. One page per run, no crawling, no login.
---

# domverdict

An agent that builds a page should not declare it done from the code alone.
domverdict loads the page in a real browser that is already installed on
the machine and returns evidence: a verdict, a findings list, and
screenshots.

## Run a check

```sh
node check.mjs <url> [outDir]
```

The report prints to stdout as JSON and is written to
`<outDir>/report.json`, with `screenshot.png` and
`screenshot-mobile.png` (390x844) when capture succeeds.

Verdicts: `pass` and `warn` exit 0. `fail` (a fail-level finding, or the
checker could not run) and `unreachable` (the page never loaded, content
checks skipped) exit 1. A usage error exits 2 before any browser starts.

Requirements: Node (tested on v24) and an installed Chromium, Chrome,
Edge, or Brave. The checker searches system paths and the Playwright and
Puppeteer caches. Set `CHROME_BIN` for a specific binary. Nothing is
downloaded; with no browser present the verdict is `fail` with a finding
that says so.

## What it checks

Fail level: nearly empty body, broken images, console errors and
uncaught exceptions, HTTP 400+ responses (missing favicon is a warning),
forms that cannot be submitted.

Warning level: missing title, meta description, or h1; hidden content;
empty or `#` links; missing `lang`, image `alt`, or input labels (three
basic checks, not an accessibility audit); load over 2,500 ms; page
weight over 2 MB; form action missing with no JS handler; unnamed inputs;
failed network requests; favicon errors; screenshot timeouts.

The time and weight thresholds are heuristics. On a slow network the
slow-page warning can fire on a healthy page. Say so when reporting it.

## Baseline diff

```sh
node check.mjs <url> out --baseline out/report.json
node diff.mjs old/report.json new/report.json [--json]
```

Reports verdict movement, findings added and removed, and
`regression` / `improvement` flags. Screenshot comparison is a byte hash,
so animated pages always show a changed screenshot. Judge regressions by
the findings, not the screenshot flag alone.

## Form submit test (localhost only)

```sh
node check.mjs http://127.0.0.1:8080/contact out --submit-test
```

Fills the first form with synthetic values, clicks the real submit
button, and reports whether a request reached the server. Non-local
targets are refused before any browser starts. Forms whose action points
off the machine are skipped, never clicked. Without the flag, no form is
ever submitted. Never use this against a real site.

## MCP server

```sh
node mcp-server.mjs
```

Stdio MCP server, one tool: `check_page` with `url` and optional
`outDir`, `baseline`, `submitTest`, `includeScreenshots`. Returns the
report as structured content plus the PNGs as image content. A `fail`
verdict is a normal result, not a tool error.

## Reporting rules

- Report the verdict and the fail-level findings first, with the
  screenshot paths. Do not soften a `fail` into "mostly works".
- `unreachable` means no content claims at all. Do not guess why the
  page is down beyond the navigation error in the report.
- One page per run. No crawling, no login, no clicking through flows.
  A pass here does not prove the whole site works.
