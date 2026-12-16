---
name: statikcms
description: Edit and build StatikCMS websites through the StatikCMS MCP server (https://mcp.statikcms.com/mcp) - read the build contract, edit drafts, upload a site or new design, make previews, and request a publish that a person confirms.
---

# StatikCMS

StatikCMS is the CMS for AI-built websites: a person builds a plain HTML, CSS and JavaScript website (often with an AI tool), uploads it to StatikCMS, and then edits its text, images, lists and pages as named fields without editing code. StatikCMS hosts and publishes the site.

The StatikCMS MCP server is at `https://mcp.statikcms.com/mcp`. The person signs in with their StatikCMS account (GitHub or Google; a new account is created at first sign-in), chooses one team, and chooses what you may do: read (always), edit drafts, request a publish, and create projects (team Owners and Admins only). You never do more than their own role in that team allows.

## Use it when the person wants to
- see or change the content of a StatikCMS website (text, images, links, lists, pages);
- build a new website that they will edit in StatikCMS, or upload a website or a new design;
- prepare a preview, or ask for a publish.

## Order of work
1. **Read the build contract first** with `get_build_contract`. It states the rules a website must follow to be editable and this team's plan limits (pages, upload size). Follow it exactly; do not guess limits.
2. **Look before you change:** `list_projects`, `get_project`, `get_page` and `get_content` show the projects, pages and their editable fields.
3. **Edit drafts only:** `update_field` changes one field (`get_shared` shows shared content such as a header or footer). `upload_website` uploads a built website as a ZIP (at most 20 MB through MCP); StatikCMS checks it, which uses one site import from the team's allowance, and finds its content in a minute or two: follow it with `get_upload_status`.
4. **Redesign without losing content:** start from `get_redesign_package` (the current design with StatikCMS's content IDs and the rules for keeping them; Owners and Admins), keep those IDs, and upload the new design with `upload_website` and `replaces`. A redesign becomes a design update for the person to review: `get_design_update` shows it, `choose_in_design_update` makes one decision, and `accept_design_update` (into the drafts) or `reject_design_update` ends it.
5. **Show the result:** `preview` makes a private preview link of the draft. Share it with the person.
6. **Publishing is the person's decision:** `request_publish` only asks. Nothing goes live until a person confirms it in StatikCMS (`get_publish_request` shows the request). Never say a change is live because you requested a publish.
7. **New website:** `create_project` (if allowed) makes an empty project; then build the site to the build contract and upload it with `upload_website`.

## Building a website for StatikCMS
- Plain static files: HTML, CSS and JavaScript, with `index.html` at the root; every page its own `.html` file. No React, Next.js, Vue, Svelte, Angular or other framework that renders the page in the browser; no server code.
- All content in the HTML itself (not in CSS or written by scripts).
- Repeating items (cards, menu items, FAQs) share the same markup, side by side in one container.
- Mark editable elements with `data-statik-id` and `data-statik-type`, and declare sections, lists and shared parts in `statikcms.json`, as the build contract describes. See `examples/plain-html-site/` in this repository.

## If something is refused
Read the reason and tell the person. Plan limits (projects, pages, publishes, upload size) are refused with a readable reason: do not retry them. A `429` means too many requests: wait for `Retry-After`.

More: https://statikcms.com/build-with-ai
