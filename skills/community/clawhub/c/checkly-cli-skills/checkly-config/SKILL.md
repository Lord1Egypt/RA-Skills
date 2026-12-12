---
name: checkly-config
description: Configure Checkly CLI projects with checkly.config.ts including project settings, check defaults, file discovery patterns, runtime configuration, and Playwright integration. Use when setting up new projects, configuring check discovery, setting global defaults, validating projects, diagnosing alert integration entitlement refusals, or troubleshooting project structure. Triggers on checkly.config, configuration, project setup, check discovery, defaults, checkly validate, project validation, alert entitlements, Integration not included in your plan.
allowed-tools: Read Bash(checkly whoami:*) Bash(checkly checks list:*) Bash(checkly checks get:*) Bash(checkly account plan:*) Bash(checkly account usage:*)
---

# checkly config

Commands are written as `checkly <command>`. Install the pinned CLI in the project with `npm install --save-dev --save-exact checkly@10.10.0`, then run each command as `npx --no-install checkly <command>`; the project-local binary is not on `PATH`, and this form never downloads a different version.

Configure Checkly CLI projects with `checkly.config.ts`.


CLI **10.7.0+** rejects `undefined`/`null` required channel values as not set and empty/whitespace-only strings as invalid, without reporting their values. This covers incident.io/Opsgenie/Telegram `apiKey`, PagerDuty `serviceKey`, Rootly `secret`, and Slack/webhook `url` (including inherited Rootly, incident.io and Teams URLs). `deploy` (including `deploy --preview`) and `validate` check them; `test`, `pw-test` and normal `import plan` (including `--preview`) skip only this new presence check before config loads. Entitlement and Slack connection checks still apply, as do user-written module-load guards. TypeScript `!` is not a runtime guard. Supply approved values where deployment runs; never print secrets to diagnose this error. [Immutable predicate](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/constructs/alert-channel.ts), [command scope](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/commands/import/plan.ts), [test scope](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/commands/test.ts), [pw-test scope](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/commands/pw-test.ts).

## Quick start

```typescript
// checkly.config.ts
import { defineConfig } from 'checkly'

export default defineConfig({
  projectName: 'My App',
  logicalId: 'my-app-monitoring',
  repoUrl: 'https://github.com/acme/my-app',
  checks: {
    frequency: 5,
    locations: ['us-east-1', 'eu-west-1'],
    tags: ['production', 'api'],
    runtimeId: '2025.04',
    checkMatch: '**/__checks__/**/*.check.{js,ts}',
    browserChecks: {
      testMatch: '**/__checks__/**/*.spec.{js,ts}',
    },
  },
  bundle: {
    packages: {
      embed: ['@acme/**', '!@acme/public-*'],
      prune: {
        peerDependencies: ['**', '!@acme/runtime-peer'],
      },
    },
  },
  runner: {
    cache: {
      install: {
        version: '2026-09-04',
      },
    },
    registries: {
      upstreams: {
        npmjs: { url: 'https://registry.npmjs.org/' },
        internal: {
          url: 'https://npm.example.com/',
          auth: { type: 'bearer', token: '${INTERNAL_NPM_TOKEN}' },
        },
      },
      packages: [
        { pattern: '@acme/**', upstreams: ['internal'] },
        { pattern: '**', upstreams: ['npmjs'] },
      ],
    },
  },
})
```

These top-level package controls apply only to Playwright Check Suites:

- `bundle.packages.embed` downloads verified package tarballs on the CLI machine and uploads them when runners cannot reach the source registry. Entries apply in order; `!` excludes prior selections, `*` stays within one package-name segment, and `**` crosses the `/` scope separator.
- `bundle.packages.prune` rewrites only bundled `package.json` copies, removing dependencies that remote installation does not need. It does not edit workspace files.
- `runner.registries` overrides registry routing only on Checkly runners. Rules are first-match-wins and must end with an exact `**` catch-all. Bearer tokens must be a single `${VAR}` reference resolved from Checkly environment variables; never put a literal credential in config.

See `checkly-playwright` for supported lockfiles, member-scoped pruning, cache effects, validation, and secret-handling details.

### Dependency-cache invalidation

Checkly caches installed dependencies for Playwright Check Suites using the workspace's dependency inputs—the lockfile plus every workspace member's `package.json` and registry configuration, whether or not that member is in the bundle—plus the bundle's own install inputs, including registry configuration and the resolved embedded/pruned package sets. The key can therefore change without a file edit when a different set of workspace members lands in the bundle. To invalidate that cache persistently for deployed and scheduled suites, set `runner.cache.install.version` to a string or safe integer and change it when dependencies must be reinstalled:

```typescript
export default defineConfig({
  projectName: 'My App',
  logicalId: 'my-app-monitoring',
  runner: {
    cache: {
      install: {
        version: process.env.DEPENDENCY_CACHE_VERSION,
      },
    },
  },
})
```

This runner-level setting applies to the one code bundle shared by all Playwright Check Suites. An unset or empty-string value leaves the cache key unchanged, so an optional environment variable is safe. Migration warning: `caching` is removed and fails configuration loading. Replace `caching.dependencyCache.version` with `runner.cache.install.version` and ensure every environment uses a CLI that supports the current setting. For one ad-hoc reinstall, use `--refresh-cache` with `checkly test`, `checkly pw-test`, `checkly trigger`, or `checkly checks run` instead of changing committed configuration.

## Project validation

`checkly validate` authenticates, reads account/runtime APIs, and loads and executes project/config code. It does not deploy resources or run checks, but it is not isolated, offline, or universally side-effect-free. Review project code and authorize its execution and API access before invoking it.

For the visible core command, flags, diagnostic order, alert entitlement refusal and exemptions, read [project validation](references/validation.md).

## Configuration validation diagnostics

Commands that load `checkly.config.*` collect configuration problems and render them with config-file attribution instead of stopping at the first error. `test`, `pw-test`, `validate`, `deploy`, and `import plan` show config diagnostics before project or construct diagnostics; fatal config diagnostics exit with status 1. Read and fix the full set before rerunning rather than addressing only the first line.

`checkly trigger` also rejects an invalid config instead of silently continuing. A missing or otherwise unloadable config can still be tolerated by trigger-only workflows, so use `checkly validate` when the config itself must be proved valid. Human-readable diagnostics go to stderr; command results go to stdout. Use exit status to distinguish failure (1), invalid arguments (2), and pending confirmation (3). Removed properties are errors, including when passed through JavaScript or type casts.

Constructs may be declared directly in `checkly.config.*`. The CLI records that config file as their declaring source, so relative paths on those constructs resolve from the config file's directory rather than the shell's working directory. This includes a config-declared `CheckGroup`'s `browserChecks.testMatch` and a setup script's `entrypoint`; keep those paths relative to the config file and do not rewrite them as process-relative workarounds.

## Deployment defaults and runtime diagnostics

Dashboard display settings belong on the `Dashboard` construct, not a new `checkly.config.ts` key. CLI **10.4.0+** accepts `sortByStatus` (default `false`, failing checks first), `showCheckRunLinks` (default `false`, bar-chart run links), and `showGroupNames` (default `true`). Only omitted text properties are cleared: `logo` and `header` to `''`; `customUrl`, `customDomain`, `favicon`, `link`, `description` to `null`. Every other omitted Dashboard property preserves its stored value, including web edits; this includes tags, layout, refresh/pagination, display/privacy booleans and custom CSS. Set intended values explicitly. [Immutable construct source](https://github.com/checkly/checkly-cli/blob/34833c407768368d6ce64c759a979aec029b732f/packages/cli/src/constructs/dashboard.ts) and [CSS bundle source](https://github.com/checkly/checkly-cli/blob/34833c407768368d6ce64c759a979aec029b732f/packages/cli/src/constructs/dashboard-bundle.ts).

Deploy writes properties carried in its payload; omission behavior is resource- and property-specific, not universal ownership of stored values. For checks, omitting description/intent clears it; omitting automatic repair restores account inheritance. Retry defaults and alert-channel/dashboard/private-location/maintenance resets are listed in `checkly-deploy`; review the plan before applying web-only values that code would reset.

`checks.shouldFail` applies only to `ApiCheck`, `UrlMonitor` and `TcpMonitor`. It does not invert other check types. Migration warning: remove `checks.browserChecks.shouldFail` and `checks.multiStepChecks.shouldFail`, even when false. Other types that previously inherited true now deploy false, changing their pass/fail interpretation.

Deploy and validate warn when a check has neither public nor private locations after defaults/group settings are resolved. Set `checks.locations`, `checks.privateLocations`, or explicit group/check locations. The warning does not block deployment.

A `SlackAppAlertChannel` with nonempty `slackChannels` fails `validate`, `deploy`, `test` and `pw-test` when the account reports the Checkly Slack app as disconnected, including previously deployed channels. Confirm the intended account before connecting the app; removing the channel requires explicit approval. Connection does not establish plan entitlement; see [validation rules](references/validation.md). If the API omits Slack integration state, this check is skipped; that does not establish deliverability.

The native `oxc-parser` reads TypeScript without loading the project's TypeScript compiler, including projects using TypeScript 7. Stricter syntax parsing rejects constructs such as an uninitialized `const` or `await` as an identifier; accessor class fields are supported. A missing platform-native parser package requires reinstalling dependencies with optional packages on the target OS, rather than copying `node_modules` across systems. Malformed `tsconfig.json` is ignored as absent; validate its syntax independently when module/path settings matter.

Check bundling excludes dependencies reached only through declaration-level `import type`, `export type { X } from`, or `export type * from`. It still follows `import { type X } from`: although Checkly's runtime erases that import, a project compiled with `verbatimModuleSyntax` can retain a side-effect import. This is not a blanket exclusion of files containing only types.

Each construct is attributed to the file that declares it, including shared modules. This controls deploy-plan source labels, test file filters, list grouping and relative `entrypoint` paths. When `repoUrl` is unset, deploy/test resolve it from GitHub Actions repository variables, then git `origin`, converting SSH URLs to HTTPS and removing credentials. `init` records the resolved URL in generated config.

Set authentication environment variables before the command starts; loading another `.env` from config/check code cannot change the authenticated account or endpoint mid-run. See `checkly-auth`.


## Configuration file structure

### Required properties

```typescript
{
  projectName: string,    // Display name in Checkly UI
  logicalId: string,      // Unique project identifier
}
```

**Example:**
```typescript
export default defineConfig({
  projectName: 'E-commerce API',
  logicalId: 'ecommerce-api-prod',
})
```

### Check defaults

Configure defaults that apply to all checks:

```typescript
{
  checks: {
    frequency: number,              // Minutes between checks (1, 5, 10, 15, 30, 60, etc.)
    locations: string[],            // Checkly datacenter locations
    tags: string[],                 // Tags for organization
    runtimeId: string,              // Runtime version (e.g., '2025.04')
    
    // File discovery
    checkMatch: string | string[],  // Pattern for check files
    ignoreDirectoriesMatch: string[], // Directories to skip
    
    // Alert settings
    alertChannels: AlertChannel[],  // Default alert channels
    
    // Retry configuration
    retryStrategy: RetryStrategy,   // Default retry behavior
  }
}
```

**Example with comprehensive defaults:**
```typescript
import { defineConfig } from 'checkly'
import { RetryStrategyBuilder } from 'checkly/constructs'

export default defineConfig({
  projectName: 'Production Monitoring',
  logicalId: 'prod-monitoring',
  checks: {
    frequency: 5,
    locations: ['us-east-1', 'us-west-1', 'eu-west-1'],
    tags: ['production', 'critical'],
    runtimeId: '2025.04',
    
    retryStrategy: RetryStrategyBuilder.fixedStrategy({
      baseBackoffSeconds: 60,
      maxRetries: 2,
      maxDurationSeconds: 600,
      sameRegion: true,
    }),
    
    checkMatch: '**/__checks__/**/*.check.{js,ts}',
    ignoreDirectoriesMatch: ['**/node_modules/**', '**/.git/**'],
  },
})
```

### Browser check configuration

Auto-discover Playwright spec files as browser checks:

```typescript
{
  checks: {
    browserChecks: {
      testMatch: string | string[],  // Pattern to match spec files
      frequency: number,              // Override default frequency
      locations: string[],            // Override default locations
      tags: string[],                 // Additional tags
    }
  }
}
```

**Example:**
```typescript
export default defineConfig({
  checks: {
    frequency: 10,
    locations: ['us-east-1'],
    
    browserChecks: {
      testMatch: '**/__checks__/**/*.spec.{js,ts}',
      frequency: 5,  // Browser checks run more frequently
      tags: ['e2e', 'browser'],
    },
  },
})
```

### Playwright Check Suite

Configure full Playwright test suite as a single check:

```typescript
{
  checks: {
    playwrightConfigPath: string,    // Path to playwright.config.ts
    include: string | string[],       // Additional files to bundle
    
    playwrightChecks: [
      {
        name: string,
        frequency: number,
        testCommand: string,          // Command to run tests
        locations: string[],
        tags: string[],
      }
    ],
  }
}
```

**Example:**
```typescript
export default defineConfig({
  checks: {
    playwrightConfigPath: './playwright.config.ts',
    include: ['./fixtures/**/*.json'],
    
    playwrightChecks: [
      {
        logicalId: 'e2e-test-suite',
        name: 'E2E Test Suite',
        frequency: 10,
        testCommand: 'npm run test:e2e',
        locations: ['us-east-1', 'eu-west-1'],
        tags: ['e2e', 'critical'],
      },
    ],
  },
})
```

### CLI configuration

Configure CLI behavior. Omit `reporters` for automatic `ci` output in CI/agent mode and `list` elsewhere; set it only for an intentional override:

```typescript
{
  cli: {
    runLocation: string,            // Default location for 'checkly test'
    privateRunLocation: string,     // Private location slug
    verbose: boolean,               // Show full logs
    reporters: string[],            // Default reporters
    retries: number,                // Test retry attempts (0-3)
    maxFailures: number,            // Stop test/trigger after n final failures (integer >= 1)
  }
}
```

**Example:**
```typescript
export default defineConfig({
  cli: {
    runLocation: 'us-east-1',
    verbose: false,
    retries: 1,
  },
})
```

## File discovery patterns

### Check discovery

The CLI discovers check files using glob patterns:

| Pattern | Default | Discovers |
|---------|---------|-----------|
| `checkMatch` | `**/*.check.{js,ts}` | Explicit check definition files |
| `browserChecks.testMatch` | (none) | Auto-created browser checks from specs |
| `multiStepChecks.testMatch` | (none) | Auto-created multi-step checks |

**Examples:**

```typescript
// Discover checks in specific directory
checks: {
  checkMatch: '**/__checks__/**/*.check.ts',
}

// Multiple patterns
checks: {
  checkMatch: [
    '**/__checks__/**/*.check.ts',
    '**/monitoring/**/*.check.ts',
  ],
}

// Auto-discover browser checks
checks: {
  browserChecks: {
    testMatch: '**/__checks__/**/*.spec.ts',
  },
}
```

### Ignore patterns

Exclude directories from discovery:

```typescript
checks: {
  ignoreDirectoriesMatch: [
    '**/node_modules/**',
    '**/.git/**',
    '**/dist/**',
    '**/build/**',
  ],
}
```

**Note**: `node_modules` and `.git` are always ignored by default.

## Configuration hierarchy

Configuration values cascade from global to specific:

```
1. Checkly account defaults (lowest priority)
   ↓
2. checkly.config.ts defaults
   ↓
3. CheckGroup properties
   ↓
4. Individual check properties (highest priority)
```

**Example:**

```typescript
// checkly.config.ts - global defaults
export default defineConfig({
  checks: {
    frequency: 10,
    locations: ['us-east-1'],
  },
})

// check-group.ts - group overrides
const criticalChecks = new CheckGroup('critical-checks', {
  frequency: 5,  // More frequent than default
})

// api-check.ts - check-level override
new ApiCheck('auth-api', {
  name: 'Auth API',
  frequency: 1,  // Most frequent - overrides group and global
  group: criticalChecks,
  // locations inherited from config (us-east-1)
})
```

## Location configuration

### Available locations

`me-south-1` (Bahrain) is retired. Remove or replace it in check, monitor and group `locations`, shared `checks.locations`, and `cli.runLocation`. TypeScript no longer accepts it; JavaScript or casts fail configuration validation in `validate`, `deploy`, `test` and `pw-test`. An explicit `--location me-south-1` on `test`, `pw-test` or `trigger` is invalid input (exit 2); a retired configured run location is a configuration error (exit 1). Import-generated code omits the retired region.

Common Checkly datacenter locations:

| Region | Location Code |
|--------|---------------|
| US East (N. Virginia) | `us-east-1` |
| US West (California) | `us-west-1` |
| Europe (Ireland) | `eu-west-1` |
| Europe (Frankfurt) | `eu-central-1` |
| Asia Pacific (Singapore) | `ap-southeast-1` |
| Asia Pacific (Tokyo) | `ap-northeast-1` |
| South America (São Paulo) | `sa-east-1` |

**Example:**
```typescript
checks: {
  locations: ['us-east-1', 'eu-west-1', 'ap-southeast-1'],
}
```

### Private locations

For on-premise or private network monitoring:

```typescript
checks: {
  privateLocations: ['my-vpc-location'],
}

cli: {
  privateRunLocation: 'my-vpc-location',  // For testing
}
```

## Runtime configuration

### Runtime versions

Specify Node.js runtime and available npm packages:

```typescript
checks: {
  runtimeId: '2025.04',  // Latest runtime
}
```

**Runtime version format**: `YYYY.MM`

**To check available runtimes:**
```bash
# Runtime info shown during test/deploy
checkly test
```

### Environment variables

Set environment variables for all checks:

```typescript
import { defineConfig } from 'checkly'

export default defineConfig({
  checks: {
    environmentVariables: [
      { key: 'API_BASE_URL', value: 'https://api.example.com' },
      { key: 'API_KEY', value: process.env.API_KEY!, locked: true },
    ],
  },
})
```

**Environment variable hierarchy:**
1. Check-level variables (highest priority)
2. Group-level variables
3. Global account variables (set in Checkly UI)

## Workflows

### Initial project setup

1. **Create the project with a pinned CLI:**
   ```bash
   mkdir my-checkly-project && cd my-checkly-project
   npm init -y
   npm install --save-dev --save-exact checkly@10.10.0
   mkdir -p __checks__
   ```

   The `create-checkly` initializer and `checkly init` are not used here: both write a floating `"checkly": "latest"` dependency into `package.json`, even when the initializer itself is version-pinned.

2. **Edit checkly.config.ts:**
   ```typescript
   export default defineConfig({
     projectName: 'My Production Monitoring',
     logicalId: 'prod-monitoring',
     repoUrl: 'https://github.com/myorg/myapp',
     checks: {
       frequency: 5,
       locations: ['us-east-1', 'eu-west-1'],
       tags: ['production'],
       runtimeId: '2025.04',
     },
   })
   ```

3. **Test configuration:**
   ```bash
   checkly validate
   ```

### Migrating from auto-generated config

If CLI generates config automatically (when `playwright.config.ts` exists):

1. **Review generated config:**
   ```bash
   cat checkly.config.ts
   ```

2. **Customize settings:**
   ```typescript
   export default defineConfig({
     projectName: 'Your Project Name',  // Update this
     logicalId: 'your-project-id',      // Update this
     checks: {
       frequency: 10,
       locations: ['us-east-1'],
       playwrightConfigPath: './playwright.config.ts',
     },
   })
   ```

3. **Validate:**
   ```bash
   checkly validate
   ```

### Adding browser check auto-discovery

Enable auto-discovery for Playwright specs:

1. **Update checkly.config.ts:**
   ```typescript
   export default defineConfig({
     checks: {
       browserChecks: {
         testMatch: '**/__checks__/**/*.spec.ts',
       },
     },
   })
   ```

2. **Create checks directory:**
   ```bash
   mkdir -p __checks__
   ```

3. **Add Playwright specs:**
   ```bash
   # Specs are automatically discovered and deployed
   ls __checks__/*.spec.ts
   ```

4. **Test discovery:**
   ```bash
   checkly test
   # Should show auto-discovered checks
   ```

## Troubleshooting

### "No checks found"

**Cause**: `checkMatch` pattern doesn't match your files

**Solution**:
1. Verify file paths:
   ```bash
   find . -name "*.check.ts"
   ```

2. Update pattern in checkly.config.ts:
   ```typescript
   checks: {
     checkMatch: '**/your-directory/**/*.check.ts',
   }
   ```

3. Test:
   ```bash
   checkly validate
   ```

### "Cannot find module 'checkly'"

**Cause**: Missing checkly package

**Solution**:
```bash
npm install --save-dev --save-exact checkly@10.10.0
```

### "Duplicate logical ID"

**Cause**: Two resources have the same logical ID

**Solution**:
1. Ensure `logicalId` in checkly.config.ts is unique across your account
2. Check for duplicate check IDs in your code
3. Use descriptive, unique IDs: `'my-app-homepage-check'` not `'check-1'`

### Configuration not applying

**Cause**: More specific configuration overriding defaults

**Solution**:
1. Check configuration hierarchy (check > group > config > account)
2. Verify check isn't part of a group with different settings
3. Use `--verbose` flag to see resolved configuration:
   ```bash
   checkly test --verbose
   ```

## Existing-group test scheduling

Use `group: CheckGroupV2.fromId(123)` for an existing group, including a `playwrightChecks` entry. A missing group-name error while scheduling tests can be a run-payload problem rather than a missing config name: CLI **10.7.1+** preserves the reference's null group definition. Verify the effective project CLI version and retain intended membership; see `checkly-test` for payload distinctions and command scope.

## Related Skills

**Getting started:**
- See `checkly-auth` for authentication before using config
- See `checkly-test` to validate your configuration
- See `checkly-deploy` to deploy configured checks

**Check creation:**
- See `checkly-checks` for creating API and browser checks
- See `checkly-playwright` for Playwright test suite configuration
- See `checkly-groups` for organizing checks with groups
