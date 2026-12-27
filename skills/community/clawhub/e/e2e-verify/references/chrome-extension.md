# Testing a Chrome extension (Manifest V3) with Playwright

Written from one setup: Playwright 1.64 on Windows, a Vite-built MV3 extension with a new-tab override and a service worker. Facts taken from documentation and not re-run there are marked `not re-observed`; confirm those on your own run before quoting them.

## Launch

- Extensions load only in a **persistent context**: `chromium.launchPersistentContext(userDataDir, …)`. A plain `browser.newContext()` ignores them.
- Run **Playwright's bundled Chromium** (or Chrome for Testing), not the user's installed branded Chrome. Recent branded Chrome builds ignore `--load-extension` (not re-observed).
- **`headless: true` alone is not enough.** Playwright's default headless binary is the headless shell, which does not load extensions. Use full Chromium in new headless mode: `channel: 'chromium'` (not re-observed) or an explicit `executablePath` to the full binary. Don't fall back to a visible window, which takes the user's keyboard focus.
- Test the **built output**. Point `--load-extension` at the build directory and build first, as one script (`build && playwright test`), because a stale build gives a green run of old code.

## The fixture

One context per test, a throwaway profile, the extension ID read from the service worker URL:

```ts
import { test as base, chromium, type BrowserContext, type Page } from '@playwright/test'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const extensionPath = resolve(dirname(fileURLToPath(import.meta.url)), '..', 'dist')

type Fixtures = { context: BrowserContext; extensionId: string; extensionPage: Page }

export const test = base.extend<Fixtures>({
  // eslint-disable-next-line no-empty-pattern
  context: async ({}, use) => {
    const userDataDir = mkdtempSync(join(tmpdir(), 'ext-e2e-'))
    const context = await chromium.launchPersistentContext(userDataDir, {
      headless: true,
      channel: process.env.PW_CHROMIUM_PATH ? undefined : 'chromium',
      executablePath: process.env.PW_CHROMIUM_PATH || undefined,
      args: [`--disable-extensions-except=${extensionPath}`, `--load-extension=${extensionPath}`],
    })
    await use(context)
    await context.close()
    rmSync(userDataDir, { recursive: true, force: true })
  },

  extensionId: async ({ context }, use) => {
    let [worker] = context.serviceWorkers()
    if (!worker) worker = await context.waitForEvent('serviceworker')
    await use(new URL(worker.url()).host)
  },

  extensionPage: async ({ context, extensionId }, use) => {
    const page = await context.newPage()
    await page.goto(`chrome-extension://${extensionId}/<page>.html`)
    await use(page)
  },
})

export { expect } from '@playwright/test'
```

- `<page>.html` is whichever extension page the test is about (new tab, popup, options). This does not prove that a new-tab **override** takes over (`chrome://newtab` was not tried). If the override is the requirement, test that separately and say so.
- Assert persisted state from inside the extension page, where `chrome.storage` exists: `await page.evaluate(async () => (await chrome.storage.local.get('<key>')).<key>)`. Check both the visible effect and the stored value, and reload to prove it persisted.

## Browser revision mismatch

Playwright wants one specific Chromium revision and fails to launch when the machine has a different one cached. Run `npx playwright install chromium` once, or point `PW_CHROMIUM_PATH` at the cached `chrome` binary under the Playwright browser cache. Don't point it at the user's installed Chrome.

## Cold-start flake

In that setup about three of ten full runs had a test time out or fail in launch or teardown after 30 s or more, while the rest finished in about ten seconds. The cause was not found. If you see it, rerun the suite once, quote both results, and say `flaky on cold start — cause not found`. Don't raise the test timeout, which hides the hang and slows every later failure, and don't report the second, green run alone.

## Proving no OS pointer or focus was used

Use the sampler as `SKILL.md` describes, running it for longer than the suite:

```powershell
Start-Process pwsh -ArgumentList '-NoProfile','-File','<skill-dir>/scripts/pointer-sample.ps1','-Seconds','40','-OutFile','pointer.txt' -WindowStyle Hidden
npx playwright test
Start-Sleep 40
Get-Content pointer.txt
```

The script is Windows-only. On another OS, sample that platform's cursor position and active window the same way across the run.

## Out of reach

- The browser toolbar, the extensions menu, "keep this change" prompts, permission prompts and native file pickers live outside the page. Test the page-level behavior behind them and list the native step under **Not walked**. An OS-level driver in background mode is a possible route that has not been tried here.
- OAuth and `chrome.identity` sign-in need real accounts, which the safety gate rules out.
- Network calls the extension makes on load hit real hosts. Stub them with `page.route` when a flow must be deterministic.
