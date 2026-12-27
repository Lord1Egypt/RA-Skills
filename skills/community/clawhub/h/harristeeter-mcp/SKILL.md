---
name: harristeeter-fpx
description: Shop Harris Teeter from a shell — search groceries with prices and pickup stock at your store, read and change the cart, list pickup windows, see the checkout draft and past orders — through the user's signed-in harristeeter.com tab with the fpx CLI. Use when asked to find Harris Teeter products or prices, build a grocery cart, check pickup times, or look up Harris Teeter orders without running harristeeter-mcp.
---

# Harris Teeter via fpx

harristeeter.com (Kroger's platform) answers only a real browser — Akamai resets
any server-side connection — so every call goes through the user's signed-in tab
with `fpx` (`@fetchproxy/cli`) and the ContextMint Bridge extension.

## One-time setup

The shared fpx setup — installing the CLI and the ContextMint Bridge
extension, pairing (an 8-digit `XXXX-XXXX` code), exit codes, and what
`fpx health` can and cannot see — is in
[`references/fpx-setup.md`](references/fpx-setup.md), copied from
`@fetchproxy/cli`'s `skill-reference/SETUP.md`. The Harris Teeter-specific part:

```sh
fpx profile add harristeeter --domain harristeeter.com
fpx profile declare harristeeter --allow-in-page
fpx pair -p harristeeter --subdomain www    # approve the 8-digit pair code in ContextMint Bridge
```

Declare before you pair: a later `profile declare` that changes the scope
re-prompts pairing. Keep a signed-in https://www.harristeeter.com tab open. If a
second browser also runs ContextMint Bridge, stderr shows a fresh pair code on
every call while the call still succeeds — do not approve those; it is the other
browser being turned away (`fpx trust list` shows which browser the profile
pinned). When a call fails, `fpx pair -p harristeeter --subdomain www` makes a
real round trip and says which part is missing; `fpx health` never connects to
the bridge, so it cannot diagnose a failure.

## Use `scripts/ht`

```sh
scripts/ht search "2% milk" 5     # upc, description, brand, size, price, salePrice, pickupStock
scripts/ht cart                   # cart lines with names and prices
scripts/ht add 0000000094011 2    # add 2 to whatever is in the cart
scripts/ht set 0000000094011 1    # absolute quantity; 0 removes
scripts/ht remove 0000000094011
scripts/ht timeslots              # pickup windows + fees for the current cart
scripts/ht checkout               # checkout draft(s): window, total, link
scripts/ht orders 180             # purchase history, last N days
scripts/ht store                  # pickup store + store context
scripts/ht coupons clipped        # e-VIC coupons (unclipped | clipped | all) [search]
scripts/ht clip <couponId>        # load to card;  scripts/ht unclip <couponId>
scripts/ht specials               # My Specials;  scripts/ht weeklyad <dept 1-18> [text]
scripts/ht points                 # fuel points
scripts/ht receipt <receiptKey>   # one purchase in full (the site sometimes refuses it)
scripts/ht upcoming               # orders not yet picked up
scripts/ht recipes chili          # then: scripts/ht recipe <id>
scripts/ht lists                  # shopping lists;  scripts/ht list <listId>
scripts/ht oa-departments         # Order Ahead; then oa-menu <departmentId>, oa-times <date> <departmentId>
scripts/ht rx                     # prescriptions — needs the pharmacy sign-in (below)
```

**Pharmacy** commands need a separate sign-in: open https://www.harristeeter.com/rx/dashboard,
sign in again (a one-time code only on a browser it doesn't know yet); pharmacy access lasts one hour from sign-in and can't be extended, and if a pharmacy tab is open when it ends the whole site signs out. Keep a
regular harristeeter.com tab open too — the bridge can't send POSTs from a pharmacy page.

Rules:
- **Resolve before you write.** Get UPCs from `search`; never guess one. UPCs are
  13 digits with leading zeros (`ht` pads shorter ones).
- **Re-read after a write.** `add`/`set`/`remove` print the cart re-read; check the
  line actually moved — an unavailable item can be silently dropped.
- **No checkout or ordering from the shell.** Creating the checkout reserves a
  pickup window and is confirmation-gated in harristeeter-mcp (`ht_start_checkout`);
  placing the order is always the user pressing "Place Order" on
  https://www.harristeeter.com/checkout — the payment step carries fraud and
  bot-detection signals only the real page produces.

Exit codes (`scripts/ht`; the full fpx table is in `references/fpx-setup.md`):
`0` ok · `1` usage / not signed in / no store chosen · `2` bridge down ·
`3` bot wall · `4` upstream HTTP error (the API's code and reason go to stderr).

Raw request shapes (headers, bodies, the store-context `x-laf-object`) are in
`references/requests.md`.

<!-- fleet:context-groups -->
## In context groups

Harris Teeter is a member of the **food** and **health** groups (mcp-host context groups): 38 of 39 tools carry `_meta.mint`; `ht_healthcheck` carries none.

- Nothing here answers **what's new** or **what's due** or **what's on**.
- Every other hinted tool, by intent:
  - **lookup:** `ht_search_products`, `ht_get_products`, `ht_find_stores`, `ht_get_store`, `ht_get_cart`, `ht_list_timeslots`, `ht_get_checkout`, `ht_list_orders`, `ht_list_upcoming_orders`, `ht_get_receipt`, `ht_list_coupons`, `ht_list_specials`, `ht_get_weekly_ad`, `ht_get_fuel_points`, `ht_search_recipes`, `ht_get_recipe`, `ht_list_shopping_lists`, `ht_get_shopping_list`, `ht_oa_list_departments`, `ht_oa_list_menu`, `ht_oa_get_item`, `ht_oa_list_pickup_times`, `ht_rx_session`, `ht_rx_list_prescriptions`
  - **change:** `ht_set_store`, `ht_add_to_cart`, `ht_update_cart_item`, `ht_remove_from_cart`, `ht_start_checkout`, `ht_clip_coupon`, `ht_unclip_coupon`, `ht_create_shopping_list`, `ht_rename_shopping_list`, `ht_delete_shopping_list`, `ht_add_to_shopping_list`, `ht_remove_from_shopping_list`
  - **send:** `ht_oa_place_order`, `ht_rx_request_refill`
- **Browser-bridged:** every call rides your signed-in tab through the ContextMint Bridge, so when the browser is closed (or the extension is not connected) the group answers that Harris Teeter needs your browser open, rather than an empty list.
<!-- /fleet:context-groups -->

No read is canonical yet (upcoming orders and refill status have not been seen
with real data), so "anything due…?" asks do not reach harristeeter-mcp; ask for
Harris Teeter by name.
