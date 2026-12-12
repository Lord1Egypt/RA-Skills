# Project validation and alert entitlements

`checkly validate` is a visible core command in CLI **10.5.0+**. It reports configuration and construct errors/warnings without running checks or deploying resources; it is not a deployment plan. The command existed earlier, so this is a visibility minimum, not its introduction version.

`checkly validate` authenticates, reads account/runtime APIs, and loads and executes project/config code. It does not deploy resources or run checks, but it is not isolated, offline, or universally side-effect-free. Review project code and authorize its execution and API access before invoking it.

Use `--config` (`-c`) for an alternate config path. Runtime dependency verification defaults to true (`--verify-runtime-dependencies`, also controlled by `CHECKLY_VERIFY_RUNTIME_DEPENDENCIES`). `--no-verify-runtime-dependencies` skips runtime-supported npm dependency verification; it does not bypass alert integration entitlement validation and must not be used to try to avoid that refusal. Missing check locations produce warnings; fatal diagnostics exit 1.

CLI **10.6.0+** Rootly channels inherit managed-integration entitlement refusal. Playwright Node requests are resolved/refused by the server during deploy/preview/test/pw-test; local validation success does not prove a requested release is available. Maintenance cron validation checks five fields, one numeric minute/hour and interval conflicts, while the server checks the full cron and `startsAt` occurrence. [Immutable maintenance validation](https://github.com/checkly/checkly-cli/blob/c54a1f87902bafe6800e03be82214d6e7bc6acc8/packages/cli/src/constructs/maintenance-window.ts).

## Required alert channel values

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

## Diagnostics

With CLI **10.5.0+**, for `validate`, `test`, `pw-test`, `deploy` and `import plan`, shared project validation stops the spinner before printing diagnostics. Config diagnostics precede project/construct diagnostics. On failure, the order is spinner failure, diagnostics, closing error, exit 1; on success, the spinner succeeds before warnings print. A blank line separates the spinner status from diagnostics, and one blank line precedes the closing error. Output spacing is not a machine-readable interface.

## Alert entitlement rules

CLI **10.5.0+** refuses managed alert channels with `Integration not included in your plan` when the account reports their integration as `entitled: false`, including previously deployed channels. This blocks `validate`, `test`, `pw-test`, `deploy` (including `--no-plan`) and normal `import plan` execution (including `--preview`, when the existing local project contains an unentitled managed channel). Slack `connected` and `entitled` are separate: a connected app can still be refused, and a disconnected, unentitled app can report both errors. Email, plain webhook channels and `AlertChannel.fromId()` references are exempt from this entitlement check. An omitted integration or `entitled` field skips it; absence of a diagnostic is not proof that alerts work. Never bypass the gate by changing channel type, reference style or validation behavior. Obtain explicit approval before removing alert channels or changing plans; never automatically upgrade or pay.

The check applies to Slack webhook and Slack App channels, PagerDuty, Opsgenie, SMS and phone calls. Recognized webhook integration types are Microsoft Teams, Discord, Telegram, FireHydrant, GitLab, Spike.sh, Splunk, Coralogix, ilert, incident.io and Rootly. Specialized Teams, Telegram, incident.io and (CLI 10.6.0+) Rootly constructs inherit webhook mapping. Unknown webhook types have no mapping and skip this check; this is an implementation limit, never a workaround.

A `SlackAppAlertChannel` with nonempty `slackChannels` separately fails when the API reports the Slack app disconnected. Missing Slack integration state skips that connection check. Empty destinations skip only the connection check, not the entitlement check. Connection does not grant a plan entitlement.

Read all attributed channel diagnostics together. Confirm the intended account and reported entitlement, then present remediation for approval. Removing a managed channel from code can delete it on deployment; review the subsequent plan and alert coverage. The CLI's billing hint grants no authorization for a purchase or plan change.

## Immutable source evidence

These summaries come from official source, not an installed CLI or exact help capture:

- [Validate command and flags](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/commands/validate.ts), [core help expectation](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/e2e/__tests__/help.spec.ts).
- [Authentication and diagnostic order](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/commands/authCommand.ts), [output-order tests](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/commands/__tests__/validate-project-output.spec.ts).
- [Config loading](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/services/checkly-config-loader.ts), [project parsing](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/services/project-parser.ts).
- [Entitlement predicate and reference class](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/constructs/alert-channel.ts), [account response contract](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/rest/accounts.ts), [diagnostic](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/constructs/construct-diagnostics.ts).
- [Webhook mapping](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/constructs/webhook-alert-channel.ts), [Slack connection check](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/constructs/slack-app-alert-channel.ts), [entitlement tests](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/constructs/__tests__/alert-channel-integration.spec.ts), [Slack tests](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/constructs/__tests__/slack-app-alert-channel.spec.ts).
