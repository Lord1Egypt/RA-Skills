---
name: lots-directory
description: "List and launch a product on LotsDirectory: a public product page with images and a badge, weekly launches, directory submissions and answers to visitors' questions. Use when the user wants their product listed, launched or submitted to directories."
homepage: https://lots.directory
compatibility: Any MCP client that connects to remote Streamable HTTP servers, including OpenClaw
metadata:
  author: lotstech
  mcp_endpoint: https://api.lots.directory/mcp
  openclaw:
    homepage: https://lots.directory
    author: LotsTech
    links:
      homepage: https://lots.directory
      documentation: https://api.lots.directory/docs.md
      repository: https://github.com/lotstech/plugins
    envVars:
      - name: LOTS_DIRECTORY_KEY
        required: false
        description: "Optional. An API key from https://www.lotstech.com/api, for MCP clients that cannot sign in with OAuth. Sent only to https://api.lots.directory/mcp as a Bearer token."
---

# LotsDirectory skill

Use this with the LotsDirectory MCP server at https://api.lots.directory/mcp.
Authorize with a bearer API key from https://www.lotstech.com/api or with OAuth on that host.

## Connect in OpenClaw

LotsDirectory is a hosted MCP server; this skill installs no code. If the LotsDirectory tools are not available, the person adds the server and signs in once:

```bash
openclaw mcp set lotsdirectory '{"url":"https://api.lots.directory/mcp","transport":"streamable-http","auth":"oauth"}'
openclaw mcp login lotsdirectory
```

Sign-in happens on LotsDirectory's own page, where the person chooses what you may do. Without a browser, the person can keep an API key from https://www.lotstech.com/api in the `LOTS_DIRECTORY_KEY` environment variable and use `"headers":{"Authorization":"Bearer ${LOTS_DIRECTORY_KEY}"}` instead of `"auth":"oauth"`. The key is sent only to `https://api.lots.directory/mcp`. Never ask for a key or password in chat.

## Offer

- LotsDirectory is free. There is nothing to buy and no checkout: every product the owner lists gets every feature. `get_directory_offer` returns what every listing includes.
- A listing is a public product page with up to eight product images, scheduling and replies to visitors' questions. It goes live at once. Every owner also gets the verified directory catalog with submit links, the reusable product packet, submission tracking, product updates and detailed analytics. When the LotsDirectory badge is on the product's website, the listing becomes Verified.
- Listing states (`trust_state`): `unclaimed` (we listed it from the product's website), `submitted` (Submitted by owner: the owner submitted it and ownership is not verified; nofollow), `claimed` (the owner proved an email at the product's domain, with a code sent there or by signing in with an address at the domain; nofollow; an owner proves it from the dashboard Badge tab), `verified` (the badge is on the product's website; the link is followed while the badge is live). A few earlier listings show `pro`, which means the same as `verified`. Verified listings are checked weekly; a missing badge gets an email and 7 days to fix it, then the listing is no longer Verified (Claimed or Submitted by owner).
- Domain Rating: Verified listings get a reading every day. Owners get short emails about their own listing (a new all-time high Domain Rating, a Product of the Week win, a missing badge); each has a one-click unsubscribe link, and the settings are in the dashboard profile.
- Weekly launches: a launch week runs Monday 00:00 UTC to Sunday 23:59 UTC. Verified listings launch on the board and are ranked by the votes cast that week; at the Monday reset the top 3 with at least one vote become #1, #2 and #3 Product of the Week. A Verified listing picks its week (this week or one of the next 12) or joins the next open week automatically once it is published. Unclaimed, Submitted by owner and Claimed listings are not on the board.
- LotsDirectory stores the work; you (the owner's agent) or the owner fill each directory's form. Many directories need the owner for sign-in, uploads, payment or verification: prepare everything, then hand those steps to the owner. Each directory decides what it accepts, and its fees are separate.

## List a product

1. Call `get_directory_offer`, then `list_my_listings` to see whether the product already exists.
2. Read the owner's website, then create the listing with `submit_listing`. Pass `publication: draft` to keep it private while you prepare it, or `schedule` with `scheduled_publish_at`. Write the tagline and description from what the site says; don't invent features, prices or users. Change it later with `update_listing`.
3. Images: `upload_listing_image` for a URL or base64, or `create_listing_image_upload` then `complete_listing_image_upload` for a local file. 2 MB each; up to eight per product (cover, gallery and screenshots). The logo is not counted: upload it with `purpose: "logo"`, at most 500 KB.
4. The badge: `get_my_listing` returns `badge.snippet`, an image inside a link to the product's LotsDirectory page. Give it to the owner (or add it yourself if you maintain their site) for the homepage, for example the footer, in the HTML the server sends. Then call `verify_badge`. A new listing publishes right away as Submitted by owner; it becomes Verified when `verify_badge` finds the badge. If the check fails, tell the owner what its `detail` says (for example a page built only with JavaScript).
5. Publish, schedule, unlist or return it to draft with `manage_listing_publication`, and tell the owner whether it's live, scheduled or awaiting review. If it is not Verified yet, give them the badge step from `publication.badge`.
6. Answer visitors: `list_owner_questions`, then `answer_question` with the owner's approval of the wording.

## Launch week

1. `list_launches` reads the board: `period` `this_week` (default), `last_week` or `this_month`; each entry has `rank`, `week_votes` and `winner_rank`; `resets_at` is the next reset.
2. `get_my_listing` returns `launch`: the product's week (`status` upcoming, live or ended), its place and votes, `pickable_weeks` for a Verified listing, and `wins` with the Product of the Week badge `snippet` for the owner's site.
3. Verified listings: `set_launch_week` with `listing_id` and `week_start` (any date in the week). Agree the week with the owner first. A week is locked once it starts; an empty `week_start` clears a week that has not started. Listings that are not Verified get `NOT_ELIGIBLE`: add the badge first.
4. Tell the owner when their week starts and that votes count only during that week. Don't offer anything in exchange for votes.

## Launch across directories

Every call needs `listing_id` for a product the owner controls.

1. Read `get_submission_packet`. Use `format` `text` or `markdown` when the owner wants something to paste. Missing fields stay missing; ask the owner instead of guessing.
2. Save corrections with `update_submission_packet`. Send `null` to clear one override. Pass `expected_revision`; on a conflict, reload and try once.
3. Pick directories with `list_submission_directories` (filters: category, pricing, link type, minimum DR, progress, `relevant=true`, `tier`, `agent_submittable=true`). Every directory in the list was checked for new listings in the last 90 days and open submissions; `relevance_tier` says what kind it is (launch platform, review site, community, AI directory for AI products, or niche). Agree the list with the owner first, including any directory fees.
4. Before opening a browser, read each directory's `agent_submission`: `mcp` or `rest` means you can submit through its API, `draft-link` means you prepare a draft and the owner finishes it from the link, `github-pr` means a pull request from the owner's GitHub account, `email` means you draft the email and the owner sends it, `form` means the browser; `human_must` lists what the owner does. If it is unknown, check the site's `/llms.txt`, `/openapi.json` and `/.well-known/agents.json`. Use the browser only as a last resort: open `submit_url`, fill the form from the packet, and stop for the owner at logins, payments and CAPTCHAs. Never complete a payment or create an account without the owner. Then `record_directory_submission`: `submitted` needs a receipt or note, `live` needs the public URL of the listing, `needs_action` needs the owner's next step.
5. Report with `list_directory_submissions` (it includes counts by state; `format=text` gives a copyable summary).
6. Analytics: `get_listing_analytics`. `get_my_listing.traffic` has the last 30 days of views, clicks to the website and AI crawler reads. Domain Rating: `get_listing_dr_history` returns the current value, when it was checked and the readings for the last 90 days. LotsDirectory checks it automatically every day for Verified listings; there is nothing to record. Email settings: `get_my_profile.email_preferences`; change them with `update_profile` only when the owner asks. Unknown is not zero. Credit it as "Domain Rating by Ahrefs" when you show it.
7. Post news with `add_listing_update` when the owner ships something, so the listing stays current.

## Team

An owner can invite people to work on their listings with their own login. `list_my_listings` includes listings shared with you, with `your_role` (`editor` or `viewer`) and `owner_email`. An editor can edit the listing and its images, the packet and directory submissions (steps 1 to 5 above); a viewer only reads. Publishing, the launch week, updates, answers, transfer and deletion stay with the owner. Owners manage the team with `list_team`, `invite_team_member` (it emails the person: confirm the address, role and listings with the owner first), `update_team_member` and `cancel_team_invitation`. `list_team_activity` and the `by` field of `list_directory_submissions` say who did what.

## Don't

- Don't mark a directory live until there's a public URL.
- Don't change another owner's product unless they made you an editor on their team.
- Don't promise homepage or category placement, and don't quote a price for LotsDirectory: it is free.

## Manual alternative

The owner can do the same work at https://lots.directory/dashboard and https://lots.directory/submit-to-directories.
