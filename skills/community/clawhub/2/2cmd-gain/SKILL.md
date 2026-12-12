---
name: 2cmd-gain
description: "Show 2cmd measured impact as a scoreboard: less code, less cost, more speed, from the agentic benchmark averages. One-shot display."
homepage: https://github.com/2cmddev/2Cmd
license: MIT
---

# 2Cmd Gain

Display this scoreboard when invoked. One-shot: do NOT change mode, write flag
files, or persist anything.

The figures are 2Cmd's agentic benchmark: headless Claude Code (Opus 5.5,
default effort) on 44 tasks (feature tickets in a real FastAPI + React repo,
bug fixes, security and privacy cases, changes that must reach every caller,
small apps), 3 runs each, against the same agent without the skill. 18 of the tasks have hidden checks for correctness and
safety. Each figure is the geometric mean of the per-task medians. They are
measured, not computed from the current repo.
Source: `benchmarks/results/2026-12-04-agentic-2cmd-0.0.6.md`.

Reply in the user's language, including reports and their headings. Keep code, commands and file names as they are.

## Scoreboard

Render plain ASCII bars. The bar length shows 2cmd as a share of the
no-skill baseline; the label carries the exact figure:

```
  2cmd gain           benchmark · 44 tasks × 3 runs · Opus 5.5

  no-skill        ████████████████████  100%
  Lines of code   ███████·············   36%   ▼ 64%
  Output tokens   █████████···········   46%   ▼ 54%
  Cost            ██████████████······   68%   ▼ 32%
  Time            ██████████··········   49%   ▼ 51%
  Hidden checks passed   54/54  (no-skill 52/54)

  This repo:  /2cmd-debt  (shortcuts you deferred)
              /2cmd-audit (what's still cuttable)
```

## Honesty boundary

These are benchmark averages, not this repo. NEVER print a per-repo savings
number ("you saved X lines/tokens here"): the unbuilt version was never
written, so there is no real baseline to subtract from in a live repo. The
only real per-repo figures come from `/2cmd-debt` (a counted ledger), and
this card points there instead of inventing one.

## Boundaries

One-shot display. Edits nothing, changes no mode.
