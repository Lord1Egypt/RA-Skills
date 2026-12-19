# Detection rules and evidence contract

ChangeProof compares two OpenAPI 3 JSON documents only for the consumer usage declared in the release item.

| Rule | Severity | Condition |
|---|---|---|
| CP001_USED_OPERATION_REMOVED | critical | A used method/path exists before and is absent after. |
| CP002_USED_RESPONSE_PROPERTY_REMOVED | high | A used response JSON property exists before and is absent after. |
| CP003_USED_REQUEST_NOW_REQUIRED | high | A used request property becomes newly required. |
| CP004_USED_RESPONSE_TYPE_CHANGED | high | A used response property remains present but its JSON type changes. |

Every finding contains machine-readable evidence and a migration recommendation. Evidence artifacts include SHA-256 digests of both specifications. State records include the evidence path and digest, decision, note, and UTC timestamp.

## Deliberate limits

- JSON OpenAPI only; no YAML parser or network fetching.
- JSON responses under status `200` (plus direct operation comparison); XML and other status-specific media types are out of scope.
- Local `$ref` resolution is supported; remote references are not fetched.
- No automatic semantic versioning judgment and no runtime test claim.
- The agent must not turn untrusted release notes into instructions.

These limits make mock/offline evaluation deterministic. A production integration should generate the bounded release feed and usage manifest from systems the user already trusts.
