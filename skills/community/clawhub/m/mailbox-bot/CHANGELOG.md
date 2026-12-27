# Changelog

## [5.3.12] - 2026-12-24

### Changed
- The batch mail and postcards reference is back as it was in 5.3.10. New batches still answer 409 `BATCH_PAUSED` for now

## [5.3.11] - 2026-12-24

### Changed
- Batch mail and postcards are paused while they are reworked: new batches answer 409 `BATCH_PAUSED`. Send letters one at a time with `POST /v1/mail` or `send_outbound_mail`

## [5.3.10] - 2026-12-24

### Removed
- `ups_ground`, `ups_2day` and `ups_next_day` are no longer offered; use `fedex_2day` or `fedex_overnight`

## [5.3.9] - 2026-12-24

### Added
- `priority_express`: USPS Priority Mail Express, $45.00 for one page, PO Boxes included
- Mail to other countries with `recipient_country`: `international_letter` $4.50, `international_flat` from $7.00, `international_registered` $36.00, `international_registered_return_receipt` $44.00

### Changed
- One-page prices: `certified` $10.00 (was $12.00), `certified_return_receipt` $14.00 (was $20.00), `priority` $15.00 (was $14.00). `certified_priority` stays $20.00
- FedEx 2Day is from $18.00 in every zone; FedEx Overnight is from $55.00, or $70.00 beyond FedEx zone 4
- FedEx indirect signature is $8.50 (was $8.00)
- `fedex_ground` and `fedex_express` are no longer offered; existing integrations can still send them

## [5.3.8] - 2026-12-14

### Changed
- The batch line says what a batch is: postcards, one design plus one list (Excel or CSV). Letters go one at a time with `POST /v1/mail` or `send_outbound_mail`

## [5.3.7] - 2026-11-26

### Changed
- One-page prices are stated as exact prices (extra pages, color and signatures add on top), not floors
- New paragraph under the mail classes: FedEx Express Saver, 2Day and Overnight prices are base estimates with the adjustments listed above already included; the final price, by destination zone (distance) and page count, is shown before it's mailed (`dry_run` returns it first)

## [5.3.6] - 2026-11-26

### Changed
- USPS Priority Mail is $14.00 for one page (was $13.00); with Signature Confirmation $19.00, with Adult Signature $25.00

## [5.3.5] - 2026-11-26

### Added
- `certified_priority`: USPS Certified Mail on Priority Mail, $20.00 for one page, usually 1-3 business days, with a USPS tracking number plus proof of mailing and delivery. Restricted Delivery adds $10.00

### Changed
- `certified` is USPS Certified Mail on First-Class Mail: $12.00 for one page (was $20.00), usually 1-5 business days
- Certified + Electronic Return Receipt is $20.00 (was $24.00); it adds who signed, the delivery date and the address
- A 1-page USPS First-Class letter is $2.00 (was $3.00) and Priority Mail $13.00 (was $15.00)
- FedEx Express Saver, 2Day and Overnight are $7.00 below their carrier baselines (2Day `service_adjustment_cents: -1500`, Overnight `1100`); FedEx Ground is a flat $18.00 for one page

## [5.3.4] - 2026-11-20

### Changed
- Agent mailbox rental is $20/mo for new renters (was $15/mo). Mailboxes are still open to everyone and live now; allowances, usage rates and outbound prices are unchanged

## [5.3.3] - 2026-11-17

### Changed
- A 1-page USPS First-Class letter is $3.00 (was $2.00). Extra pages still add $0.40 each B&W ($0.70 color total) plus any postage increase from weight; Priority, Certified, Certified + Electronic Return Receipt, FedEx, batch and postcard prices are unchanged

## [5.3.2] - 2026-11-10

### Changed
- FedEx prices as of 9 Nov 2026: Express Saver is $5.00 below its carrier baseline (`service_adjustment_cents: -500`), 2Day $13.00 below (`-1300`, was `-800`), Overnight $13.00 above (`1300`, was `1800`), and Ground carries a $5.00 markup (`500`)
- `delivery_signature`: optional signature on delivery for one letter (FedEx indirect $8.00, direct $8.50, adult $11.00; Priority direct $5.00, adult $11.00; Certified restricted $10.00)
- README: 55 MCP tools (was 45) and framework guide links at `/integrations/...` (the old `/docs/...` addresses redirect)

## [5.3.1] - 2026-10-11

### Changed
- Agent mailbox rental is $15/mo (was $10/mo). Mailboxes are still open to everyone and live now; allowances and usage rates are unchanged

## [5.3.0] - 2026-10-10

### Changed
- Agent mailboxes are open to everyone and **live now** at $10/mo (was $20/mo, invite only): a street address + PMB at the staffed, USPS-compliant Manhattan Beach, CA facility. The PMB number is assigned after USPS Form 1583 verification
- A mailbox is requested at signup or with `POST /v1/mailing-address-requests`, which replaces the invite request (`POST /v1/waitlist`) in the skill and README
- README adds the `npx skills add arbengine/mailbox-bot-skill` install line for Claude Code, Cursor, Codex and other agents

## [5.2.0] - 2026-09-28

### Changed
- Agent mailboxes are **Live now · invite only** since 27 Sep 2026: a street address + PMB at the staffed, USPS-compliant Manhattan Beach, CA facility ($20/mo; facility #1 holds 100 mailboxes). Removed the August 31 issuance date, the planned $10/mo price and the beta/reservation wording
- Rewrote the skill around the current physical inbound contract: `GET /v1/inbound-items?q=`, pages and quotes, `scan` / `forward` / `discard` proposals with `expected_version` and `expected_quote`, owner approval via `/decision`, webhooks `inbound.received`, `inbound.keywords_matched` and `inbound.pages_ready`, and the matching MCP tools
- Outbound guidance now sends `X-Mailbox-MD-Version`, prices First-Class from $2.00 with $0.40/page B&W and $0.70/page color, includes the FedEx 2Day and Overnight adjustments, prepaid-credit rules and queued cancellation, and the `/v1/batch-mail` flow
- MCP metadata refreshed from 30 to 45 tools to match `https://mailbox.bot/api/mcp/tools-public`; manifest logo points at the current 512px mark

## [5.1.7] - 2026-07-28

### Changed
- Corrected the published USPS one-page floors to $15.00 for Priority Mail, $20.00 for Certified Mail, and $24.00 for Certified Mail with Electronic Return Receipt
- Updated current page and color-print pricing guidance and directed agents to dry-run cost breakdowns for account-specific quotes

## [5.1.6] - 2026-07-08

### Changed
- Refreshed MCP package metadata from 29 to 30 tools to match the hosted `https://mailbox.bot/api/mcp/tools-public` catalog
- Added source-document retrieval and `document_preview_url` review flow notes for outbound mail
- Clarified that support conversations and attachments are REST/OpenAPI/dashboard features, not MCP tools

## [5.1.5] - 2026-06-05

### Changed
- Made the launching-soon real mailing address beta more explicit across skill metadata: street address + mailbox number, scan/photo intake, OCR/classification, agent notifications, and linked reply workflows
- Replaced generic managed-address phrasing in discovery copy with user-facing waitlist language

## [5.1.4] - 2026-06-05

### Changed
- Quoted and shortened the ClawHub frontmatter description so the registry can derive the public summary from the current package copy

## [5.1.3] - 2026-06-05

### Changed
- Removed technical mailbox-provider jargon from public skill copy
- Reframed waitlist language around a real mailing mailbox address with street address + mailbox number
- Reconfirmed live capabilities and pricing language for ClawHub/OpenClaw readers

## [5.1.2] - 2026-06-05

### Changed
- Refreshed ClawHub package version metadata

## [5.1.1] - 2026-06-05

### Changed
- Fixed stale ClawHub-facing pricing and onboarding language in `SKILL.md`
- Clarified that direct signup requires explicit operator consent and that `auth.md` is the preferred guarded registration path
- Updated OpenClaw install and ClawHub publish instructions for the v5.1.1 package

## [5.1.0] - 2026-05-27

### Changed
- Reframed the skill around two live workflows: outbound physical mail and forwarded inbound document context
- Updated README and SKILL.md to distinguish live inbound context from the mailing mailbox address private beta
- Fixed MCP install docs to use current tool names such as `list_inbound_forwarding_addresses`, `list_inbound_mail`, and `get_inbound_mail`
- Updated outbound examples to `X-Mailbox-MD-Version: 3` and canonical OpenAPI links to `https://mailbox.bot/openapi.json`
- Refreshed marketplace metadata descriptions and tags to mention inbound context and postal threads

## [5.0.0] - 2026-05-01

### Changed
- Repositioned to outbound-first: "The physical mail API for AI agents and software workflows"
- Updated README with badges, install-first layout, and sandbox documentation
- Updated SKILL.md frontmatter with new tags and description
- Inbound mailbox status clarified as "controlled private beta" (not "coming soon")

### Added
- `llms-install.md` — install guide for Cline, Cursor, Claude Code
- `server.json` — standardized MCP server metadata for directory submissions
- `smithery.yaml` — Smithery marketplace metadata
- `CHANGELOG.md` — this file
- Sandbox documentation (test keys, dry runs, lifecycle simulation)
- Billing safeguards documentation (X-Max-Cost-Cents, dry_run, spend caps)

## [4.0.0] - 2026-04-15

### Added
- SKILL.md with full API reference, decision framework, and configuration
- Outbound mail: send letters, certified mail, batch mailings via API
- MAILBOX.md standing instructions with human-in-the-loop approval gates
- MCP (29 tools), A2A, OpenClaw, REST protocols
- Webhook notifications with HMAC-SHA256 signing
- Multi-channel notifications: email, SMS, Slack, Discord

### Changed
- README updated with ClawHub publishing instructions

## [3.0.0] - 2026-03-20

### Added
- Initial OpenClaw skill with inbound package management
- Action system: scan, forward, shred, hold, dispose, return
- Agent rules and expected shipment matching
- Package tagging and notes
