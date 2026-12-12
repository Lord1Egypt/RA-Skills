---
name: oo-apollo
description: "Apollo. Use this skill for ANY Apollo request — reading, creating, updating, and deleting data. Whenever a task involves Apollo, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "Apollo"
  author: "OOMOL"
  version: "1.0.6"
  services: ["apollo"]
  icon: "https://static.oomol.com/logo/third-party/Apollo.svg"
---

# Apollo

Operate **Apollo** through your OOMOL-connected account. This skill calls the `apollo` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected Apollo. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "apollo" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "apollo" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `activate_sequence` — Activate an Apollo sequence and resume scheduled outreach. Credit usage: 0 credits. [write]
- `add_contacts_to_sequence` — Enroll saved contacts in an existing sequence using explicitly selected mailboxes. This can start sending emails. Inspect skippedContactIds; HTTP success does not mean every contact was enrolled. [write]
- `add_people_to_prospects` — Enrich up to 10 Apollo people IDs, then save matched profiles as workspace contacts. Consumes enrichment credits. Unmatched people are not saved. A failure after enrichment may already have consumed credits; inspect saved contacts before retrying. [write]
- `archive_sequence` — Archive a sequence and end enrollment. Credit usage: 0 credits. [destructive]
- `bulk_create_accounts` — Create up to 100 accounts. Matching existing accounts are returned without modification. Inspect created and existing records in raw. Credit usage: 0 credits. [write]
- `bulk_create_contacts` — Save up to 100 contacts. Existing matches are not overwritten, except email-import placeholders. Inspect raw for created and existing contacts. Credit usage: 0 credits. [write]
- `bulk_enrich_organizations` — Enrich up to 10 companies by domains or matching details. Details take precedence over domains. Consumes 1 Apollo credit per company.
- `bulk_enrich_people` — Enrich up to 10 people. Consumes Apollo credits based on requested data and your plan. Phone and waterfall enrichment can be asynchronous; use the exact requestId string with get_enrichment_result.
- `bulk_update_account_stage` — Update stages, names, owners or custom fields for up to 1000 accounts. Choose common updates or per-account changes. Async mode supports only accountIds. Credit usage: 0 credits. [write]
- `bulk_update_contacts` — Update up to 1000 contacts with common or individual changes. Batches over 100 are asynchronous; success can mean queued. Use update_contact_stage to change stages. Credit usage: 0 credits. [write]
- `check_api_key_status` — Test the connected Apollo API key with the official auth health endpoint. Does not test access to every endpoint or plan feature. Credit usage: 0 credits.
- `complete_task` — Mark an Apollo task completed, optionally adding a note. Credit usage: 0 credits. [write]
- `create_account` — Create an Apollo CRM account. Does not enrich company data. Credit usage: 0 credits. [write]
- `create_call_record` — Log an external call in Apollo. Does not place a phone call. Credit usage: 0 credits. [write]
- `create_contact` — Save a contact in your Apollo workspace. Enrichment is separate. Deduplication is off by default; runDedupe=true can overwrite an existing contact. [write]
- `create_custom_field` — Create an Apollo custom field for contacts, accounts or deals. Credit usage: 0 credits. [write]
- `create_deal` — Create an Apollo deal associated with an optional account. Credit usage: 0 credits. [write]
- `create_email_draft` — Create an unsent Apollo email draft for a contact or reply to an existing message. Does not send the email. Credit usage: 0 credits. [write]
- `create_sequence` — Create a sequence with steps and email variants. Inactive by default. Sending requires approved touches with non-empty bodies. To reassign ownership, call update_sequence after creation. Credit usage: 0 credits. [write]
- `create_sequence_step` — Add a step using Apollo's complete-list sequence update API. You must supply every current step and touch to retain in existingSteps; omitted existing steps are removed. Use an empty list only for an empty sequence. Do not use a stale snapshot. Credit usage: 0 credits. [destructive]
- `create_task` — Create an Apollo task for a contact and owner. Credit usage: 0 credits. [write]
- `deactivate_sequence` — Deactivate an Apollo sequence and stop its scheduled outreach. Credit usage: 0 credits. [destructive]
- `enrich_organization` — Enrich an Apollo organization by domain, name, website or LinkedIn URL. Consumes 1 credit per company.
- `enrich_person` — Enrich a person by matching identifiers. Consumes Apollo credits based on requested data. Phone and waterfall results may be asynchronous; use requestId with get_enrichment_result.
- `export_conversations` — Start a conversation export for a UTC time range and notify a workspace member by email. Retrieve the file URL with get_conversation_export. Credit usage: 1 credit per exported conversation with AI insights, otherwise 0; charges accumulate across conversations. [write]
- `get_account` — Retrieve a saved Apollo account by ID. Credit usage: 0 credits.
- `get_api_usage_stats` — Retrieve Apollo API usage statistics for the current team and key.
- `get_contact` — Get a saved Apollo contact by ID. Credit usage: 0 credits.
- `get_conversation` — Get an Apollo conversation, transcript, participants and recording metadata. Credit usage: 1 credit if the conversation has AI insights, otherwise 0.
- `get_conversation_export` — Get the signed download URL for an Apollo conversation export. A 404 means not found or access denied and is not treated as a pending export. Credit usage: 0 credits.
- `get_credit_usage_stats` — Get Apollo credit balances and current billing cycle. Credit usage: 0 credits.
- `get_current_user_profile` — Get the authenticated Apollo user and optional credit balances. Credit usage: 0 credits.
- `get_deal` — Retrieve an Apollo deal. Credit usage: 0 credits.
- `get_email_activities` — Retrieve content and open/click activity for an Apollo outreach email. Credit usage: 0 credits.
- `get_email_content` — Get the contents of up to 10 Apollo emails. Credit usage: 0 credits.
- `get_email_send_status` — Check asynchronous email sending status. Credit usage: 0 credits.
- `get_enrichment_result` — Retrieve asynchronous enrichment results using the exact request ID string. RESULT_PENDING errors or an in_progress webhook status without a result mean processing; unknown or expired IDs remain errors.
- `get_labels` — List Apollo lists and their labels. This endpoint is not paginated. Credit usage: 0 credits.
- `get_organization` — Get complete company information by Apollo organization ID. Consumes 1 credit per company.
- `get_organization_job_postings` — List one page of an organization's job postings. Consumes 1 Apollo credit per page. If no pagination metadata is returned, continue with page until an empty page.
- `get_task` — Retrieve an Apollo task. Credit usage: 0 credits.
- `get_typed_custom_fields` — List workspace custom field definitions and their types. This endpoint is not paginated. Credit usage: 0 credits.
- `get_user` — Find an Apollo workspace user by ID by paging through the official user list. Credit usage: 0 credits; may issue multiple API calls.
- `list_account_stages` — List available Apollo account stages. This endpoint is not paginated. Credit usage: 0 credits.
- `list_contact_stages` — List Apollo contact stages. This endpoint is not paginated. Credit usage: 0 credits.
- `list_deals` — Search Apollo deals and return one page with pagination metadata. Credit usage: 0 credits.
- `list_email_accounts` — List linked sending mailboxes to select an email account ID for sequence enrollment. This endpoint is not paginated.
- `list_email_schedules` — List sending schedules for sequence creation and updates. This endpoint is not paginated. Credit usage: 0 credits.
- `list_fields` — List Apollo system, custom or CRM-synced fields. This endpoint is not paginated. Credit usage: 0 credits.
- `list_notes` — List Apollo record notes using skip/limit pagination. Credit usage: 0 credits.
- `list_opportunity_stages` — List Apollo deal stages and pipeline identifiers. This endpoint is not paginated. Credit usage: 0 credits.
- `list_users` — List Apollo workspace users, one page at a time. Credit usage: 0 credits.
- `query_analytics_report` — Query Apollo analytics metrics and dimensions. Metric names and smart reference columns must match https://docs.apollo.io/reference/sync-report-metrics. Uses the current workspace's reporting access. Credit usage: 0 credits.
- `search_accounts` — Search saved Apollo accounts and return one page with pagination metadata. Credit usage: 0 credits.
- `search_calls` — Search Apollo call records and return one page with pagination metadata. Credit usage: 0 credits.
- `search_contacts` — Search saved workspace contacts, not the global Apollo people database. Returns one page and Apollo pagination metadata.
- `search_conversations` — Search Apollo meetings and dialer conversations. Returns one page with pagination metadata. Credit usage: 0 credits.
- `search_news_articles` — Search company news and return one page with pagination metadata. Consumes 1 Apollo credit per page, with up to 25 results per page.
- `search_organizations` — Search Apollo organizations and return one page with pagination metadata. Consumes 1 Apollo credit per page.
- `search_outreach_emails` — Search Apollo outreach emails by status, reply sentiment, sequence and dates. Returns one page with pagination metadata. Credit usage: 0 credits.
- `search_people` — Search Apollo people without revealing emails or phone numbers. Credit usage: 0 credits. Returns one page and totalEntries when supplied by Apollo.
- `search_sequences` — Search existing outreach sequences by name. Returns one page; configure sequence steps in Apollo before enrolling contacts.
- `search_tasks` — Search Apollo tasks and return one page with pagination metadata. Credit usage: 0 credits.
- `send_email_now` — Queue a draft, scheduled or failed email for immediate sending from the authorized user's mailbox. Success means queued, not delivered. Use get_email_send_status; do not retry blindly after timeouts. Credit usage: 0 credits. [write]
- `update_account` — Update an Apollo account. Omitted fields remain unchanged. Credit usage: 0 credits. [write]
- `update_account_ownership` — Reassign saved Apollo accounts to a workspace user. Credit usage: 0 credits. [write]
- `update_call_record` — Update a logged Apollo call. Credit usage: 0 credits. [write]
- `update_contact` — Update saved contact details. Omitted fields remain unchanged. Credit usage: 0 credits. [write]
- `update_contact_ownership` — Reassign contacts to an Apollo workspace user. Credit usage: 0 credits. [write]
- `update_contact_stage` — Move saved contacts to an Apollo contact stage. Credit usage: 0 credits. [write]
- `update_contact_status_in_sequence` — Stop, finish, or remove contacts across selected sequences. Does not delete the contact records. [destructive]
- `update_deal` — Update an Apollo deal, its stage, owner and custom fields. Credit usage: 0 credits. [write]
- `update_list` — Rename an Apollo list or update its Book of Business setting. Credit usage: 0 credits. [write]
- `update_sequence` — Update sequence settings, sharing or the complete step list. Omitted steps in emailerSteps are removed; retain every existing step and touch ID you want to keep. active=false pauses outreach. Credit usage: 0 credits. [destructive]
- `update_task` — Update an Apollo task. For scheduled tasks, Apollo resets omitted priority to medium and creatorId to the acting user. Use complete_task to finish a task. Credit usage: 0 credits. [write]

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change Apollo state — confirm the exact payload and effect with the user before running.**
- **Actions tagged `[destructive]` remove or overwrite data — always confirm the target and get explicit approval first.**

## First-time setup

These are **one-time** steps — do not repeat them on every call. Run a step only when a command fails for the matching reason.

- **`oo: command not found`** — install the oo CLI (other platforms: <https://cli.oomol.com/install-guide.md>):

  ```bash
  curl -fsSL https://cli.oomol.com/install.sh | bash    # macOS / Linux
  ```

  ```powershell
  irm https://cli.oomol.com/install.ps1 | iex           # Windows PowerShell
  ```

- **Not signed in / authentication error** — sign in to your OOMOL account once:

  ```bash
  oo auth login
  ```

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — Apollo is not connected, or the connection expired or lacks a scope. Connect once (auth type: API key) at:

  ```text
  https://console.oomol.com/connections/apollo
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- API documentation: https://docs.apollo.io/reference/authentication
