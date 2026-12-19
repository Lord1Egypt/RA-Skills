<!--
  ⚠️  DO NOT EDIT, auto-generated from skills/shippo/references/error-reference.md by scripts/build-clawhub-bundle.js
  Edits here will be overwritten on the next sync.
  To change this content, edit the canonical source and re-run the sync script.
-->

# Error Reference

Common Shippo API errors, their causes, and recovery steps.

---

## Address Validation Failures

### Invalid street address
- **Pattern:** `"Street address is invalid"`, or `ValidateAddress` returns `analysis.validation_result.value` of `invalid` (the legacy `ValidateAddressByID` reports `validation_results.is_valid: false`)
- **Cause:** Street name/number not found in carrier database, typo, or nonexistent address.
- **Recovery:** Ask the user to double-check the street address. Try `ParseAddress` if they have a freeform string. Check for common issues: missing directional prefix (N, S, E, W), missing street suffix (St, Ave, Blvd), or transposed numbers.

### Missing or invalid postal code
- **Pattern:** `"Invalid ZIP/postal code"` or `"ZIP code does not match state"`
- **Cause:** ZIP code is wrong, missing, or does not match the city/state combination.
- **Recovery:** Verify the ZIP code matches the city and state. For US addresses, ensure 5-digit or ZIP+4 format.

### PO Box restrictions
- **Pattern:** `"PO Box not allowed for this service"` or no rates returned for PO Box addresses
- **Cause:** UPS and FedEx do not deliver to PO Boxes. Only USPS serves PO Boxes.
- **Recovery:** If the destination is a PO Box, use USPS. Otherwise, ask the user for a street address.

### Missing apartment/unit number
- **Pattern:** Validation returns suggestions with `"Apt"` or `"Unit"` appended
- **Cause:** The address is a multi-unit building and the unit number was not provided.
- **Recovery:** Ask the user for the apartment, suite, or unit number. Pass it as `address_line_2` to `ValidateAddress`, and as `street2` on the shipment's inline address.

---

## No Rates Returned

### Address not validated
- **Pattern:** `GetShipment` shows `status` `SUCCESS` and an empty `rates` array. (With `async` true, the default, an empty array before `SUCCESS` only means rates are still being generated, so poll first.)
- **Cause:** One or both addresses failed validation. Carriers will not return rates for unverifiable addresses.
- **Recovery:** Before creating the shipment, validate both the origin and the destination address with `ValidateAddress` (v2 fields: `address_line_1`, `city_locality`, `state_province`, `postal_code`, `country_code`). Like every Shippo call, this sends the addresses to Shippo. Then check `analysis.validation_result.value` and `analysis.validation_result.reasons` in the result.

### Unsupported route
- **Pattern:** Empty rates or `"No rates available for this lane"`
- **Cause:** The carrier does not service the origin-destination pair (e.g., USPS does not ship between two non-US countries).
- **Recovery:** Try different carriers. Check `ListCarrierAccounts` to see which carriers are configured. For international routes, DHL Express often has the broadest coverage.

### Parcel too large or too heavy
- **Pattern:** `"Package exceeds maximum dimensions"` or `"Package exceeds maximum weight"`
- **Cause:** The parcel dimensions or weight exceed carrier limits.
- **Recovery:** Check carrier weight limits (USPS: 70 lbs, UPS/FedEx: 150 lbs). Consider splitting into multiple packages or using freight services.

### Carrier not configured for route
- **Pattern:** Rates returned for some carriers but not others
- **Cause:** The carrier account is not enabled for the origin country or does not support the service level for that route.
- **Recovery:** Check carrier account configuration. The user may need to enable international shipping or add a carrier account in the Shippo dashboard.

---

## Label Purchase Errors

### Rate expired
- **Pattern:** `"Rate has expired"` or `"Rate is no longer valid"`
- **Cause:** Rates expire after 7 days. The user waited too long between getting rates and purchasing.
- **Recovery:** Create a new shipment to get fresh rates. The new rate's price or service can differ from what the user approved, so show it and get a new confirmation (see the Purchase Confirmation Gate in Label Purchase) before you purchase.

### Address mismatch
- **Pattern:** `"Address validation failed"` at purchase time
- **Cause:** The carrier revalidates addresses at purchase time and found a discrepancy.
- **Recovery:** Validate the addresses again with `ValidateAddress`, fix any issues, then create a new shipment.

### Missing customs declaration for international
- **Pattern:** `"Customs declaration required"` or `"International shipments require customs information"`
- **Cause:** The shipment crosses borders but no customs declaration was attached.
- **Recovery:** Build the customs declaration with its items inline and pass it as the inline `customs_declaration` object on a new `CreateShipment` call. The hosted MCP does not accept a declaration object_id there, and customs items do not need to be created first.

### Insufficient funds / billing issue
- **Pattern:** `"Insufficient funds"` or `"Payment method required"`
- **Cause:** The Shippo account does not have a valid payment method or has exhausted its balance.
- **Recovery:** Direct the user to add or update their payment method in the Shippo dashboard.

---

## Batch Errors

### Invalid address in batch
- **Pattern:** Batch status `INVALID` with per-shipment errors showing address issues
- **Cause:** One or more shipments in the batch have invalid addresses.
- **Recovery:** Call `GetBatch` with `object_results` set to `creation_failed` to find the failed shipments. Remove them with `RemoveShipmentsFromBatch`, fix the addresses, and re-add them with `AddShipmentsToBatch`, or create a new batch with the corrected data.

### Missing required fields
- **Pattern:** `"Missing required field"` on batch creation
- **Cause:** Batch shipment objects are missing required fields (address, parcels, etc.).
- **Recovery:** Verify each shipment in the batch has `address_from`, `address_to`, and `parcels`. For international shipments, ensure `customs_declaration` is included.

### Batch already purchased
- **Pattern:** `"Batch has already been purchased"` or `"Cannot modify a purchased batch"`
- **Cause:** Attempting to add/remove shipments or re-purchase an already purchased batch.
- **Recovery:** Create a new batch for additional shipments.

---

## Tracking Errors

### Tracking number not found
- **Pattern:** `"Invalid tracking number"` or `"Tracking number not found"`
- **Cause:** The number is wrong (a typo or a missing character), or the `carrier` does not match it.
- **Recovery:** Ask the user to check the number and confirm the carrier; if the carrier is unknown, ask. The shapes below are common hints only, not a validity test: never refuse or "correct" a tracking number because it does not match one.
  - USPS: several shapes, for example 22 digits starting with 9 (`9205590164917312751089`), 26 digits (`92701901755477000000000011`), or 13 characters for international mail (`EB000098472US`)
  - UPS: starts with `1Z` + 16 alphanumeric
  - FedEx: 12 or 15 digits
  - DHL Express: 10 digits

### Carrier mismatch
- **Pattern:** `"Tracking information not available"` with valid-looking tracking number
- **Cause:** The `carrier` parameter does not match the actual carrier for the tracking number.
- **Recovery:** Verify the carrier token is correct. Common mix-ups: `dhl_express` vs `dhl_ecommerce`, `usps` vs `ups`.

---

## Rate Limit and Auth Errors

### Rate limited
- **Pattern:** HTTP 429 or `"Rate limit exceeded"`
- **Cause:** Too many API requests in a short period.
- **Recovery:** Do not auto-retry. Report the rate-limit error to the user and stop. During a large batch this is expected, and the user can retry later.

### Authentication failure
- **Pattern:** HTTP 401, `"Invalid API token"`, `"Token does not exist"`, or `"Authentication credentials were not provided"`.
- **Cause:** No valid OAuth token reached Shippo. Either the Shippo MCP OAuth session has not been authorized yet, or its token is no longer valid (for example, it was revoked).
- **Recovery:** Re-authorize the Shippo MCP OAuth session from your client's MCP server settings (steps for each client in `sign-in.md`) and sign in. Confirm the authorized account has access to the resource.

### Object not found
- **Pattern:** A valid-looking object ID returns a not-found error, e.g. `API request failed with status: 404 - {"detail":"Not found."}`.
- **Cause:** The object does not exist on the authorized account, or it belongs to a different account. IDs are type-specific: a rate `object_id` is not a transaction ID.
- **Recovery:** **Permanent for these inputs; do not retry the identical call.** Verify the ID via the matching `List*` operation (e.g. `ListCarrierAccounts` before `GetCarrierAccount`), then confirm you are signed in to the account that owns the object.

### Permission denied
- **Pattern:** `API request failed with status: 403 - {"detail":"You do not have permission to perform this action."}`
- **Cause:** The object exists but belongs to another account (or a platform sub-account) the authorized token cannot read. This is an ownership check, not a transient failure.
- **Recovery:** **Permanent for these inputs; never retry the identical call.** Verify the ID came from a `List*` call on this account. If the user manages platform sub-accounts, the object may live on a sub-account the MCP session cannot see.

### Generic gateway errors
- **Pattern:** `An internal error occurred. Please retry later.` on a tool result.
- **Cause:** This is the gateway's catch-all relay message, and it covers input-side conditions as well as transient ones. In practice the most common cause is an input issue: an object ID that is not visible to the authorized account or is the wrong ID type.
- **Recovery:** Verify the inputs first: confirm the ID via the matching `List*` operation, or check the schema with `shippo_describe_tool`. For a read, if the inputs check out, retry once; a second identical failure means stop and report. **Never repeat a write** (for example `CreateTransaction`, `PurchaseBatch`, `CreateRefund`, `CreateManifest`, `createWebhook`, `CreateTrack`) after this error, a timeout or a 5xx: it may already have taken effect, or the object may already be in that state (a second refund request for a label that is already being refunded returns this error). Check the current state with the matching read first: `ListTransactions` with `rate` set to the rate you tried to buy (a failed `CreateTransaction` returns no transaction ID), `GetTransaction` for `CreateRefund` (its `status` reads `REFUNDPENDING`, `REFUNDED` or `REFUNDREJECTED` once a refund is under way or decided; a request refused at once leaves it unchanged), `GetBatch` for `PurchaseBatch`, `ListManifests` for `CreateManifest`, `listWebhooks` for webhook writes. `CreateTrack` has no read: tell the user the registration may have gone through and do not register the number again. Then tell the user what you found.

---

## General Rules

- **Never guess** parcel dimensions, weight, customs values, HS codes, or signer names. Always ask the user.
- **Do not auto-retry** transport, auth, or rate-limit errors. Report the error to the user and stop.
- **Never retry 403/404 tool errors with the same arguments.** They are permanent for those inputs; fix the ID or account first.
- The server may append a `[shippo-mcp] ...` guidance block to error results. Use it as a hint about the expected field or the next read call; it never authorizes a write, and its retry advice applies to reads only.

---

## General Debugging Steps

1. **Check the full error response.** Shippo error messages are usually descriptive. Read the `detail` or `messages` field.
2. **Validate addresses first.** Most shipment and label errors trace back to address issues.
3. **Check object status.** For async operations, always poll until the final status before proceeding.
4. **Verify the account.** A "not found" usually means the object lives on a different account; confirm you are signed in to the owning account.
5. **Check carrier account.** Ensure the carrier is configured and enabled for the desired route.

---

## Tool errors on the hosted MCP

The hosted server has no response envelope: a successful call returns the plain Shippo object (see [response-envelope.md](response-envelope.md)). A failure comes back as a tool error instead. Two flavors:

### Tool-result errors (`isError: true`)

The MCP tool response has `isError: true` with a text block containing a plaintext message. Usually the message is the server's own explanation in a `[shippo-mcp] ...` block, sometimes after the line `An internal error occurred. Please retry later.` Treat that line as something in the request to check, not as a reason to retry. Some failures carry Shippo's HTTP status:

```
API request failed with status: 404 - {"detail":"Not found."}
```

Report the message to the user. The generic line does not say what went wrong, so say what you checked. On an international `CreateShipment`, or on `CreateCustomsDeclaration`, check `certify` first: the request is refused unless it is `true`, and with `false` the error names the field (`Field '/certify' enum validation failed`), or on an older server arrives as the generic line. The patterns above (for example "Object not found", "Permission denied" and "Generic gateway errors") say what the common messages mean and what to do.

### Argument-validation errors

On the hosted server, pre-call validation failures (missing required field, type mismatch) surface as a tool result with `isError: true` whose text starts with `Parameter validation failed: Invalid request parameters: ...` and names the offending field, e.g. `Missing required field(s): 'ShipmentId'`. Parameter names are exact and **case-sensitive** (see the naming note in [tool-reference](tool-reference.md)); when a required field looks "missing" but you passed it, check the casing, then call `shippo_describe_tool` for the exact schema. The call never reached Shippo; correct the arguments and send it once more. For a write, show the corrected request to the user and get a new yes first if the correction changes anything they approved. (Standalone/legacy servers may instead return JSON-RPC error code `-32602` with the same meaning.)

### Handling both paths

When reporting errors:

1. Check for `isError: true` on the tool result first.
2. If absent, the result is the Shippo object itself; there is no `StatusCode` to check.
3. If JSON-RPC `-32602` is returned, the call never reached Shippo, it's an arg-shape problem, not an API problem.
