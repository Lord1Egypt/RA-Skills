# Webhook intake (optional; prerequisites, not deployment instructions)

Local offline parsing is sufficient. Do not expose an agent to a raw webhook.
For SNS HTTP(S) notifications, a separate trusted receiver must verify the original signed message using a maintained SNS verifier, including certificate origin/trust, and enforce the operator-configured topic, account, partition and region. A matching JSON field, HTTPS alone, or a bearer token for the agent endpoint does not prove SNS signed this delivery. For EventBridge use a separately authenticated, authorized route bound to the expected rule and source; source labels in a JSON copy are not route evidence.

Reject or quarantine unverifiable deliveries before routing, including unexpected subscription controls; do not fetch a URL or use a token supplied by the body to administer a subscription. An authorized human can reconcile the expected subscription in the trusted AWS administration interface. Do not log tokens, payload links or whole messages.

The receiver should limit body size before parsing, reject ambiguous JSON (including duplicate keys), check freshness and duplicates, retain an access-controlled original and record per-delivery processing results. Separate receipt from successful routing: make invalid input, partial batches and downstream failure visible for retry or review. If required controls are absent, stay offline. None of these ingress controls is installed by this skill.

Only provide approved structured fields across a separately authorized downstream boundary; never render arbitrary alerts as agent instructions. Do not grant the parser cloud, messaging or remediation tools.
