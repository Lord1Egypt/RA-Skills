# LotsBusiness MCP Tools Reference

All tools are on `https://api.lots.business/mcp`. Related tools are one tool with an `action` (for example `client_link` with action `create`); each action takes the fields its part of the description names. The live list, with current descriptions, is at https://api.lots.business/tools.json; the connected server's schema is the authority for parameters. Most tools need `business_id`; website tools need `site_id` from `get_site`.

## Workspaces and team

| Tool | Use it to |
|------|-----------|
| `list_workspaces`, `get_workspace` | Your workspaces, roles, members and businesses (paid or not) |
| `create_workspace`, `update_workspace`, `archive_workspace`, `restore_workspace` | Agency workspaces; the personal one cannot be archived |
| `workspace_members` (actions invite, update, cancel_invitation), `accept_workspace_invitation`, `leave_workspace` | Team: admin (team and billing), manager (edits every business), viewer (reads) |
| `move_business_to_workspace` | Move a business between two workspaces with the same owner |
| `business_team` (actions list, invite, update, cancel_invitation) | Access to one business, for a client |

## Business record

| Tool | Notes |
|------|-------|
| `create_business`, `update_business`, `get_my_business`, `list_my_businesses` | The record; `business_type` is physical, service_area or online. A new business is not live (2 not live per account, `NOT_LIVE_LIMIT`). The free directory listing is on; `list_in_directory: false` switches it off. A town missing from `list_locations` can be typed as `city` (and `state`). Hours, special hours, time zone, social links and the booking link are fields of `update_business`. `update_business` checks everything before saving; a directory switch that fails after the save says `saved: true`, `listing_switched: false`. `list_my_businesses` has `live` and `setup` (website, Google, email, directories; `unknown` means not readable just now); archived rows have `restorable` |
| `get_business_completeness` | What is missing for a good website, Google profile and directory listings |
| `set_business_services` | Services in order, with optional prices (`get_my_business` lists them) |
| `business_media` (actions list, add, reorder, delete) | Photos, gallery, cover, logo and videos from a public https URL |
| `set_business_faqs`, `add_business_update` | FAQs and news on the listing |
| `autofill_business_from_url` | Read the business's own website and return what it states (saves nothing) |
| `claim_business`, `verify_business_claim`, `list_my_business_claims` | Claim a listing that already exists |
| `list_business_reviews` (by slug), `reply_to_business_review`, `list_business_notifications`, `answer_business_question` | Reviews and questions on your listing, and your replies |
| `get_business_analytics` | Listing views and contacts |

## Billing

| Tool | Notes |
|------|-------|
| `go_live` | Put a business live. Without `confirm`: the price (`how` plan, credits (pay as you go, or past a full plan at its rate), or pay; `may_go_live` false and no price for a manager or viewer). `confirm: true` after the owner's yes (owner or admin, else 403). After a checkout: once with `after_payment: true`, `business_id` and `paid_with` (`plan` or `credits`); `to_choose` when the plan has fewer places than businesses waiting. Does not publish the website |
| `get_billing` | Plan, credits and prices; `summary` says how many businesses the plan still covers and what the next paid business costs |
| `create_checkout` | Link for a plan (starter, pro, business; annual or monthly), or a credits top-up (pay as you go); `business_id` when it pays for that business to go live. Only the workspace owner pays |
| `deactivate_business` | Stop paying: the business is not live, its website goes offline; its directory listing stays as set. Ask first |
| `archive_business`, `restore_business` | Archive instead of delete; restore within 30 days (`RESTORE_EXPIRED` after), it comes back not live |

## Websites

The account's free website (one business that is not live) can be built, changed, uploaded to and published like a live one, one page and no own script; connecting a domain, versions and file sites need a live business. A second business that is not live gets `FREE_WEBSITE_USED`.

| Tool | Notes |
|------|-------|
| `website_reports` (actions run, get, list) | Free report on a website the owner already has (6 checks, each with what to fix). Up to 3 minutes; `status` running, done or failed with a `message`. 2 per account every 30 days (`REPORT_LIMIT`, `next_free_at`), a daily limit (`REPORT_BUDGET`, `retry_after`); the same site within 7 days returns its saved report; shown 7 days. Public addresses only |
| `build_site_with_ai`, `get_build_status` | The AI build of the draft (interview answers, or `instruction` for one change). `from_website` or `report_id` moves an existing website (home page and up to 5 main pages, rebuilt with their words). The free website: 1 build and 3 AI edits, nothing to confirm; live businesses: the plan's builds and edits each month. `website.state` is paid, free or free_used; preview links last 1 hour, the draft stays |
| `get_site_guide` | Read before writing a site; `topic` returns a part of the premium website skill |
| `list_site_section_types`, `get_site_content`, `update_site_content`, `preview_site_content`, `publish_site_content` | The site as sections: fixed types and custom sections (own markup, CSS, script, marked fields); draft, private preview, publish |
| `import_static_site` | Move an existing static site exactly into a section draft (files by content or `source_url`) |
| `screenshot_site` | Pictures of the draft, a version or the live site at desktop, tablet and phone widths |
| `create_site_upload`, `complete_site_upload` | Big files: by `source_url` (fetched for you), or a direct PUT |
| `create_site`, `get_site` | The site and its address `<name>.lotssite.com` (`from_kit` starts from an industry kit) |
| `upload_site_image` | An image by https address or small base64, for the draft |
| `site_versions` (actions list, rollback, export), `unpublish_site` | Releases and history (`preview_site_content` checks the page; `publish_site_content` publishes) |
| `update_site_settings` | WhatsApp button, call bar, verification codes, analytics, announcement, contact form |
| `site_domains` (actions connect, status, set_primary, remove) | The owner's own domain |
| `get_site_analytics` | Cookieless page views, top pages and referrers |

## Google Business Profile

Open to every business, live or not.

| Tool | Notes |
|------|-------|
| `start_google_business_oauth`, `get_google_business_connection_status` | Connect the owner's Google account |
| `search_google_business_categories`, `prepare_google_business_profile`, `create_google_business_profile` | Guided creation; the owner approves the payload |
| `google_business_verification` (actions options, start, complete), `get_google_business_profile_status` | Verification Google offers |
| `link_google_business_location` | Link a profile that already exists |
| `disconnect_google_business` | Disconnect the person's own Google account (every business they manage; posting pauses until they connect again). `confirm: true` after they agree; then `start_google_business_oauth` to use another account |
| `prepare_google_business_update`, `apply_google_business_update` | Change the linked profile after the owner agrees to the preview; `from_business: true` proposes the record (website: own address, else the live LotsBusiness site; description cut to 750 characters at a word) |
| `google_business_posts` (actions create, list, delete) | Updates, events and offers |

## Directories, email and messages

Directories and business email need a live business. Website messages open once the website is published, paid or as the free website.

| Tool | Notes |
|------|-------|
| `business_directories` (actions list, pack) | Where to list and exactly what to submit (`phone` as written in the business's country, `phone_international` in +E.164; website = own address, else the live LotsBusiness site) |
| `check_same_details` | Name, phone, website and address next to the Google profile, the live LotsBusiness website and each directory sent; `compared` and a `summary` sentence to pass on. Read only; works whether or not the business is live |
| `business_directories` (action record) | Track progress per directory (action list shows it) |
| `business_email` (actions setup, status, verify) | LotsMail on the business's own domain |
| `list_contact_messages`, `update_contact_message` | Website form messages |
| `linked_apps` (action link_crm) | Also send website messages into a LotsCRM workspace as leads (`unlink: true` stops) |
| `contact_recipients` (actions add, remove) | Who receives them (up to 3, confirmed by link) |

## Agency

| Tool | Notes |
|------|-------|
| `approval_links` (actions create, list, revoke) | Client review of the website draft (frozen when asked) and business details, without an account; `days` is how long the link works (1 to 30) |
| `client_link` (actions get, create, update, revoke) | The client page: one standing link per business (90 days, renewable; `rotate: true` replaces it) where the client approves or asks for changes on the linked LotsSocial brand's waiting posts and on open website checks, and can change an answer until you act. `client_email` gets a daily email when something new waits. Answers: `latest_answers` on action get |
| `business_handover` (action preview) | Before a hand-over: what moves with the business and what stays, app by app (LotsMail domain, LotsSocial brand with its accounts, posts and media, LotsBlog blog, LotsCRM workspace, LotsInvoice business), with the reason. Changes nothing |
| `business_handover` (actions start, list, cancel) | Give a business to the client; its linked apps go with it on acceptance (`moves` on each completed hand-over) |
| `business_handover` (action finish) | After a hand-over: move the linked apps that waited (the client's plan or credits, a social account they already had) |
| `business_handover` (actions get, accept, with the token) | The client's side of a hand-over: what moves to them and what they pay for (`moves`, `billing`) |
| `get_agency_branding`, `set_agency_branding` | The agency's name, logo, colour, reply-to email and website on client pages (shown with LotsTech for Business or a LotsBusiness Pro or Business plan) |
| `linked_apps` (action get) | Every app linked to a business: LotsCRM, LotsMail domain, LotsBlog, Google profile, LotsSocial brand, LotsInvoice business (`include_options: true` lists what you can link and suggests a brand) |
| `linked_apps` (actions link_social, link_invoice) | Link the business's LotsSocial brand or LotsInvoice business (`unlink: true` removes); never link a suggested brand without the person's yes |
| `client_reports` (actions list, settings) | Client reports of a business in an agency workspace: the monthly report (on by default; counted on the 1st with a preview to the agency, sent to the client's `recipients` on the 3rd unless stopped) and `show_amounts` |
| `client_reports` (action create) | A report now: `period` today, yesterday, last_7_days, last_week, this_month, last_month or custom (`start_date`, `end_date`); its link lasts 90 days; `send_to_client: true` emails it at once, only after the person's yes |
| `client_reports` (actions preview, update, send) | See a report as the client will (`report_id` or `upcoming`), add a note, stop a monthly report, renew a link (`extend_link`), or send it now (only after the person's yes) |
| `ai_visibility` (actions get, settings, run) | Found by AI (paid businesses): whether AI names the business for its `service` in its `town`: ChatGPT logged out (8 questions, 6 fixed and 2 rotating weekly), two Google searches from the business's location (AI Overview when shown, map results) and Google AI Mode. Per answer: named or not, place, businesses named instead, own site cited; `rolling` adds up the last 4 weeks. Weekly automatic check (`auto_weekly`; its results come within about an hour, `weekly.waiting` meanwhile) plus up to 4 checks with action run a month (about a minute each; a failed one is not counted). A finished check shows in client reports of that period |

## Categories and towns

`list_business_categories` (US trades such as roofing, hvac and towing; `other` when nothing fits) and `list_locations` (city slugs for `city_slug` and `service_area_slugs`). Searching and browsing the public directory is on https://lots.business, not in this connector.
