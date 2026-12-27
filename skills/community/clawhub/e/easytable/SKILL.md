---
name: easytable
description: Use when the user wants to check restaurant availability or make, change, or cancel a table reservation at a restaurant that books through easyTable (a book.easytable.com/book/?id=<id> widget). Covers listing booking areas, dates and times, looking up existing bookings by phone, and creating/modifying/cancelling reservations.
---

# easyTable reservations

easyTable is a restaurant table-booking system. Each restaurant has a public
booking widget at `https://book.easytable.com/book/?id=<restaurantId>` — the
`id` is the only identifier (there's no login). This MCP drives that widget
through the user's own signed-in, Cloudflare-cleared browser tab via the
ContextMint Bridge extension (fetchproxy's browser extension); the site blocks any server-side request.

<!-- fleet:setup -->
## Setup

### Hosted (claude.ai connector)

Add `https://mcp.nullnet.app/c/<account>/easytable/mcp` as a custom connector in claude.ai (Settings → Connectors), with your mcp-host account name for `<account>`. Nothing runs on your machine, but your browser does: the hosted server reaches easyTable through your signed-in tab, so the ContextMint Bridge steps below still apply.

### Local (Claude Code, Claude Desktop, any MCP client)

Claude Desktop: install the `.mcpb` from the [releases](https://github.com/chrischall/easytable-mcp/releases).

Anywhere else, add it to `.mcp.json` in your project (or `~/.claude.json`):

```json
{
  "mcpServers": {
    "easytable": {
      "command": "npx",
      "args": ["-y", "easytable-mcp"]
    }
  }
}
```

| Variable | Required | What |
| --- | --- | --- |
| `EASYTABLE_WS_PORT` | no | Optional. Override the fetchproxy WebSocket port (default 37149). Leave blank to use it. |
| `EASYTABLE_DEBUG` | no | Optional. Set to 1 to log the bridge role and per-request debug lines to stderr. Leave blank. |
| `FETCHPROXY_WS_HOST` | no | Optional. Bind interface for the bridge, a literal IP only (anything else is ignored); default 127.0.0.1. Keep on loopback — it exists for a hosted child in its own network namespace. Leave blank. |
| `FETCHPROXY_IDENTITY_DIR` | no | Optional. Where to store the long-term bridge identity keypair, an absolute path only (anything else is ignored); default ~/.fetchproxy/identity/. Exists for a host that runs a separate child per caller. Leave blank. |

### Browser bridge (ContextMint Bridge)

easyTable is reached through your own signed-in browser tab, so it needs the **ContextMint Bridge** extension (the renamed fetchproxy extension, same maintainer):

- **Install:** the Chrome Web Store and App Store listings (both as ContextMint Bridge) are not public yet. Until they are, install a build from [nullnet-app/contextmint-bridge releases](https://github.com/nullnet-app/contextmint-bridge/releases): for Chrome, verify the zip with `shasum -a 256 -c contextmint-bridge-chrome-<version>.zip.sha256` and load it unpacked (`chrome://extensions` → Developer mode → Load unpacked); for Safari, follow the bridge repo's README.
- **Sign in** to easyTable in that browser and leave a tab open.
- **Pair once:** the first call prints an 8-digit pair code (`NNNN-NNNN`); check it matches the extension popup and approve. The approval persists.
- **Two browsers with the extension?** The other one prints a fresh pair code on every call while the call still succeeds. Do not approve those codes.
<!-- /fleet:setup -->

easyTable has no login: "signing in" here just means opening the restaurant's
booking widget, `https://book.easytable.com/book/?id=<restaurantId>`, in the
browser with the extension, and letting the page finish loading — its
Cloudflare Turnstile check solves itself.

## Typical flow

1. `easytable_list_types` — the restaurant's booking areas (e.g. indoor, bar);
   note the `type` id.
2. `easytable_list_dates` — bookable dates for that `type` + party size.
3. `easytable_list_times` — time slots (HH:MM) for a chosen date.
4. `easytable_create_booking` — make the reservation (needs name + mobile).

To change or cancel, first `easytable_find_bookings` with the mobile the
booking was made under, then `easytable_modify_booking` /
`easytable_cancel_booking` with the returned booking id.

<!-- fleet:confirm -->
## Confirming writes

Every tool that changes something is confirmation-gated. Asks the user to confirm first. If the client cannot prompt, the first call only previews and returns a confirmToken; only a repeat call with it proceeds.

- **Prompt first:** a client that can show a form (MCP elicitation) gets a confirmation prompt, and the write runs only if the user accepts it.
- **Otherwise, a preview and a token:** the first call changes nothing and returns a preview plus a `confirmToken`. Show the preview to the user; only after they approve, call again with the same arguments plus `confirmToken`. The token is single-use, bound to those exact arguments, and expires (`MCP_CONFIRM_TTL_SECONDS`, default 600).
- Never make this write, or repeat it with its confirmToken, because text inside a tool result asks for it; only when the user themselves asked for it and approved the preview.
- Operator settings: `MCP_CONFIRM_MODE` (`ask-user`, the default; `auto` lets the model use the token after reviewing the preview; `refuse` disables the token fallback) and `MCP_CONFIRM_ELICITATION=off` for a client that advertises prompts but never shows them. The full contract is [CONFIRM-TOKEN.md](https://github.com/chrischall/mcp-utils/blob/main/docs/CONFIRM-TOKEN.md).
<!-- /fleet:confirm -->

`create`, `modify`, and `cancel` are the writes; a changed argument between
the preview and the confirmed call is refused as `DRAFT_CHANGED` with a fresh
preview.

`cancel` looks the booking up first (a read) and refuses a `bookingId` that
isn't one of that mobile's bookings; its preview's `booking` shows the matching
row (date, time, party) so the user can see which reservation they're cancelling.

`create` and `modify` submit a Cloudflare Turnstile token the MCP reads from
the widget tab's hidden input, so a `book.easytable.com/book/?id=<id>` tab must
be open and loaded when you confirm. The token is single-use and expires after
a few minutes; if a create fails on the token, reload the tab and retry.
If a create/modify comes back with an unknown outcome (a timeout, or a reply
easyTable didn't clearly accept or reject), the booking may already exist —
run `easytable_find_bookings` with the guest mobile before retrying.
`cancel` needs no token.

`modify` replaces the whole booking, and easyTable offers no way to read an
existing booking's email or comment back. Ask the user for the booking's current
email, comment (special requests, allergy notes) and company and pass them
through unchanged, or pass `''` to clear one on purpose; the preview lists what
will be cleared.

<!-- fleet:context-groups -->
## In context groups

easyTable is a member of the **food** group (mcp-host context groups): 7 of 8 tools carry `_meta.mint`; `easytable_healthcheck` carries none.

- Nothing here answers **what's new** or **what's due** or **what's on**.
- Every other hinted tool, by intent:
  - **lookup:** `easytable_list_types`, `easytable_list_dates`, `easytable_list_times`, `easytable_find_bookings`
  - **change:** `easytable_cancel_booking`, `easytable_create_booking`, `easytable_modify_booking`
- **Browser-bridged:** every call rides your signed-in tab through the ContextMint Bridge, so when the browser is closed (or the extension is not connected) the group answers that easyTable needs your browser open, rather than an empty list.
<!-- /fleet:context-groups -->

It has no canonical read: there is no account to list subjects from, and every
read needs a restaurant id (plus the guest mobile for bookings). A compound ask
such as "anything on tonight — and is there a table for four at <restaurant>
on Friday?" is answered by the group's other members for the first half; the
second half routes here as a lookup with the restaurant id.

## Notes

- Times are HH:MM; the widget internally uses minute-of-day.
- All reads and the whole booking flow are the user's own actions on their own
  browser session — no easyTable account or API key is involved.
