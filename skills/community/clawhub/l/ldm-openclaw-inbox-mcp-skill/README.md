# Inbox placement testing for OpenClaw

Use this OpenClaw skill to check which mailbox folder received your draft. Open the web report for results by provider, follow detected copies for up to 24 hours, and request real webmail screenshots when your key and provider support them. The local MCP client uses a free account key. Each test you create counts against its quota.

[Read the Inbox Check MCP setup guide](https://check.live-direct-marketing.online/docs/mcp?utm_source=github&utm_medium=referral&utm_campaign=inbox_placement&utm_content=openclaw_readme)

## Choose a connection

| What you need | Where to start |
| --- | --- |
| Managed testing in OpenClaw with your existing account and key | [Published OpenClaw skill on ClawHub](https://clawhub.ai/live-direct-marketing/skills/ldm-openclaw-inbox-mcp-skill) and the local setup below |
| A free test without an Inbox Check account, key or local package | [Guest Remote MCP](https://check.live-direct-marketing.online/docs/mcp#guest-integration) or the [downloadable guest skill](https://check.live-direct-marketing.online/skills/inbox-placement/SKILL.md) |

## Connect a local client to the verified npm release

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

Keep your key in your client's private settings. Use `me_get` for scopes and quota and `providers_list` for availability. For a new manual test, use `tests_create` with the actual sender as `recipient_email` and your chosen providers. The returned addresses belong to external test mailboxes. Use a draft approved for sharing with them. If it contains customer data or private links, use a test copy or confirm permission before sending. Use `tests_get` with the same token or open the web report. For an existing token, read the result without creating a new test. Creating a test does not send your campaign.

See [SKILL.md](SKILL.md) for the full workflow and [Inbox Check API docs](https://check.live-direct-marketing.online/docs?lang=en) for current request fields and limits.

See an [educational example report](https://check.live-direct-marketing.online/docs/example-report) before creating a test.

## What you can see

- **Web report by provider.** See the measured folder and available SPF, DKIM and DMARC results for each received copy. The private report link is available for seven days from test creation.
- **Real webmail screenshots.** In the browser test, request a screenshot of the real mailbox interface on supported providers when capture is available. Managed screenshot requests also depend on your key's access. Guest MCP has no screenshot tool. [Screenshot methodology](https://check.live-direct-marketing.online/docs/methodology?lang=en#webmail-methodology)
- **The same copy for up to 24 hours.** Hourly checks are scheduled from first confirmed detection of each eligible external copy, without resending the email. The report shows folder changes and leaves gaps when a check cannot confirm placement. [Placement history](https://check.live-direct-marketing.online/docs/methodology?lang=en#placement-history)
- **Rotating test addresses.** For a new test, Inbox Check selects one eligible address per available provider, favoring mailboxes assigned least often in the previous 24 hours. A single eligible mailbox can repeat. A permanent test-address link keeps its set while those mailboxes remain active.

## Check a sending domain

Run a [free one-time check of DNS, mail and website status](https://check.live-direct-marketing.online/domain-monitoring?lang=en). To monitor changes separately from the inbox test, set up domain monitoring and confirm your email. The default schedule checks about every six hours.
