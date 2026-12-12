---
name: checkly-test
description: Test Checkly checks locally using checkly test command, including filtering, reporters, retry strategies, and debugging workflows. Use when testing checks before deployment, validating changes, debugging failures, or running checks in CI/CD. Triggers on checkly test, test checks, run checks locally, check validation, debug checks.
allowed-tools: Read Bash(checkly whoami:*) Bash(checkly checks list:*) Bash(checkly checks get:*) Bash(checkly account plan:*) Bash(checkly account usage:*)
---

# checkly test

Commands are written as `checkly <command>`. Install the pinned CLI in the project with `npm install --save-dev --save-exact checkly@10.10.0`, then run each command as `npx --no-install checkly <command>`; the project-local binary is not on `PATH`, and this form never downloads a different version.

Test Checkly checks locally with `checkly test`.


`test` and `pw-test` skip the CLI **10.7.0+** alert-channel value check; entitlement and Slack connection checks still apply, and user-written module-load guards can still require secrets. `deploy` (including `deploy --preview`) and `validate` retain the value check, while normal `import plan` (including `--preview`) skips it; see `checkly-deploy` for deployment guidance. Never print secrets to diagnose failures. [Immutable test scope](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/commands/test.ts), [pw-test scope](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/commands/pw-test.ts).

For `Illegal instruction` / exit 132 during TypeScript parsing on non-BMI2 x86-64 GNU/Linux, use CLI **10.8.1+**: it pins `oxc-parser` to **0.159.0**, fixing the regression introduced in **10.5.0**. Verify the effective project CLI and lockfile because launchers can delegate locally. This is a host parser failure, not a remote test outcome; the Node 22.13.0 minimum is unchanged. [Exact dependency](https://github.com/checkly/checkly-cli/blob/615054d3a8b91f594ea2f4b1e53ddcd3313b4e9d/packages/cli/package.json); [official compatibility notes](https://github.com/checkly/checkly-cli/releases/tag/10.8.1).

## Quick start

```bash
# Test all checks
checkly test

# Test specific check
checkly test __checks__/api.check.ts

# Test with verbose output
checkly test --verbose

# Test in specific location
checkly test --location=eu-west-1

# List recorded test sessions after CI or cloud runs
checkly test-sessions list --status failed --limit 10

# Drill into a failed session and a specific result/error group
checkly test-sessions get <session-id> --result <result-id>
checkly test-sessions get <session-id> --error-group <error-group-id> --full-error
```

## How it works

`checkly test` executes your checks in Checkly's runtime environment (same as production) without deploying persistent resources or changing recurring schedules. Perfect for:
- ✅ Pre-deployment validation
- ✅ CI/CD integration
- ✅ Local development iteration
- ✅ Debugging check failures

The CLI dispatches test sessions through Checkly's asynchronous scheduling API and watches scheduling before collecting results. Scheduling failures now fail fast with the server error instead of waiting for the per-check timeout. With `--detach`, the CLI confirms scheduling reached a terminal state before exiting, so dispatch failures still return non-zero.

## Tests referencing existing groups

For `group: CheckGroupV2.fromId(123)` or `group: CheckGroupV1.fromId(123)`, use CLI **10.7.1+** if scheduling fails with `checkRunJobs[0].group.name is required`. The run job must preserve `group: null` for the existing reference; an absent group stays `undefined`, and a declared group remains an object with content hashes stripped. Keep the authored reference and check the effective project CLI version instead of replacing or deploying the group. See [group payloads and command scope](references/group-references.md), including Playwright suites, ad hoc `pw-test`, triggered runs and deploy boundaries.

## Empty selections, timeouts and early stopping

`test` exits 1 if no checks match a file filter, `--grep` or `--tags`. Use `--list` to inspect the selection (exit 0), or `--no-fail-on-no-matching` only when an empty selection is intentional. `pw-test` also exits 1 for no checks; it has no matching opt-out flag. A passing empty selection must not stand in for a test gate.

```bash
checkly test --list
checkly test --tags smoke --max-failures=2
checkly trigger --max-failures=2
# Only for workflows where zero matches are intentionally acceptable
checkly test --grep optional --no-fail-on-no-matching
```

`--max-failures=<n>` on `test` and `trigger`, or `cli.maxFailures`, stops waiting once n checks have final failures, writes reports, requests best-effort session cancellation and exits 1. The limit must be an integer of at least 1; omit the setting for no limit. A successful retry does not count as a failure. Unfinished checks report `Not finished`; JSON includes `stoppedEarly`. Some checks may still execute remotely. The flag cannot combine with `--detach`, or with `test --update-snapshots`. A configured `cli.maxFailures` is ignored for detached runs and ignored with a notice for snapshot updates.

For `test`, `trigger` and `pw-test`, `--timeout` measures run time from each check's start and restarts on retries. Scheduling delay is excluded; a check that never starts times out after the configured timeout plus 900 seconds. CLI-side timeouts mean the CLI stopped waiting, not necessarily that the remote check stopped.

Timed-out results use `result: "Timed out"` in JSON, `T` in dot output, and a timeout marker/count in list/CI/GitHub reporters; exit remains 1. Match both `Fail` and `Timed out` if parsing result strings, or use exit status. Reporters show retry counts and count recovered checks as both passed and flaky. The CLI guards against duplicate results at timeout boundaries and retries failed result-stream connections. Cancellation failure no longer crashes Ctrl+C handling; a second Ctrl+C yields shell status 130.

Stdout contains results and summaries. Progress, warnings and errors go to stderr. Default reporter is `ci` in CI and agent mode, `list` otherwise; an explicit flag/config overrides it. Set `CI=false` (or `0`, `no`, `off`) to disable CI detection even on provider hosts. Avoid pinning `reporters: ['list']` in general-purpose configs if automatic selection is desired.


## Command reference

```bash
checkly test [file-pattern] [options]
```

### Options

| Flag | Description |
|------|-------------|
| `--location=<location>` | Run in specific datacenter (e.g., `us-east-1`) |
| `--verbose, -v` | Show full check output and logs |
| `--reporter=<type>` | Output format: `list`, `dot`, `ci`, `github`, `json` |
| `--retries=<n>` | Retry failed checks (0-3) |
| `--config=<path>` | Path to checkly.config.ts |
| `--verify-runtime-dependencies` | Validate npm package versions |
| `--refresh-cache` | Force a one-off dependency reinstall for this run |
| `--env-file=<path>` | Load environment variables from file |
| `--grep=<pattern>` | Filter checks by name pattern |
| `--tags=<tags>` | Filter by tags |
| `--list` | List matching checks without running them |
| `--no-fail-on-no-matching` | Accept an intentionally empty test selection |
| `--max-failures=<n>` | Stop after n final failures (integer >= 1) |
| `--timeout=<seconds>` | Per-check running timeout; scheduling delay excluded |

## Recorded test sessions

Use `test-sessions` drilldown commands for recorded sessions after `checkly test`, `checkly trigger`, CI runs, or Playwright Reporter uploads when you need failure details, result IDs, or error-group context for RCA.

For cancelled or timed-out runs started by `checkly test`, `checkly trigger`, or `checkly pw-test`, inspect the recorded session with the existing commands below; cancellation handling is backend/runner wiring rather than a separate public `test-sessions` command or flag.

```bash
# List recent sessions
checkly test-sessions list

# List failed sessions from a branch as JSON
checkly test-sessions list --status failed --branch main --limit 20 --output json

# Filter sessions by provider or error group
checkly test-sessions list --provider github --error-group <error-group-id>

# Inspect a session summary and error-group IDs
checkly test-sessions get <session-id>

# Wait for a running session to finish before rendering
checkly test-sessions get <session-id> --watch

# Drill into one result or one error group
checkly test-sessions get <session-id> --result <result-id>
checkly test-sessions get <session-id> --error-group <error-group-id> --full-error
```

CLI **10.8.0+** renders unfinished API/browser/multi-step result details without requiring run data: `RUNNING`/`CANCELLED` appear as `running`/`cancelled`, missing response time as `-`, and absent request/response/errors are tolerated. Finished results retain their outcome. This fixes `test-sessions get <session-id> --result <result-id>` and the shared formatter used by `checks get <check-id> --result <result-id>` in detail/Markdown output; it adds no test reporter field or polling guarantee. JSON retains the API payload, including pending data when supplied. [Result formatter](https://github.com/checkly/checkly-cli/blob/615054d3a8b91f594ea2f4b1e53ddcd3313b4e9d/packages/cli/src/formatters/check-result-detail.ts); [result schema](https://github.com/checkly/checkly-cli/blob/615054d3a8b91f594ea2f4b1e53ddcd3313b4e9d/packages/cli/src/rest/check-results.ts).

### `test-sessions list` flags

| Flag | Description |
|------|-------------|
| `--limit`, `-l` | Number of sessions to return (1-100; default 20). |
| `--cursor` | Cursor from previous output for pagination. |
| `--from` / `--to` | ISO date or Unix timestamp range filters. |
| `--status` | Filter by `running`, `failed`, `passed`, or `cancelled`; repeatable. |
| `--branch` | Filter by Git branch; repeatable. |
| `--user` / `--no-users` | Filter by commit owner/invoking user, or include sessions without users. |
| `--provider` | Filter by `github`, `vercel`, `api`, `trigger`, or `pw_reporter`; repeatable. |
| `--search`, `-s` | Search session text fields (3-200 characters). |
| `--error-group` | Filter by test-session error group ID. |
| `--output`, `-o` | Output format: `table`, `json`, or `md`. |

### `test-sessions get` flags

| Flag | Description |
|------|-------------|
| `--result`, `-r` | Show details for a specific test-session result ID. |
| `--error-group` | Show details for an error group ID from the session. |
| `--error-groups-limit` | Number of error-group IDs to show in the summary (default 5). |
| `--full-error` | Print complete raw error for an error group. |
| `--watch`, `-w` | Watch a running session until it completes before rendering. |
| `--output`, `-o` | Output format: `detail`, `json`, or `md`. |

## Workflows

### Basic testing

```bash
# Test everything
checkly test

# Output:
# Parsing your project... done
# Running 3 checks in us-east-1.
# 
# __checks__/api.check.ts
#  ✔ API Status Check (234ms)
# __checks__/homepage.spec.ts  
#  ✔ Homepage Check (2.1s)
# __checks__/login.spec.ts
#  ✔ Login Flow (3.4s)
#
# 3 passed, 3 total
```

### Test specific checks

```bash
# Single file
checkly test __checks__/api.check.ts

# Multiple files
checkly test __checks__/api.check.ts __checks__/homepage.spec.ts

# Pattern matching
checkly test __checks__/api-*.check.ts

# By name (grep)
checkly test --grep="Homepage"
```

### Verbose debugging

```bash
checkly test --verbose

# Shows:
# - Request/response details (API checks)
# - Console logs (browser checks)
# - Screenshots (on failure)
# - Full stack traces
# - Environment variables used
```

### Testing in different locations

```bash
# Test from EU datacenter
checkly test --location=eu-west-1

# Test from multiple locations (requires configuration)
# Set in checkly.config.ts:
checks: {
  locations: ['us-east-1', 'eu-west-1'],
}
```

### CI/CD integration

```yaml
# GitHub Actions
name: Test Checks
on: [push]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with:
          node-version: '22.13.0'
      
      - run: npm ci
      - run: npx --no-install checkly test
        env:
          CHECKLY_API_KEY: ${{ secrets.CHECKLY_API_KEY }}
          CHECKLY_ACCOUNT_ID: ${{ secrets.CHECKLY_ACCOUNT_ID }}
```

### GitHub Check re-runs

For optional GitHub Check Re-run integration and the job-ID/re-run-mode metadata forwarded with test sessions, see `checkly-advanced`. The `github` reporter writes a Markdown summary file; it does not emit annotations or enable that integration by itself.

### Test with retries

```bash
# Retry failed checks once
checkly test --retries=1

# Useful for flaky tests or network issues
```

### Environment variables

```bash
# Inline
API_BASE_URL=https://staging.example.com checkly test

# From .env file
checkly test --env-file=.env.test

# .env.test
API_BASE_URL=https://staging.example.com
API_KEY=test-key-123
```

## Reporters

The `github` and `json` file reporters send completed-check counters and retried-attempt progress to stderr, not into the report files. With `list`, `dot` or `ci`, that console reporter supplies progress; with `github,json`, only the first file reporter supplies it. They do not duplicate the startup `Running N checks` line. Stdout summaries and report formats are unchanged.

### Playwright runtime refusal and output

With CLI **10.6.0+**, Playwright Node versions/ranges are sent to Checkly after whitespace/leading-`v` normalization, without local major remapping. Invalid/unsupported requests can fail `test` and `pw-test` with the server message before normal results exist; fix the intended engine source with approval rather than assuming an empty/missing report means success. Deploy/preview Node request lines are stdout output from deploy, not a new test reporter field or artifact. Existing JSON/GitHub file destinations and stderr progress rules still apply. [Immutable engine source](https://github.com/checkly/checkly-cli/blob/c54a1f87902bafe6800e03be82214d6e7bc6acc8/packages/cli/src/constructs/playwright-check.ts).

### List reporter (default outside CI and agent mode)

```bash
checkly test --reporter=list

# Detailed output with timings
```

### Dot reporter

```bash
checkly test --reporter=dot

# Compact: . = pass, F = fail, T = timed out
```

### CI reporter

```bash
checkly test --reporter=ci

# Optimized for CI logs
```

### GitHub reporter

GitHub table cells escape pipes and replace CR/LF line breaks with spaces in check names, types and filenames, including unfinished rows. Like JSON, its progress goes to stderr; see the shared reporter rules above.

```bash
checkly test --reporter=github

# Writes ./checkly-github-report.md (override with CHECKLY_REPORTER_GITHUB_OUTPUT)
```

With CLI **10.5.0+**, when a session supplies a `Link` column, a run-error row without a result ID retains an empty link cell. If any row needs a `Filename` column, missing source files render as `-` for both completed and unfinished checks. These are source-backed output semantics, not captured help or binary output. [Immutable reporter source](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/reporters/github.ts).

### JSON reporter

JSON is written to `./checkly-json-report.json` (override with `CHECKLY_REPORTER_JSON_OUTPUT`). Parse that file; stdout contains a brief summary, saved-file notice and session URL, not the JSON report. Keep stderr separate for progress and diagnostics.

```bash
checkly test --reporter=json

# Writes ./checkly-json-report.json (override with CHECKLY_REPORTER_JSON_OUTPUT)
```

For failed gRPC, SSL, and traceroute monitors, terminal and JSON reporters include type-specific diagnostics when available. Inspect gRPC status/health/metadata, TLS certificate and handshake details, or traceroute hops/latency/packet loss before falling back to generic network troubleshooting.

## Validation before testing

`checkly validate` authenticates, reads account/runtime APIs, and loads and executes project/config code. It does not deploy resources or run checks, but it is not isolated, offline, or universally side-effect-free. Review project code and authorize its execution and API access before invoking it.

CLI **10.5.0+** refuses managed alert channels with `Integration not included in your plan` when the account reports their integration as `entitled: false`, including previously deployed channels. This blocks `validate`, `test`, `pw-test`, `deploy` (including `--no-plan`) and normal `import plan` execution (including `--preview`, when the existing local project contains an unentitled managed channel). Slack `connected` and `entitled` are separate: a connected app can still be refused, and a disconnected, unentitled app can report both errors. Email, plain webhook channels and `AlertChannel.fromId()` references are exempt from this entitlement check. An omitted integration or `entitled` field skips it; absence of a diagnostic is not proof that alerts work. Never bypass the gate by changing channel type, reference style or validation behavior. Obtain explicit approval before removing alert channels or changing plans; never automatically upgrade or pay.

[Immutable validation source](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/commands/validate.ts) and [entitlement source](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/constructs/alert-channel.ts).

## Testing strategies

Before running, resolve configuration errors: retired `me-south-1` in locations/defaults is rejected, and `--location me-south-1` fails with exit 2. A `SlackAppAlertChannel` with destinations fails when the account reports the Checkly Slack app as disconnected; confirm the intended account before connecting the app; channel removal requires explicit approval. The same validation applies to `validate`, `deploy` and `pw-test`.

If `test`, `pw-test` or `trigger` cannot connect to the result stream, the error identifies the Checkly connection failure and includes its cause in `Details`, including per-address causes from an aggregate connection error. Diagnose connectivity/proxy/broker configuration; an MQTT transport failure is not a failed assertion. Errors while processing results or reporter callbacks fail the run rather than escaping as unhandled queue/timer errors. Once the run stops, pending timers and queued results are cleared.

### Local-first workflow

```bash
# 1. Write Playwright test
cat > __checks__/new-feature.spec.ts

# 2. Test locally with Playwright (fastest)
npx playwright test __checks__/new-feature.spec.ts

# 3. Validate in Checkly runtime
checkly test __checks__/new-feature.spec.ts

# 4. Deploy when passing
checkly deploy
```

### Pre-deployment validation

```bash
# Run full test suite before deploy
checkly test && checkly deploy
```

### Debugging failures

```bash
# 1. Run with verbose output
checkly test __checks__/failing.spec.ts --verbose

# 2. Check for common issues:
#    - API endpoint changed?
#    - Auth token expired?
#    - Selector changed (browser checks)?
#    - Environment variable missing?

# 3. Test locally first (browser checks)
npx playwright test __checks__/failing.spec.ts --headed

# 4. Compare environments
#    - Local vs Checkly runtime
#    - Check Node.js version
#    - Check npm package versions
```

## Troubleshooting

### "No checks found to test"

**Solution**:
```bash
# Check configuration
checkly validate

# Verify files exist
ls -la __checks__/

# Check checkMatch pattern in checkly.config.ts
```

### "Check failed: Connection timeout"

**Causes**:
- Endpoint not accessible from Checkly locations
- Firewall blocking Checkly IPs
- Endpoint genuinely down

**Solution**:
```bash
# Test from different location
checkly test --location=eu-west-1

# For private endpoints, use private locations
```

### "Module not found" errors

**Cause**: npm package not available in Checkly runtime

**Solution**:
```bash
# Validate dependencies
checkly test --verify-runtime-dependencies

# See supported packages:
# https://www.checklyhq.com/docs/runtimes/
```

### Flaky tests

**Solution**:
```bash
# Enable retries
checkly test --retries=2

# Or configure in checkly.config.ts:
checks: {
  retryStrategy: RetryStrategyBuilder.fixedStrategy({
    maxRetries: 2,
    baseBackoffSeconds: 60,
  }),
}
```

## Testing vs Deploying

| Command | Purpose | Scheduled | Billed |
|---------|---------|-----------|--------|
| `checkly test` | Validation | ❌ No | ❌ No* |
| `checkly deploy` | Production monitoring | ✅ Yes | ✅ Yes |

*Test runs count towards your account's test run limit but are not billed separately.

## Related Skills

- See `checkly-deploy` for deploying checks after testing
- See `checkly-checks` for creating checks to test
- See `checkly-playwright` for Playwright-specific testing
- See `checkly-advanced` for retry strategies and reporters
