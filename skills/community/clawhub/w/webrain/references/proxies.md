---
name: proxies
description: Proxy egress for real browsers — lanes, session context switching, multi-exit batch fan-out, and health rules.
---

# Proxy egress for real browsers

`WEBRAIN_PROXIES` rotates the **no-browser HTTP** paths only (`webrain_serp`,
`webrain_scrape`, `webrain_batch{op:"read"}`, `webrain_download`, and crawl
`sitemap`/`validate`). It does **not** apply to `webrain_navigate` or a browser
batch.

A real browser's exit is fixed when the **browser process** or **browser
context** is created. There is no per-request proxy switch inside one page: the
document, XHR/fetch, WebSocket, fonts, and images share that browser's network
stack. Rotation therefore belongs at the **lane** or **session** boundary, not
at the HTTP-request boundary.

## Proxy trust boundary (read before enabling one)

A proxy is a third party added to the browsing path. Its operator can see every
destination host and the connection metadata around it, and with a
TLS-interception certificate it can read content and credentials. Before
enabling one:

- name the provider and say what it can observe, and get explicit approval for
  *that* provider — routing egress is a privacy decision, not a performance knob;
- keep TLS certificate verification on; never install an interception CA or
  disable verification;
- do not route an authenticated session through a proxy the user has not
  approved; with no approved proxy, report the block instead of switching egress
  silently.

## Decision table

| Need | Use | Why |
|---|---|---|
| One exit for every tool on a browser | `webrain launch <svc> <profile> --proxy URL` | process-wide, works on Chrome and obscura |
| Change Chrome egress without relaunching | `webrain_session{op:"open", session_id, proxy}` | new Chrome browser context; Chrome only |
| Many exits for one batch | one browser per proxy + `cdp_urls` | `url[i]` is assigned to `backend[i % n]` |
| Stateless HTTP discovery | `WEBRAIN_PROXIES` | per-request round robin with a 120 s dead-exit cooldown |
| Identity-sensitive site | one sticky profile + one exit | IP/state changes are a fraud signal |

## Recipe: plan the lanes

`webrain proxy-lanes` reads `WEBRAIN_PROXIES` and prints one lane per exit with a
unique port/profile, the exact launch command, and a ready `cdp_urls` batch
payload. It is **read-only** — no browsers are launched.

```bash
# Chrome lanes, ports 9300+
webrain proxy-lanes --engine chrome --start-port 9300

# machine-readable plan
webrain proxy-lanes --engine chrome --json
```

Supported engines: `chrome`, `obscura`, `lightpanda`. Run each printed lane in its
own terminal (each `webrain launch`/engine process stays alive), then pass the
printed `cdp_urls` to `webrain_batch`.

## Recipe: one browser lane per exit

Launch one browser process per proxy, each on its own port and profile. Do not
put two proxies on one process: a process has one proxy.

```text
Chrome lane 0: webrain launch scrape lane0 --port 9300 --proxy http://user:pass@exit-a:8080
Chrome lane 1: webrain launch scrape lane1 --port 9301 --proxy http://user:pass@exit-b:8080
Chrome lane 2: webrain launch scrape lane2 --port 9302 --proxy http://user:pass@exit-c:8080
Chrome lane 3: webrain launch scrape lane3 --port 9303 --proxy http://user:pass@exit-d:8080
```

Then fan the batch out. Each URL goes to one backend by index; backends run
concurrently.

```json
{
  "op": "eval",
  "urls": ["https://example.com/a", "https://example.com/b"],
  "cdp_urls": [
    "http://127.0.0.1:9300",
    "http://127.0.0.1:9301",
    "http://127.0.0.1:9302",
    "http://127.0.0.1:9303"
  ],
  "concurrency": 4,
  "per_backend_concurrency": 1
}
```

- `per_backend_concurrency: 1` means one tab per lane. Tabs on the same backend
  share that browser's proxy, cookies, and profile; raise it only for stateless
  work where sharing an IP is acceptable.
- Duplicating the **same endpoint** in `cdp_urls` adds connections to one
  browser; it does **not** add another exit. For proxy rotation each entry must
  be a different browser launched with a different proxy.
- For domain affinity, group URLs by domain before dispatch and keep each group
  on one lane. A blind round robin can put two requests for one site on two
  IPs, which looks worse than a single slower exit.

### obscura

Obscura takes its proxy at launch, not per context:

```bash
WEBRAIN_OBSCURA_PROXY=http://user:pass@exit-a:8080 webrain obscura --port 9320
```

Launch one obscura process per exit and use the same `cdp_urls` pattern. Upstream
`obscura serve --proxy` accepts HTTP and SOCKS5; webrain passes the env value
through as `--proxy`.

### Lightpanda

Lightpanda takes its proxy globally at launch (`--http-proxy`), including on
`serve`; it has no per-context proxy. webrain maps:

```bash
WEBRAIN_LIGHTPANDA_PROXY=http://user:pass@exit-a:8080 webrain lightpanda --port 9330
```

For bearer-authenticated proxies, also set
`WEBRAIN_LIGHTPANDA_PROXY_BEARER_TOKEN` (mapped to `--proxy-bearer-token`). A
requested proxy is not retried without the flag: if the binary refuses it, the
launch fails rather than leaking the host IP. There is no native Windows binary;
run this lane in WSL or Docker.

## Chrome: switch a session's context

`webrain_session{op:"open", proxy}` creates a Chrome **browser context** with
`Target.createBrowserContext({proxyServer})`. Re-opening the same `session_id`
with another proxy is the supported live switch.

```json
{
  "op": "open",
  "session_id": "job-42",
  "cdp_url": "http://127.0.0.1:9222",
  "proxy": "http://user:pass@new-exit:8080",
  "keep_identity": true
}
```

Caveats:

- **Real Chrome only.** obscura and Lightpanda reject per-context proxy and the
  call errors instead of pretending to route.
- A new context is a **fresh profile**. `keep_identity:true` copies cookies
  only; localStorage, IndexedDB, service workers, and in-memory SPA state do not
  follow.
- Do not switch a bank/Google/Stripe session mid-flow. Pin one exit per profile
  and relaunch with the same `<service>/<profile>` and a new `--proxy`; the
  on-disk profile keeps the identity.
- Set `WEBRAIN_TZ` and `WEBRAIN_LOCALE` to the exit IP's region before the
  runtime starts. A foreign proxy plus the host's timezone/locale is a detection
  signal.

## Health and failure handling

The HTTP pool marks an exit dead for **120 s** on 403/429/503 or a transport
reset, then returns it. It never has no answer: if every entry is cooling down
it clears the cooldown and tries again. Browser lanes get **no automatic health
tracking**.

For each browser lane:

- Probe `/json/version` before assigning work.
- Retire/replace a lane on **407 Proxy Authentication Required**, repeated TCP
  resets, DNS failures, or repeated `connect_errors`.
- Do not retire a lane for a target `403`/`429` alone: the site may be blocking
  the profile, not the proxy. Re-test with a harmless URL or a different target
  on the same lane.
- On a multi-minute job, give a failed lane a cooldown and launch a replacement;
  do not keep feeding URLs to a dead process.

## HTTP → browser handoff

If discovery runs through `webrain_scrape`/`webrain_crawl` and the browser then
visits the same site, the site may bind state to the first IP. The HTTP pool's
fallback is process-global and opaque, so:

- pass an **explicit `proxy`** to the HTTP call, and
- use that **same proxy** for the corresponding browser lane.

Do not rely on the pool picking the same exit twice.

## Anti-patterns

- Sending a real browser's traffic through `WEBRAIN_PROXIES` and expecting
  per-request rotation. The browser pool does not exist.
- Putting one proxy on a process and expecting `cdp_urls` to give that process
  several exits. Duplicate endpoints add connections, not IPs.
- Rotating IPs in the middle of a login/checkout/consent flow.
- Using `per_backend_concurrency > 1` with an identity-bound lane; all its tabs
  share the proxy and cookie jar.
- Treating a `403` as proof the proxy is dead, or a `407` as a site block.
- Expecting a failed Lightpanda launch with `WEBRAIN_LIGHTPANDA_PROXY` to fall
  back to a direct connection — it deliberately does not.
