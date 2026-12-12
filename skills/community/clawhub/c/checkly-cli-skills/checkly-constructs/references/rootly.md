# Rootly alert channels

CLI **10.6.0+** exports `RootlyAlertChannel` from `checkly/constructs`. It requires `name`, `url` (`string` or `URL`) and `secret`; optional `payload` defaults to `RootlyAlertChannel.DEFAULT_PAYLOAD`. The URL identifies a Rootly Checkly alert source/target: `https://webhooks.rootly.com/webhooks/incoming/checkly_webhooks/notify/<TYPE>/<ID>`, where the type is `Service`, `Group` (team) or `EscalationPolicy`.

Illustrative configuration only; obtain explicit approval for the destination, subscription changes and deployment. Supply values through the approved environment and never print them:

```typescript
import { RootlyAlertChannel } from 'checkly/constructs'

const url = process.env.ROOTLY_WEBHOOK_URL
const secret = process.env.ROOTLY_SECRET
if (!url || !secret) throw new Error('Rootly configuration is required')

export const onCall = new RootlyAlertChannel('production-on-call-rootly', {
  name: 'Production on-call',
  url,
  secret,
})
```

CLI **10.7.0+** also validates Rootly `secret` and inherited `url`; see [required channel values](alert-channel-values.md). Its presence checks reject whitespace-only strings too, which this truthiness guard does not. The example guard remains deliberately stricter in command scope than the CLI: it runs at module load, not just at deploy. Both variables must be available whenever a command loads this module as part of the project, including `validate`, `test`, `pw-test`, `deploy --preview` and normal `import plan`. A test-only PR job without the approved Rootly environment will fail closed too. Do not remove the guard or substitute dummy secrets to make that job pass; arrange approved secret access or a deliberately separate project configuration and review its scope.

The construct fixes `WEBHOOK_ROOTLY` and `POST`, sends one `secret` header and uses `payload` as the webhook template. The header is synthesized with `locked: false`; an environment reference prevents a source literal but does not make the API payload a stored Checkly secret. Keep generated payloads, plans and diagnostics private. Omitted query parameters synthesize as `[]` and `webhookSecret` as `null` (this signing field is distinct from the Rootly header secret).

To migrate an existing Rootly `WebhookAlertChannel`, retain its logical ID so the next approved deploy updates the channel in place with its ID and check subscriptions. Move any custom `template` to `payload`; omission replaces it with the default payload. Keep channels needing extra headers, query parameters or a signing `webhookSecret` as `WebhookAlertChannel`: the specialized props cannot express those settings, and migration replaces headers with the single `secret` header, clears query parameters to `[]` and clears `webhookSecret` to `null` on the next deploy. Removing those settings instead requires explicit approval. Review an authorized deploy preview for all changed settings before applying. The Rootly construct inherits integration entitlement validation: reported `entitled: false` refuses the managed channel. Never change channel type or reference style to evade that refusal; plan changes or channel removal require explicit approval.

Import/codegen dispatches `WEBHOOK_ROOTLY` to this construct. It requires `POST`, exactly one header named `secret` (case-insensitive), no query parameters except an absent/empty array, and no truthy unmasked `webhookSecret`. The specialized Rootly generator refuses unsupported shapes with `ImportSafetyViolation`; the generic webhook dispatcher catches that refusal and falls back to `WebhookAlertChannel`, preserving the broader shape. Do not assume every Rootly-tagged webhook becomes the specialized construct. A masked preview signing field does not prove the field is absent. Generation writes the header value as a literal `secret` (a mask in preview); inspect actual generated files privately and replace literal credentials with approved environment references before staging or sharing. Never deploy a mask. A nonempty custom template becomes `payload`; the default is omitted unless explicitly requested by codegen, and empty/missing templates are omitted, so review default substitution.

Deploy write-back maps name, URL and template-to-`payload`, subject to general secret/computed-value safeguards. It refuses headers derived from `secret`, fixed method and webhook type; secrets or withheld values require manual handling. URL mapping does not authorize writing a secret webhook URL. Review the reported skips and resulting diff; no write-back choice authorizes deployment.

Source-backed semantics: [construct](https://github.com/checkly/checkly-cli/blob/c54a1f87902bafe6800e03be82214d6e7bc6acc8/packages/cli/src/constructs/rootly-alert-channel.ts), [import/codegen](https://github.com/checkly/checkly-cli/blob/c54a1f87902bafe6800e03be82214d6e7bc6acc8/packages/cli/src/constructs/rootly-alert-channel-codegen.ts), [dispatch](https://github.com/checkly/checkly-cli/blob/c54a1f87902bafe6800e03be82214d6e7bc6acc8/packages/cli/src/constructs/webhook-alert-channel-codegen.ts), [write-back](https://github.com/checkly/checkly-cli/blob/c54a1f87902bafe6800e03be82214d6e7bc6acc8/packages/cli/src/services/write-back/plan.ts), [entitlement](https://github.com/checkly/checkly-cli/blob/c54a1f87902bafe6800e03be82214d6e7bc6acc8/packages/cli/src/constructs/webhook-alert-channel.ts).
