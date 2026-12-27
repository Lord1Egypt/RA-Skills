---
name: qrsteward
description: Create and manage printed dynamic QR codes through the QRSteward MCP server. Use when the user wants to make QR codes (one or up to 200 at once from a list or CSV), change where a printed QR code points, swap the PDF behind a code such as a restaurant menu, group codes by campaign, read scan counts, or download PNG, SVG or ZIP files.
license: MIT
compatibility: Needs an MCP client that supports remote Streamable HTTP servers with OAuth sign-in, and a QRSteward account.
---

# QRSteward

QRSteward is a hosted MCP server for dynamic QR codes. Codes created on the free allowance keep q.qrsteward.com even after upgrade. New paid codes use go.qrsteward.com. Change the existing code to keep the printed image working.

## Connect

Add the remote MCP server `https://mcp.qrsteward.com/mcp` (Streamable HTTP). The client opens a browser to sign in with OAuth; no password or key is shared with the assistant. The user needs a QRSteward account (https://qrsteward.com): $19 a month for 200 editable codes, charged when the user subscribes. The user can start free with 3 editable codes and no card.

If a tool says the account is not ready, call `get_account_status` and give the user the link it returns. Never ask for a card or payment details in the chat.

## Tools

- `create_code`: one code for a web address, or for a PDF copied from a public address and hosted by QRSteward.
- `bulk_create_codes`: up to 200 codes in one call, each with an address and optional name and campaign. Rejected rows come back with a reason; if the rows would pass a limit, nothing is created.
- `list_codes`: codes with destinations, campaigns and states.
- `update_destination`: point an existing code at a new web address.
- `replace_pdf`: serve a new PDF behind an existing code; the old PDF is deleted.
- `set_campaign`: put codes in a campaign or clear it.
- `get_scan_report`: scans by day, country and device type for a code, a campaign or the account, up to 90 days.
- `download_codes`: links to PNG or SVG files, or one ZIP. Links last 60 minutes and work for anyone holding them, so share them only with the user.
- `pause_code`: show a neutral page until the code is resumed.
- `archive_code`: retire a code for good. This cannot be undone; confirm with the user first.
- `get_account_status`: whether the account is ready to use.

## First code

For a single web address, ask for a name and destination, create the code and offer its PNG. A free account can create 5 codes a calendar month and change destinations 3 times a day across the account. Bulk creation, hosted PDFs, campaigns, SVG and ZIP require paid access. Static images made in the free browser generator cannot be edited or tracked through these tools.

Daily broken-link checks cover active paid web codes only. Two consecutive failures trigger an owner email when alerts are enabled. Check the Codes page for failures. Scan counts alone cannot confirm a healthy destination.

## Common requests

- "Make a QR code for https://example.com/menu called Spring menu."
- "Create a code for each of these 40 product pages, campaign Shelf labels."
- "Swap the PDF behind every code in the Downtown campaign for https://example.com/winter-menu.pdf." List the campaign's codes with `list_codes`, then call `replace_pdf` for each.
- "How many scans did the Trade show campaign get last week, by country?"

## Limits

- Paid accounts can hold 200 active or paused codes at a time and create up to 1,000 new codes per calendar month (UTC). Archiving frees a place but never gives a creation back.
- Hosted PDFs up to 20 MB, and only real PDF files are accepted.
- Destinations are checked against a malware and phishing blocklist.
- Scan reports store no IP addresses.
- Custom domains, vCard and Wi-Fi codes and team seats are unavailable. The separate REST API is documented at https://qrsteward.com/docs#api.

Docs: https://qrsteward.com/docs · Support: hello@qrsteward.com
