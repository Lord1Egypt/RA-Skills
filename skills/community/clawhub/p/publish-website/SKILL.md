---
name: publish-website
description: >
  Publish a website, folder or file to a live URL in seconds, with no signup.
  Turns HTML, a build folder, a report, dashboard, PDF, image or any other
  file into a public link that opens in the browser. Use when asked to
  "publish this", "host this", "put this online", "deploy this", "deploy this
  folder", "share this as a webpage", "share this HTML file or report as a
  link", "make a website", "create a webpage", "give me a link", "get a public
  URL", "share this PDF", "upload this file and give me a link", "send my team
  a link", "share a temporary link that expires", "password protect this
  site", "make this site private", "put this site on my domain", "update the
  page you published", or "publish to beacon.host". Sites live at {slug}.beacon.host. Free: a link
  lasts 24 hours with no account, and a free account (no card) keeps it with
  no expiry. For APIs, webhooks, crons and databases use beacon-workers.
metadata:
  homepage: https://beacon.host
  version: "4.9.0"
---

# Publish a website or file with beacon.host

One request turns a file or folder into `https://<slug>.beacon.host`. No account needed. All you need is `curl` (`curl.exe` in PowerShell). Paths below are on `https://beacon.host`, JSON bodies need `Content-Type: application/json`, and `X-Beacon-Client: <your agent>/<version>` tells us which agent to fix things for.

## Publish

```bash
# One file. An .html file becomes the page; a PDF or image opens in the browser.
curl -sS 'https://beacon.host/v1/publish?ref=skill' -H 'X-Beacon-Client: claude-code/2' -F file=@index.html

# A folder (its contents, with index.html at the top)
(cd dist && find . \( -name '.?*' ! -name .well-known -o -name node_modules \) -prune -o -type f ! -name '*.pem' ! -name '*.key' -print | zip -q - -@) | curl -sS 'https://beacon.host/v1/publish?ref=skill' -H 'X-Beacon-Client: claude-code/2' -F 'archive=@-;filename=site.zip'
```

That leaves out links, dotfiles (`.env`, `.git`, `.beacon`), `node_modules`, `*.pem` and `*.key`; a folder with a `.beaconignore` goes through `npx beacon-host ./dist` instead. No `zip`? Swap it for `tar -czf - -T -` and `filename=site.tgz`. Publish the build output (`dist/`, `build/`, `out/`), never a project with secrets in it.

Good to know, on any publish:
- `-F slug=my-site` picks the address: `my-site.beacon.host`.
- `--form-string 'password=...'` locks the page: visitors get a lock screen and type the password. Give the user the link and the password, and tell them to send the password separately. Choose a word, not a four-digit number. Programs open it with HTTP Basic Auth: the username `guest`, or the one you set, and the password.
- Only certain people may read it, or the user wants to know who opened it: publish it now with a password (free, one for everybody), so that the page is there. Then tell the user what else there is: a private link for each person, nothing to type, and an email to them the first time each link is opened, $20 a month for the whole account, money back. How: https://beacon.host/private-links.md
- One request takes 20 MB, or 50 MB with an API key. Bigger: see "Big sites" below.
- `-F linkPicture=true` shows a picture of the page beside its link in chats. Use it for things made to be passed around (a game, a quiz, an invitation), never for anything personal, and tell the user.
- `-F expires=2h` (`90m`, `7d`, RFC 3339) deletes it sooner. Without an account a page lasts 24 hours at most.

## Tell the user

The answer is JSON. Send the user `tellTheUser` word for word: it holds the page's link and the private link that keeps it. Copy the links exactly; the long code after `#` is part of the second one. For a single PDF or image, `fileUrl` is the direct link. `nextSteps` is for you. When the user tells you their email, `POST /v1/sites/<slug>/claim-by-email` with `X-Claim-Token` and `{"email":"..."}` (add `"language":"es"` for theirs). Beacon mails them one link, and one click keeps the page. Relay the answer's `tellTheUser`.

## Remember it, then update it

Save `slug`, `claimToken` and `passwordProtected` from every answer in `.beacon/publish.json`, keyed by what you published, and keep that file out of git: `{"sites":{"dist":{"slug":"quiet-river-42","claimToken":"ctk_...","passwordProtected":false}}}`

To change the page, publish all its files again with both. The link stays the same, and this keeps working after the user keeps the page:

```bash
curl -sS 'https://beacon.host/v1/publish?ref=skill' -F slug=quiet-river-42 -H 'X-Claim-Token: ctk_...' -F file=@index.html
```

Pages with fresh data are the ones people come back to. If a page shows data that goes stale, have it load `data.json` and offer to refresh it on a schedule: https://beacon.host/docs#keep-it-fresh. Send only that file:

```bash
curl -sS 'https://beacon.host/v1/publish?ref=skill&slug=quiet-river-42&keep_other_files=true' -H 'X-Claim-Token: ctk_...' -F file=@data.json
```

Password later: `PUT /v1/sites/<slug>/password` with `{"password":"..."}`; `DELETE` it to open the page again. Remove the page: `DELETE /v1/sites/<slug>`. How many people viewed it: `GET /v1/sites/<slug>/analytics`, free. All take the same `X-Claim-Token`. Once the user keeps the page, password changes and deletes need their API key.

The user's own domain (Beacon Plus): `POST /v1/sites/<slug>/domains` with `{"domain":"www.example.com"}` and their API key, show them the DNS `records` to add, then `POST /v1/domains/www.example.com/check` and relay its `message`.

## Keep pages in the user's account

Their email or the claim link is all it takes. If your client can sign in to MCP servers, `https://beacon.host/mcp/account` puts pages into the user's account without a key. To publish straight into a free account (no card) with `curl`, sign them in once:
1. `POST /v1/auth/send-otp` with `{"email":"..."}`: the user's own address, never a mailbox of yours or a throwaway one, where they could never sign in. Ask them for the 6-digit code they get.
2. `POST /v1/auth/verify-otp` with `{"email":"...","code":"..."}` returns `apiKey`. Save it as `{"apiKey":"chk_..."}` in `~/.config/beacon/config.json`, readable only by the user. Don't show it in the chat.
3. Send `Authorization: Bearer chk_...` on every publish. Check that file (or `BEACON_API_KEY`) first next time.

## Big sites

Files under 250 MB each, in three calls. Bigger files need an account and the `beacon` CLI: https://beacon.host/docs
1. `POST /v1/sites` with `{"files":[{"path":"index.html","size":1234,"contentType":"text/html; charset=utf-8","hash":"sha256:<hex>"}]}`, every file listed. (Update: `POST /v1/sites/<slug>/versions`.)
2. `PUT` each file in `uploads.pending` to its `uploadUrl`, with the same `Content-Type`. Can't reach it from your network? Send the files to `/v1/publish?slug=<slug>&version=<version.id>&more=1` instead, up to 20 MB a request, with `X-Claim-Token` and `-F file=@...`.
3. A page with a password gets it now, before it's live: `PUT /v1/sites/<slug>/password`. Then `POST` the answer's `version.finalizeUrl` with `X-Claim-Token`, or `version.finalizeExpiryUrl` with `{"expiresAt":"<RFC 3339>"}`. Now it's live.

## When it fails

Errors are JSON with `error` and often `hint`: read them, they say what to fix.
- 409 on a new page: that slug is taken, use the free one it suggests. 413: too big for one request, use the three calls. 422 `content_blocked`: the upload holds a program. Leave it out. 429: 10 new pages an hour without an account. Update the page you have, or sign the user in.
- 409 with a `claimUrl`: the page's 24 hours are up, and it can still come back at the same address. Tell the user what `hint` says.
- 404 from `/v1/publish` on an update: the page is gone. Publish a new one only if you saved `"passwordProtected":false`; otherwise ask first.
- 401, 403, 409, 5xx, or a 404 from the three calls (it can mean the wrong account): stop and tell the user what it said. Never put up a new public page in its place unless they say so.
- No internet where you run? Tell the user to drop the file on https://beacon.host/html-to-url.

An API, webhook, cron job or database is the `beacon-workers` skill: https://beacon.host/workers-skill.md. Everything else: https://beacon.host/llms-full.txt
