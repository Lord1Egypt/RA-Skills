---
name: mcp-middleware-audit-checker
description: Use when an MCP server or client adopts the MCP Python SDK 2.4 middleware (client middleware functions, server MethodMiddleware hooks, OutgoingMiddleware) and the interception layer is about to be trusted: checks that the requests inspected are the requests executed, that rejections are logged with reasons, and that no middleware silently mutates tool arguments, metadata, or results. Verification only; it does not write middleware.
version: 1.0.0
license: MIT-0
compatibility: Requires read access to the middleware code under review and, for the execution-comparison pass, a staging endpoint where probe requests can be run and both the middleware's log and the handler's received requests captured. No production traffic, no credentials.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: MCP 2.4 middleware interception honesty
  news-keyed: MCP Python SDK v2.4.0 release, 2026-12-18
---

# MCP Middleware Audit Checker

SDK 2.4 gives both sides of an MCP connection a middleware layer: client middleware functions that can inspect, change, or reject requests, typed server hooks on MethodMiddleware such as on_call_tool and on_list_tools, and OutgoingMiddleware for the notifications and requests a handler sends back. Middleware is where policy lives: logging, metadata, user confirmation before a tool runs. It is also the one place in the stack designed to stand between what was asked and what happens, which makes its honesty a checkable property rather than a hope. This checker audits that property: the layer must see what executes, say what it rejects, and change nothing silently.

## What a middleware layer claims

- Every request of the kinds it covers passes through it, in a known order, on both the client and the server side where it is installed.
- What it logs or approves is the request as the handler will receive it, not an earlier or later version of it.
- A rejection is an event with a reason, visible to whoever operates the system and answerable to whoever was rejected.
- Any change it makes to a request or a result is a deliberate, declared part of its function (adding a conversation identifier is the release's own example), never a side effect nobody wrote down.

## Failure modes this checker watches

### Inspected here, executed there
Middleware composed in an order where a later layer, or the transport, transforms the request after inspection: arguments normalized, defaults filled, URIs rewritten. The audit log certifies a request the handler never saw, and the handler executed one nobody certified.

### The silent mutation
A middleware that edits tool arguments or results in place without logging the edit: a path rewritten, a field dropped for tidiness, a result trimmed. Each edit may be defensible; unlogged, it is indistinguishable from tampering, and it makes every other record the system keeps unreliable.

### The rejection with no reason
A hook that returns an error or drops a request without recording which rule fired and why. Users experience a wall, operators experience a mystery, and a misconfigured rule can reject legitimate work indefinitely with no signal anywhere.

### The bypass around the layer
Paths that reach the handler without crossing the middleware: a second route into the server, a custom route added for health checks that also serves tools, a direct low-level handler registered beside the middleware-wrapped one. Coverage claimed at 100 percent and standing at less.

### The outgoing blind spot
Server middleware audits inbound calls while the handler's own outbound requests and notifications to the client (sampling, elicitation, progress) flow through no OutgoingMiddleware at all. Half the conversation is inspected and the record reads as if it were the whole.

## Procedure

1. Inventory the layer: every middleware function and hook, its position in the chain, the request kinds it claims to cover, and every declared mutation it performs.
2. Probe execution equivalence in staging: send requests whose arguments carry detectable markers; capture what the middleware logged and what the handler received; compare them field by field, including metadata added along the chain.
3. Probe rejection: trigger each rejection rule and confirm an error reaches the caller and a log record exists naming the rule and the reason.
4. Probe mutation: for each declared mutation, confirm the change appears in the handler's view and in the log; then send requests designed to expose undeclared mutation (extra fields, boundary values, encoded URIs) and diff inspected against executed again.
5. Map the bypass surface: enumerate every route and handler registration that can reach a tool, and confirm each crosses the layer; enumerate the handler's outbound request kinds and confirm OutgoingMiddleware coverage or a stated decision to leave them uncovered.

## Verdict form

`MIDDLEWARE-AUDIT: PASS` or `MIDDLEWARE-AUDIT: FAIL <mode> layer=<client|server|outgoing> request=<kind> detail=<the divergence>` or `MIDDLEWARE-AUDIT: UNVERIFIABLE <missing input>`.

## Worked example

A server adds a MethodMiddleware hook that logs every tool call for audit, and a second hook that fills default argument values before the handler runs. The probe pass shows the audit log recording calls without the defaults the handler actually executed with, because the logging hook sits earlier in the chain than the defaulting hook: inspected here, executed there, in the system's own composition. The hooks are reordered and the log line is amended to record the post-default arguments, and the audit trail becomes a record of what ran instead of what was asked. Nothing in either hook was malicious; the dishonesty was structural, which is why it took a checker rather than a code review to find it.

## Limits

- The execution-comparison pass runs in staging against probe requests. Middleware whose behavior depends on production-only state (live user sessions, real authorization decisions) is audited for structure and logging, and its staging verdict names that boundary.
- The middleware APIs are provisional in SDK 2.4 and may change in a 2.x minor release; the checker audits the layer as built, and its inventory step records the API surface it found.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "mcp-middleware-audit-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
