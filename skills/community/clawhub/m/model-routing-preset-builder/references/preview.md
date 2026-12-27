# Read-only preview

Use an inspected private JSON snapshot with at least one entry in `roles` and a map of `available_models`. Map each verified model ID to its supported effort strings. Each exact role label maps `model` and `effort` to an object containing `value` (a model/effort ID or null) and `binding` (`explicit`, `inherited`, `unbound`, or `unknown`), plus `runtime`, `billing` and `fallback` as strings or null. Do not include credentials. For example:

```json
{"roles":{"bug-fix":{"model":{"value":null,"binding":"unbound"},"effort":{"value":null,"binding":"unbound"},"runtime":"native","billing":"subscription","fallback":null}},"available_models":{"gpt-6.1-terra":["medium"]}}
```

The preview reads only and prints no raw runtime, billing or fallback values. Verify the snapshot and available model/effort pairs on the actual channel first. The tool preserves explicit bindings, blocks proposals when either binding is unknown, and leaves unavailable choices unresolved. Subscription table alternatives need a decision; provider display names are not config IDs. The preview does not authorize or perform changes.
