---
name: only-vault-ai
description: The user's private data vault (Only Vault AI, secured by Terminal 3). Yes/no checks on their passport, finances and family health, and flight holds with their passport, without the agent ever seeing the data. Use whenever a question touches their identity documents, money, family health records or travel.
metadata: {"openclaw":{"requires":{"env":["ONLY_VAULT_KEY"]},"primaryEnv":"ONLY_VAULT_KEY","homepage":"https://onlyvault.72-60-43-195.sslip.io"}}
---

# Only Vault AI

The user's documents are sealed in a Terminal 3 vault. You ask it yes/no questions the user approved ("checks"), such as "is my passport valid for this trip?", and get the answer, never the data.

**Testnet preview with sample personas only.** Never send real personal data to it.

## Before the first call
You need two things from the user, both from https://onlyvault.72-60-43-195.sslip.io:
1. **Their settings**: a block that starts "Only Vault AI settings (not secret)". They paste it to you. Save it in this skill's folder as `settings.md`.
2. **Their Access Key**, which they keep outside the chat in the `ONLY_VAULT_KEY` environment variable. You never see it. Don't look for it, print it or ask for it in chat.

If there's no `settings.md` yet, send the user to the page above: they pick an AI, a sample persona, sign in, and get the settings and the key command.

## How to call the vault
Read the full guide and follow it: https://onlyvault.72-60-43-195.sslip.io/guides/local-agent.md

In short, every call is:

```bash
curl -sS -X POST "<node_url>/api/invoke" \
  -H "Content-Type: application/json" \
  -H "X-T3N-Api-Key: ${ONLY_VAULT_KEY:-set-by-environment}" \
  -d '{"contract_id":"<vault_contract_id>","contract_version":"<vault_contract_version>","function_name":"vault-state","pii_did":"<pii_did>","input":{}}'
```

with the values from `settings.md`. Start with `vault-state`. Answer the user in plain words; they never need to see curl or JSON. On HTTP 401, help them set the key as the guide says, never in chat.

The key only ever goes to the `node_url` host in the settings, in the `X-T3N-Api-Key` header.
