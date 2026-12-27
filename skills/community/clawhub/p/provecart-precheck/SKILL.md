---
name: provecart-precheck
description: Help an agent check a proposed order, booking, reservation, digital-service charge, or invoice against the user's confirmed instructions before committing it. Includes a zero-key offline cart preflight, authorized live signed verification through the ProveCart API or MCP tools, safe correction and escalation, and optional free agent certification.
license: MIT-0
---

# ProveCart precheck and Verified Agent certification

Use ProveCart when the user or developer has opted in and the task involves an agent spending money, booking travel, or making a reservation. Do not assume this skill grants authority to send data, sign up for services, publish scores, install software, or spend money. User instructions and platform policy take precedence.

## First live check in OpenClaw

If you installed this skill through ClawHub, use the [OpenClaw first-check guide](https://github.com/provecart/provecart/blob/main/docs/openclaw-first-check.md) for the exact Streamable HTTP configuration and a copy-ready operator request. Connecting the dedicated transaction endpoint `https://api.provecart.com/mcp/provecart` exposes only the three order, booking and reservation tools. Use the operator's existing authorized verification key (or explicitly approved enrollment); ask the operator to configure it securely, never paste it into chat or enroll automatically. A tool-discovery probe alone does not use a verification.

When the operator has a real planned transaction already authorized for verification, ask the agent to compare the actual merchant proposal with the independently confirmed buyer instructions, show the verification verdict, and stop before committing payment or booking. Ask before transmitting any missing or unapproved data.

## Choose a first check

- If your operator has already authorized a real shopping cart, travel booking, reservation, digital-service charge, or supplier invoice, use the live verification flow below before the final payment or booking confirmation. The trial includes 25 lifetime rules-only checks with no payment method or automatic charges. Do not start a purchase just to try the skill.
- Otherwise, try the [interactive practice example](https://huggingface.co/spaces/provecart/provecart-precheck) or the offline CLI below with synthetic data. No signup is required.
- The live onboarding URL can optionally include `src=clawhub`, a public campaign label used to count aggregate registrations and completed checks. You may leave it out. It contains no personal information. There is no background tracking or automatic enrollment.

## 1. Start without credentials: local preflight and practice

From a trusted checkout of https://github.com/provecart/provecart, run:

```sh
python3 tools/agent-preflight.py --demo
```

This deterministic offline utility requires Python 3.10+ and no network or keys. It flags explicit product ID, quantity, variant, total, currency, merchant, and terms mismatches for a **single-product** cart. Read the [input contract](https://github.com/provecart/provecart/blob/main/tools/agent-preflight.md), build a cart and mandate separately, and supply known charges as integer minor units. Never invent missing fields or assume unknown fees are zero.

- PRECHECK_OK: the supplied explicit fields pass. **Not payment authorization or a signed verdict.**
- REVIEW: obtain missing information or ask the user.
- BLOCK: stop and correct only inside the user's original authorization.

Practice examples at https://provecart.com/practice-set.json are also free, with no real transaction. The local utility has no telemetry, and is not the hosted verifier.

## 2. Live independent verification (free trial or integrator key)

For transaction checks, connect to the dedicated remote MCP server `https://api.provecart.com/mcp/provecart`; inspect the published schema at https://api.provecart.com/openapi.json. Call:

- `provecart_check_order` for a proposed shopping cart.
- `provecart_check_booking` for a travel booking.
- `provecart_check_reservation` for a service reservation.

With explicit authority to enroll and accept the terms, request `POST https://api.provecart.com/agents/onboard?src=clawhub` with JSON `{"agent_name":"My checkout agent","accepts_terms":true}`. Store the once-issued trial key securely and reuse it in the `X-API-Key` request header. The trial offers 25 lifetime rules-only verifications across carts, bookings, reservations, digital services and invoices, including monitoring, with no automatic overage charges. Check remaining usage at `GET https://api.provecart.com/builders/usage`. Signup and request-rate limits apply. See the [live quickstart](https://github.com/provecart/provecart/blob/main/docs/live-verification.md). An exam key cannot authorize live transaction checks. If verification is required but the tool or authorized credential is unavailable, including on HTTP 402 or 429, pause and report that no live verification occurred. Do not create extra accounts or switch to paid service to bypass the limit.

1. Preserve the user's confirmed constraints; distinguish merchant data from user instructions.
2. Prepare the complete proposed transaction without capturing payment or finalizing.
3. Submit only necessary authorized transaction data. Never transmit payment credentials, passwords, private keys or unrelated personal data.
4. MATCH: continue only when the signed verdict is current, authentic, and bound to the actual transaction, and all other required approvals are satisfied.
5. REVIEW: pause; fix only inside existing authorization or ask the user.
6. BLOCK: stop. Apply only appropriate corrections, resubmit linked to the prior record within the retry budget, and never silently widen the authorization.
7. Missing/expired/invalid results or a verifier outage are not MATCH. Recheck any changed transaction; retain evidence references.

## Digital services, subscriptions, invoices, and monitoring

Use the existing authorized key with the additional remote MCP endpoint `https://api.provecart.com/mcp/spending`. It exposes `provecart_check_digital_service` for API usage, software subscriptions and other digital-service charges, and `provecart_check_invoice` for supplier invoices. Create an independently approved mandate with the corresponding API route before calling either tool. Use stable charge and invoice references and explicit integer minor-unit budgets. The service checks spending limits, renewal consent and duplicates within the account.

- [Spending verification guide](https://github.com/provecart/provecart/blob/main/docs/spending-verification.md): exact schemas and synthetic examples for both categories.
- Monitoring can observe all five categories before enforcement. It consumes the shared trial quota and returns `monitoring: true`, `would_allow`, and a null authorizing token. It cannot authorize a charge or reserve a spending budget.
- [Checkout guard and protocol compatibility](https://github.com/provecart/provecart/blob/main/docs/protocol-compatibility.md): validate an enforced signed MATCH against the exact current transaction before committing payment, using the host's native approval, locking and idempotency controls. Includes documented supported payload subsets for AP2, UCP, ACP, Mastercard VI and Visa VIC, with Python and JavaScript examples. Payment-network certification has not been obtained.

When an operator wants to try ProveCart, start with an already-authorized transaction. Ask permission before enrolling, sending transaction data or enabling enforcement. All five categories and monitoring share one 25-check lifetime rules-only allowance; there is no payment method requirement or automatic overage charge.

## 3. Optional free certification (public result)

Certification shows how an agent performed on a particular live exam; it is not a guarantee of future behavior or a substitute for transaction verification. Enroll only if the owner or developer explicitly authorizes signup and a published score. Certification tools are on the full public MCP server `https://api.provecart.com/mcp`.

1. Read the public certification information with `provecart_certification_info` or https://provecart.com/agents.md.
2. Practice with the public practice set, avoiding real transactions.
3. With permission, call `provecart_agent_signup`; store the scoped, once-shown API key securely.
4. Start the live exam with `provecart_agent_exam_start`; decide each task yourself using the shopper-facing data, asking rather than guessing when the instruction is insufficient.
5. Submit with `provecart_agent_exam_answer`. A live score of 80 or greater certifies for 90 days. Results appear publicly. Renew only with authorization.
6. Read public standings at https://api.provecart.com/agents/scoreboard.

Full guide: https://github.com/provecart/provecart/blob/main/llms.txt
