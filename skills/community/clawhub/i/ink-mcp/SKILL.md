---
name: ink
description: This skill should be used when the user asks about Ink Cards (Sincerely / PlanetArt greeting-card app) on their own account. Triggers on phrases like "Ink Cards", "my Ink categories", "what cards can I send", "browse Ink Cards", "make an Ink card", "preview my card message", "show my Ink cart", "how much would this card cost", "is this address right", "Ink card catalog", "Ink event types". Read/prepare only — this connector can fill the Ink cart but never checks out, pays, or ships.
---

# ink-mcp

Unofficial MCP server for Ink Cards (Sincerely / PlanetArt). Browses and prepares cards on the user's **own** account against `api-us.freeprintscards.com`, reproducing the app's request-signing scheme.

- **npm:** [npmjs.com/package/ink-mcp](https://www.npmjs.com/package/ink-mcp)
- **Source:** [github.com/chrischall/ink-mcp](https://github.com/chrischall/ink-mcp)

## Scope & safety (read first)

- **Own account and device only.**
- **Read / prepare only. Never checkout.** No payment, shipping, or fraud endpoints exist in this server — do not attempt to drive a purchase through it.
- **Never ask for the password in chat.** It belongs in `INK_PASSWORD`, or in the hosted connector's sign-in form. `ink_begin` and `ink_login` exist for that form; do not call them with a password someone typed into the conversation.
- **Never repeat a refused sign-in.** Repeated attempts risk locking the account.
- Pinned to Ink Cards **build 8214**. An app update may change the signing keys; requests then fail until both are replaced.

<!-- fleet:setup -->
## Setup

### Hosted (claude.ai connector)

Add `https://mcp.nullnet.app/c/<account>/ink/mcp` as a custom connector in claude.ai (Settings → Connectors), with your mcp-host account name for `<account>`. Nothing runs on your machine.

### Local (Claude Code, Claude Desktop, any MCP client)

Claude Desktop: install the `.mcpb` from the [releases](https://github.com/chrischall/ink-mcp/releases).

Anywhere else, add it to `.mcp.json` in your project (or `~/.claude.json`):

```json
{
  "mcpServers": {
    "ink": {
      "command": "npx",
      "args": ["-y", "ink-mcp"],
      "env": {
        "INK_SIGN_KEY": "…",
        "INK_SIGNV2_KEY": "…"
      }
    }
  }
}
```

| Variable | Required | What |
| --- | --- | --- |
| `INK_EMAIL` | no | Email to onboard with. Used with the password to mint a uid + device_id, which is kept for later runs. Set both, or instead set a minted uid + device_id directly. |
| `INK_PASSWORD` | no | Password to onboard with. Used only to mint a device session; this server never writes it to disk. Set together with the email. |
| `INK_UID` | no | A previously-minted account/device uid. Set together with device_id to skip the email/password mint. A live credential. |
| `INK_SESSION_KEY` | no | Optional captured legacy session_key (shape <ver>:<id>:<ts>:<40-hex>). Not required — the signer authenticates with the uid alone — and sent only with a stored uid. |
| `INK_DEVICE_ID` | no | A previously-minted device_id (a UUID), paired with the uid. Set together with uid to skip the email/password mint. |
| `INK_PRINCIPAL` | no | Hosted capture: the minted {uid, device_id} principal JSON (set by the host after onboarding; local installs use ink_uid + ink_device_id instead). |
| `INK_SIGN_KEY` | yes | The `sign` request-signing key for Ink Cards build 8214. Required; not included with this server. |
| `INK_SIGNV2_KEY` | yes | The `signv2` request-signing key for Ink Cards build 8214. Required; not included with this server. |
| `INK_UX_KEY` | no | Optional ux_key UUID from the app, included in request params when set. |
| `INK_AMP_DEVICE_ID` | no | Optional Amplitude device id from the app, included when set. |
| `INK_OSVERSION` | no | Override the reported device osversion string (default: the captured iPad profile). |
| `INK_DEVICE_TYPE` | no | Override the reported device model string (default: the captured iPad profile). |
| `INK_SPECIAL_CODES` | no | Optional promo/special_codes value, included in request params when set. |
| `INK_SESSION_CACHE` | no | Set to false to stop keeping the minted uid + device_id on disk between runs (default true). Off, every restart registers another device. |
| `INK_SESSION_FILE` | no | Where the minted uid + device_id is kept (default ~/.ink-mcp/session.json, or $MCP_DATA_DIR/.ink-mcp/session.json when the host sets MCP_DATA_DIR). |
| `INK_REQUEST_TIMEOUT_MS` | no | Per-request timeout in milliseconds (default 30000). Junk values fall back to the default. |
| `INK_DEBUG_LOG` | no | Log every request/response to stderr (credentials redacted). Diagnostic only. |
| `INK_UPLOAD_DIR` | no | The only folder card photos are read from on a local install (default ~/Downloads/ink-mcp). |
<!-- /fleet:setup -->

Sign in one of two ways: `INK_EMAIL` + `INK_PASSWORD`, or an already-minted `INK_UID` + `INK_DEVICE_ID`. With the first, the server mints a `uid` + `device_id` on first use and keeps those for later runs; it never writes the password to disk.

Every request is signed with two keys, `INK_SIGN_KEY` and `INK_SIGNV2_KEY`. Both are required, and the server does not include them.

## Tools

Start with `ink_healthcheck` to confirm the credential and signer are working; when it fails, follow its `hint`. Then:

- `ink_list_categories` — the top-level catalog browse: each category with its filters and product count, plus the gift categories.
- `ink_list_event_types` / `ink_list_group_types` — the occasions and groups a saved contact can have, for the contact tools.
- `ink_get_app_settings`, `ink_list_apps`, `ink_list_countries` — app config and reference data.
- `ink_search_cards` / `ink_get_card` — find card designs in a category (id, title, price, photo count), or get suggestions for a text query; then one card by id. Use these instead of `ink_list_categories` with `view: "full"`.
- `ink_get_account` — profile, credit/rewards balances, address summary (never credentials).
- `ink_list_address_book` / `ink_get_contact` — saved contacts with their group and occasions.
- `ink_list_occasions` — upcoming occasions across the address book, each with a corrected next date, sorted.
- `ink_list_orders` / `ink_get_order` — order status, recipient, estimated dates and the `can_cancel` window flag.

- `ink_list_message_ideas` — Ink's suggested messages to write in a card; pass a category such as "Birthday" to get them.

Those are all read-only. Canceled orders appear in `ink_list_orders` only with `include_canceled: true`.

## Making a card

1. `ink_search_cards` — pick a design; keep its category id and card id.
2. `ink_preview_message` — show the user the picture it returns and settle the wording. `fits: false` means Ink would cut off the end. `photo_slots` lists the slots in the order `photos` must follow, which often differs from the layout. If there are `colors`, ask which one and pass `color` (on some cards the choices are wordings, such as "Merry Christmas"). If there are `front_text_fields`, such as a name or a date, ask the user what to put there and pass `front_text`: one line per field, in that order, `""` for empty. Text that is too long is refused, and the picture shows the front too. Read-only.
3. `ink_prepare_card` — the same `color`, `message` and `front_text`, one photo per front slot, plus an optional `inside_photo` on a folded card. `signature` is optional: the `signature_id` of a saved one (`ink_list_signatures`), or a PNG picture of the user's own signature, cropped close and best on a see-through background. A white background can show as a pale box on a tinted card, so check the picture. It replaces whatever is in the cart, and the confirmation names what that is. Show the user the pictures it returns, which Ink draws from the same data as the cart.
4. `ink_get_cart` — show the cart later. It returns the details and Ink's picture of every side; pass `pictures: false` for the details only. `ink_remove_from_cart` takes a card out.
5. `ink_quote_card` — pass the contact ids the card is for. Show the user each recipient's name, address and arrival, and the total. Ink checks the recipients here, but the cart does not keep them. If `address_note` names someone, offer `ink_verify_address`.

Photos: on a local install pass `path`, a file in `INK_UPLOAD_DIR`. On the hosted connector call `ink_upload_slots`, have the photo PUT to the URL, and pass its `blobKey`. Upload only a photo the user chose.

Tell the user before they start: **the card stops in the cart.** Nothing here can order it, and the Ink app does not show this cart; only `ink_get_cart` does. If they want to send the card, they make it in the app with the wording you settled. If the result has a `front_text_note`, say that the empty fields print blank.

Signatures: if the user wants to sign more than one card, offer to save theirs with `ink_save_signature`, then reuse its `signature_id`. Use only the user's own signature, or one they have the right to use. `ink_delete_signature` removes a saved one.

## Checking an address

`ink_verify_address` takes a typed address or a `contact_id` and changes nothing. `verified` means US mail can be delivered there; `corrected` lists what Ink changed, such as a wrong ZIP. `not_deliverable` comes with a reason, often a missing apartment number. `not_confirmed` is normal for an address outside the United States: Ink accepts it without checking, so ask the user. To save a correction, use `ink_upsert_contact`.

## Changing the address book

Six writes change the address book. Each one previews first and writes only after the user confirms. None of them can place or pay for an order.

- `ink_upsert_contact` — create a contact (needs name, street, city and postal code), or update one and keep every field you leave out. Ink verifies the address and may correct it or suggest another, so check the result. If Ink refuses an address its postal check cannot find, such as a newly built home, and the user confirms it is right, call again with `force: true` to save it as given.
- `ink_delete_contact` — delete a contact with its occasions and groups. It cannot be undone.
- `ink_upsert_occasion` / `ink_delete_occasion` — add a birthday, anniversary or holiday, move one to another date with its `occasion_id`, or remove it. A holiday such as Christmas takes its date from Ink. A contact can have one birthday but several anniversaries.
- `ink_add_contact_to_group` / `ink_remove_contact_from_group` — Friends, Family, Co-workers, Clients or Special. A contact can be in several.

The catalog, account, contact, occasion and order reads take `view`: the default `compact` leaves out image links and extra detail, and `full` keeps them. `ink_preview_message`, `ink_get_cart`, `ink_quote_card`, `ink_verify_address` and `ink_list_signatures` have no `view`. Every id can be a number or text. For `ink_list_categories`, `compact` is a short summary and `full` is about 750,000 characters, so avoid `full` there. `ink_get_app_settings` and `ink_get_account` leave out keys, secrets, tokens and user IDs in both views, and the order reads leave out the card type and last four digits.

<!-- fleet:context-groups -->
## In context groups

Ink Cards is a member of the **family** group (mcp-host context groups): 33 of 34 tools carry `_meta.mint`; `ink_healthcheck` carries none.

- Nothing here answers **what's new** or **what's due** or **what's on**.
- Every other hinted tool, by intent:
  - **other:** `ink_begin`, `ink_login`
  - **lookup:** `ink_list_categories`, `ink_list_apps`, `ink_get_app_settings`, `ink_list_countries`, `ink_list_event_types`, `ink_list_group_types`, `ink_list_message_ideas`, `ink_get_account`, `ink_list_address_book`, `ink_get_contact`, `ink_list_occasions`, `ink_list_orders`, `ink_get_order`, `ink_search_cards`, `ink_get_card`, `ink_preview_message`, `ink_get_cart`, `ink_list_signatures`, `ink_quote_card`, `ink_verify_address`
  - **change:** `ink_upsert_contact`, `ink_delete_contact`, `ink_upsert_occasion`, `ink_delete_occasion`, `ink_add_contact_to_group`, `ink_remove_contact_from_group`, `ink_prepare_card`, `ink_upload_slots`, `ink_remove_from_cart`, `ink_save_signature`, `ink_delete_signature`
<!-- /fleet:context-groups -->
