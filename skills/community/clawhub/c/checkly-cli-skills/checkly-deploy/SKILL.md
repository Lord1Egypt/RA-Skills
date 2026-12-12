---
name: checkly-deploy
description: Deploy Checkly checks to production with checkly deploy, including force deployment, preview changes, and CI/CD integration strategies. Use when deploying monitoring checks, updating production configuration, or integrating with deployment pipelines. Triggers on checkly deploy, deploy checks, production deployment, CI/CD deployment.
allowed-tools: Read Bash(checkly whoami:*) Bash(checkly checks list:*) Bash(checkly checks get:*) Bash(checkly account plan:*) Bash(checkly account usage:*)
---

# checkly deploy

Commands are written as `checkly <command>`. Install the pinned CLI in the project with `npm install --save-dev --save-exact checkly@10.10.0`, then run each command as `npx --no-install checkly <command>`; the project-local binary is not on `PATH`, and this form never downloads a different version.

Deploy project definitions to Checkly with a reviewed, property-level plan. These commands contact Checkly; `validate` checks configuration but is not a deploy preview.

`checkly validate` authenticates, reads account/runtime APIs, and loads and executes project/config code. It does not deploy resources or run checks, but it is not isolated, offline, or universally side-effect-free. Review project code and authorize its execution and API access before invoking it.

CLI **10.5.0+** refuses managed alert channels with `Integration not included in your plan` when the account reports their integration as `entitled: false`, including previously deployed channels. This blocks `validate`, `test`, `pw-test`, `deploy` (including `--no-plan`) and normal `import plan` execution (including `--preview`, when the existing local project contains an unentitled managed channel). Slack `connected` and `entitled` are separate: a connected app can still be refused, and a disconnected, unentitled app can report both errors. Email, plain webhook channels and `AlertChannel.fromId()` references are exempt from this entitlement check. An omitted integration or `entitled` field skips it; absence of a diagnostic is not proof that alerts work. Never bypass the gate by changing channel type, reference style or validation behavior. Obtain explicit approval before removing alert channels or changing plans; never automatically upgrade or pay.

[Immutable validation source](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/commands/validate.ts) and [entitlement source](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/constructs/alert-channel.ts).


CLI **10.7.0+** rejects `undefined`/`null` required channel values as not set and empty/whitespace-only strings as invalid, without reporting their values. This covers incident.io/Opsgenie/Telegram `apiKey`, PagerDuty `serviceKey`, Rootly `secret`, and Slack/webhook `url` (including inherited Rootly, incident.io and Teams URLs). `deploy` (including `deploy --preview`) and `validate` check them; `test`, `pw-test` and normal `import plan` (including `--preview`) skip only this new presence check before config loads. Entitlement and Slack connection checks still apply, as do user-written module-load guards. TypeScript `!` is not a runtime guard. Supply approved values where deployment runs; never print secrets to diagnose this error. [Immutable predicate](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/constructs/alert-channel.ts), [command scope](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/commands/import/plan.ts), [test scope](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/commands/test.ts), [pw-test scope](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/commands/pw-test.ts).

CLI **10.9.0+** always sends `MaintenanceWindow.statusPageVisibility`: omission hides the window and clears its page/service/component links. Preserve intended web settings before deploying. CLI **10.10.0+** supports v2 page links and extends write-back from scalar/reminder leaves to references, grouped `affectAllServices` changes and missing visibility blocks. Unsafe references, unknown page generation, invalid scope and local conflicts can still be refused; null scalar removals remain manual. Review partial edits/skips; accepting write-back writes local files and stops without deploying. See [reference write-back](references/reference-writeback.md) for the exact supported properties and consent. [Immutable synthesis](https://github.com/checkly/checkly-cli/blob/fa9a7426efad40b94bafc6c5ecb262cf6d2ae419/packages/cli/src/constructs/maintenance-window.ts); [write-back rules](https://github.com/checkly/checkly-cli/blob/fa9a7426efad40b94bafc6c5ecb262cf6d2ae419/packages/cli/src/services/write-back/plan.ts).

CLI **10.8.0+** always sends maintenance descriptions; omission sends `null` and can clear a web description on the first deploy. Preserve intended text in code and review the plan. Write-back supports supplied descriptions but skips web-cleared/null descriptions for manual editing. It also writes legacy `triggerIncident` scalar leaves (`severity`, `name`, `description`, `notifySubscribers`); service changes require CLI **10.10.0+** reference write-back, while remote-only whole-trigger additions/removals remain manual. Legacy boolean settings, shared/computed values and separately reported `origin: code` conflicts are refused. An `origin: both` leaf with a reported remote value can replace a local edit, including when both sides added the trigger; missing remote values are refused. Review partial edits/skips and any replacement of local edits; accepting write-back stops without deploying. Triggers remain v2-only and deprecated with a warning; v3 automation uses component/tag rules, not a service substitution. [Synthesis](https://github.com/checkly/checkly-cli/blob/615054d3a8b91f594ea2f4b1e53ddcd3313b4e9d/packages/cli/src/constructs/maintenance-window.ts); [write-back semantics](https://github.com/checkly/checkly-cli/blob/615054d3a8b91f594ea2f4b1e53ddcd3313b4e9d/packages/cli/src/services/write-back/plan.ts).

For `Illegal instruction` / exit 132 during TypeScript parsing on non-BMI2 x86-64 GNU/Linux, use CLI **10.8.1+**: it pins `oxc-parser` to **0.159.0**, fixing the regression introduced in **10.5.0**. Verify the effective project CLI and lockfile because launchers can delegate locally. This is a host parser failure, not a remote test outcome; the Node 22.13.0 minimum is unchanged. [Exact dependency](https://github.com/checkly/checkly-cli/blob/615054d3a8b91f594ea2f4b1e53ddcd3313b4e9d/packages/cli/package.json); [official compatibility notes](https://github.com/checkly/checkly-cli/releases/tag/10.8.1).

## Review and apply

Validation can stop planning: a `SlackAppAlertChannel` with destinations requires a connected Checkly Slack app when the account API reports its state. This includes channels deployed before disconnection; confirm the intended account before connecting the app; channel removal requires explicit approval. Remove retired `me-south-1` from checks, monitors, groups, `checks.locations` and `cli.runLocation`. These checks also apply to `validate`, `test` and `pw-test`.

Checks and monitors send their default degraded/max limits explicitly, matching existing backend defaults rather than changing unset deployed limits. Review any baseline or payload-format changes in the plan; ICMP and traceroute validation compares explicit values with effective defaults (see `checkly-monitors`).

```bash
checkly validate
checkly deploy --preview
# Machine-readable plan (does not deploy)
checkly deploy --dry-run > deploy-plan.json
# Apply a reviewed plan using the token returned by the preview
checkly deploy --plan-token <plan-token>
```

These are command examples, not captured terminal output. A preview or dry run uploads neither code bundles nor Playwright snapshots. An ordinary deploy parses, validates and bundles locally, requests a plan, asks for confirmation, then uploads and applies that plan. The plan marks `+` creates, `~` updates, `-` deletes and `=` baseline writes, and shows property and script diffs without revealing secrets.

Planning is on by default. Unchanged resources are not written. If the account changes between planning and applying, the CLI refuses the stale plan. An unpinned `--force` run can make a new plan and retry; a run pinned with `--plan-token` stops instead. Preview again and review the new changes before retrying.

The first planned deploy, including the first after `--no-plan`, writes existing resources once to establish a baseline. Identical resources show `=` and count under “to set a baseline”; changed resources show `~`. Payload changes can also produce updates with the note `payload format changed (CLI upgrade)`. Review resets carefully.

CLI **10.7.0+** shares the construct-diff renderer with the experimental codegen drift export. Preview keeps its existing masked-value behavior, project defaults and origin labels. Unrenderable/oversized comparisons can fall back to property notes; a value that cannot be serialized is noted as changed. Older status-page versions no longer require a registered reference variable to render their diff. [Shared renderer](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/services/deploy-diff/construct-diff.ts), [reference registration](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/services/deploy-diff/import-shape.ts).

A plan with nothing to apply exits 0 without confirmation, including in CI/agent mode without `--force`. It prints `No changes.` and `Project "<name>" is up to date.` In CLI 10.6.0+, Node request lines can follow that result. It still records deployment state and renews the comparison baseline. Explicit scheduling with scope `all` can run unchanged checks subject to frequency/threshold filters.

## Confirmation and output

For an ordinary interactive deploy, the plan and `Apply these changes?` prompt go to stderr; explicit human-readable `--preview` output goes to stdout. In CI or agent mode, a deploy that needs approval returns exit **3** with `status: "confirmation_required"`, planned changes and a `confirmCommand` pinned to the plan token when available. Present the changes and run that command verbatim after authorization. Exit **2** means invalid flags or arguments; **1** means failure. Do not treat exit 3 as success or retry it blindly with `--force`.

`--force` skips confirmation; it does not disable planning or bypass a supplied plan token. Use it for already authorized automation. Final results go to stdout; progress, warnings, hints, errors and interactive plans/prompts go to stderr. `--dry-run` emits a JSON envelope on stdout: `status: "dry_run"`, `changes`, `confirmCommand`, and (when planned) `preview: { planToken, diff }`. An unplanned fallback has no `preview` object. `--preview` emits a human-readable plan and a command to apply the token later.

## Node.js requests and validation refusal

With CLI **10.6.0+**, Playwright Node requests retain their version/range (trimmed, one leading `v` removed) and are resolved by Checkly, with no local major remapping. Unsupported majors, unavailable exact releases and invalid values can now refuse deployment, preview or test. Review the named check and source and obtain approval for the intended runtime change.

Successful deployment and human-readable `--preview` append Node request/source/release lines to stdout, deduplicated by those three values. `resolvedEngineVersion` comes from check diff entries; if absent/null, output names only request and source. These lines are not stderr diagnostics or test reporter output. `--dry-run` and confirmation-required JSON envelopes have no appended lines. Do not parse ordinary deploy stdout as one JSON document. An HTTP 400 preview `ValidationError` prints Checkly's refusal on stderr and exits 1 immediately; it does not warn and fall back to a dry run. Other unavailable-planning fallbacks retain their existing limits.

Rootly write-back maps name/URL/payload under existing secret safeguards; headers derived from `secret` and fixed method/type are refused. Maintenance write-back groups interval, unit, cron and repeat end; cron edits are supported, but unsets or unsafe values skip the group, including interval-to-cron switches requiring removals. Merge skips manually, review the resulting code and get approval before deploying.

Source-backed summary (no binary capture): [deploy](https://github.com/checkly/checkly-cli/blob/c54a1f87902bafe6800e03be82214d6e7bc6acc8/packages/cli/src/commands/deploy.ts), [Node output](https://github.com/checkly/checkly-cli/blob/c54a1f87902bafe6800e03be82214d6e7bc6acc8/packages/cli/src/services/deploy-diff/node-versions.ts), [write-back](https://github.com/checkly/checkly-cli/blob/c54a1f87902bafe6800e03be82214d6e7bc6acc8/packages/cli/src/services/write-back/plan.ts).

## Options

| Flag | Contract |
|---|---|
| `--preview`, `-p` | Show changes without applying them. |
| `--dry-run` | Print a JSON preview without deploying. |
| `--plan` / `--no-plan` | Planning defaults on. Opting out writes every resource. |
| `--plan-token` | Require the supplied plan token to match; unavailable with `--no-plan`. |
| `--fail-on-drift` / `--no-fail-on-drift` | Refuse overwriting changes made in Checkly since the previous planned deploy. |
| `--prune-unmanaged-relations` | Delete externally added alert subscriptions/private-location assignments; requires planning. |
| `--preserve-resources` | Detach resources removed from code, preserving resources and run history for UI management. |
| `--force`, `-f` | Skip confirmation in authorized automation. |
| `--output`, `-o` | Show changes after deployment; a boolean, not an output-format selector. |
| `--verbose`, `-v` | Include resource names and IDs. |
| `--config`, `-c` | Select the project configuration. |
| `--verify-runtime-dependencies` / `--no-verify-runtime-dependencies` | Runtime dependency validation defaults on. |
| `--cancel-in-progress-deployment` | Intentionally supersede an in-progress deployment instead of waiting. |

Migration warning: `--prune-relations` was renamed to `--prune-unmanaged-relations`. Without pruning, unmanaged subscriptions and assignments are kept and listed in the plan.

If planning is unavailable, ordinary deploys may fall back with a warning. `--plan-token`, relation pruning and drift protection require a plan and fail rather than silently dropping that protection.

## Drift protection and writing web changes into code

**Warning:** `checkly deploy --force` changes hosted monitoring without a confirmation prompt. Use it only in an already authorized pipeline.

```bash
# For an authorized pipeline: protect web edits and preserve removed resources/history
checkly deploy --force --fail-on-drift --preserve-resources
# Review drift without applying
checkly deploy --preview --fail-on-drift
```

`--fail-on-drift` exits 1 and writes nothing if the deploy would overwrite externally edited or deleted resources. `CHECKLY_FAIL_ON_DRIFT=1` enables it across a pipeline; `--no-fail-on-drift` overrides the environment. It cannot be used with `--no-plan`. `--preview` prints the plan before failing on drift; `--dry-run` ignores this guard and reports changes in JSON. Baseline-only writes have no previous baseline to compare, so produce a warning instead.

When web edits can be represented in code, the interactive prompt offers **Update my code with the changes made in Checkly**. This edits construct files in place, preserves style and emits helpers such as `Frequency`, `RetryStrategyBuilder` and `AssertionBuilder`. It then stops without deploying. Review `git diff` before another deploy. See [reference write-back](references/reference-writeback.md) for CLI **10.10.0+** support. References, secrets and computed values that cannot be safely rewritten are listed for manual migration; a write-back error may leave some files updated, so review them even on failure.

## Properties owned by the deployment

The following properties have explicit omission resets. Dashboard resets apply only to the listed text properties; other omitted Dashboard properties preserve stored values, including web-only edits. Put intended settings into code before applying the plan.

| Resource | Defaults when omitted |
|---|---|
| API, browser, multistep checks and `CheckGroupV1` | `retryStrategy`: one immediate retry in another region. |
| Monitors and `PlaywrightCheck` | No CLI retries; Playwright handles its own retries. |
| Checks | Empty `description` and `intent`; `aiAutoRepairEnabled` follows the account setting. |
| Alert channels | `sendRecovery: true`, `sendFailure: true`, `sendDegraded: false`, `sslExpiry: false`, `sslExpiryThreshold: 30`. |
| `PrivateLocation` | No `proxyUrl`. |
| `Dashboard` | Only the text properties are cleared: `logo` and `header` to `''`; `customUrl`, `customDomain`, `favicon`, `link`, `description` to `null`. All other omitted Dashboard properties preserve stored values (web edits included): tags, layout, refresh/pagination, display/privacy booleans and custom CSS. Set intended values explicitly. [Immutable synthesis and bundle sources](https://github.com/checkly/checkly-cli/tree/34833c407768368d6ce64c759a979aec029b732f/packages/cli/src/constructs). |
| `MaintenanceWindow` | `timezone: 'UTC'`, no `repeatEndsAt` or (CLI 10.6.0+) `repeatCron`, and (CLI 10.8.0+) `description: null`, clearing stored text. In CLI 10.9.0+, omitted `statusPageVisibility` hides the window and unlinks all pages/services/components, resetting visibility settings to their defaults. v2 links require CLI 10.10.0+ and use services/all-services; component configs stay v3-only. Preserve intended descriptions and visibility in code; changing timezone while active fails until it ends. |

Removing `group` from a `PlaywrightCheck` also removes the deployed group membership. See `checkly-constructs` for removed-property migration and `shouldFail` restrictions.

## Immediate scheduling is opt-in

Deploying configures ongoing monitoring according to each check's schedule, but does not trigger an immediate run by default.

| Flag | Meaning |
|---|---|
| `--schedule-on-deploy` / `--no-schedule-on-deploy` | Enable immediate post-deploy runs; default off. |
| `--schedule-on-deploy-scope=changed\|all` | Default `changed`: created/updated checks only. `all` includes unchanged checks. |
| `--schedule-on-deploy-threshold=<n\|auto>` | Schedule none if the eligible count exceeds the threshold. Heartbeats do not count. `auto` currently selects 500; server cap 2000. |
| `--schedule-on-deploy-min-frequency=<n\|auto>` | Skip checks running more frequently than this many minutes. `0` includes every frequency; `auto` currently selects 10. |

Threshold and minimum-frequency values must be non-negative whole numbers or `auto`. Explicit scheduling sub-options without `--schedule-on-deploy` are invalid (exit 2). Scope and frequency filters apply before the threshold. The CLI reports counts and reasons for skipped scheduling; server-selected limits can change.

```bash
# Explicitly schedule all eligible checks, including frequent ones, after deployment
checkly deploy --schedule-on-deploy --schedule-on-deploy-scope=all --schedule-on-deploy-min-frequency=0
```

## Authorized CI deployment

Set `CHECKLY_API_KEY` and `CHECKLY_ACCOUNT_ID` before starting the CLI. Use a supported Node.js runtime **22.13.0 or later**, install the locked project dependencies, run the intended tests, and apply only after they pass.

**Warning:** `--force` skips confirmation, including approval of deletions in the plan; `--fail-on-drift` protects web edits, not resources removed from code. The examples below use `--preserve-resources` to detach removed resources and keep their history. Review the plan and intentionally authorize the pipeline's creates, updates, resets and detachments. If deletion is intended, review a preview without preservation and pin its `--plan-token` when applying that exact approved plan; do not rely on drift protection as a deletion guard.

```bash
# Run only in already authorized automation; preservation does not make updates harmless.
npm ci
npx --no-install checkly test && npx --no-install checkly deploy --force --fail-on-drift --preserve-resources
```

### Minimal GitLab CI example

Store `CHECKLY_API_KEY` and `CHECKLY_ACCOUNT_ID` as masked/protected GitLab CI/CD variables, scoped to the intended account/environment; never put their values in YAML. The manual default-branch job is an approval gate for the reviewed changes, not permission for an agent to start it. The Node image is above the CLI's minimum runtime floor. Use a deployment-stage job in the project's existing stage list.

**Warning:** this job deploys with `--force`, which skips confirmation; keep it manual and restricted to the protected default branch.

```yaml
deploy-checks:
  stage: deploy
  image: node:24
  resource_group: checkly-production
  rules:
    - if: '$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH'
      when: manual
  script:
    - npm ci
    - npx --no-install checkly test
    - npx --no-install checkly deploy --force --fail-on-drift --preserve-resources
```

The job inherits the two protected variables. Restrict default-branch and deployment approval permissions, and use the same locked code and account when reviewing the plan and running the approved job.

### Test-and-review helper

`scripts/test-and-deploy.sh` intentionally accepts no arguments: it tests the default project, then lets the CLI present/confirm its plan. In CI/agent mode a nonempty unapproved plan returns exit 3; an unchanged plan can return 0. After approval, run the returned `confirmCommand` verbatim **directly**, not through the helper. For a custom configuration or already authorized CI flags, invoke `checkly test` and `checkly deploy` directly with the same `--config` path. The helper rejects arguments before running any checks rather than testing one configuration and forwarding a different deploy target.

An empty test selection fails by default. Do not suppress it in a gate intended to prove tests ran. Jenkins, TeamCity and AWS CodeBuild are detected alongside other CI providers; `CI=false`, `0`, `no` or `off` disables CI detection even on provider hosts. Prefer serialized deployment jobs per project.

## Removing resources and projects

Normal deployment deletes resources removed from code and their run history. Use `--preserve-resources` to detach them instead. Review deletions in the plan before authorizing deployment.

**Warning:** `checkly destroy` deletes the project and, unless `--preserve-resources` is given, every resource in it. Run it only on an explicit request to decommission the project.

```bash
checkly deploy --preview --preserve-resources
checkly deploy --preserve-resources
# Decommission a project only when explicitly intended
checkly destroy
# Keep its resources as account-level resources
checkly destroy --preserve-resources
```

`destroy` also accepts `--force`, `--config` and `--cancel-in-progress-deployment`. It follows asynchronous progress, waits on concurrent operations and treats an already-missing project as deleted. `validate` is not a preview of deletion. A transient lock while verifying a deployment is retried up to three times. Failure to retrieve a heartbeat ping URL after success produces a warning rather than invalidating the deployment.

## Related skills

See `checkly-test`, `checkly-auth`, `checkly-config`, and `checkly-import` for test gates, credentials, defaults and existing-resource adoption.
