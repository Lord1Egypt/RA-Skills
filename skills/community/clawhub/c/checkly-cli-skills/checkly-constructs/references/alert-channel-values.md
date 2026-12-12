## Alert channel values at project load

CLI **10.7.0+** checks required alert credentials and webhook URLs during construction, before deploy sends resources. A channel accepted by an older CLI can now stop deployment. The diagnostic names the property without including its value.

| Channel | Checked properties |
| --- | --- |
| `IncidentioAlertChannel` | `apiKey` and inherited `url` |
| `OpsgenieAlertChannel` | `apiKey` |
| `TelegramAlertChannel` | `apiKey`; its URL is built internally |
| `PagerdutyAlertChannel` | `serviceKey` |
| `RootlyAlertChannel` | `secret` and inherited `url` |
| `SlackAlertChannel` | `url` |
| `WebhookAlertChannel` and subclasses such as `MSTeamsAlertChannel` | `url` |

`undefined` (including an unset environment variable) and `null` produce a required-property diagnostic: `The value of "<property>" is not set.` Empty strings and whitespace-only strings produce an invalid-property diagnostic: `must not be empty.` Other non-string values produce `must be a string`; a `URL` object passes this presence check, but that does not establish validity for every property's declared type. Nonblank strings are checked using `trim()` without changing the supplied value. TypeScript's `!` does not supply a missing environment value.

Deploy, deploy preview and `validate` retain this check. `test`, `pw-test` and normal `import plan` disable only this secret-presence check before loading config; they do not send alert channels and need no deploy-channel secrets solely for this check. Entitlement and Slack connection validation still apply. User-written module-load guards can still fail those commands. The debug project parser checks secrets normally and skips them when emulating `pw-test`; the session default and reset are enabled. Do not set internal session flags as an operator workaround.

Supply the intended values in the approved deployment environment. Diagnose presence without printing or logging actual secrets, URLs or generated payloads. Missing incident.io and Telegram keys previously could produce unusable channels containing `undefined`; other affected channels could reach API refusal. Passing validation does not prove delivery or authorization.

Source-backed semantics: [shared predicate](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/constructs/alert-channel.ts), [session default/reset](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/constructs/session.ts), [test](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/commands/test.ts), [pw-test](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/commands/pw-test.ts), [import](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/commands/import/plan.ts), [debug parser](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/commands/debug/parse-project.ts), and [per-channel tests](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/constructs/__tests__/alert-channel-secrets.spec.ts).
