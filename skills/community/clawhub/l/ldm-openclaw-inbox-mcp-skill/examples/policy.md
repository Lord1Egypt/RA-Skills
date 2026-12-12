# OpenClaw Policy

Use this policy with the [pinned local config](openclaw-mcp.json) for `ldm-inbox-check-mcp@1.1.3`:

```text
Before a bulk send, run one inbox placement preflight if the user requests it.

Check scopes and quota with me_get, then read the current provider list with providers_list.
Use tests_create once with the approved sender as recipient_email and the selected available providers.
The returned addresses belong to external test mailboxes. Confirm the draft and recipients are approved for sharing. For customer data or private links, use an approved test copy. The user or their explicitly authorized sending service sends the copy.
Read that same test with tests_get. A waiting, not-received or unknown row is not Spam. Mark missing or partial observations as inconclusive.
A screenshot needs an explicit request, a key with permission and current provider capacity. Guest MCP cannot request screenshots.

Apply the user's supplied preflight policy only to measured evidence. A threshold such as 70% is a private policy, not a delivery guarantee. Explain the confirmed folders, available authentication results and observation gaps. Do not start a live campaign based only on the test or treat an inconclusive result as a pass.
```

## Suggested Providers

- Fast default: Gmail + Outlook
- US/EU B2B: Gmail + Outlook + Yahoo + iCloud
- Russia/CIS: Gmail + Outlook + Mail.ru + Yandex
- Broad audit: providers returned by `providers_list` within the key’s scope
