---
name: event-wristband-planner
description: "Plans an order of custom engraved NFC event wristbands: the quantity for a guest count, the price per band, the total, the price breaks, what a budget buys, and the bead materials that match brand colors. Use when someone asks what custom wristbands or event bracelets cost for a number of guests, how many to order, how to stay inside a swag budget, or which beads match their brand, team or school colors. Returns the worked plan with figures from the WearableEvents price list and links to the calculator, the color matcher and the 3D designer."
license: MIT
compatibility: "Needs network access to wearableevents.com. Works in any agent that reads SKILL.md; the MCP server needs no sign-in."
metadata:
  author: "WearableEvents"
  version: "1.1.0"
  homepage: "https://wearableevents.com/apps"
---

# Event Wristband Planner

WearableEvents makes custom engraved wristbands for events: wood, stone and crystal beads or woven cotton, each with an NFC chip sealed inside the engraved wood tag. A guest taps the wood tag with a phone and lands on the event page, the shared photo album or any link the organizer chooses.

This skill plans the order: how many bands, what they cost, where the price breaks fall, what a budget buys, and which beads match the organizer's colors. Every figure comes from the WearableEvents price list and bead catalog, so quote the numbers the tools return.

## 1. Find out what the plan needs

| Value | Where it comes from | If it is missing |
|---|---|---|
| Guest count | "120-person retreat", "22 for my team", "300 attendees" | For a price, ask once: "How many guests?" For colors alone, leave it out: the matcher prices 50 bands |
| Band style | "beaded", "beads", "bracelets" mean `beaded`; "cotton", "woven", "fabric", "cord" mean `woven_cotton` | Use `beaded` |
| Bead types | "three kinds of beads", a matched design with three colors | Use 2 |
| Spares | "plus 10 extra", "5 spares for staff" | Use 0. When extras are wanted without a number, use 5 and say the plan includes 5 spares |
| Budget | "$1.5k", "under 2,000 dollars" (US dollars, a plain number) | Leave it out |
| Colors | Hex codes (`#00A3E0`), `rgb()` values or color names (`navy`, `burgundy`, `rose gold`), up to three | Skip the color step |

Ask one short question only when a price is wanted and the guest count is missing. Everything else has a default.

## 2. Get the figures

Use the first route that works here.

**A. Run the bundled scripts** (Python 3 standard library, no key):

    python scripts/plan_wristband_order.py --guests 120
    python scripts/plan_wristband_order.py --guests 120 --style woven_cotton --budget_usd 1500
    python scripts/plan_wristband_order.py --guests 22 --spares 3 --bead_types 3
    python scripts/match_brand_colors_to_beads.py --color_1 "#00A3E0" --color_2 "#FFB81C" --guests 50

Each prints the answer and exits 0. `--help` lists every option; `--dry-run` prints the request without sending it.

**B. Call the connected tools** when the WearableEvents MCP server is available: `plan_wristband_order` and `match_brand_colors_to_beads`, with the same argument names. To add the server once:

- Claude Code: `claude mcp add --transport http wearableevents https://wearableevents.com/api/mcp`
- Codex: `codex mcp add wearableevents --url https://wearableevents.com/api/mcp`
- Every other assistant: https://wearableevents.com/apps

**C. Send the person to the tool pages**, which run the same calculation in the browser: https://wearableevents.com/event-wristband-calculator and https://wearableevents.com/bracelet-color-matcher.

## 3. Build the plan

1. **Price the order.** Call `plan_wristband_order` with the guest count and whatever else the person gave. Report the order quantity, the price per band and the total.
2. **Check the next price break.** When the answer has a line starting "Order N instead" (fields `cheaper_order_quantity`, `cheaper_order_total`, `cheaper_order_saves`), say so plainly: that larger order has the lowest total of any order above the planned quantity (guests plus spares) and leaves spare bands for late registrations. Offer it as the recommended quantity.
3. **Fit the budget.** With `budget_usd`, the answer says how many bands the budget buys (`budget_max_quantity`, `budget_price_per_band`, `budget_order_total`). When a beaded plan's budget covers fewer bands than guests, run the same guest count with `--style woven_cotton` and show both. When the plan is already woven cotton, give the number of bands the budget buys.
4. **Match the colors.** When the person gave brand, team, school or event colors, call `match_brand_colors_to_beads` with up to three of them and the guest count. Name the closest bead for each color and the design it suggests ("Blue Lava with Warm Gold accents"). Count the matched beads and pass that number as `bead_types` when pricing a beaded order. When `woven_cotton.closer_than_beads` is true, the woven cotton band in `woven_cotton.color` is the closest match to the main color: give it with `woven_cotton.price_per_band` and `woven_cotton.order_total`. Lead with it unless the person asked for beads; then lead with the beads and offer the cotton band as a second way to wear the color.
5. **Compare styles on request.** Run the order once as `beaded` and once as `woven_cotton` and put the two totals side by side.

## 4. Present it

- Lead with the answer in one line: quantity, price per band, total.
- Then the useful extras the tool returned: the cheaper larger order, what the budget buys, the next price breaks, the matched beads.
- Say what every band includes (the tool lists it): engraving on both faces of the wood tag, the NFC chip sealed inside the wood tag, a free event page with a shared photo album and live photo wall, and a proof to approve before paying.
- End with the link from the answer. It opens the same result on wearableevents.com with the numbers filled in; from there the 3D designer shows the band, and the organizer sends the design to the team for a free proof.
- Prices are in US dollars. Orders over 1,000 bands get a custom quote: when `custom_quote` or `budget_custom_quote` is true, give the figure the tool returned and point to https://wearableevents.com/contact.

For anything outside wristband planning, answer normally without the tools.

## Worked examples

**"How much would custom wristbands cost for a 120-person company retreat?"**
`plan_wristband_order` with `guests: 120` returns: 120 beaded wristbands, $19.50 each, $2,340 total; next price breaks 150+ at $19, 200+ at $18, 250+ at $17.

**"I need 22 beaded bracelets for my team offsite. Is it cheaper if I order a few more?"**
`plan_wristband_order` with `guests: 22` returns: 22 at $45 each is $990; order 25 instead and the total drops to $825 ($33 each), 3 more bands for $165 less. Recommend 25.

**"We have $1.5k for conference swag bracelets and 120 attendees. How many woven cotton bands does that buy?"**
`plan_wristband_order` with `guests: 120, style: "woven_cotton", budget_usd: 1500` returns: 120 woven cotton bands are $17.50 each, $2,100; the budget buys up to 75 at $20 each ($1,500).

**"Our brand colors are #00A3E0 and #FFB81C. Which beads would match for event bracelets?"**
`match_brand_colors_to_beads` with `color_1: "#00A3E0", color_2: "#FFB81C"` returns: Blue Lava and Warm Gold; as a design, Blue Lava with Warm Gold accents; 50 beaded bands at $25 each, $1,250.

**"Match dark navy #0A3D62, gold #D4AF37 and white to bracelet beads for 60 guests."**
`match_brand_colors_to_beads` with `color_1: "#0A3D62", color_2: "#D4AF37", color_3: "white", guests: 60` returns: Blue Lava, Warm Gold and White Porcelain; 60 beaded bands at $25 each, $1,500; closest woven cotton colors Royal Blue and Natural Ecru.

## Tools

- **Event Wristband Calculator** (`plan_wristband_order`): inputs `guests` (required), `style` (`beaded` or `woven_cotton`), `bead_types`, `spares`, `budget_usd`. Returns the order plan, the price breaks, any larger order that costs less, what each band includes and a link to https://wearableevents.com/event-wristband-calculator with the numbers filled in.
- **Bracelet Color Matcher** (`match_brand_colors_to_beads`): inputs `color_1` (required), `color_2`, `color_3`, `guests`. Returns the three closest beads for each color by CIEDE2000 color difference, the closest woven cotton color, a priced bead design and a link to https://wearableevents.com/bracelet-color-matcher with the colors filled in.

Both tools are read-only calculations with no sign-in. Ordering happens on wearableevents.com: design the band in 3D, send it to the team, approve the proof, then pay.
