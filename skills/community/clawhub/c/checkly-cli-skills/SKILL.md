---
name: checkly-cli-skills
description: Comprehensive Checkly CLI command reference and Monitoring as Code workflows. Use when user mentions Checkly CLI, monitoring as code, synthetic monitoring, API checks, browser checks, Playwright testing, GitHub Check re-runs, gRPC/SSL/traceroute monitors, check deployment, account plans, entitlements, organization usage, credits, spending caps, or checkly commands. Routes to specialized sub-skills for auth, config, checks, monitors, testing, deployment, imports, account plan and usage, constructs, and advanced patterns. Triggers on checkly, GitHub Check Re-run button, repository_dispatch, monitoring as code, synthetic monitoring, checkly cli, checkly.
allowed-tools: Read Bash(checkly whoami:*) Bash(checkly checks list:*) Bash(checkly checks get:*) Bash(checkly account plan:*) Bash(checkly account usage:*)
metadata:
  {
    "openclaw":
      {
        "emoji": "✓",
        "requires": { "bins": ["node", "npx"], "env": ["CHECKLY_API_KEY", "CHECKLY_ACCOUNT_ID"] },
        "primaryEnv": "CHECKLY_API_KEY",
        "notes":
          [
            "Install the Checkly CLI in the project at an exact version (npm install --save-dev --save-exact checkly@10.10.0); no automatic installer is declared because the supported node installer can only install an unpinned global package.",
            "Requires Node.js 22.13.0 or later, plus a Checkly account and API key (signup at checklyhq.com/signup or via 'checkly login').",
            "Credentials can be set via environment variables (CHECKLY_API_KEY, CHECKLY_ACCOUNT_ID) or stored in platform-specific Checkly CLI configuration via 'checkly login'.",
            "Config stored in checkly.config.ts and auth credentials in system config.",
            "Browser checks optionally require playwright binary and @playwright/test dependency.",
          ],
      },
  }
---

# Checkly CLI Skills

Comprehensive Checkly CLI command reference and Monitoring as Code (MaC) workflows.

The current Checkly CLI requires Node.js 22.13.0 or later. Verify `node --version` before install, init, test, or deploy workflows; upgrading only the project dependency does not bypass the CLI's host-runtime floor.

## CLI invocation

Commands in this skill pack are written as `checkly <command>`. Run them with a version-pinned Checkly CLI: install it in the project with `npm install --save-dev --save-exact checkly@10.10.0`, commit the lockfile, and invoke it through the package manager (`npx --no-install checkly <command>` or `pnpm exec checkly <command>`). In CI, run `npm ci` and use the same `npx --no-install checkly` form, because the project-local binary is not on `PATH`. Do not run Checkly through a package runner that downloads an unpinned version on demand.

## Credentials and data handling

This skill pack needs two credentials, read by the Checkly CLI from the environment or from `checkly login`: `CHECKLY_API_KEY` and `CHECKLY_ACCOUNT_ID`. Every other variable in the examples (`API_TOKEN`, `TEST_EMAIL`, `TEST_PASSWORD`, `NPM_TOKEN`, `API_BASE_URL`) is a placeholder for the user's own application and is not required by Checkly. Do not open, print, copy or transmit files that hold credentials or registry tokens; pass secrets only as environment-variable references. Commands that change a Checkly account (`deploy`, `destroy`, `import commit`, `members update`, `members delete`, `account spending-cap`) need explicit user approval before they run.

## Process and output contract

For source-backed details on reporter streams, validation, crash reporting, native-parser compatibility and error diagnosis, read [runtime contracts](references/runtime-contracts.md).

Commands return results on stdout and progress, warnings, human-readable errors, hints and prompts on stderr. Keep streams separate for JSON parsing. Exit codes: 0 success, 1 failure, 2 invalid flags/arguments, 3 confirmation required. A second Ctrl+C terminates with SIGINT (shell status 130).

Deploy plans by default and schedules no immediate checks unless `--schedule-on-deploy` is set. No-change plans need no confirmation. `test` and `pw-test` fail on an empty selection; only `test --no-fail-on-no-matching` opts out. See `checkly-deploy` and `checkly-test` for the full contracts.

When no reporter is configured, CI and agent runs use `ci`, other runs use `list`. Jenkins, TeamCity and AWS CodeBuild are detected; `CI=false`, `0`, `no` or `off` disables CI mode even on GitHub/GitLab hosts. Login/logout/switch/create-checkly prompt only when stdin and stderr are terminals: piping stdout preserves prompts, redirecting stderr disables them.

A global CLI or a version-qualified package-runner invocation such as `npx checkly@10.10.0` delegates to the project's installed CLI. A version mismatch prints which version actually runs. `CHECKLY_NO_DELEGATION=1` opts out; a failed delegation warns and falls back to the invoking CLI. If construct creation reports two installations, align resolution and run the project dependency rather than mixing construct identities.

`init` can initialize an empty directory in CI/agent mode, including creating package.json. When it creates `checkly.config.ts` it also rewrites the `checkly` dependency to `latest` and can install Checkly's bundled agent skill into the project, so prefer writing `checkly.config.ts` yourself (see "Installation methods"); if `init` was run, restore the pin with `npm install --save-dev --save-exact checkly@10.10.0`. Agent output uses `status: "success"` or `status: "error"` with `message`; failures exit 1. `api` preserves binary bytes and JSON string/null responses; `--jq` requires JSON.


For CLI **10.7.0+** missing alert secret/API key/webhook URL diagnostics, use `checkly-constructs` or `checkly-config`; for external private-location slug generation, nullable resources, formatting, drift diffs and Playwright construct exports, use `checkly-import`. Test/import secret-check exemptions preserve entitlement checks.

For Rootly alert channels or maintenance cron schedules (`repeatCron`), use `checkly-constructs`; for Playwright Node version/range detection or refusal, use `checkly-playwright`; for deploy Node output and preview validation failures, use `checkly-deploy`. These contracts describe CLI **10.6.0+**; earlier compatibility minima below remain unchanged.

`validate` is listed as a core command in CLI **10.5.0+**. Route project validation and alert integration refusal to `checkly-config`. `checkly validate` authenticates, reads account/runtime APIs, and loads and executes project/config code. It does not deploy resources or run checks, but it is not isolated, offline, or universally side-effect-free. Review project code and authorize its execution and API access before invoking it.

For existing-group test scheduling failures (`checkRunJobs[0].group.name is required` with `CheckGroupV2.fromId()` or `CheckGroupV1.fromId()`), route to `checkly-test` and `checkly-groups`. CLI **10.7.1+** preserves null group references in test payloads; this does not change deploy ownership or triggered-run APIs.

For maintenance description ownership (omission clears stored text) and legacy `triggerIncident` deprecation/v3 automation, use `checkly-constructs` and `checkly-deploy`; for import preview reporting, use `checkly-import`; for unfinished result rendering, use `checkly-test`. For native-parser `Illegal instruction` / exit 132 on non-BMI2 x86-64 GNU/Linux, read [runtime contracts](references/runtime-contracts.md#native-parser-compatibility). These contracts require CLI **10.8.0+**, except the parser correction requires **10.8.1+**.

For CLI **10.9.0+** maintenance `statusPageVisibility`, v3 page/component links and reminders, use `checkly-constructs`; for import/codegen and drift rendering use `checkly-import`; for local write-back and deployment resets use `checkly-deploy`. Omitting visibility hides and unlinks it on the next deploy. CLI **10.10.0+** adds deprecated v2 maintenance-page links and guarded reference write-back; see the same skills for exact scope. Earlier feature minima and the Node 22.13.0 host floor remain unchanged.

## Choose CLI or MCP first

This skill pack drives the `checkly` CLI in a shell. Use the CLI for authoring, testing, importing, and deploying Monitoring as Code. Checkly MCP covers only a subset of live-account work: check status/results, test sessions, root-cause analysis, triggering deployed checks, and incidents.

Before the first command that talks to the Checkly API:

1. With shell access, run `checkly whoami` once.
   - If it succeeds, continue with the CLI, even when Checkly MCP tools are also connected.
   - If authentication fails, do not work around it for authoring, testing, imports, or deploys; authenticate with `checkly login` or `CHECKLY_API_KEY` plus `CHECKLY_ACCOUNT_ID`.
   - For supported live-account work only, an authenticated Checkly MCP connection may be used as a fallback. Call its `whoami` tool first and name the account being used.
2. Without shell access, use connected Checkly MCP tools only for their supported live-account operations. The MCP server cannot replace the CLI for Monitoring as Code.

Never mix CLI and MCP evidence without confirming that both sessions use the same account ID. A fallback write still requires the same explicit review/confirmation as the corresponding CLI action.

Run `checkly skills` before choosing a live CLI action. It loads the current action list locally and does not require Checkly authentication.

## Quick start

```bash
# Install the pinned CLI in the project (see "Installation methods" for a new project)
npm install --save-dev --save-exact checkly@10.10.0

# Test project checks in the Checkly runtime
checkly test

# Deploy to Checkly cloud
checkly deploy

# Inspect Checkly's bundled CLI agent references when needed
checkly skills
```

## What is Monitoring as Code?

The Checkly CLI provides a TypeScript/JavaScript-native workflow for coding, testing, and deploying synthetic monitoring at scale. Define your monitoring checks as code, test them locally, version control them with Git, and deploy through CI/CD pipelines.

**Key benefits:**
- **Codeable** - Define checks in TypeScript/JavaScript
- **Testable** - Run checks locally before deployment
- **Reviewable** - Code review your monitoring in PRs
- **Native Playwright** - Use standard @playwright/test specs
- **CI/CD Native** - Integrate with your deployment pipeline

## Skill organization

This skill routes to specialized sub-skills by Checkly domain:

**Getting Started:**
- `checkly-auth` - Authentication setup and login
- `checkly-config` - Configuration files (checkly.config.ts), project setup, project validation and alert integration entitlements
- `checkly-members` - Account member and pending-invite listing, role updates, and removals
- `checkly-usage` - Account plans, contract/self-service usage and projections, grouped series, and authorized spending-cap changes

**Core Workflows:**
- `checkly-test` - Local testing workflow with checkly test
- `checkly-deploy` - Deployment to Checkly cloud
- `checkly-import` - Import existing checks from Checkly to code

**Check Types:**
- `checkly-checks` - API checks, browser checks, multi-step checks
- `checkly-monitors` - Heartbeat, TCP, DNS, URL, gRPC, SSL, and traceroute monitors
- `checkly-groups` - Check groups for organization and shared config

**Advanced:**
- `checkly-constructs` - Constructs system and resource management
- `checkly-playwright` - Playwright test suites and configuration
- `checkly-advanced` - Retry strategies, reporters, GitHub Check Re-run button and repository-dispatch handler setup, environment variables, bundling

**Operations:**
- `checkly-members` - Audit and manage Checkly account access with `checkly members`
- `checkly-usage` - Route account questions precisely: `checkly account plan` for plans, entitlements, feature limits, or private-location availability; `checkly account usage terms/term/summary/series/projections` for contract/self-service consumption; `checkly account spending-cap` for overage limits, requiring explicit exact-account/value or removal authorization before writes
- `checkly-test` - Also covers `checkly test-sessions` for recorded test-session drilldown and RCA context
- `checkly-checks` - Inspect, run, and delete deployed checks with `checkly checks`; confirm live-run targets before `checks run`, and use `checks delete --dry-run` before destructive deletes
- `checkly-assets` - List/download result assets such as logs, traces, videos, screenshots, pcap, reports, and files for failure investigation

## When to use Checkly CLI vs Web UI

**Use Checkly CLI when:**
- Defining monitoring as part of your codebase
- Automating check creation/updates in CI/CD
- Testing checks locally during development
- Version controlling monitoring configuration
- Managing multiple checks efficiently
- Integrating monitoring with application deployments

**Use Web UI when:**
- Exploring Checkly for the first time
- Viewing dashboards and historical results
- Analyzing check failures and incidents
- Managing account-level settings
- Configuring alert channels (email, Slack App, PagerDuty)
- Setting up private locations

## Common workflows

### New project setup

```bash
# Initialize project with a pinned CLI, then add checkly.config.ts (see "Installation methods")
mkdir my-checkly-project && cd my-checkly-project
npm init -y
npm install --save-dev --save-exact checkly@10.10.0

# Authenticate
checkly login

# Test in the Checkly runtime
checkly test

# Deploy to cloud
checkly deploy
```

### Daily development

```bash
# Create new API check
cat > __checks__/api-status.check.ts <<'EOF'
import { ApiCheck, AssertionBuilder } from 'checkly/constructs'

new ApiCheck('api-status-check', {
  name: 'API Status Check',
  request: {
    url: 'https://api.example.com/status',
    method: 'GET',
    assertions: [
      AssertionBuilder.statusCode().equals(200),
      AssertionBuilder.responseTime().lessThan(500),
    ],
  },
})
EOF

# Test in the Checkly runtime
checkly test

# Deploy when ready
checkly deploy
```

### Browser check with Playwright

```bash
# Create browser check
cat > __checks__/homepage.spec.ts <<'EOF'
import { test, expect } from '@playwright/test'

test('homepage loads', async ({ page }) => {
  const response = await page.goto('https://example.com')
  expect(response?.status()).toBeLessThan(400)
  await expect(page).toHaveTitle(/Example/)
  await page.screenshot({ path: 'homepage.jpg' })
})
EOF

# Test with Playwright locally (faster)
npx playwright test __checks__/homepage.spec.ts

# Test via Checkly runtime
checkly test __checks__/homepage.spec.ts

# Deploy
checkly deploy
```

### Import existing checks

```bash
# Preview generated code without creating a plan
checkly import plan --preview

# Create the plan and generated code
checkly import plan

# Review generated code
git diff

# Apply one reviewed plan, but keep it pending during PR review
checkly import apply --plan-id <plan-id> --no-commit

# After the generated code is merged into the deployment branch, preview commit
checkly import commit --plan-id <plan-id> --dry-run
```

Do not deploy generated import code before applying its plan: that can create duplicate resources. Keep the applied plan pending until the generated code is durable, then commit it through the confirmation protocol in `checkly-import`.

### Agent-mode confirmation protocol

Write commands such as `deploy`, `destroy`, `import commit`, and `import cancel` return exit code 3 with `status: "confirmation_required"` in agent mode. Present the returned `changes` to the user, then run the returned `confirmCommand` verbatim only after explicit approval. Do not append `--force` yourself, remove flags that appear in the returned command, or assume parser-default flags are user intent.

### Inspect deployed check failures

```bash
# List failing checks
checkly checks list --status failing

# Inspect a deployed check and recent runs
checkly checks get <check-id>
checkly checks get <check-id> --output json

# Drill into an error group or specific result
checkly checks get <check-id> --error-group <error-group-id>
checkly checks get <check-id> --result <result-id>
```

When investigating a deployed failure, look for `errorGroups`, `rootCause`, or `RCA` fields in the output. If Checkly already surfaced Rocky AI root-cause analysis, reuse that context before suggesting additional debugging steps.

If `rca run` reports `Rocky AI is disabled for this account.` (exit 1; JSON `code: "ERR_ROCKY_AI_DISABLED"`), an account owner must enable Rocky AI using the account-settings link in the error. Do not retry or edit checks to fix this account setting. This code identifies the disabled-feature condition, not every HTTP 403.

To trigger deployed checks rather than test local project definitions, route to `checkly-checks` for `checkly checks run`. This creates live check sessions using deployed locations and alerting rules, so confirm the intended check IDs or tags before running it; omitting selectors targets all deployed checks.

For alerting questions, use read-only JSON/API evidence before table output:

```bash
checkly checks get <check-id> --output json
checkly api /v1/checks/<check-id>
checkly alert-channels list --output json --limit 100
```

Only fetch alert-channel details for channel IDs referenced by the selected check or matching group. If the raw REST check payload has a non-null `groupId`, inspect groups once with `checkly api /v1/check-groups` and match that ID. Inspect returned `doubleCheck` and `retryStrategy` for retry behavior; removing `groupId` and `doubleCheck` from construct inputs did not remove those REST fields. Do not probe guessed account/global alerting endpoints; if output only shows `useGlobalAlertSettings: true`, say global alert settings are selected but their policy details were not available in the inspected CLI/API output.

## Decision Trees

### "What type of check should I create?"

```
What are you monitoring?
├─ REST API / HTTP endpoint
│  ├─ Simple availability → API Check (request + status assertion)
│  ├─ Complex validation → API Check; sequential API flows → Multi-Step Check
│  └─ Just uptime/ping → URL Monitor (simpler, faster)
│
├─ Web application / User flow
│  ├─ Single page → Browser Check (one .spec.ts file)
│  ├─ Multiple browser steps → Browser Check
│  └─ Full test suite → Playwright Check Suite (playwright.config.ts)
│
└─ Service health / Infrastructure
   ├─ Periodic heartbeat → Heartbeat Monitor
   ├─ TCP port → TCP Monitor
   ├─ DNS record → DNS Monitor
   ├─ Simple HTTP → URL Monitor
   ├─ gRPC method / health service → gRPC Monitor
   ├─ Certificate / TLS posture → SSL Monitor
   └─ Network path / packet loss → Traceroute Monitor
```

**Quick reference:**
- **API Check**: HTTP requests with assertions (status, headers, body, response time)
- **Browser Check**: Single Playwright spec file for web testing
- **Multi-Step Check**: Sequential API workflows using Playwright request APIs
- **Playwright Check Suite**: Multiple Playwright tests with projects/parallelization
- **Monitors**: Simple health checks without code execution

### "Test locally or deploy?"

```
What stage are you at?
├─ Developing new check
│  ├─ Browser check → npx playwright test (fastest iteration)
│  └─ API check → checkly test (includes assertions)
│
├─ Ready to validate
│  └─ checkly test (runs in Checkly runtime, catches issues)
│
└─ Ready for production
   └─ checkly deploy (schedule checks to run continuously)
```

**Testing hierarchy:**
1. `npx playwright test` - Fastest, local Playwright execution (browser checks only)
2. `checkly test` - Validates in Checkly runtime, catches compatibility issues
3. `checkly deploy` - Deploys for continuous scheduled monitoring

### "File-based or construct-based checks?"

```
How do you want to define checks?
├─ Auto-discovery (convention over configuration)
│  ├─ Browser checks → *.spec.ts files matching testMatch pattern
│  ├─ Multi-step → *.check.ts files with MultiStepCheck construct
│  └─ API checks → *.check.ts files with ApiCheck construct
│
└─ Explicit definition
   ├─ Programmatic → Construct instances in .check.ts files
   └─ Full control → Playwright Check Suite with playwright.config.ts
```

**Patterns:**
- **Auto-discovery**: Configure `checks.browserChecks.testMatch` in checkly.config.ts
- **Explicit constructs**: Import from `checkly/constructs` and instantiate
- **Playwright projects**: Define multiple test suites with different configs

### "Where should configuration go?"

```
What are you configuring?
├─ Project-level (all checks)
│  └─ checkly.config.ts → defaults, locations, frequency, runtime
│
├─ Group-level (related checks)
│  └─ CheckGroup construct → shared settings for subset of checks
│
└─ Check-level (individual)
   └─ Check constructor → override defaults for specific check
```

**Configuration hierarchy** (specific overrides general):
1. Check-level properties (highest priority)
2. CheckGroup properties
3. checkly.config.ts defaults
4. Checkly account defaults (lowest priority)

## Project structure

Typical Checkly CLI project:

```
my-monitoring-project/
├── checkly.config.ts          # Project configuration
├── __checks__/                # Check definitions
│   ├── api.check.ts           # API check construct
│   ├── homepage.spec.ts       # Browser check (auto-discovered)
│   ├── login.spec.ts          # Another browser check
│   └── utils/
│       ├── alert-channels.ts  # Shared alert channel definitions
│       └── helpers.ts         # Shared helper functions
├── playwright.config.ts       # Playwright configuration (optional)
├── package.json
└── node_modules/
    └── checkly/               # CLI package with constructs
```

## Checkly bundled agent references

Migration warning: `checkly rules` is removed and exits 127; use `checkly skills` instead when you need Checkly's bundled AI-agent documentation, actions, or reference snippets:

```bash
checkly skills
checkly skills configure
checkly skills configure api-checks
checkly skills install
```

This repository is an external multi-skill package for agent clients. Use the bundled `skills` command when inspecting or installing upstream guidance. File read/write failures exit 1. In CLI **10.3.0+**, upstream installer targets also include `kiro` (`.kiro/skills/checkly`) and `antigravity`, `devin`, `mistral-vibe`, `zed`, `kilo-code` (each `.agents/skills/checkly`). These are upstream single-skill destinations, separate from this repository's selective installation. Installation or overwrite requires user authorization; this reference does not authorize either. [Immutable target map](https://github.com/checkly/checkly-cli/blob/c58d58c171152336dfc87f2e7b77e742f9b4ffa5/packages/cli/src/services/skills.ts).

## Installation methods

### New or existing project (recommended)

```bash
# New project only: create the directory and package.json
mkdir my-checkly-project && cd my-checkly-project
npm init -y

# Install the CLI at an exact version and commit the lockfile
npm install --save-dev --save-exact checkly@10.10.0
mkdir -p __checks__
```

Then create `checkly.config.ts` in the project root:

```typescript
// checkly.config.ts
import { defineConfig } from 'checkly'

export default defineConfig({
  projectName: 'My Application Monitoring',
  logicalId: 'my-app-prod',
  checks: {
    frequency: 5,
    locations: ['us-east-1', 'eu-west-1'],
    runtimeId: '2025.04',
    checkMatch: '**/__checks__/**/*.check.{js,ts}',
    browserChecks: { testMatch: '**/__checks__/**/*.spec.{js,ts}' },
  },
})
```

The `create-checkly` initializer and `checkly init` are not used here: both write a floating `"checkly": "latest"` dependency into `package.json`, even when the initializer itself is version-pinned.

### Global installation (not recommended)

```bash
npm install -g checkly@10.10.0
checkly test
```

**Note**: Prefer the project-local install and run it with `npx --no-install checkly <command>`, so each project uses its own pinned CLI version.

## Related Skills

**Getting started:**
- See `checkly-auth` for authentication setup
- See `checkly-config` for project configuration
- See `checkly-test` for local testing workflow
- See `checkly-usage` for account plans, entitlements, contract credits, self-service USD usage, usage reporting, and spending caps

**Creating checks:**
- See `checkly-checks` for API and browser checks
- See `checkly-monitors` for simpler health checks
- See `checkly-playwright` for full test suite setup

**Advanced workflows:**
- See `checkly-deploy` for deployment strategies
- See `checkly-constructs` for understanding the object model
- See `checkly-advanced` for retry strategies, reporters, and opt-in GitHub Check re-runs

**Import existing:**
- See `checkly-import` to migrate from web UI to code
