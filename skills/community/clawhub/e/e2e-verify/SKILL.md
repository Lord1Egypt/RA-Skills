---
name: e2e-verify
description: >-
  Verify a change end-to-end in a real browser, routed by one question - who needs this check to run again? Ephemeral
  checks walk the flows; regression-critical ones (auth, money, signup, checkout, deletion) get durable Playwright
  tests. An AI-walked flow yields "no issues found in the paths walked", never "e2e passes". Never production, never
  real user cookies. Use this skill whenever the user says "verify this in the browser", "test it end to end", "test
  my web app", "verify the web UI", "e2e test this", "write playwright tests", "run expect", "run browser-use", "smoke
  test the UI", "does it actually work", "test my browser extension", or "/e2e-verify" - even if they do not name the
  skill. Not for native mobile (maestro-mobile-test), unit or integration authoring (write-tests), debugging a failing
  e2e test (diagnose), or browser automation that isn't testing.
---

# E2E Verify

Prove in a real browser, against running code, that a user can do the thing the diff is meant to enable.

## The safety gate — before any browser opens

1. **The target is local or staging.** Name it in the report. If the only URL available is production, stop and ask.
2. **No real user cookies or accounts.** Flows that change data (payments, deletion, invites that email people) run only against seeded or throwaway data. If none exists, report that as a blocker. A recording or trace of a screen with personal or regulated data is itself disclosure: know where the engine writes it, and delete it when the run is done.
3. **Something is listening.** Load the base URL and see a real response before walking a flow. If nothing answers, start the dev server the repo's own way. Report "the app wasn't running" separately from "the app failed".

## Route the request

The question is who needs this check to run again.

| Signal | Route |
|---|---|
| "Does my change work?", pre-merge confidence, exploratory | **A: Ephemeral** |
| The flow is money, auth, signup, checkout or data loss; the user says "add e2e tests"; or the same flow has been re-verified by hand twice | **B: Durable** |
| Feature just built and it's a critical flow | **A now, then B**, with the smoke run's steps as the test's spec |

## Keep the user's pointer and focus out of it

The user should be able to keep working while the check runs. Drive in-page flows through the browser's debugging protocol (Playwright, CDP, every engine below), headless. Protocol input never moves the OS cursor, while screen-driving computer-use tools take the real pointer, and a visible browser window takes the keyboard focus even though the cursor never moves. Open a visible window only with the user's explicit yes.

OS-level input is only for native UI the protocol cannot reach (browser toolbar, native file pickers, permission prompts), in a driver's background mode. List that step under **Not walked** unless you observed it working.

Report `Input: protocol` only when [scripts/pointer-sample.ps1](scripts/pointer-sample.ps1) (Windows) showed it: start it in the background with `-Seconds` longer than the run and `-OutFile <file>`, run the test, then read the file. It parks the cursor, then samples the cursor position and foreground window; one position and no new foreground window is the evidence. Ask the user to keep hands off for those seconds, since their input looks the same as the tool's. Otherwise report `Input: not checked`.

## Route A: ephemeral verification

Use the first engine that is installed and fits the flow:

1. **Scripted and recorded**, with `record-browser-test` (if installed, and Chrome is present), when the flow stays on one page after sign-in and someone who did not watch the run will rely on the result. Write the walk as a body with a `check` per requirement-derived expectation. Multi-page flows, native dialogs and handlers that need a real gesture fall through to the engines below with `Recording: none - <why>`.
2. **Expect**: the `/expect` MCP integration where it is wired up, else `expect-cli` on PATH: `expect tui --target branch -u <non-prod-url> --no-cookies -m "<what to test>" -y`. `--no-cookies` matters because `tui` takes the system browser's cookies by default. Read [references/expect.md](references/expect.md) first; it covers flags, session video and platform failures.
3. **browser-use** (`python -c "import browser_use"` succeeds in its venv, or the user names it): an AI agent drives headless Chromium from a natural-language task, which suits exploratory walking. See [references/browser-use.md](references/browser-use.md).
4. **You drive the browser** with whatever this session has (Playwright MCP, claude-in-chrome, preview tools). List the user-visible flows the diff touches, walk each as a user would, and check text and behavior through DOM or accessibility state, using screenshots for layout questions only. After each flow read the console and the failed network requests: a page that looks right while logging exceptions is a finding.
5. **None available:** offer the install with one `AskUserQuestion`, and never install without a yes. Options:
   - Playwright (`npm init playwright@latest`), which you then drive.
   - browser-use (`scripts/browser-use/setup.sh`: a local venv; needs an LLM API key or local Ollama).
   - Expect (`npm i -g expect-cli` is inert, but the separate `expect init` step writes an MCP entry into every coding agent it finds and downloads an unpinned skill from GitHub).
   - Skip. Then report `e2e: not verified — no browser tooling` and stop; reading the code is not a substitute for watching it run.

Expect and browser-use choose their own path, so compare the flows they walked with the routes the diff touches, and walk what they missed yourself.

**Report what was observed.** An AI-simulated user is a fallible verifier, so the claim is "no issues found in the paths walked", with the paths listed. Each flow gets a named observation, and whatever was not walked is listed too:

> Walked 3 flows against localhost:3000 (seeded account): login → dashboard (observed: redirect + username rendered), create invoice (observed: row appears, total 107.10, console clean), delete invoice (observed: 409 on double-delete — **finding**, quoted below). Not walked: mobile viewport, payment path (no test Stripe key).

Zero findings across enumerated flows is a valid outcome. Then add:

- the `Recording:` and `Delivered:` lines as `record-browser-test` defines them, or `Recording: none - <why>`. An engine's own session video doesn't count, since it carries no captions saying which checks ran.
- `Input: protocol (cursor positions: <n>, foreground changed: <yes|no>)` or `Input: not checked`.

## Route B: durable Playwright tests

1. **Extend what the repo has.** Look for `playwright.config`, `cypress.config` or an `e2e/` directory and imitate its strongest test. Scaffold (`npm init playwright@latest`) only if nothing exists, and say so. A **Chrome extension** needs a different launch: [references/chrome-extension.md](references/chrome-extension.md). An **MCP server** is driven with a real headless client and judged on its tool-call trace: [references/mcp-servers.md](references/mcp-servers.md).
2. **One test per user journey.** Test through the UI only what is about the flow: the journey, the wiring, the redirect. Business-logic variations belong in unit tests; note what you pushed down.
3. **Selectors a user would recognize:** `getByRole`, `getByLabel`, `getByTestId`, not CSS chains or `nth-child`.
4. **No sleeps.** Use web-first assertions, or poll the condition. Don't settle a flaky test with `waitForTimeout`.
5. **Independent tests.** Seed state through the API or fixtures instead of the UI, and create auth once as a `storageState` fixture.
6. **Prove each test can fail.** Break the behavior or the assertion target, run, quote the red; revert, run, quote the green.
7. **Run the suite and quote its summary line.** A result you didn't observe is `not run`.
