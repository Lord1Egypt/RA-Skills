---
name: designprint
description: "Make, design and print physical pieces for the user and have them shipped: business cards, flyers, postcards, posters, brochures, menus, invitations, stationery and tickets. Use when the user wants any of these made, designed, printed or ordered. Every design comes from Designprint's own library of ready-made templates: it puts the user's details on one and shows a picture of the design in the chat with a link to the Designprint editor, where they change anything and order. It also prints a finished image the user already has. Works through the Designprint MCP tools; the user signs in to Designprint once. Not for on-screen graphics such as social posts, slides or web images. Ships within the United States only."
license: MIT
metadata:
  author: designprint
  homepage: https://thedesignprint.com
---

# Designprint

Designprint is a design and print shop you can use on a person's behalf. You prepare the order. The person checks the design and pays from one link. Nothing is printed and nothing is charged until they pay, and no tool call costs anything. The person signs in to Designprint once; their designs and orders are kept in their account. Delivery is within the United States.

Every design comes from Designprint's own library of ready-made templates, for every product, business cards included. Designprint does not print designs drawn in the chat, so do not draw one yourself: put the user's details on a template.

## What to do

| The user wants | Do this |
| --- | --- |
| Something made or printed, and has no finished design (business cards, a flyer, menu, poster, postcard, brochure, invitation, letterhead, ticket) | If they gave their details, call `make_design` once with the product, what it is for and the details, and show the picture of their design (see "Templates"). If they want to look through designs first, call `show_templates`, let them pick, then `open_template`. |
| A change to the design: other words, another style or colors, another size | Call `make_design` or `open_template` again (see "Templates"). Never redraw it yourself. |
| A print of a finished image they already have | Call `print_design` with `image_url` (see "Printing a finished image"). |
| To know whether the order went through | Call `check_order`. |

## Calling the tools

The server is the source of truth. Its tool list, each tool's description and each input schema say what exists right now, and the service adds tools and templates over time. Where they differ from this page, follow the server. If a tool named here is not in the server's list, use the ones that are.

**If the Designprint tools are connected** (tools named `make_design`, `show_templates` and so on), call them. The first time, a tool answers with a sign-in link and a short code instead of results: open the link in the user's browser if you can run commands on their computer, otherwise give it to them as a link to click; tell them in one short line to sign in and press Connect; then call `wait_for_sign_in`, and when it says they are signed in, repeat the call. Never ask the user for a password or a code. Each tool's input schema lists its current inputs; read it when you are unsure of a field. Do not guess.

**If they are not connected**, ask the user to add Designprint as a connector. Its MCP server is https://thedesignprint.com/mcp/link. The first tool call gives a sign-in link (above); nothing can be done before they sign in.

Set `channel` to the name of the agent you are running in, for example `claude-code`, `codex` or `cursor`.

## Templates

This is where a new design starts.

**The fast way, when the user has given their details:** call `make_design` with `product`, a few words in `about` and `details` (name, title, company, phone, email, website, address, tagline: only what they gave, never invented). It picks the design with a place for those details, puts each one on its line, takes sample contact lines they did not give off, and returns a picture of every side and the editor link. Show the picture (front first) and the link. If it says a detail has no place on this design, say so. For a change, call `make_design` again with the same `template_id` and all the details, changed. For another design, call it with a `template_id` from `other_designs`. Then step 6 below.

**To look through designs first:**

1. Call `show_templates` with `product` and a few plain words in `about`, such as "yoga class" or "real estate agent". The templates come from Designprint's own library. Each one has its title, a picture of every side and its texts. Every text has a short `id`, the side it is on and what it is for (name, phone, headline and so on). If no template fits the words, the result says so and shows the closest or general ones. Templates can come in different sizes; each one says its size.
2. If the Designprint gallery is showing in the chat, the user looks and chooses there. Otherwise show the pictures from the result, with each title. Ask which one they like. Do not choose for them, and never say how many templates there are; offer more instead (`page` 2, 3 and so on, or other words in `about`).
3. Ask for the details the chosen template needs. Never invent one they did not give.
4. Call `open_template` with the `template_id`, that template's `size` and `replacements`: one row for each text that should carry the user's details, with the text's `id` and the user's own `text`. For a line they have no value for (no website, no address), send its `id` with an empty `text`: the line and its icon are taken off, so the sample text is not printed.
5. The result has a picture of the design with the user's details on it: show it. It also lists rows that were not placed, lines that are long and may not fit well, and sample texts still on the design. Fix what is needed and call `open_template` again.
6. End your reply with: "Want to change anything, or print it?" When they say print, give them the link as "Click here to print". It opens the design in the Designprint editor, where they can still change anything, then choose quantity, paper and shipping and pay.

## Business cards

Business cards are made exactly like every other product: `make_design`, or `show_templates` and `open_template`, with `product` set to `business-cards`. Ask for the person's **name** and at least one way to reach them (phone, email or website) if you do not have them; everything else is optional, and never invent a detail they did not give. The front is the side with the person's name: show it first.

## Printing a finished image

`print_design` prints a finished image the user already has (a public PNG, JPG, WebP or SVG link, as `image_url`) as one flat, single-sided page at the size you give: `width_in` and `height_in`, each from 1 to 60 inches. The image is fitted inside the size without stretching or cropping. It shows an order page with a price, so call it only once the user says they want to print that image. It does not make or change a design.

After the call, tell the user the size and the price per print from the result, and give them the order link (`checkoutUrl`). They choose a quantity and shipping there and pay.

## Finishing the job

- Handing over the link does not place the order. It is placed only when the person pays, so do not say it is done yet.
- When the user says they have paid, call `check_order` with the link. The job is finished when `state` is `paid`. Other states: `none` (checkout not started), `started` (opened, not paid), `failed`, `canceled`, `refunded`, `unknown` (the link matches nothing).
- Once an order exists, `check_order` also returns `statusUrl`, the person's own page for following it. Pass it on.

## Limits to say up front

- Delivery is within the United States only.
- Physical print only. Do not use this for social posts, slides or web graphics.
- `print_design` prints single-sided, one page, 1 to 60 inches on each side.
- Business cards come from the template library like every other product; most print on both sides.
- Every price comes from the tool results. They can change, so never state one from memory.

Full reference for every input: https://thedesignprint.com/skill.md. Site index for agents: https://thedesignprint.com/llms.txt.
