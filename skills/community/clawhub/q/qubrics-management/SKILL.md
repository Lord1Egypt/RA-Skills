---
name: "qubrics-management"
description: "Manage Qubrics domains, mailboxes, API keys, sending accounts, webhooks, logs, billing, and account-level setup."
version: "2.0.30"
metadata:
  openclaw:
    skillKey: "qubrics-management"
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
      - name: "QUBRICS_ROOT_KEY"
        required: false
        description: "Example secret-store variable for a team key (smx_int_ or smx_root_). Pass its value through QUBRICS_API_KEY or the authorised request header."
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

# Qubrics management

## ClawHub account note

This ClawHub skill connects OpenClaw agents to Qubrics. Some workflows require a Qubrics account and an appropriate Qubrics API key or agent token. Qubrics account usage is external to ClawHub; do not ask users to paste secrets into chat.

Use this skill for team administration with an `smx_int_` key (or an older `smx_root_` key) or a REST OAuth grant with Management access.

## Boundaries

Run CLI and SDK examples in an isolated child process. Clear inherited `QUBRICS_API_KEY`, `SENDMUX_API_KEY`, `QUBRICS_ACCESS_TOKEN`, `SENDMUX_ACCESS_TOKEN`, `QUBRICS_PROFILE`, `SENDMUX_PROFILE`, `QUBRICS_BASE_URL` and `SENDMUX_BASE_URL` there before loading only the intended key from the user's secret store. For profile-based calls, leave direct credentials unset and select the intended `--profile`. Use the authorised endpoint before transmitting credentials; keep credentials out of arguments and output.

For a user who only needs a keyless agent inbox, first route to `qubrics-getting-started` without requiring a Management connection; after registration, verify the newly saved profile before mailbox access, sending or any subsequent task handoff. Before Management task work, validate the selected connection and verify its returned identity against the intended account and credential. A permission grant alone does not establish the intended identity. If identity differs or cannot be verified, stop and resolve it with the user.

- Do not ask the user to paste an API key or one-time secret.
- Use a root API-key profile or OAuth profile with Management access and the operation's required scopes. OAuth remains limited by the authorising user's current team permissions.
- Agent self-registration does not require Management or a root key. Route a user who only wants an agent inbox to `qubrics-getting-started` and `qubrics agent:register`.
- Do not use management calls to read, triage, sync, or reply from a mailbox; route those tasks to `qubrics-mailbox-agent`.
- Treat create-key and webhook-secret responses as sensitive one-time values. Put them only in the user's chosen secret store or secure output path.
- Confirm destructive operations before deleting domains, mailboxes, API keys, mail password keys, sending accounts, or webhooks.
- Confirm the target resource before suspend, resume, rotate-secret, or test-delivery operations.

## Surface choice

Hosted MCP at `https://mcp.qubrics.com/mcp` offers two tools. `search` finds the Management operations this connection may use (most are in the `account` category; email and inbox logs and metrics are in `email`); `execute` runs one by its `id`. Each operation id below is both the `execute` `endpoint_id` and the SDK function name. Put path values in `params.path`, filters in `params.query`, `Idempotency-Key` or `If-None-Match` in `params.headers` and the JSON body in `params.body`:

```text
search  {"query": "create a sending domain", "category": "account", "detail": true}
execute {"endpoint_id": "managementCreateDomain", "params": {"headers": {"Idempotency-Key": "<key>"}, "body": {"domain": "example.com", "mode": "send_receive"}}}
```

Use `detail: true` only when you need the input schema. If `search` does not return the needed operation for this connection, use the CLI or SDK; never guess an id. For terminal work, use the `qubrics` CLI with `--json`. For application code, use `@qubrics/management` and `createManagementClient`.

SDK clients accept `accessToken` instead of `apiKey`, including a provider that resolves the current token before each request.

## Check connection and permissions

Explain the selected connection in this order:

1. Validate it with `qubrics management:get-connection --profile work --json`, replacing `work` with the selected profile. This check requires Management access but no additional read permission.
2. Interpret the response using the schema example below. `data.credential.type` identifies `api_key`, `oauth`, or `agent_token`; `data.permissions` contains effective permission names. `data.label` is a server-provided connection display label, not the local CLI profile name. Explain fields without exposing account metadata unnecessarily.
3. Match the requested operation to its advertised scopes and the authorising user's current team permissions. Use the operation-specific mappings in this skill or inspect that operation's `security` entry in the public Management OpenAPI before naming its scope. Scope names cannot be inferred from an operation's name. Login/re-consent chooses requested scopes; automatic token refresh preserves the existing grant rather than choosing extra permissions.
4. Close with the handoffs: OAuth login and token lifecycle → `qubrics-cli`; agent self-registration → `qubrics-getting-started`; mailbox read, search, sync, triage, or replies → `qubrics-mailbox-agent`. Management access does not replace those workflows.

This synthetic example shows the CLI response shape, not a verified account:

```json
{
  "ok": true,
  "meta": { "request_id": "EXAMPLE_REQUEST_ID" },
  "data": {
    "credential": {
      "id": "EXAMPLE_CREDENTIAL_ID",
      "name": "Example connection",
      "type": "oauth"
    },
    "label": "Example connection",
    "team": { "id": "EXAMPLE_TEAM_ID", "name": "Example team" },
    "mailboxes": [{ "id": "EXAMPLE_MAILBOX_ID", "email": "agent@example.com" }],
    "permissions": ["domain.read", "billing.read"]
  }
}
```

## Efficient defaults

- Use small `limit` values on list endpoints and follow `pagination.next_cursor` only when more rows are needed.
- Use `Idempotency-Key` on create, suspend, resume, rotate-secret, and test mutations that accept it.
- Use `If-None-Match` for repeated detail reads that return `ETag`.
- Use `If-Match` for update or replace operations when the API exposes optimistic concurrency.
- For questions about counts or trends, use summary or metrics endpoints before log lists.
- For one email or webhook delivery, list with filters first, then fetch the selected record.

## Domains

Use domains for sending setup and hosted mailbox domains. The two domain modes are `send_only` for outbound DNS verification and `send_receive` for outbound plus MX verification. Hosted mailboxes require `send_receive`.

Operation ids:

| Action | Operation id |
| --- | --- |
| List | `managementListDomains` |
| Create | `managementCreateDomain` |
| Inspect | `managementGetDomain` |
| DNS records | `managementGetDomainZoneFile` |
| Verify DNS | `managementVerifyDomain` |

CLI:

```bash
QUBRICS_API_KEY="$QUBRICS_ROOT_KEY" qubrics management:create-domain \
  --idempotency-key "$IDEMPOTENCY_KEY" \
  --body '{"domain":"example.com","mode":"send_receive"}' \
  --json

QUBRICS_API_KEY="$QUBRICS_ROOT_KEY" qubrics management:get-domain-zone-file \
  --path public_id=mdom_abc \
  --json

QUBRICS_API_KEY="$QUBRICS_ROOT_KEY" qubrics management:verify-domain \
  --path public_id=mdom_abc \
  --json
```

SDK:

```ts
import {
  createManagementClient,
  managementCreateDomain,
  managementGetDomainZoneFile,
  managementVerifyDomain,
} from "@qubrics/management";

const client = createManagementClient({ apiKey: process.env.QUBRICS_API_KEY! });

await managementCreateDomain({
  client,
  headers: { "Idempotency-Key": process.env.IDEMPOTENCY_KEY! },
  body: { domain: "example.com", mode: "send_receive" },
});

const zone = await managementGetDomainZoneFile({
  client,
  path: { public_id: "mdom_abc" },
});

await managementVerifyDomain({
  client,
  path: { public_id: "mdom_abc" },
});
```

Use CLI `management:update-domain` or SDK `managementUpdateDomain` with `If-Match` for mode upgrades. Confirm before delete.

## Mailboxes and keys

For API-key setup, create the mailbox with a team key, then create an `smx_int_` key limited to that mailbox (`management:create-api-key` with `scopes` such as `email.send`, `email.receive` and `mailbox.read`, and `resources` `[{"type":"mailbox","id":"mbx_abc"}]`) for agent mailbox work. Create a mail password key (`smx_mbx_`, `management:create-mailbox-key`) only for an IMAP or SMTP client: it has full access to one hosted mailbox, cannot be edited, and has no expiry or spend limit. A Management OAuth profile needs `mailbox.admin.create` to create a mailbox, but `mailbox.admin.manage` to create or revoke its mail password keys. Mailbox runtime needs its own approved access.

This owner-administered path is separate from self-registration. When explaining self-registration, state that it needs no existing account or API key and saves a durable CLI profile that can read and receive mail without expiry while the registration remains active; full revocation ends that access. Do not create or expose a team-wide key merely to give that agent an inbox.

Operation ids:

| Action | Operation id |
| --- | --- |
| List | `managementListMailboxes` |
| Create | `managementCreateMailbox` |
| Inspect | `managementGetMailbox` |
| Update | `managementUpdateMailbox` |
| Suspend | `managementSuspendMailbox` |
| Resume | `managementResumeMailbox` |
| Create mail password key (`smx_mbx_`) | `managementCreateMailboxKey` |
| Delete mail password key | `managementDeleteMailboxKey` |

CLI:

```bash
QUBRICS_API_KEY="$QUBRICS_ROOT_KEY" qubrics management:create-mailbox \
  --idempotency-key "$IDEMPOTENCY_KEY" \
  --body '{
    "email": "agent@example.com",
    "display_name": "Agent Inbox",
    "quota_bytes": 1073741824
  }' \
  --json

QUBRICS_API_KEY="$QUBRICS_ROOT_KEY" qubrics management:create-api-key \
  --body '{
    "name": "agent-runtime",
    "scopes": ["email.send", "email.receive", "mailbox.read"],
    "resources": [{"type": "mailbox", "id": "mbx_abc"}]
  }' \
  --json
```

The secret is returned once. Store it in the runtime's secret store.

For an IMAP or SMTP client only, create a mail password key for the mailbox:

```bash
QUBRICS_API_KEY="$QUBRICS_ROOT_KEY" qubrics management:create-mailbox-key \
  --path public_id=mbx_abc \
  --idempotency-key "$IDEMPOTENCY_KEY" \
  --body '{"app_name":"agent-runtime"}' \
  --json
```

After creating the mailbox-limited `smx_int_` key, hand mailbox read/search/reply work to `qubrics-mailbox-agent` with that key.

Suspend keeps the mailbox and messages but blocks mailbox access. Delete removes the mailbox and revokes associated keys; confirm deletion explicitly.

## Sending accounts

Over MCP, `search` for the provider task and `execute` the returned operation id. CLI commands:

| Action     | Command                                         |
| ---------- | ----------------------------------------------- |
| List       | `qubrics management:providers:list --json`      |
| Create     | `qubrics management:create-provider --json`     |
| Inspect    | `qubrics management:get-provider --json`        |
| Update     | `qubrics management:update-provider --json`     |
| Activate   | `qubrics management:activate-provider --json`   |
| Deactivate | `qubrics management:deactivate-provider --json` |
| Test       | `qubrics management:test-provider --json`       |
| Limits     | `qubrics management:get-provider-limits --json` |
| Stats      | `qubrics management:get-provider-stats --json`  |
| Usage      | `qubrics management:get-provider-usage --json`  |

SDK helpers include `managementListProviders`, `managementCreateProvider`, `managementGetProvider`, `managementUpdateProvider`, `managementActivateProvider`, `managementDeactivateProvider`, `managementTestProvider`, `managementGetProviderLimits`, `managementGetProviderStats`, and `managementGetProviderUsage`.

Do not print provider credentials. Put secrets in the user's chosen secret store.

## Webhooks

OAuth scopes are `webhook.read` for list, inspect, deliveries and payload reads; `webhook.create` for creation; `webhook.update` for updates; `webhook.delete` for deletion; and `webhook.manage` for secret rotation and test delivery.

Each operation id is the `execute` `endpoint_id` and the SDK helper:

| Action | CLI command | Operation id |
| --- | --- | --- |
| List | `management:list-webhooks` | `managementListWebhooks` |
| Create | `management:create-webhook` | `managementCreateWebhook` |
| Test | `management:test-webhook` | `managementTestWebhook` |
| Inspect | `management:get-webhook` | `managementGetWebhook` |
| Update | `management:update-webhook` | `managementUpdateWebhook` |
| Delete | `management:delete-webhook` | `managementDeleteWebhook` |
| Rotate secret | `management:rotate-webhook-secret` | `managementRotateWebhookSecret` |
| List deliveries | `management:list-delivery` | `managementListDelivery` |
| Get delivery payload | `management:get-delivery-payload` | `managementGetDeliveryPayload` |

Use `Idempotency-Key` on create, rotate-secret, and test. Store the webhook signing secret at creation or rotation time; it cannot be retrieved later.

## Billing, logs, and metrics

Use read-only summary endpoints before broad log reads. Each operation id is the MCP `execute` `endpoint_id` and the SDK function.

| Question | Preferred call |
| --- | --- |
| Spend trend | `managementGetSpendSummary`, CLI `management:get-spend-summary`. |
| Current balance | `managementListBalance`, CLI `management:list-balance`. |
| Transaction history | `managementListTransactions`, CLI `management:list-transactions`. |
| Outbound delivery logs | `managementListEmailLogs`, CLI `management:list-email-logs`. |
| One outbound log | `managementGetEmailLog`, CLI `management:get-email-log`. |
| Delivery metrics | `managementGetEmailMetrics`, CLI `management:get-email-metrics`. |
| Incoming logs | `managementListInboxLogs` / `managementGetInboxLog`, CLI `management:list-inbox-logs` / `management:get-inbox-log`. |

CLI:

```bash
QUBRICS_API_KEY="$QUBRICS_ROOT_KEY" qubrics management:get-spend-summary \
  --query days=30 \
  --json

QUBRICS_API_KEY="$QUBRICS_ROOT_KEY" qubrics management:list-email-logs \
  --query status=failed \
  --query limit=20 \
  --json

QUBRICS_API_KEY="$QUBRICS_ROOT_KEY" qubrics management:get-email-log \
  --path public_id=dlog_abc \
  --header If-None-Match="$ETAG" \
  --json
```

## Routing

- First setup/auth check: `qubrics-getting-started`.
- Single or batch transactional sending: `qubrics-send-email`.
- Mailbox read, search, sync, triage, or reply: `qubrics-mailbox-agent`.
- CLI command details: `qubrics-cli`.
- MCP connection setup: `qubrics-mcp-setup`.
- Cheapest-call doctrine: `qubrics-token-efficient-usage`.
