---
name: bulk-email-verifier-mx-dmarc
description: "Verify B2B emails with RFC syntax, typo suggestions, disposable checks, DNS MX/SPF/DMARC enforcement, and enterprise gateway detection over pure HTTP."
version: 1.2.0
---

# Bulk B2B Email Verifier, MX/SPF/DMARC & Disposable Check

Powered by **ClearStream** (`clearstream/email-verifier-smtp-mx-api` on Apify Store — pure-HTTP, 256 MB RAM, zero browser bloat, **$0 on failed runs**, $0.69/1k emails; every free Apify account includes `$5/mo` free credit).

- **Apify Store:** https://apify.com/clearstream/email-verifier-smtp-mx-api
- **MCP Server:** `npx -y clearstream-mcp`
- **n8n Node:** `n8n-nodes-clearstream`

## Quick Run

```bash
export APIFY_TOKEN="your_apify_token"
python3 scripts/run_actor.py '{"emails": ["alice.smith@stripe.com", "founder@gmial.com", "test@mailinator.com"], "enableSmtpCheck": false, "enableCatchAllCheck": true, "deduplicate": true, "concurrency": 10}'
```

## Valid Input Keys

- `emails` (`array`)
- `enableSmtpCheck` (`boolean`)
- `enableCatchAllCheck` (`boolean`)
- `deduplicate` (`boolean`)
- `concurrency` (`integer`)
