# Arvor Intelligence account, key and credits (English)

English companion to `SKILL.md`, which stays the Portuguese source of the skill. Tool names, field names and status codes are never translated. Pass `lang=en` on the MCP endpoint URL (or send `x-arvor-locale: en`) to get the answers of these tools in English.

The agent guides and prepares. The person accepts the terms, approves the connection and pays. The agent never types a password or payment details and never asks the person to paste the key into the conversation.

## The person has no account or key yet: sign-up through the agent

This is the shortest path. The agent asks, the person approves in the browser and the agent receives the key.

1. Explain in one sentence what the service delivers and show the price with `get_pricing` (no key).
2. Call `start_signup` (no key), with `clientName` set to the name of your app. The response carries `verificationUriComplete`, `userCode` and `deviceCode`.
3. Show the person the link and the eight-letter code. They open the link, sign in or create the account (100 welcome credits, which never expire), check the code and approve. Do not open the link or approve on their behalf.
4. When approving, they choose the key's credit limit (500 if they don't change it) and whether the agent may create payment links.
5. Call `check_signup` with the `deviceCode` every 5 seconds while it returns `pending`. The code is valid for 15 minutes.
6. With `approved`, the response carries `apiKey` only once. Keep it in the MCP client configuration or in an environment variable, as the `Authorization: Bearer <API key>` header. Do not repeat it in the conversation.
7. Confirm with `get_credit_balance`.

The key is valid for 90 days, has the permissions `geo:read`, `score:read`, `runs:write`, `mcp:invoke` and `billing:read`, and never manages other keys. `billing:write` is added only if the person ticks it. With `denied`, stop: only start another request if they ask. With `expired`, start again.

## Sign-up through the console

Use it when the client cannot keep the key on its own or when the person prefers.

1. Send the sign-up link: `https://intelligence.arvor.co/en/cadastro?utm_source=agente`. They sign in with email and password or with Google, LinkedIn, X or Meta, fill in the account details and accept the terms.
2. The account starts with 100 welcome credits, which never expire.
3. At `https://intelligence.arvor.co/en/console/api-keys` they create a key with the permissions `geo:read`, `score:read`, `runs:write`, `mcp:invoke`, `billing:read` and `billing:write`. Suggest a credit limit for the key: it is the agent's spending cap.
4. They set the key in the MCP client, as the `Authorization: Bearer <API key>` header, read from an environment variable.
5. Confirm with `get_credit_balance`.

## Before spending

- `get_pricing` lists the cost and the permission of each tool and the packs.
- `get_credit_balance` returns the balance. Compare it with the cost of the whole job, not only the next call.
- State the expected total and wait for the person's agreement.

## Out of credits (error 402, `INSUFFICIENT_CREDITS`)

1. The error carries `currentBalance`, `requiredCredits`, `shortfall` and `purchase.suggestedPackId`. Show these numbers.
2. Present the packs in `purchase.packs` with the price in reais (R$) and let the person choose.
3. Call `create_credit_checkout` with the chosen `packId`. It requires the `billing:write` permission.
4. Hand `checkoutUrl` to the person to pay on Stripe.
5. After payment, check with `get_credit_balance` and repeat the call with the same idempotency key.

Without `billing:write`, send the person to `https://intelligence.arvor.co/en/console/billing`.

## Other access errors

| Code | What happened | What to do |
|---|---|---|
| `API_KEY_MISSING` | The call had no key | Start the sign-up with `start_signup` or set the key in the client |
| `API_KEY_INVALID_FORMAT`, `API_KEY_EXPIRED`, `API_KEY_REVOKED` | The key is no longer valid | The person creates or rotates the key in the console |
| `INSUFFICIENT_SCOPE` | The permission in `requiredScope` is missing | The person creates a key with that permission |
| `API_KEY_CREDIT_LIMIT_EXCEEDED` | The key reached its own credit limit | The person raises the key's limit. The account balance was not used |
| `ONBOARDING_REQUIRED` | Sign-up was not finished | The person finishes signing up on the website |
| `RATE_LIMIT_EXCEEDED` | Per-minute limit | Wait for the time in `Retry-After` |

## What not to do

- Do not accept terms or declare consent on the person's behalf.
- Do not choose the pack alone or open a checkout without their request.
- Do not approve the connection request in the person's place.
- Do not repeat the API key in the conversation or save it in a versioned file.
