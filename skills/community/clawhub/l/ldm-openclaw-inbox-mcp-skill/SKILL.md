---
name: ldm-inbox-check-mcp
description: Free inbox placement testing for OpenClaw agents. Read web reports, track detected messages for up to 24 hours and request supported webmail screenshots. Local MCP uses a free account key.
version: 1.1.3
metadata:
  openclaw:
    requires:
      env:
        - INBOX_CHECK_API_KEY
      bins:
        - npx
    primaryEnv: INBOX_CHECK_API_KEY
    envVars:
      - name: INBOX_CHECK_API_KEY
        required: true
        description: Bearer API key for Inbox Check service. Starts with icp_live_.
      - name: INBOX_CHECK_BASE_URL
        required: false
        description: Optional base URL override. Defaults to https://check.live-direct-marketing.online.
    install:
      - kind: node
        package: ldm-inbox-check-mcp@1.1.3
        bins: [ldm-inbox-check-mcp]
    emoji: "\U0001F4EC"
    homepage: https://github.com/live-direct-marketing/ldm-openclaw-inbox-mcp-skill
---

# LDM Inbox Check MCP

Use this managed OpenClaw skill to check where a specific campaign draft lands in test mailboxes before a bulk send. It requires your own Inbox Check API key. A successfully created test uses one check from that key's quota.

If the user simply wants a free test without an account or key, use the separate [guest Remote MCP setup](https://check.live-direct-marketing.online/docs/mcp#guest-integration). It connects over Streamable HTTP without installing this package. The guest workflow does not provide this skill's managed history, account operations or screenshot requests.

## Managed local setup

Use the verified tool names below with `ldm-inbox-check-mcp@1.1.3`. Supply `INBOX_CHECK_API_KEY` through your client's private configuration or secret manager. The value in this example is a placeholder, not a key.

```json
{
  "mcpServers": {
    "inbox-check": {
      "command": "npx",
      "args": ["-y", "ldm-inbox-check-mcp@1.1.3"],
      "env": {
        "INBOX_CHECK_API_KEY": "<configured private key>"
      }
    }
  }
}
```

The optional `INBOX_CHECK_BASE_URL` override is for a trusted self-hosted service. Leave it unset for Inbox Check.

## Check the actual draft

1. If the user already has a managed test token, call `tests_get({"token":"SAVED_TEST_TOKEN"})` first. Do not start another test just to retrieve a result.
2. Before a new test, call `me_get({})` to check scopes and remaining quota, then `providers_list({})` for current providers. Proceed only when the user requested a new check and is ready to test the draft.
3. Call `tests_create` once for a manual test, for example `tests_create({"recipient_email":"sender@example.test","providers":["gmail","outlook"]})`. Replace the placeholder with your actual sender and select only available providers. The legacy name `inbox_check_create` is a manual alias. If you want one provider selected by the recipient address’s mail provider, use `tests_auto_create({"recipient_email":"recipient@example.test","sender_email":"sender@example.test"})` instead. For supported webmail screenshots, first call `tests_webmail_availability({})`, confirm the user explicitly wants capture, then set `screenshots: true` only on the manual request and only with current entitlement and capacity. Leave it off otherwise. See the [OpenAPI document](https://check.live-direct-marketing.online/api/openapi.json) for other fields.
4. Save the returned token, test addresses and report URL privately. Creating the test does not send mail. Explain that the returned addresses belong to external test mailboxes. Send a draft only when the user has authorized sharing that content with those recipients. If it contains customer data or private links, use an approved test copy. Send the approved draft from the user's authorized sender, or give the addresses to the user to send. Preserve any address suffixes.
5. Poll `tests_get` for the same token. Report measured Inbox, Spam or other folder results by provider, the available SPF/DKIM/DMARC evidence, and which copies were not observed or could not be checked. If requested capture is ready, use the same test token and the returned probe identifier with `tests_webmail({"token":"SAVED_TEST_TOKEN","probeId":"RETURNED_PROBE_ID","dimension":"desktop"})`. The other supported dimension is `narrow`. An unavailable screenshot is not a placement result. Mark partial results as partial. On 429 use the indicated retry time. If create times out with unknown outcome, do not replay it automatically.

## Read the web report

Open the returned report URL to see where each detected copy landed. Inbox Check observes a detected external copy for up to 24 hours from its first confirmed placement. Report gaps as unknown. The web report is available for seven days from test creation. See an [educational example](https://check.live-direct-marketing.online/docs/example-report) without a private token.

For a new test, the service favors eligible seed mailboxes used least in the preceding 24 hours. An address can repeat. A permanent link keeps its assigned seed set while active. Webmail screenshots show the provider interface when the mailbox supports capture and the request can be served. For separate domain, DNS and website monitoring, use [monitoring](https://check.live-direct-marketing.online/monitoring). Read the [placement methodology](https://check.live-direct-marketing.online/docs/methodology?lang=en#placement-history) for the observation rules.

## Report the decision

Use a supplied campaign policy when available. The previous default 70% Inbox threshold is a preflight policy, not a delivery guarantee. Missing or partial evidence is inconclusive, not a pass. Clearly distinguish a confirmed Spam/Junk result, an authentication failure and an observation gap.

Recommend proceeding, revising the draft or pausing. Do not send the live campaign on the strength of the preflight alone. Keep report tokens and API keys out of public logs and never delete a test unless the user asks.
