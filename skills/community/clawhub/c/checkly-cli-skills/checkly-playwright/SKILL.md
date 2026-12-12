---
name: checkly-playwright
description: Configure Playwright test suites with Checkly including playwright.config.ts integration, multiple projects, and full test suite deployment. Use when running complete Playwright test suites as checks, managing multiple browsers, or leveraging Playwright's full feature set. Triggers on playwright config, test suite, playwright project, multiple browsers.
allowed-tools: Read Bash(checkly whoami:*) Bash(checkly checks list:*) Bash(checkly checks get:*) Bash(checkly account plan:*) Bash(checkly account usage:*)
---

# checkly playwright

Commands are written as `checkly <command>`. Install the pinned CLI in the project with `npm install --save-dev --save-exact checkly@10.10.0`, then run each command as `npx --no-install checkly <command>`; the project-local binary is not on `PATH`, and this form never downloads a different version.

Run full Playwright test suites as Checkly checks.

`pw-test` validates the project: remove retired `me-south-1` from locations/defaults, and resolve any `SlackAppAlertChannel` with destinations whose account reports a disconnected Checkly Slack app. Confirm the intended account before connecting the app; channel removal requires explicit approval. An explicit `--location me-south-1` fails with exit 2, including before `--create-check` can write that location. Missing Slack integration state in an API response skips that check.

The `github`/`json` reporters send completed-check counters and retried-attempt progress to stderr, leaving their summary/report formats unchanged. Only one file reporter supplies progress; `list`, `dot` or `ci` takes over when present. An MQTT connection failure now includes the underlying causes in `Details`; diagnose result-stream connectivity before changing test assertions.

CLI **10.5.0+** refuses managed alert channels with `Integration not included in your plan` when the account reports their integration as `entitled: false`, including previously deployed channels. This blocks `validate`, `test`, `pw-test`, `deploy` (including `--no-plan`) and normal `import plan` execution (including `--preview`, when the existing local project contains an unentitled managed channel). Slack `connected` and `entitled` are separate: a connected app can still be refused, and a disconnected, unentitled app can report both errors. Email, plain webhook channels and `AlertChannel.fromId()` references are exempt from this entitlement check. An omitted integration or `entitled` field skips it; absence of a diagnostic is not proof that alerts work. Never bypass the gate by changing channel type, reference style or validation behavior. Obtain explicit approval before removing alert channels or changing plans; never automatically upgrade or pay.

[Immutable entitlement source](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/constructs/alert-channel.ts) and [Slack checks](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/constructs/slack-app-alert-channel.ts).


`test` and `pw-test` skip the CLI **10.7.0+** alert-channel value check; entitlement and Slack connection checks still apply, and user-written module-load guards can still require secrets. `deploy` (including `deploy --preview`) and `validate` retain the value check, while normal `import plan` (including `--preview`) skips it; see `checkly-deploy` for deployment guidance. Never print secrets to diagnose failures. [Immutable test scope](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/commands/test.ts), [pw-test scope](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/commands/pw-test.ts).

CLI **10.7.0+** experimental `checkly/codegen` exports can generate a `PlaywrightCheck` construct, but cannot recover uploaded config/tests/dependencies. Review rebased or placeholder config paths against the original project. CLI `import` still refuses suites. [Immutable contract](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/constructs/playwright-check-codegen.ts).

## Playwright Check Suite

Deploy entire Playwright test suite:

```typescript
// checkly.config.ts
export default defineConfig({
  bundle: {
    packages: {
      embed: ['@acme/**', '!@acme/public-*'],
    },
  },
  checks: {
    playwrightConfigPath: './playwright.config.ts',
    playwrightChecks: [
      {
        logicalId: 'e2e-test-suite',
        name: 'E2E Test Suite',
        frequency: 10,
        testCommand: 'npm run test:e2e',
        locations: ['us-east-1', 'eu-west-1'],
        tags: ['e2e'],
      },
    ],
  },
})
```

## Structured check intent

`PlaywrightCheck` supports durable intent for Checkly root-cause analysis and check repair:

```typescript
import { PlaywrightCheck } from 'checkly/constructs'

new PlaywrightCheck('critical-browser-journey', {
  name: 'Critical Browser Journey',
  playwrightConfigPath: './playwright.config.ts',
  intent: {
    goal: 'Verify that users can complete the critical browser journey.',
    constraints: [
      {
        type: 'MUST_PRESERVE',
        statement: 'Do not weaken the final success assertion.',
      },
    ],
  },
})
```

The shorthand `checks.playwrightChecks` entries do not expose `intent`; use an explicit `PlaywrightCheck` construct when intent is required. Intent does not replace Playwright assertions. Provide an object to set or update intent; omit it or set `intent: null` to have none. Both omission and `null` clear any web-authored intent on deployment. A goal is required and limited to 2,000 trimmed characters. Constraints use exact uppercase types `REQUIRED_OUTCOME` or `MUST_PRESERVE`, with at most 20 of each type and 1,000 trimmed characters per statement.

## Playwright configuration

```typescript
// playwright.config.ts
import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './tests',
  fullyParallel: true,
  projects: [
    { name: 'chromium', use: { browserName: 'chromium' } },
    { name: 'firefox', use: { browserName: 'firefox' } },
    { name: 'webkit', use: { browserName: 'webkit' } },
  ],
})
```

### Runtime engine auto-detection

CLI **10.6.0+** sends Node versions/ranges to Checkly after trimming whitespace and removing one leading `v`; unsupported or invalid requests can fail instead of being remapped. Detection priority is `devEngines.runtime`, `engines.runtime`, `.node-version`, `.nvmrc`, `.tool-versions`, Volta, then `engines.node`. Node takes precedence over Bun. Read [Node.js requests](references/node-versions.md) for root-versus-package lookup, aliases, explicit engines, server resolution, deploy output and refusal diagnosis. Do not rely on earlier fixed patch or minimum-major mappings.

### Bun engines and grouping

When no Node source yields a request, Bun auto-detection tries the first `bun` entry in the project/workspace root's `.tool-versions`, then `.bun-version`, then `package.json` `engines.bun`. The package range is reduced to its minimum major.minor; file pins use major.minor. Volta does not select Bun. A detected Node request takes precedence even if Checkly will refuse it.

Use `Engine.bun('1.4')` to select Bun 1.4, or `Engine.bun('1')` for the latest available Bun 1.x. An auto-detected Bun 1.4.x pin resolves to 1.4; a pin of 1.5 or later within Bun 1.x resolves to 1.4 with a notice; Bun 2.x is refused. The host CLI still requires Node.js 22.13.0 or later.

Assign suites with `group: myGroup` on `PlaywrightCheck` or a `playwrightChecks` entry. Use a config-declared `CheckGroupV2` or `CheckGroupV2.fromId()` for an existing group. Removing the group property also removes the deployed association. See `checkly-constructs` for migration warnings. For a grouped `PlaywrightCheck` selected by `checkly test`, use CLI **10.7.1+** for correct existing-group run payloads. Ordinary `pw-test` creates an ad hoc suite without a group, although it shares the test runner. See `checkly-test`, `references/group-references.md`, for the scope and null-versus-undefined contract.

`checkly pw-test` exits 1 when no checks match. Its `--timeout` starts when a check actually runs (with an additional 900-second wait limit for one that never starts); see `checkly-test` for result statuses and reporting.


## Multiple projects

```typescript
playwrightChecks: [
  {
    logicalId: 'chromium-tests',
    name: 'Chromium Tests',
    testCommand: 'npx playwright test --project=chromium',
    frequency: 5,
  },
  {
    logicalId: 'cross-browser-tests',
    name: 'Cross-Browser Tests',
    testCommand: 'npx playwright test',
    frequency: 30,
  },
]
```

## Private package registries

The Checkly CLI resolves private registry settings for Playwright Check Suites on its own; do not add registry config files to `include`. Keep registry credentials as environment-variable references. See [private registries](references/private-registries.md).

### Automatic lockfile pruning

For monorepos whose bundle includes only part of the workspace, Checkly automatically prunes the bundled lockfile to the bundle's dependency graph. The workspace files are unchanged. Supported inputs are pnpm lockfile versions 6/9, npm lockfile versions 2/3, text `bun.lock`, and Yarn Berry `yarn.lock`; Yarn Classic is unsupported, and for binary `bun.lockb` regenerate a text lockfile with `bun install --save-text-lockfile`. pnpm 12 lockfiles that lead with a package-manager environment document are supported; pnpm emits this document when `package.json` declares a `packageManager` field. Version detection, pruning, and subset verification read only the application document, pnpm's regenerated output ships whole, and the `patchedDependencies` rewrite carries the environment document over verbatim. The workspace package-manager binary must be available on the CLI machine. npm and pnpm prefer cached registry metadata and contact the registry only for cache misses; pnpm also pins pruning to the workspace's own content-addressable store so a temporary directory on another filesystem does not silently use an empty store.

The prune budget defaults to 30 seconds. Set `CHECKLY_LOCKFILE_PRUNE_TIMEOUT=<seconds>` when a cold or slow registry legitimately needs more time; `0` disables the timeout, while invalid values are ignored. Whenever pruning is required but cannot run or its result cannot be verified—including when the package-manager binary is unavailable or the pnpm store directory cannot be determined—the original lockfile ships unchanged and the CLI emits a warning or note explaining why. For a timeout, the diagnostic names the timeout override and package-manager partial output is logged; for a subset-verification failure, the diagnostic names unexpected entries and the full list is logged. Enable these details with `DEBUG='checkly:cli:services:check-parser:*'`. `CHECKLY_LOCKFILE_PRUNE=0` disables pruning only as a last resort. Prefer fixing cache/store access or including the workspace member the checks actually import rather than carrying unrelated dependencies.

For pnpm projects with `patchedDependencies`, Checkly filters out patches that only apply to unbundled workspace members. If the CLI names stale patch declarations, the lockfile is out of date with the config; refresh it with a regular install.

### Embedding private package tarballs

Use top-level `bundle.packages.embed` when runners cannot fetch specific Playwright Check Suite packages:

```typescript
bundle: {
  packages: {
    embed: [
      '@acme/**',
      '!@acme/public-*',
      '@vendor/legacy-client@2.1.0',
    ],
  },
}
```

Entries resolve against the workspace-root lockfile. A name embeds every selected version; `name@version` pins one version. A pin suits a package the lockfile holds only in that version: use the example's `@vendor/legacy-client@2.1.0` only after checking that condition, not as a default for a multi-version dependency. `*` stays within a package-name segment, while `**` crosses `/` and can select scoped and unscoped names. A `!` entry subtracts from selections made before it, so order matters. A positive entry that contributes no embeddable package fails validation unless later exclusions deliberately remove its whole selection; unmatched exclusions are no-ops, and a final empty selection warns.

When a pin or version-specific `!` exclusion leaves other versions of the same embedded package in the shipped lockfile, `checkly test`, `checkly pw-test`, and `checkly deploy` report the mismatch on stderr during bundle finalization, naming the package, embedded versions, and missing versions. `checkly validate` does not run this comparison, and an empty bundle returns before the warning; a clean validation or absent report alone is not proof of full version coverage. Checkly runners serve that package's registry metadata from the bundle alone, so installs that resolve metadata, such as npm's, can fail with `ETARGET` for an unembedded version. Embed **every version the shipped lockfile uses**: selecting by package name without a version pin or individual-version exclusion is simplest, but explicitly listing each required version also covers the set. A single-version pin remains appropriate when the lockfile uses only that version. This is a warning, not a validation failure or a guarantee that every package manager will fail: direct-tarball lockfile installs can still succeed. When lockfile pruning succeeds, the comparison uses the pruned lockfile, so versions needed only by omitted workspace members do not warn.

The CLI verifies tarballs against lockfile integrity, or registry metadata for Yarn Berry. For embedded packages resolved from a Yarn Berry lockfile, every deploy needs registry access—even with a warm cache—to fetch package metadata before cache lookup. List every unreachable private dependency, including transitive ones; selecting a package does not automatically embed its private dependencies. Workspace, git, file, URL, and unverifiable entries must remain available through normal bundling or runner registry access. Pruned-out lockfile packages are not embedded because the runner will not install them.

For pnpm, `link:` targets resolve relative to the importing workspace member, not the workspace root. For example, `link:../design-system` from `packages/e2e` stays inside the workspace. The parser classifies these non-escaping links as workspace packages lexically; this is not proof that the target is a declared workspace member. Such packages are not registry tarballs to embed and ship only when the required member is actually included in the code bundle. For partial bundles, import the depending member from check code when the checks genuinely need it; do not assume every workspace member ships.

An exact `embed` entry naming only a sibling (for example `@acme/design-system`) fails as not embeddable: remove that entry rather than rewriting a valid sibling link. A wildcard that also selects embeddable registry packages skips the workspace match, reported only in the `checkly:cli:services:embedded-packages` debug log. A wildcard with no embeddable match still follows the selection-error/exclusion rules above. A genuinely escaping link remains unembeddable. Do not treat every `../` target as outside the workspace when diagnosing embed selections.

The cache defaults to `node_modules/.cache/checkly`; use `CHECKLY_CACHE_DIR` only for a deliberate writable/shared cache. Changing the embedded set invalidates the runner dependency cache.

### Pruning bundled package manifests

Use `bundle.packages.prune` to remove dependencies from uploaded `package.json` copies without modifying files on disk. This is useful for unused peer dependencies that pnpm `auto-install-peers` would otherwise install:

```typescript
bundle: {
  packages: {
    prune: [
      { member: '.', remove: { devDependencies: ['docs-*'] } },
      {
        member: '@acme/e2e',
        keep: { dependencies: ['@acme/test-utils', 'playwright'] },
      },
    ],
  },
}
```

The top-level value may instead be a global pattern array or a dependency-class map over `dependencies`, `devDependencies`, `peerDependencies`, and `optionalDependencies`; `true` removes a whole class. Patterns use the embed wildcard and ordered `!` exclusion grammar, but not `name@version`. Use `**`, not `*`, to include scoped names.

Member-scoped entries select manifest names; `.` selects the workspace root. `remove` composes with other removals. `keep` declares the member's entire remaining dependency set, empties unmentioned classes, and overrides removals for that member, so prefer exact member names. Pruning is not checked against imported code: never remove a runtime dependency. When a lockfile is bundled, manifest pruning is applied only if lockfile pruning succeeds in the same run; otherwise original manifests ship with a warning.

### Runner registry routing

When registry URLs work on the CLI machine but not from Checkly runners, configure runner-only routing:

```typescript
runner: {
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
}
```

Rules are first-match-wins and must end with the exact `**` catch-all. Upstreams within one rule are attempted in order; failure does not fall through to a later broader rule, preventing private package-name leakage. Routing patterns support `*`/`**`, but not `!` or version pins. Bearer tokens must be exactly one `${VAR}` reference resolved from Checkly environment variables. Embedded packages take priority. This routing does not affect CLI-side downloads or lockfile pruning, which still use local registry configuration.

## Dependency cache invalidation

Checkly keys installed dependencies from the workspace's dependency inputs—the lockfile plus every workspace member's `package.json` and registry configuration, whether or not that member is in the bundle—plus the bundle's own install inputs, including registry configuration and the resolved embedded/pruned package sets. The key can therefore change without a file edit when a different set of workspace members lands in the bundle. If those inputs are unchanged but a deployed or scheduled Playwright Check Suite needs a persistent reinstall, change `runner.cache.install.version` in `checkly.config.ts`:

```typescript
export default defineConfig({
  projectName: 'My monitoring project',
  logicalId: 'my-monitoring-project',
  runner: {
    cache: {
      install: {
        version: '2', // string or safe integer; change to invalidate
      },
    },
  },
})
```

Do not place cache configuration on an individual suite or check: one uploaded code bundle serves all Playwright Check Suites. Unset and empty-string versions leave the key unchanged. Migration warning: `caching` is removed. Replace `caching.dependencyCache.version` with `runner.cache.install.version` and ensure all CLI environments support that setting. For a one-off reinstall during an ad-hoc run, use `--refresh-cache` on `checkly test`, `checkly pw-test`, `checkly trigger`, or `checkly checks run` instead.

## Related Skills

- See `checkly-checks` for individual browser checks
- See `checkly-test` for testing Playwright checks
