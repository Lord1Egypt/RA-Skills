---
name: company-contact-details-extractor-mcp
description: "MCP server for the Mamba Labs Company Contact Details Extractor actor on Apify. Find a company contact page and extract role emails, a phone number and a postal address. Use when you want an AI agent to call the Company Contact Details Extractor MCP server (extract_company_contact_details) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Company Contact Details Extractor MCP"
  source: "https://github.com/mambalabsdev/mcp-company-contact-details-extractor"
  npm: "@mambalabsdev/mcp-company-contact-details-extractor"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Company Contact Details Extractor MCP

## What this does

Give it a company domain and it finds that company's contact page, then returns the role email addresses published on it, a main phone number in E.164 where the country resolves, and a postal address. One flat row per company.

Named individuals are never returned. An address is kept only when its domain belongs to the company and its local part is in the role vocabulary, so `info@`, `support@`, `sales@` and `privacy@` survive and a person's address is dropped by an allow list rather than by a name detector. The row reports how many addresses were found and how many were rejected and why, so a thin result is never mistaken for a site that publishes nothing.

All of the extraction runs on Apify. This package is a thin client that calls the actor and hands back the result unchanged.

## Requirements

| Requirement | Needed | Used for |
| --- | --- | --- |
| Apify account and API token (`APIFY_TOKEN`) | Required | The server runs the Mamba Labs actor on Apify, billed to your own account |
| Node.js 18 or newer | Required | Starts the MCP server with `npx` |

Missing a required item? Stop and tell the user what is missing. Keys come from the environment and are never written into a file, a prompt, or the output.

## Setup

Add the server to your MCP client config:

```json
{
  "mcpServers": {
    "mamba-company-contact-details-extractor": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-company-contact-details-extractor"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `extract_company_contact_details`.

## Inputs

- `company_domain` (required by this tool): bare company domain, for example `stripe.com`. This is the lookup key and the join key for every other actor in the fleet. The tool returns an error naming the field when it is missing, before any run starts.
- `company_name` (optional): used in the row and in logging. This tool gates addresses on the email domain rather than on the company name, so supplying a name does not change which addresses are kept.
- `emailTypes` (optional): which classes of role address to return. One of `all`, `general`, `support`, `sales`, `privacy`, `general_support` or `sales_only`. `all` is the default and returns general, support, sales and privacy. The narrower settings return only what they name and leave the other columns null, which is a different answer from not finding one.
- `includePhones` (optional): when true (the default) the contact page is scanned for a main phone number. Set false to skip phone extraction entirely.
- `includeAddress` (optional): when true (the default) a postal address is read from JSON-LD first and from the footer second. Set false to skip it.
- `allowFreeMailboxes` (optional): when false (the default) an address at Gmail, Outlook or another free provider is rejected, because it cannot be checked against the company domain. Set true for small business and local company lists, where a free mailbox on the contact page is often the real contact point.
- `crawlDepth` (optional): how many pages to read after the homepage. `1` (the default) reads the contact page. `2` also reads a support or legal page when the contact page yielded nothing. This is a cost and thoroughness dial, not a change of answer.
- `skipCache` (optional): when false (the default) a successful lookup is cached for seven days and reused. Set true to force a fresh fetch.
- `max_charge_usd` (optional): a cost cap in USD for this run. The actor stops before an item that could take its charges past this amount. Omit it to rely on the maximum cost per run set in Apify.

## Example prompts

- "Find the contact details for stripe.com."
- "Get the sales email for figma.com and skip the phone number."
- "Pull contact details for this local plumbing company and allow free mailboxes."
- "Extract the support address for notion.com, reading a second page if the contact page has nothing."

## Pricing

Price per event on the Apify FREE plan, from the live pricing record; paid Apify plans pay less per event.

| Event | Price (USD) |
| --- | --- |
| Actor Start (`apify-actor-start`) | 0.00005 |
| Company checked (`company-checked`) | 0.0035 |
| Contact page found (`contact-page-found`) | 0.0025 |
| Email extracted (`email-extracted`) | 0.003 |

## Source

- Repository: https://github.com/mambalabsdev/mcp-company-contact-details-extractor
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-company-contact-details-extractor
- Publisher: Mamba Labs (mambalabsdev)
