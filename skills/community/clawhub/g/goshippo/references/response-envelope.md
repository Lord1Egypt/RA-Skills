<!--
  ⚠️  DO NOT EDIT, auto-generated from skills/shippo/references/response-envelope.md by scripts/build-clawhub-bundle.js
  Edits here will be overwritten on the next sync.
  To change this content, edit the canonical source and re-run the sync script.
-->

# Response Shape

What the hosted Shippo MCP at https://mcp.shippo.com returns from `shippo_read_execute_tool` and `shippo_write_execute_tool`. There is no wrapper around the answer: no `ContentType`, `StatusCode` or `RawResponse` keys, and no payload key to look for.

## Success

The result is the Shippo API response for the operation you ran, the plain Shippo object (for example a shipment, a transaction or a list page). Read its fields directly. If the payload is not a JSON object (for example a bare list or value), the structured result wraps it as `{"result": <payload>}`.

## Failure

A failed call comes back as a tool error: the tool result has `isError: true` and a text message instead of a Shippo object. Usually the text is the server's own explanation in a `[shippo-mcp] ...` block, sometimes after the line `An internal error occurred. Please retry later.` Treat that line as something in the request to check, not as a reason to retry. An argument the schema rejects reads `Parameter validation failed: ...`; one the operation does not take is refused by name. Some failures carry Shippo's HTTP status, as `API request failed with status: 404 - {"detail":"Not found."}`. See [error-reference.md](error-reference.md#tool-errors-on-the-hosted-mcp) for what each one means and what to do.
