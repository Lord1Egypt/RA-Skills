# Browser Selection (engine × page-state)

Pick a browser on TWO dimensions: the execution engine and the page/application
state. Never pick an engine from memory — read the `challenge` field after every
`webrain_navigate` and re-evaluate.

## State-aware decision table

| Page state | Engine | Notes |
|---|---|---|
| STATIC + PUBLIC | `webrain_scrape` / `fetch_http` (no browser) | No render, no browser process, zero memory. |
| JAVASCRIPT + PUBLIC | obscura (or lightpanda) | Fast, parallel tabs. v0.2.0+ render builds screenshot + PDF; no interactive Material. |
| COMPLEX SPA (Material, dropdowns, calendars, segmented controls) | real Chrome (`cdp_urls:["http://127.0.0.1:9222"]`) | Needs a real layout+paint engine. Never obscura/lightpanda. |
| JAVASCRIPT + PUBLIC, engine already running | Moli (external CDP: `moli serve -p <port> [--lazy] [--resource]`) | DOM/text/a11y/file inputs on the default mock layout; `--lazy` for pixels + coordinates, `--resource` for images. External endpoint only; no challenge handling. |
| AUTHENTICATED (login required) | persistent profile + real Chrome + session | `webrain_session(op=login, ...)` / `webrain launch` + `webrain login`. |
| PROTECTED (Cloudflare / Turnstile / CAPTCHA / blocked) | persistent profile + real Chrome + session | Native login (`webrain_session(op=login)`); an interactive challenge the native path can't claim → a human in the headed browser. No sidecar. |
| PROTECTED + CHALLENGE (interactive Turnstile / hCaptcha) | real Chrome + human-in-the-loop | Native login auto-waits; interactive challenges need the human in the headed browser. |

## Engine matrix

| Engine | JS | SPA/Material | Screenshots | a11y | Interactive challenges | Batch |
|---|---|---|---|---|---|---|
| real Chrome | ✅ | ✅ | ✅ | ✅ | ✅ (native login) | ✅ parallel tabs |
| obscura v0.2.7+ | ✅ | ✅ apps mount (interface prototypes fixed in v0.2.6/0.2.7); no interactive Material | ✅ v0.2.0+ render builds (+ PDF) | partial | ❌ | ✅ tabs run concurrently on one process — K≈6 light pages on one connection; heavy pages = one connection per page, K≈4 (`obscura-batch.md`) |
| obscura ≤ v0.2.5 | ✅ | ❌ (hydration crash: `HTMLTemplateElement.prototype === Element.prototype`) | ✅ render builds | partial | ❌ | ✅ parallel connections, but SPA data unavailable |
| lightpanda | ✅ | ❌ | ✅ v1.0.6+ from its layout engine (text-only placeholder before) | ✅ real AX tree | ❌ | 1.0.7+ parallel tabs; older builds sequential (single target) |
| Moli 1.1.29+ (external) | ✅ | ✅ data + bundle mounting; interactive Material not validated | ✅ in `--lazy` **and** experimental `--realtime` (`renderer layout is disabled` is the default `--mock` mode) | ✅ | ❌ | ✅ parallel tabs; `--lazy`/`--realtime` for coordinates, `--resource` for optional resources |
| ephemeral ("guest") Chrome | ✅ | ✅ | ✅ | ✅ | ✅ — that is its job | tabs work (`--incognito`), but serp/CAPTCHA only |
| `fetch_http` | ❌ | ❌ | ❌ | ❌ | ❌ | N/A |

## The ephemeral Chrome is a purpose tool, not an engine

It exists for two jobs: the JS-gated SERP engines (`webrain_serp`
`engine=google|brave`) and solving an interactive CAPTCHA/Turnstile. Its profile is
the point — a persistent `serp/<profile>` unless `--fresh`, which is what keeps the
solved clearance for the next call (a fresh profile gets re-captcha'd every launch).

**It used to be `--guest`, and `--guest` cannot open a tab at all.** Verified
2026-11-07 on Chrome 151 *and* 156, same launch otherwise: `Target.createTarget`
answers `-32000 "Failed to open a new tab"` (and `"Failed to open new tab - no
browser is open"` with `newWindow:false`) because Browse-as-Guest builds a window
with no Browser in Chrome's BrowserList. `--incognito` — the same ephemerality,
cookies discarded when the window closes — accepts **both** `Target.createTarget`
and `Target.createBrowserContext`, so the launcher now passes `--incognito` and a
batch there runs parallel tabs.

The remaining reason to keep bulk work off it is not a tab limit: it is a clearance
browser, so mixing a 200-URL queue into the profile that is supposed to look human
is how the clearance gets burned.


So: guest Chrome for SERP + challenges, **real Chrome / obscura / lightpanda / an external Moli endpoint for
`webrain_batch`, `webrain_crawl` and general navigation**. "It completes" on guest
Chrome is not a reason to route work there.

## Golden rule
Don't guess the browser. `webrain_navigate` returns `challenge` — read it, then
pick the engine for the next hop. When in doubt for a protected site, start with
real Chrome + a persistent profile.
