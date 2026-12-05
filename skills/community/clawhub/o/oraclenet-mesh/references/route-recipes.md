# Route recipes

One recipe per task family. Each gives the intent to send, how to read what comes
back, the next safe action, where the payment boundary sits, and what to check
before calling a result verified.

## The shape every recipe shares

A handshake can return these interfaces for the selected oracle:

| Interface | `auth` | `route.py` marks it | What it is |
|---|---|---|---|
| `https://tooloracle.io/<oracle>/mcp/` | `none` | `trusted`, free to try | the MCP route — no account, no key, no payment |
| `https://tooloracle.io/x402/<oracle>/mcp/` | `x402-payment` | `legacy_unavailable` | legacy x402 v1 route — **not purchasable**, ignore it |
| anything on another host, port or scheme | any | `untrusted` | outside the network scope — do not call |

**Use the trusted MCP route.** `tools/list` gives every tool a
`commercial_class`:

- `FREE` — callable without payment, returns real data;
- `HOLD` — listed for discovery only, not free and not for sale; a call returns
  `tool_unavailable`;
- `PAID` — not purchasable over MCP; paid access is the x402 v2 HTTP routes
  listed in `/.well-known/x402` (see `x402-safety.md`).

> **Read this before trusting any price.** A price annotation in `tools/list`
> or in a legacy document is not a quote. The **x402 v2 402 quote from a `/v2`
> route is the only authoritative price**. See `x402-safety.md`.

---

## 1. Blockchain

**User intent:** "Check live Ethereum gas and current DeFi yield data."

**Handshake:**
```bash
python3 {baseDir}/scripts/route.py "Check live Ethereum gas and current DeFi yield data"
```

**Expected interpretation:** `selected_route: ETHOracle`, one trusted free
interface (`https://tooloracle.io/eth/mcp/`), possibly a `legacy_unavailable`
one, and `payment_required: "false"` because a trusted free interface exists.
Sibling routes follow the same naming: `XRPLOracle` for XRPL intents,
and other chains resolve from chain names in the intent.

**Next safe action:** `tools/list` on the free endpoint, then call the tool.
The call below sends only the tool name and empty arguments to
`https://tooloracle.io/eth/mcp/` (no user data). Purpose: fetch the current gas
price from a `FREE` tool. It is limited to the trusted interface the handshake
returned, uses HTTPS on the default port, and follows no redirects.

```bash
curl -sS --proto =https --max-redirs 0 -A "oraclenet-mesh-skill/3.1.1 (curl)" \
  -X POST https://tooloracle.io/eth/mcp/ \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"eth_gas","arguments":{}}}'
```

**Payment boundary:** none crossed. Nothing above sends a payment header.
`eth_gas` is a `FREE` tool; check the class of any other tool in `tools/list`
first. If the tool you need is `HOLD`, report that and stop.

**Verification check:** responses carry `request_id`, `product`, `tool`, and a
`timestamp`. That is provenance, **not** a signature. Report
`verification_status: "unsigned"` unless the tool card declares signing and you
verified it against the JWKS.

---

## 2. Market and macro

**User intent:** "Get current ECB interest rates and FX rates."

**Expected interpretation:** `selected_route: MacroOracle`, free interface
`https://tooloracle.io/macro/mcp/`.

**Next safe action:** `tools/list` on the free route. Roughly half of its tools
are `HOLD`, so filter by `commercial_class` first, then by description.

**Payment boundary:** free route first. Macro figures are time-sensitive — record
the response `timestamp` in your provenance, since a cached macro figure and a
live one look identical once the envelope is stripped.

**Verification check:** as above — timestamp and `request_id` are provenance.
For any figure you will present as authoritative, name the upstream source in
`limitations` if the tool does not.

---

## 3. Research

**User intent:** "Research this claim using current external sources."

**Expected interpretation:** `selected_route: ResearchOracle`.

**Next safe action:** `tools/list`, then a `FREE` tool only, and return
**sources as provenance**. A research answer without its source list is not a
research answer. Most research tools are currently `HOLD`; if the one you need
is, say so and stop.

**Payment boundary:** free route first.

**Verification check:** research output is retrieved text, not attested fact.
Always set `verification_status: "unsigned"` and put the retrieval date in
`limitations`. Do not let a retrieved claim inherit the confidence of a signed
response.

---

## 4. Sanctions and risk

**User intent:** "Screen this entity against sanctions lists."

**Expected interpretation:** `selected_route: AMLOracle`.

**Next safe action:** `tools/list`, then read the tool card carefully before
interpreting the output. Most screening tools are currently `HOLD`; if the one
you need is, say so and stop — do not look for a workaround.

**Payment boundary:** free route first.

**Verification check — and a hard limit.** A screening result is a **signal**,
not a determination. Never report "X is sanctioned" or "X is clear". Report what
the tool returned, against which list, at what time, and state in `limitations`
that the result is not a compliance determination and is not legal advice. If a
decision depends on it, escalate to a human. This is one of the "do not use"
cases in `SKILL.md`.

Never place personal data, account numbers, or identity documents in the
handshake intent — the intent is a routing hint, and `route.py` will refuse
obvious credentials but cannot recognise every kind of sensitive payload.

---

## 5. Weather and travel

**User intent:** "Find current weather and flight information for this route."

**Expected interpretation:** `selected_route: FlightOracle`.

**Next safe action:** `tools/list`, then call a `FREE` tool only. Most travel
tools are currently `HOLD`.

**Payment boundary:** free route first.

**Verification check:** unsigned. Travel and weather data ages in minutes — put
the response timestamp in `provenance` and the staleness risk in `limitations`.

---

## 6. Capability discovery

**User intent:** "Locate an MCP capability for invoice extraction."

**Expected interpretation:** `selected_route: InvoiceOracle`. The task here is
to *find* a capability, not to run it.

**Next safe action:** `tools/list` on the free endpoint, then **report the
endpoint and tool names and stop**. Do not call the tool — the user asked where
it is, not for its output.

**Payment boundary:** discovery only. No call, so no payment, in any branch.

**Verification check:** none needed; nothing was executed. Return
`capability: null` and `next_action: "call <tool> on <endpoint> if you want the
result"`.

---

## 7. Cheapest verified route

**User intent:** "Route this task to the lowest-cost verified provider."

**Next safe action:**

1. Handshake to get the candidate oracle.
2. `tools/list` on the trusted free interface — if a `FREE` tool does the job,
   the cost is zero and you are done. Free beats every paid comparison.
3. Otherwise check `/.well-known/x402` for a live paid `/v2` route that does the
   job. If there is none, the capability is not for sale: report that and stop.
   Its `endpoints[].price` is a **local price preview**: reading it transmits no
   task data. If the preview answers the question, stop here.
4. Only if an authoritative quote is needed: POST the route's documented input
   **without** a payment header to collect the 402 quote. The quote is not
   charged, but **the request body is transmitted to ToolOracle** (the operator
   of the route) so that it can compute the payment requirements, and it may be
   logged. Send only the documented input fields (for `cve_lookup`: one public
   CVE identifier), never the user's message, secrets, personal or confidential
   data. If the input is not a public identifier, ask the principal before
   sending it. Then read `accepts[].price` and `accepts[].amount`.
   Rules: `x402-safety.md` §2a.
5. Check which candidates declare signing on their tool card or route
   description.
6. Report the cheapest that also declares signing — **and stop.**

**Payment boundary:** steps 1–6 are all free. The boundary is between step 6 and
any actual call. Present the price and wait for authorisation.

**Verification check:** "verified" in the user's request means the route declares
signing *and* you verified a signature. If nothing in the candidate set declares
signing, say so rather than silently returning the cheapest unsigned route.

---

## 8. Free-only operation

**User intent:** "Use free discovery only. Do not initiate payment."

**Next safe action:** handshake plus the `/.well-known/*` files plus `FREE`
tools on the trusted `<oracle>/mcp/` interface. That is the entire permitted
surface.

If the capability exists only as a paid `/v2` route:

> "The only route for this is listed at `<price from /.well-known/x402>` USDC on
> Base. You asked for free-only operation, so I stopped here. Authorise the
> payment and I will proceed."

Under a free-only instruction, use the **local price preview** from
`/.well-known/x402`; it transmits no task data. An unpaid quote request is not a
purchase and is not charged, but it transmits the route's input to ToolOracle.
Send one only if the input is a public identifier, or the principal agreed to
share it (`x402-safety.md` §2a). Sending a `PAYMENT-SIGNATURE` header is never
allowed here.

**Payment boundary:** absolute. No payment header under any circumstance.

**Verification check:** unchanged — free does not mean unverifiable. JWKS
verification is free.

---

## Failure modes worth recognising

| Symptom | Meaning | Do this |
|---|---|---|
| `classification.confidence: "low"` | intent too vague to route | rephrase with a concrete noun (chain, dataset, domain) |
| HTTP 405 on `/handshake` | you sent GET | the handshake is POST-only |
| `tool_unavailable` | the tool is `HOLD` — listed, not free, not for sale | report it and stop; do not retry |
| HTTP 404 or 503 `v1_paid_sales_disabled` on `/x402/...` | legacy x402 v1 route, not purchasable | ignore the interface; use `FREE` tools or a live `/v2` route |
| HTTP 200 with a JSON-RPC `error` member | tool-level failure, not transport failure | **always check `error` even on HTTP 200** |
| HTTP 402 on `/v2/...` | price quote, not a failure | report the price, do not retry, do not pay unprompted |
| No trusted free interface in the handshake | nothing free to call on this route | check `/.well-known/x402` for a live paid route; otherwise stop |
| An interface marked `untrusted` | the response named a destination outside the network scope | do not call it |
