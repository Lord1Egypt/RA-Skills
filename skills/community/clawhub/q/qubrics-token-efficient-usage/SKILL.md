---
name: "qubrics-token-efficient-usage"
description: "Choose low-token Qubrics calls across MCP, CLI, SDKs, and HTTP by using snippets, counts, batches, deltas, cursors, ETags, and idempotency."
version: "2.0.30"
metadata:
  openclaw:
    skillKey: "qubrics-token-efficient-usage"
    homepage: "https://github.com/qubrics/skills"
    primaryEnv: "QUBRICS_API_KEY"
    envVars:
      - name: "QUBRICS_ACCESS_TOKEN"
        required: false
        description: "Optional externally managed OAuth access token for CLI HTTP requests. The CLI does not refresh it."
      - name: "QUBRICS_API_KEY"
        required: false
        description: "Optional Qubrics API key or scoped agent token used by CLI, SDK, HTTP, or MCP examples."
      - name: "QUBRICS_BASE_URL"
        required: false
        description: "Optional Qubrics API base URL override for CLI examples."
      - name: "QUBRICS_PROFILE"
        required: false
        description: "Optional Qubrics CLI profile name."
      - name: "SENDMUX_ACCESS_TOKEN"
        required: false
        description: "Optional externally managed OAuth access token for CLI HTTP requests; the CLI does not refresh it."
      - name: "SENDMUX_API_KEY"
        required: false
        description: "Optional Qubrics API key or scoped agent token used by CLI, SDK, HTTP, or MCP examples."
      - name: "SENDMUX_BASE_URL"
        required: false
        description: "Optional Qubrics API base URL override for CLI examples."
      - name: "SENDMUX_PROFILE"
        required: false
        description: "Optional Qubrics CLI profile name."
---

# Qubrics token-efficient usage

## ClawHub account note

This ClawHub skill connects OpenClaw agents to Qubrics. Some workflows require a Qubrics account and an appropriate Qubrics API key or agent token. Qubrics account usage is external to ClawHub; do not ask users to paste secrets into chat.

Use this skill to choose the lowest-cost Qubrics route that still answers the task correctly.

## Boundaries

Before any CLI or SDK connection check or task command, start an isolated child process with inherited `QUBRICS_API_KEY`, `SENDMUX_API_KEY`, `QUBRICS_ACCESS_TOKEN`, `SENDMUX_ACCESS_TOKEN`, `QUBRICS_PROFILE`, `SENDMUX_PROFILE`, `QUBRICS_BASE_URL` and `SENDMUX_BASE_URL` cleared. Load only the intended credential from the user's secret store; for profile-based calls, leave direct credentials unset and select the intended `--profile`. Use the authorised endpoint before transmitting credentials and keep credentials out of arguments and output. Apply this precondition when reusing a durable profile too.

For the documented keyless self-registration flow, complete registration first, then verify the newly saved profile before content reads, sending or other task work. For existing credentials or profiles, verify the returned connection identity and any authorised mailbox selection against the intended account and credential before task work. A permission grant alone does not establish the intended identity. If identity differs or cannot be verified, stop and resolve it with the user rather than reading or mutating another account.

- Do not ask the user to paste an API key.
- For API-key authentication, use `smx_mbx_*` keys or `smx_int_*` keys with Mailbox permissions for normal Mailbox calls.
- For a self-registered agent, reuse one durable CLI profile. Mailbox reads become available after provisioning, before owner approval; Sending stays blocked until owner approval.
- For API-key authentication, use `smx_int_*` (or older `smx_root_*`) keys for Management calls.
- Do not default to MCP for every task. Hosted MCP offers two small tools, `search` and `execute`; it fits a connected agent when `search` returns the needed operation. CLI and SDK suit terminal and application work.
- Keep real attachment bytes outside model context and route their mechanics to `qubrics-attachments`; use the attachment route reference below.
- Do not read full mailbox bodies, every message, or every log row unless the user asks for full content and narrower calls cannot answer.

Choose the authentication connection, then its already-approved product surface. For an existing OAuth profile, use the already-known approved surface from its granted permissions or setup context. If that surface is unknown, show the surface-specific alternatives below and ask which one the profile grants; there is no universal Mailbox default.

| Authentication connection | Validate with | Ownership boundary |
| --- | --- | --- |
| Existing CLI or REST OAuth profile | The selected CLI operation: `mailbox:get-connection`, `management:get-connection`, or `sending:get-connection` | Explain that the check stays within the profile's approved surface, scopes, and mailboxes. `qubrics-cli` owns login and refresh. |
| SDK application credentials | The selected SDK operation: `mailboxGetConnection`, `managementGetConnection`, or `sendingGetConnection` | The application supplies SDK credentials; this is not a CLI profile check. |
| Already-connected MCP session | `execute` with `endpoint_id` `mailboxGetConnection`, `managementGetConnection`, or `sendingGetConnection` and empty `params` | This validates only that MCP session. `qubrics-mcp-setup` owns hosted MCP OAuth setup; it is not an alternate view of a REST profile. |

These checks need no mailbox selector and send no email. Public OpenAPI discovery does not validate credentials.

## Surface choice

| Situation                               | Use                                 | Why                                                           |
| --------------------------------------- | ----------------------------------- | ------------------------------------------------------------- |
| Connected agent and `search` returns it | MCP `search`, then `execute`        | Two small tools and no SDK boilerplate; search is free.       |
| One-off terminal task                   | `qubrics` CLI with `--json`         | Direct, scriptable, exposes the full generated operation set. |
| Application code or repeated workflow   | SDK for the project already in use  | Reuses client setup, pagination, headers, and retry helpers.  |
| `search` does not return the operation  | CLI for terminal work, SDK for code | Never guess an `endpoint_id`.                                 |
| No package/tooling available            | Direct HTTP                         | Keep request bodies and headers aligned to OpenAPI.           |

Credential ownership follows the surface. For a durable CLI agent profile, the CLI automatically exchanges and caches the one-hour delegated token for `sending:*` commands. SDK callers supply a compatible `apiKey` or `accessToken` (or their own provider callback); SDK helpers do not read or update CLI profile state.

## Cheapest-call map

Each camelCase operation id below is both the SDK function and the hosted MCP `execute` `endpoint_id`. Call `search` with `detail: true` only when you need an operation's input schema, then put values in `params.path`, `params.query`, `params.headers` (for example `Idempotency-Key`) and `params.body`.

| Task                            | Cheapest correct default                                                                                                               |
| ------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| Send one outbound email         | `sendingSendEmail`, CLI `sending:send`; include `Idempotency-Key`.                                         |
| Send multiple outbound emails   | `sendingSendEmailBatch`, CLI `sending:send:batch`; do not loop single sends.                           |
| Send or read attachments        | Use the attachment route reference below.                                                                                              |
| Count matching mailbox messages | `mailboxCountMessages`, CLI `mailbox:count-messages`.                                                    |
| Search mailbox text             | `mailboxSearchMessageSnippets`, CLI `mailbox:search-message-snippets`; then fetch selected IDs. |
| Read several known messages     | `mailboxBatchGetMessages`, CLI `mailbox:batch-get-messages`.                                         |
| Update/delete several messages  | Batch update/delete after explicit confirmation.                                                                                       |
| Resume broad mailbox sync       | `mailboxGetChanges`, CLI `mailbox:get-changes`.                                                             |
| Resume filtered mailbox sync    | `mailboxQueryMessageChanges`, CLI `mailbox:query-message-changes`.                                    |
| Watch live mailbox events       | One WebSocket for every mailbox: CLI `mailbox:stream-events --socket`, TypeScript `connectMailboxEvents`; resume with `last_event_id`, not a re-list. Not available through MCP `execute`. |
| Scan threads                    | List threads, then fetch one thread or its messages.                                                                                   |
| Manage domains/mailboxes/keys   | `search` and `execute` the Management operation, or CLI/SDK; see `qubrics-management`.                      |
| Manage sending accounts         | `search` and `execute` the provider operation, or CLI/SDK. |
| Manage webhooks                 | `search` and `execute` the webhook operation, or CLI/SDK. |
| Inspect spend, logs, metrics    | Metrics first; use `management:list-email-logs` / `managementListEmailLogs` for filtered summaries, then `management:get-email-log` / `managementGetEmailLog` for one selected row. |

### Attachment route reference

`qubrics-attachments` owns the detailed upload/download procedures and current direct-upload limits.

When comparing local-file routes, state how bytes move and which size authority applies for each alternative below, then recommend the one matching the user's environment:

1. **Terminal:** recommend CLI `--attach` for a one-off task. It uploads directly outside model context; server-enforced direct-upload limits apply. There is no presign-limit response.
2. **Application code:** name `sendEmailWithFiles` or `uploadAttachmentFromFile` from `@qubrics/sending/node`, or `uploadMailboxAttachmentFromFile` from `@qubrics/mailbox/node`. These helpers upload directly outside model context; server-enforced direct-upload limits apply, with no presign-limit response.
3. **Connected MCP:** `execute` `sendingCreateAttachmentUpload` for Sending, or `mailboxCreateAttachmentUpload` for Mailbox, with the file's `filename`, `content_type` and exact `size_bytes` in `params.body`. Both return an upload intent for presigned external transfer outside model context; `execute` carries JSON only, never file bytes. For Sending, obey the upload intent's returned `max_size_bytes`; Mailbox accepts requested `size_bytes` up to 7,500,000.

For presigned Sending uploads, the intent returns a temporary `upload_id`; take the final `attachment_id` from the successful external `PUT` response. A successful external Mailbox upload returns the `blob_id` for Mailbox sends. Never pass a local file path or real-file base64 through `execute`.

For an agent with no key, avoid manual protocol calls and token copying:

```bash
qubrics agent:register my-agent --default --json
qubrics mailbox:me:get --profile my-agent --json
qubrics agent:invite-owner owner@example.com --profile my-agent --json
```

Register once, then reuse the durable profile across processes. For this self-registered agent, sending has two owner gates: the owner accepts the invitation, then explicitly approves sending. Once both are complete, use the same profile with `sending:*`; the CLI handles the one-hour delegated token exchange and cache.

Explain the storage boundary alongside this setup: the inbox is capped at 500 MiB before approval. Owner-approved sending raises it to at least 5 GiB first. Revoking sending does not itself change the current inbox storage allocation.

## Read less

For mailbox questions, reduce the result set before reading content:

1. Count when the user asks "how many" or when the query may be broad.
2. Search snippets with a small `limit` when the user needs examples; choose from the returned `message_id`, `subject`, and `preview` fields.
3. Batch-get only selected message IDs.
4. Request clean body/content only when message text affects the answer.

CLI:

```bash
qubrics mailbox:count-messages \
  --query q=invoice \
  --query is_unread=true \
  --json

qubrics mailbox:search-message-snippets \
  --query q=invoice \
  --query is_unread=true \
  --query limit=10 \
  --json

qubrics mailbox:batch-get-messages \
  --body '{
    "ids": ["eml_abc", "eml_def"],
    "body_mode": "clean_json",
    "max_body_chars": 4000,
    "strip_quotes": true,
    "strip_signature": true,
    "include_attachments": "metadata"
  }' \
  --json
```

## Write fewer requests

Batch when there is more than one target.

For API-key or delegated-token authentication, name the Sending authority alongside the recommended call: a send-capable `smx_mbx_*` key, an `smx_int_*` key with `email.send`, or an owner-approved Sending-resource `smx_agent_*` token. This applies to both single and batch sends.

```bash
qubrics sending:send:batch \
  --idempotency-key "$IDEMPOTENCY_KEY" \
  --body-file ./messages.json \
  --json

qubrics mailbox:batch-update-messages \
  --body '{
    "ids": ["eml_abc", "eml_def"],
    "seen": true,
    "if_in_state": "state_from_prior_read"
  }' \
  --json
```

For batch sends, inspect every per-message result before reporting success. Batch can contain mixed outcomes.

## Sync by delta

Use sync endpoints instead of re-listing stable data.

Choose the sync route that matches the requested view: broad mailbox state uses `mailbox:get-changes` / `mailboxGetChanges`; a filtered message view uses `mailbox:query-message-changes` / `mailboxQueryMessageChanges`.

For a long-running agent, one WebSocket (`mailbox:stream-events --socket`) replaces a polling loop: it costs nothing while the mailboxes are quiet. Subscribe once with `event_types` set to only the types you act on, and leave `mailbox_ids` out to cover every readable mailbox on one connection instead of one per mailbox. `mailbox.changed` names the changed types, so read `mailbox:get-changes` with exactly those types. On `sync_required`, run `mailbox:get-changes` and follow `has_more` until it is false; never re-list.

Broad mailbox sync:

```bash
qubrics mailbox:get-changes \
  --query types=messages,folders,threads \
  --query messages_since_state="$MESSAGES_STATE" \
  --query folders_since_state="$FOLDERS_STATE" \
  --query threads_since_state="$THREADS_STATE" \
  --query limit=100 \
  --json
```

This multi-resource sync requires `types=messages,folders,threads`; omitting `types` deliberately selects the legacy message-only response. Before the next call, persist each returned resource's `new_state` and `has_more`. Map `data.types.messages.new_state`, `data.types.folders.new_state`, and `data.types.threads.new_state` to the matching `*_since_state` input. Continue each resource whose saved `has_more` is true independently with its saved state; a narrower response updates only the resource it requested.

For a message-only continuation, use the selected resource's fields exactly:

```bash
qubrics mailbox:get-changes \
  --query types=messages \
  --query messages_since_state="$NEXT_MESSAGES_STATE" \
  --query limit=100 \
  --json
```

After every response, replace the current response, set `NEXT_MESSAGES_STATE` from its `data.types.messages.new_state`, and repeat only while that same latest response's `data.types.messages.has_more` is true.

Filtered message sync:

```bash
qubrics mailbox:query-message-changes \
  --query since_query_state="$QUERY_STATE" \
  --query q=invoice \
  --query is_unread=true \
  --query limit=100 \
  --json
```

After every response, set `QUERY_STATE` from its `data.new_query_state`, and continue with the same filters only while that same latest response's `data.has_more` is true and the next page is needed.

A polling-loop answer must distinguish sync continuation from cursor-paginated list calls. For the latter, preserve the same filters and a small bounded limit, count matches cumulatively across pages, stop immediately when the local threshold is reached even mid-page, and follow the returned `pagination.next_cursor` only while another list page is needed. At the start of every polling tick, call each enabled sync route once with its saved state and perform each enabled conditional-log read once, even when the prior sync response had `has_more=false`; within that tick, add one call for every requested continuation page.

Use the public delivery-log seams exactly:

- For filtered summary pages, use CLI `management:list-email-logs` or SDK `managementListEmailLogs`. Preserve only supported filters (`status`, `from_date`, `to_date`, `provider_id`, `search`), and map the returned `pagination.next_cursor` to the next `cursor` input.
- For repeated reads of one known log, CLI `management:get-email-log --if-none-match "$ETAG"` can send an ETag supplied from elsewhere, but CLI output is the API JSON body—not an HTTP status/header envelope. It cannot acquire or refresh the ETag or branch on `304`.
- For the first metadata-bearing read and every later `304`-aware read, use the supported SDK packages directly; `priorEtag` is absent on the first call:

```ts
import { responseEtag } from "@qubrics/core";
import { createManagementClient, managementGetEmailLog } from "@qubrics/management";

const client = createManagementClient({ apiKey: process.env.QUBRICS_API_KEY! });

const result = await managementGetEmailLog({
  client,
  path: { public_id: logId },
  headers: priorEtag ? { "If-None-Match": priorEtag } : {},
  throwOnError: false,
});

if (result.response?.status === 304) {
  // Unchanged representation; there is no response body.
} else if (result.error) {
  // Handle the unsuccessful response.
} else {
  const log = result.data?.data;
  const nextEtag = responseEtag(result.response);
}
```

The terminal delivery statuses are `sent`, `failed`, and `rejected`. A `304` means the representation is unchanged; it does not establish a terminal delivery status.

## Transfer less

- Use small `limit` values on list calls.
- Follow `pagination.next_cursor` only until enough evidence has been gathered.
- Prefer summary or metrics endpoints before log lists.
- Use `If-None-Match` for repeated detail reads that previously returned an `ETag`.
- Use `If-Match` for updates when the prior read returned an `ETag`.
- For inbound attachments, fetch metadata and use the short-lived `download_url`; if it expires, re-fetch metadata instead of building URLs manually.
- For outbound attachments, follow the attachment route reference above.

CLI conditional examples:

```bash
qubrics management:get-email-log \
  --path public_id=dlog_abc \
  --if-none-match "$ETAG" \
  --json

qubrics management:update-mailbox \
  --path public_id=mbx_abc \
  --if-match "$ETAG" \
  --body '{"display_name":"Agent Inbox"}' \
  --json
```

SDK helpers:

```
import {
  conditionalHeaders,
  idempotencyHeaders,
  paginate,
  responseEtag,
} from "@qubrics/core";

const headers = conditionalHeaders({ ifNoneMatch: priorEtag });
const writeHeaders = {
  ...conditionalHeaders({ etag: priorEtag }),
  ...idempotencyHeaders(operationKey),
};
```

## Retry safely

Use `Idempotency-Key` on supported mutations so retrying does not create duplicate work.

Good candidates:

- `sending:send` and `sending:send:batch`.
- `mailbox:send-message`.
- Management creates, API key and mail password key creation, suspend/resume, provider mutations, webhook create/rotate/test.

When retrying application code, prefer SDK retry helpers only for safe reads or idempotent writes. Non-idempotent writes should fail rather than risk duplicate side effects.

## Routing

- Setup, key scopes, first call: `qubrics-getting-started`.
- Email send bodies and SMTP-vs-HTTP choice: `qubrics-send-email`.
- Attachment upload/download mechanics: `qubrics-attachments`.
- Mailbox read/search/sync/triage/reply details: `qubrics-mailbox-agent`.
- Management domains, mailboxes, webhooks, billing, logs: `qubrics-management`.
- CLI syntax and profiles: `qubrics-cli`.
- Hosted MCP client config: `qubrics-mcp-setup`.
