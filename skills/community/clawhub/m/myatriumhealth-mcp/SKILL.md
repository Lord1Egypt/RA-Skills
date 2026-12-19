---
name: myatriumhealth-fpx
description: >-
  Read MyAtriumHealth (Atrium Health's Epic MyChart patient portal) — test
  results, medications, allergies, immunizations, health issues, visits, goals
  — from a shell with the fpx CLI (@fetchproxy/cli), by relaying requests
  through your signed-in browser tab. Use when you want your MyChart data in a
  script or one-shot without running the myatriumhealth-mcp server.
---

# MyAtriumHealth via fpx

Atrium Health's patient portal is Epic MyChart at `my.atriumhealth.org`. Its web app
talks to a clean JSON API, and this skill drives that same API through your signed-in
browser tab.

**Why the browser is required:** every MyChart cookie is `HttpOnly`, so the session
cannot be read or reproduced outside the browser, and login is MFA-gated. Requests are
relayed through the tab; the session cookie is never extracted or stored.

This reads personal health information. It only ever touches the signed-in user's own
account.

## One-time setup

The shared fpx setup (installing the CLI and the ContextMint Bridge extension,
pairing with an 8-digit `XXXX-XXXX` code, exit codes, and what `fpx health` can and
cannot see) is in [`references/fpx-setup.md`](references/fpx-setup.md), copied from
`@fetchproxy/cli`'s `skill-reference/SETUP.md`. The MyAtriumHealth-specific part:

Create the profile with its **full scope declared up front** — widening scope later
invalidates the grant and forces a re-pair:

    fpx profile add myatriumhealth --domain atriumhealth.org
    fpx profile declare myatriumhealth \
      --cookie '_Host-MyChart_Session' \
      --cookie '__RequestVerificationToken_L215YXRyaXVtaGVhbHRo0' \
      --cookie '_Host-MyChartLocale' --cookie 'MYCPERS' --cookie 'p-MYC-LBPersistence' \
      --capture-header 'cookie@my.atriumhealth.org'
    fpx pair -p myatriumhealth --subdomain my   # approve the pair code in ContextMint Bridge

Then sign in to MyAtriumHealth in the browser. The trust persists.

## Use it

    source references/mah.sh
    mah_signed_in || echo "sign in to MyAtriumHealth in Chrome first"
    export MAH_TOKEN="$(mah_token)"      # cache once per shell

    mah_api allergies/LoadAllergies | jq '[.dataList[].allergyItem | {name, severe: .isSevere}]'

`mah_api <area/Action> [json-body]` posts to the modern `api/…` endpoints (body
defaults to `{}`, which is all most of them need). `mah_legacy <Area/Controller/Action>
[querystring]` handles the older form-encoded ones (visits).

Every call needs the ASP.NET antiforgery token — `mah_token` scrapes it from a
signed-in page and the helpers attach it. Responses are large (test results 33 KB,
medications 30 KB); always project with `jq`.

**See `references/endpoints.md`** for the full endpoint list with ready-to-run,
live-verified `jq` recipes, and `references/mah.sh` for the helpers.

## Check the session, not the status code

MyChart answers an **expired session with HTTP 200 whose body is the login page**, and
the JSON endpoints then quietly return `{}`. A status check would report success
forever. `mah_signed_in` tests the body — use it when results come back empty. Sessions
are short-lived; expect to sign in again between uses.

There is a second, sneakier false green: an **empty** body. fetchproxy issues requests
from *inside* a tab on the target host, so with no my.atriumhealth.org tab open it
relays nothing — and empty text contains no login marker, so a naive "is this the login
page?" check reports SIGNED IN for a response that never happened. `mah_signed_in`
checks emptiness first and returns `2` with the real remedy (exit `1` means signed out,
`0` means signed in).

## Exit codes (fpx)

See [`references/fpx-setup.md`](references/fpx-setup.md) §4. Data goes to stdout, pair
codes and status to stderr — so `| jq` stays clean. When a call fails, `fpx pair -p
myatriumhealth --subdomain my` makes a real round trip and says which part is missing;
`fpx health` cannot (it never connects to the bridge).

## Messages

`mah_messages [folderTag]` reads the Message Center. It is the one endpoint that cannot
be called with `{}`: it needs a five-key body whose `PageNonce` is the CSP nonce of an
`/app/*` page, and whose `externalLoadParams` must list the **non-local** organizations
only (filter `api/conversations/GetOrganizations` on the explicit `isLocal` flag —
passing the local org returns HTTP 500). The helper handles all of that.

`api/item-feed/FetchItemFeed` still needs parameters that have not been captured.

## In context groups

The myatriumhealth-mcp server (not this skill) joins the **health** group on hosts
that read its `_meta.mint` hints. Its canonical reads, each with `view: 'brief'`
(one line per item, `title — <ISO date | no date> — <status>`, at most 120 characters,
after a leading `-- patient: <label>` note naming whose chart was read, and `-- none`
when there is nothing; the lines ride in the untrusted-data envelope's `data` array,
since every title is the health system's or its staff's text):

- **what's new** — `mah_list_messages`: Message Center threads, dated by the latest
  message, `unread` / `read`. Takes no date range: it is the latest, whatever the day.
- **what's on** — `mah_list_upcoming_visits`: appointments, `in progress` /
  `upcoming`. Takes `start` / `end` (`YYYY-MM-DD`, both included); a note counts the
  undated visits, and any in-progress visit that began earlier, left out of the range.
- **what's due** — `mah_list_billing_accounts`: accounts with a balance, `<amount> due`.
  Takes no date range: it is what is owed now, and the page prints no due date.

None takes a subject: every read serves the session's active patient
(`mah_set_active_patient` switches it, a write), so a question about another patient
on the same login is a switch first, not a fan-out. A compound ask looks like "any new
messages from the doctor, and do I have appointments this week?" — one line per item
from each read. Through the browser bridge (no `MAH_USERNAME` / `MAH_PASSWORD`), the
group answers "needs your browser open" when no signed-in my.atriumhealth.org tab is
there to relay through.
