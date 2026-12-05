# Interface and recovery reference

## Runnable quick start without MCP setup

Resolve <skill-dir> to this installed skill's directory, not the working directory. The helper needs Node.js 20+; install its locked dependencies once, without lifecycle scripts:

```sh
npm ci --omit=dev --ignore-scripts --prefix "<skill-dir>/scripts"
node "<skill-dir>/scripts/airnodehub.mjs" mcp tools/list
node "<skill-dir>/scripts/airnodehub.mjs" mcp list-listings '{}' > catalogue.json
node "<skill-dir>/scripts/airnodehub.mjs" mcp get-operation-details '{"operations":[{"listing":"frankfurter","operation":"getCurrency"}]}' > operation.json
```

The currency operation is a small example, not a substitute for discovering the user's actual task. Inspect operation.json's structuredContent for its live parameters, Airnode URL, expected signer and price. If still free, use those returned values:

```sh
node "<skill-dir>/scripts/airnodehub.mjs" call-free '<airnode-url>' getCurrency '{"code":"EUR"}' '<expected-address>' > currency-evidence.json
```

Read state, data and attestation from the saved file; state:verified means the helper checked the signer, signature and exact direct-envelope request locally. Parse string-valued data separately; preserve the attestation unchanged. The caller still checks source freshness and whether the result answers the question.

The mcp command supports the seven tools below and tools/list. It handles JSON/SSE, retains the complete tool result (structuredContent, isError, content and metadata), and sends no wallet, payment metadata or credentials. A priced call returns requirements; it never pays. Unlike call-free, mcp call-operation returns unverified evidence: complete the verify-attestation step before treating it as verified. A tool error is printed intact with exit code 1; inspect the saved result, not an empty chat preview. JSON arguments and projections may also be supplied as @request.json to avoid quoting large objects in the shell. All limits described below apply; the helper does not retry purchases or truncate saved results.

## MCP without a connected client

POST https://airnodehub.api3.org/mcp with Content-Type: application/json and Accept: application/json, text/event-stream. A tools/call works without an initialize handshake or session header. Parse JSON or SSE data messages according to Content-Type; inspect JSON-RPC errors and result.isError. Prefer structuredContent to parsing the human summary.

Discovery:
```json
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"list-listings","arguments":{}}}
```

A small contract lookup:
```json
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"get-operation-details","arguments":{"operations":[{"listing":"frankfurter","operation":"getCurrency"}]}}}
```

Read tools/list for current schemas. list-listings takes no arguments and supplies no prices; search-listings accepts query and limit 1–10 (empty query is a full catalogue, ignoring limit). get-listing-details takes 1–5 slugs; get-operation-details takes 1–10 listing/operation pairs. Use returned missing, unmatchedTerms and totalMatches to distinguish bad IDs, keyword misses and truncated search results.

call-operation takes listing, operation, parameters and optional responseProjection. Its current transport uses the Airnode's /api passthrough. verify-attestation understands both that binding and a direct POST envelope when given listing, operation, exact parameters and any projection. Require bound:true and no isError. Verification without a request checks only identity/integrity.

For a direct /api request instead, reconstruct the attestation from X-Airnode-Address, X-Airnode-Request-Hash, X-Airnode-Timestamp, X-Airnode-Signature and the unchanged response body. Supply verify-attestation with passthrough:{method,url,headers,body}, replacing operation/parameters. Preserve query order and declared header parameters. Use only routes in x-airnode.passthrough; do not guess a provider URL or claim x-airnode-sign=false output is attested.

## Direct envelope and the bundled free-only helper

GET the catalogue Airnode URL for its OpenAPI document. POST to that same URL with:
```json
{"operation":"getCurrency","parameters":{"code":"EUR"}}
```
This is an example; inspect its current schema and price before executing it. Success contains airnode, requestHash, timestamp, data and signature.

Additional helper commands (after the quick-start installation):
```sh
node "<skill-dir>/scripts/airnodehub.mjs" resolve '<intent>'
node "<skill-dir>/scripts/airnodehub.mjs" inspect '<airnode-url>'
node "<skill-dir>/scripts/airnodehub.mjs" call-free '<airnode-url>' '<operation>' '<parameters-json>' '<expected-address>' '[optional-projection-json]'
```
Omit the last argument when no projection is needed. inspect retains the full parameterSchema (including conditional constraints), operation descriptions, field hints and all three price maps; its legacy properties/required summaries alone are not the complete schema. call-free refuses priced operations before POST, including operation-level price hints. Its legacy needs-payment-authorisation state means “use the payment-aware host path”; it does not cancel an existing user budget. Follow [payment setup and signing](payment-policy.md) for the published SDK route, protected-wallet requirements and exact HTTP/MCP payment submission.

The helper checks the signer and exact envelope request independently. It rejects URLs outside the current official llms.txt catalogue, URL credentials/query/fragment/nonstandard ports, redirects, private/reserved IPs and DNS answers. It caps bodies at 4 MiB and supports normal public DNS connectivity, not proxy-only transports. Use a supported client for a different transport or larger response, without weakening destination checks or misreporting a local limit as provider absence.

Its envelope hash is keccak256(utf8(JSON.stringify([operation,canonical(parameters)]))), appending canonical(responseProjection) only when supplied. Canonical objects become key-sorted entry arrays recursively; keys use Unicode code-point/UTF-8-byte order, not localeCompare. Arrays keep their order. Verify EIP-191 over keccak256(encodePacked(bytes32 requestHash,uint256 timestamp,bytes dataBytes)), using unchanged data text, or JSON.stringify for legacy non-string data. A passthrough hash uses a different form: use a compatible verifier, not this envelope helper.

## Compact evidence without speculative projections

responseProjection maps aliases to RFC 6901 JSON Pointers, not JSONPath: /items/0/id, not $.items[0].id. Escape ~ as ~0 and / within a key as ~1. Root arrays need an index such as /0/id. Derive paths from the actual shape, not these examples.

Use at most 20 named fields, with distinct pointers starting with / and no ancestor/descendant overlap. An empty pointer is not supported. Include source time and units alongside the value. Keep the identical projection in verification; projected and unprojected requests have different hashes.

Projection reduces response context, not the upstream retrieval or automatically its price. A syntactically valid path that is missing can fail after a paid upstream success. If paths are uncertain, narrow the provider query and retain one unprojected result; inspect that copy locally before paying for another shape.

## Recovery decision guide

- Bad slug/operation or parameter: inspect get-operation-details and its missing results. Correct only the identified mismatch. An error may include the needed contract already.
- Upstream rejection of an optional value: compare the error with provider documentation. Omit the optional value only if doing so preserves the requested meaning; do not invent another enum. Report a contract mismatch separately from absent data.
- Missing projected field: inspect saved data if available; otherwise use a suitably bounded unprojected request within the existing budget. Record the earlier charge; repeated guessed paths can each cost money.
- Upstream 401/403: report the listing's provider-access problem; the caller supplying another guessed credential or parameter will not fix it. Use an allowed alternative and disclose it.
- Unsigned 402 versus a post-payment/facilitator error: follow [the payment failure guide](payment-policy.md). The first is a normal quote; the latter needs reserved exposure and diagnosis, not repeated signing or an assumed wallet top-up.
- 429 or transient discovery/network error: use a bounded retry/backoff, then an allowed alternative or a clear limitation. A signed payment already sent requires the payment-policy checks before retrying.
- Oversized/truncated body: distinguish the client's limit from an Airnode/upstream limit. Prefer provider filters/pagination; a projection still fetches the upstream body. Retain partial/error evidence and possible charges.
- Valid signature but error data, stale data or wrong source type: treat as a data-quality failure, not a successful answer.
- Signer/hash/signature mismatch: retain evidence and stop using that response as verified. Do not select the expected signer from the failed response.

Sources: [MCP](https://airnodehub-docs.api3.org/api-consumers/mcp), [HTTP interface](https://airnodehub-docs.api3.org/airnode/http-interface), [attestation](https://airnodehub-docs.api3.org/airnode/attestation).
