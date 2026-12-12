# Common Issues and Solutions

Commands are written as `checkly <command>`. Install the pinned CLI in the project with `npm install --save-dev --save-exact checkly@10.10.0`, then run each command as `npx --no-install checkly <command>`; the project-local binary is not on `PATH`, and this form never downloads a different version.

## Authentication

### "Could not find Checkly credentials"

```bash
# Solution 1: Interactive login
checkly login

# Solution 2: Environment variables
export CHECKLY_API_KEY="cu_xxx"
export CHECKLY_ACCOUNT_ID="12345"
```

### "401 Unauthorized"

1. Verify credentials:
   ```bash
   checkly whoami
   ```

2. Regenerate API key in Checkly UI if expired

3. Check that API key has correct permissions

## Configuration

### "No checks found"

1. Check file paths:
   ```bash
   find . -name "*.check.ts" -o -name "*.spec.ts"
   ```

2. Update `checkMatch` pattern in checkly.config.ts

3. Verify files aren't in ignored directories

### "Duplicate logical ID"

Ensure logical IDs are unique:

```typescript
// ❌ Duplicate
new ApiCheck('my-check', { ... })
new ApiCheck('my-check', { ... })  // Error!

// ✅ Unique
new ApiCheck('api-auth-check', { ... })
new ApiCheck('api-users-check', { ... })
```

## Maintenance visibility refusal or lost web settings

CLI **10.9.0+** omission of `statusPageVisibility` hides the maintenance window and unlinks pages/services/components on deploy. Preserve intended settings in code before approving a plan. Check page generations (v3 since 10.9.0; deprecated v2 since 10.10.0), membership, duplicate references, exclusive all-services/all-components flags, and at most three distinct integer-unit reminders totaling 1 hour–7 days each. `enabled: false` does not bypass validation, and `affectAllComponents: true` also covers future page components; approve that continuing scope. A visibility-only window still warns that it pauses/silences no checks. Communicate Team/Enterprise availability and backend membership checks are separate from local validation. CLI **10.10.0+** import accepts v2 links via services/all-services, but refuses v2 component configs and linked pages affecting nothing; changes to account scope or plan require authorization. CLI **10.10.0+** write-back supports references, grouped visibility links and missing blocks, but refuses unsafe references, unknown page generation and conflicting local scope edits. It stops after local edits without deploying; review `checkly-deploy`, `references/reference-writeback.md`, and authorize any later deployment separately. See `checkly-constructs`, `references/maintenance-visibility.md`, for defaults and exact constraints.

## Node engine and maintenance refusal

For CLI **10.6.0+**, inspect the Node request and its source when deploy/preview/test/pw-test refuses a Playwright suite. A pin/range is no longer reduced or remapped; invalid values (including non-alias version-file strings) and unavailable exact releases reach the server. `devEngines.runtime` and `engines.runtime` take precedence over version files, Volta and `engines.node`. Request an approved compatible version/range rather than silently overriding the project. A preview HTTP 400 ends with exit 1 and the server's message, without fallback. Deploy Node lines are stdout, not JSON-report content. [Immutable detection](https://github.com/checkly/checkly-cli/blob/c54a1f87902bafe6800e03be82214d6e7bc6acc8/packages/cli/src/services/engine-detector.ts).

For maintenance cron errors, check five fields, single numeric minute/hour, timezone and `startsAt` occurrence. The `startsAt`-to-`endsAt` duration must be shorter than every gap between consecutive occurrences, including across DST, so each window ends before the next starts. The API checks occurrence and non-overlap on deploy; local validation does not prove them. Remove interval/unit only as part of an approved schedule change. A skipped write-back may require manually merging the whole recurrence group. [Immutable recurrence contract](https://github.com/checkly/checkly-cli/blob/c54a1f87902bafe6800e03be82214d6e7bc6acc8/packages/cli/src/constructs/maintenance-window.ts) and [upstream server-check notes](https://github.com/checkly/checkly-cli/pull/1624).

## Maintenance descriptions, legacy triggers and pending results

With CLI **10.8.0+**, an omitted maintenance description is sent as `null` and can clear web text; preserve the desired description before deploying. Write-back copies supplied descriptions but skips cleared/null values. A `triggerIncident` deprecation warning identifies v2 automation, not a failed migration: v3 requires component/tag rules. Import omits boolean-only legacy triggers; CLI **10.10.0+** write-back can change a safely writable service reference in an existing object trigger, but whole-trigger additions/removals remain manual. Review these manually before adoption or deployment. See `checkly-constructs`, “Legacy incident triggers,” for construct lifecycle guidance.

For `Failed to get test session details.` on an unfinished result, CLI **10.8.0+** tolerates missing API/browser/multi-step run data in `test-sessions get --result` and the formatter shared by `checks get --result`. A displayed `running` status or `-` response time is not a passed result. See `checkly-test` for recorded-result details.

## Test scheduling rejects an existing group for a missing name

For `checkRunJobs[0].group.name is required` when a check uses `group: CheckGroupV2.fromId(123)` or `group: CheckGroupV1.fromId(123)`, verify the effective project CLI is **10.7.1+**. Both factories produce a reference that synthesizes to null, but an older runner's `stripContentHashes()` converted it into `{}`; the API interpreted that as a full, nameless group. The fixed test run sends `group: null`, while an absent group remains undefined and is omitted from JSON. Keep the authored reference; do not invent a name, replace it with an empty group, remove membership or redeploy as a workaround. A version-qualified launcher can delegate to the project's installed CLI. [Official failure diagnosis](https://github.com/checkly/checkly-cli/releases/tag/10.7.1).

This affects synthesized test jobs, including grouped Playwright suites selected by `test`. Ordinary `pw-test` constructs an ungrouped ad hoc suite; `trigger`, `checks run`, deploy and recorded-session inspection have separate paths. See `checkly-test`, `references/group-references.md`, for the source-backed contract.

## Illegal instruction / exit 132 on Linux

CLI **10.8.1+** fixes `Illegal instruction (core dumped)` / exit 132 from TypeScript parsing on x86-64 GNU/Linux CPUs without BMI2 (for example Ivy Bridge). The regression began in CLI **10.5.0** with `oxc-parser` 0.160.0; 10.8.1 pins it exactly to **0.159.0**. It can affect test/deploy parsing or project tooling such as `nuxt prepare` loading a hoisted parser. Check the effective project CLI and resolved dependency/lockfile; a version-qualified launcher can delegate to an older local CLI. Update the approved project dependency/lockfile to the fixed release rather than assuming a remote check or Node-engine failure. BMI2-capable machines, macOS, Windows and Alpine/musl were not affected by this regression. The host Node minimum remains 22.13.0; the parser fix is not a new CLI flag or remote runtime requirement.

Sources: [exact parser dependency](https://github.com/checkly/checkly-cli/blob/615054d3a8b91f594ea2f4b1e53ddcd3313b4e9d/packages/cli/package.json), [upstream compatibility rationale](https://github.com/checkly/checkly-cli/blob/615054d3a8b91f594ea2f4b1e53ddcd3313b4e9d/.claude/commands/checkly-cli-update-dependencies.md) and [official 10.8.1 release](https://github.com/checkly/checkly-cli/releases/tag/10.8.1).

CLI **10.9.0** adds an upstream repository native CPU regression checker, its offline fixtures, empty allowlist, lint allowance and CI wiring. It compares changed native platform packages in the published packages' production dependency closure; it is not a Checkly CLI command, host probe or new runtime requirement. It downloads/disassembles packages and needs network plus LLVM tools, so it is not part of an offline operator check. Dev-only native dependencies and native code lacking lockfile OS/CPU metadata are outside its coverage; instruction-family findings may need emulation to distinguish runtime dispatch. This is not a guarantee that every CPU is supported. Root `semver` 7.8.6 and `yaml` 2.9.1 are development tooling additions; published CLI runtime dependencies and Node >=22.13.0 remain unchanged, including the exact `oxc-parser` 0.159.0 pin fixed in **10.8.1**.

Sources: [checker and limits](https://github.com/checkly/checkly-cli/blob/a332a81a1f35cafc774893977be7202d64e4222b/scripts/check-native-cpu-features.mjs), [root tooling manifest](https://github.com/checkly/checkly-cli/blob/a332a81a1f35cafc774893977be7202d64e4222b/package.json), [CLI runtime manifest](https://github.com/checkly/checkly-cli/blob/a332a81a1f35cafc774893977be7202d64e4222b/packages/cli/package.json), [dependency review guidance](https://github.com/checkly/checkly-cli/blob/a332a81a1f35cafc774893977be7202d64e4222b/.claude/commands/checkly-cli-update-dependencies.md).

## Runtime Issues

### "Module not found"

Package not available in Checkly runtime:

```bash
# Check supported packages
checkly test --verify-runtime-dependencies
```

See [Checkly Runtimes](https://www.checklyhq.com/docs/runtimes/)

### "Check timeout"

1. Increase timeout (browser checks):
   ```typescript
   test('slow check', async ({ page }) => {
     test.setTimeout(60000)  // 60 seconds
     // ...
   })
   ```

2. Check endpoint accessibility from Checkly locations

## Browser Checks

### Selector Not Found

```typescript
// ❌ Fragile
await page.click('.button')

// ✅ Robust
await page.click('[data-testid="submit-button"]')
await page.click('button:has-text("Submit")')
```

### Flaky Tests

Add explicit waits:

```typescript
// Wait for network idle
await page.waitForLoadState('networkidle')

// Wait for specific element
await page.waitForSelector('[data-testid="content"]')

// Wait for condition
await page.waitForFunction(() => document.readyState === 'complete')
```

## CLI process and upgrade diagnostics

- Exit 3 with `confirmation_required` means pending approval, not an invalid flag (exit 2). Preserve the status and returned command; do not blindly force a retry.
- Results/JSON are on stdout; progress, errors and prompts are on stderr. Keep them separate when parsing.
- `test`/`pw-test` with no checks exit 1. Inspect discovery with `test --list`; use `test --no-fail-on-no-matching` only when emptiness is intentional.
- A CLI timeout is reported as `Timed out` and exits 1; it measures time from check start, and remote work may continue. `--max-failures` can instead leave `Not finished` results.
- Reinstall dependencies with optional packages on the correct OS if the native TypeScript parser cannot load. Fix syntax that the native parser rejects. Malformed tsconfig files are ignored.
- Missing check locations warn: set public/private locations explicitly or through group/project defaults. Logical IDs longer than 255 characters fail validation.
- Account/endpoint variables cannot change after authentication. Set them before CLI launch. `whoami --output json` identifies the effective account and its source.
- Duplicate-install construct errors identify the packages involved. Use the project-installed CLI and align construct resolution; normal CLI delegation selects that installation.

## Missing alert channel value

CLI **10.7.0+** rejects `undefined`/`null` required channel values as not set and empty/whitespace-only strings as invalid, without reporting their values. This covers incident.io/Opsgenie/Telegram `apiKey`, PagerDuty `serviceKey`, Rootly `secret`, and Slack/webhook `url` (including inherited Rootly, incident.io and Teams URLs). `deploy` (including `deploy --preview`) and `validate` check them; `test`, `pw-test` and normal `import plan` (including `--preview`) skip only this new presence check before config loads. Entitlement and Slack connection checks still apply, as do user-written module-load guards. TypeScript `!` is not a runtime guard. Supply approved values where deployment runs; never print secrets to diagnose this error. [Immutable predicate](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/constructs/alert-channel.ts), [command scope](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/commands/import/plan.ts), [test scope](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/commands/test.ts), [pw-test scope](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/commands/pw-test.ts).

## Import fails on a null value

An import failure such as `Number value cannot be null` can be addressed with CLI **10.7.0+**, which omits the affected nullable optional fields during generation. Review resulting defaults rather than replacing nulls with invented values. [Immutable null regression cases](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/constructs/__tests__/null-value-codegen.spec.ts).

## Deployment

### "Validation errors"

```bash
# Show all errors
checkly validate

# Fix errors in code
# Re-validate
checkly validate
```

### "Quota exceeded"

- Upgrade Checkly plan
- Delete unused checks in UI
- Optimize check frequency

## API Checks

### Assertion Failures

Use verbose mode to debug local test execution:

```bash
checkly test --verbose
```

Shows full request/response details.

For deployed failures, inspect the check record and recent runs:

```bash
checkly checks get <check-id>
checkly checks get <check-id> --output json
```

Look for `errorGroups`, `rootCause`, or `RCA` fields. If Rocky AI already produced a root-cause analysis, reuse that before adding more manual debugging advice.

### Rocky AI Disabled

If `rca run` reports `Rocky AI is disabled for this account.`, it exits 1 and includes an account-settings link. JSON output includes `code: "ERR_ROCKY_AI_DISABLED"`. Ask an account owner to enable Rocky AI there; retrying or editing check definitions cannot fix the setting. Do not treat every HTTP 403 as this condition.

### Alert Did Not Fire

Use read-only structured evidence; table output can omit critical alerting fields.

```bash
checkly checks get <check-id> --output json
checkly api /v1/checks/<check-id>
checkly alert-channels list --output json --limit 100
```

If the raw REST check payload has a non-null `groupId`, fetch groups once with `checkly api /v1/check-groups` and match that ID. Compare only returned `activated`, `muted`, `groupId`, `alertSettings`, `useGlobalAlertSettings`, `alertChannelSubscriptions`, `doubleCheck`, and `retryStrategy` fields. The removal of `groupId` and `doubleCheck` from construct inputs does not remove those API fields; inspect both retry fields on existing checks. Do not probe guessed account/global alert endpoints; if only `useGlobalAlertSettings: true` is visible, report that the global policy details were unavailable in the inspected output.

### Environment Variable Not Working

```typescript
// Note: API_BASE_URL and API_TOKEN are examples of user-defined variables
// for your own checks. They are NOT required by Checkly CLI itself.
// Define them based on your application's needs.

// ✅ Correct usage
request: {
  url: '{{API_BASE_URL}}/users',  // Your custom base URL variable
  headers: [
    { key: 'Authorization', value: 'Bearer {{API_TOKEN}}' },  // Your custom auth token
  ],
}

environmentVariables: [
  { key: 'API_BASE_URL', value: 'https://api.example.com' },
  { key: 'API_TOKEN', value: process.env.API_TOKEN! },  // Load from your .env
]
```

## Getting Help

1. **Check CLI version**:
   ```bash
   checkly --version
   ```

2. **Enable verbose logging**:
   ```bash
   checkly test --verbose
   ```

3. **Community & Support**:
   - [Checkly Community](https://community.checklyhq.com/)
   - [GitHub Issues](https://github.com/checkly/checkly-cli/issues)
   - [Checkly Support](https://www.checklyhq.com/support/)
