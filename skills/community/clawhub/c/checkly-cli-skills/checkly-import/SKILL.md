---
name: checkly-import
description: Import existing Checkly resources into Monitoring as Code with the plan, apply, commit, and cancel lifecycle. Use when migrating UI-managed checks to code, generating Checkly resource code, safely reserving imported resources, or completing an import after merge. Triggers on import checks, migrate to code, import plan, import apply, import commit, import cancel, checkly import.
allowed-tools: Read Bash(checkly whoami:*) Bash(checkly checks list:*) Bash(checkly checks get:*) Bash(checkly account plan:*) Bash(checkly account usage:*)
---

# checkly import

Commands are written as `checkly <command>`. Install the pinned CLI in the project with `npm install --save-dev --save-exact checkly@10.10.0`, then run each command as `npx --no-install checkly <command>`; the project-local binary is not on `PATH`, and this form never downloads a different version.

Import existing Checkly resources into code through an explicit plan → apply → commit lifecycle.

CLI **10.9.0+** generates maintenance `statusPageVisibility` for v3 pages, including affected resources and reminders. CLI **10.10.0+** also generates deprecated v2 page links using `StatusPage` variables or `StatusPage.fromId()`; v2 component configs and linked pages affecting nothing are refused. Omission in deployed code hides and unlinks visibility, so review generated defaults and references before adoption. See [codegen details](references/codegen.md#maintenance-visibility-and-drift) for page-generation metadata, reference normalization and write-back limits.

## Safety model

The stages have different effects:

1. **Preview** generates a code preview without creating an import plan.
2. **Plan** generates code and creates a plan, but does not link live resources yet.
3. **Apply** links existing resources to the generated code in a pending state. Deployments can then modify those resources, but pending-import safeguards prevent absent resources from being deleted.
4. **Commit** permanently places the imported resources under normal Checkly CLI project management. The plan can no longer be canceled, and a later deploy can delete resources removed from code.
5. **Cancel** removes an uncommitted plan and its pending links. It does not undo live-resource changes made by earlier deploys.

Do not deploy generated import code before applying its plan: that can create duplicate resources and block the import.

## Recommended agent/PR workflow

### 1. Preview or create a plan

```bash
# Inspect generated code without creating a plan
checkly import plan --preview

# Create a real import plan and write generated files under __checks__
checkly import plan

# Use another generated-code root when required
checkly import plan --root src/__checks__
```

Prefer the explicit `checkly import plan` subcommand; bare `checkly import` is a hidden alias for it and follows the same command path, including project validation. By default, all importable resources are considered; pass only documented resource selectors when narrowing the import. [Immutable alias registration](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/commands/import/plan.ts#L138-L140).

CLI **10.8.0+** reports preview code generation and its directory on stdout, with the no-plan/duplicate-resource warning on stderr, then stops without apply or commit prompts. This applies to `import plan --preview` and the hidden `import --preview` alias. Preview still reads the account, loads/validates project code and writes generated files; it is not an offline operation. Preview files are not linked to resources and must not be deployed. A real import still requires a plan and the existing apply/commit lifecycle. [Immutable reporting and alias source](https://github.com/checkly/checkly-cli/blob/615054d3a8b91f594ea2f4b1e53ddcd3313b4e9d/packages/cli/src/commands/import/plan.ts).

### 2. Review generated code before linking anything

Generated check/group locations omit retired `me-south-1` (Bahrain). Review the remaining public/private coverage rather than reintroducing the region. Generation compares check properties against the loaded project's defaults to avoid silently adopting different settings.

CLI **10.7.0+** rejects `undefined`/`null` required channel values as not set and empty/whitespace-only strings as invalid, without reporting their values. This covers incident.io/Opsgenie/Telegram `apiKey`, PagerDuty `serviceKey`, Rootly `secret`, and Slack/webhook `url` (including inherited Rootly, incident.io and Teams URLs). `deploy` (including `deploy --preview`) and `validate` check them; `test`, `pw-test` and normal `import plan` (including `--preview`) skip only this new presence check before config loads. Entitlement and Slack connection checks still apply, as do user-written module-load guards. TypeScript `!` is not a runtime guard. Supply approved values where deployment runs; never print secrets to diagnose this error. [Immutable predicate](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/constructs/alert-channel.ts), [command scope](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/commands/import/plan.ts), [test scope](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/commands/test.ts), [pw-test scope](https://github.com/checkly/checkly-cli/blob/d166bcbb812eaa397da4d8df762c39ec777a3d1a/packages/cli/src/commands/pw-test.ts).

CLI **10.7.0+** import uses eligible external private-location slugs, splits named import lines longer than 80 characters, and omits affected nullable optional fields. Read [generation contracts](references/codegen.md) for reference precedence, defaults, experimental drift rendering and Playwright export limits; CLI import still cannot recover Playwright suites.

CLI **10.8.0+** preserves maintenance descriptions and object-valued legacy incident triggers. Inspect omitted legacy boolean triggers, service references and description clearing before adoption; see [description and incident generation](references/codegen.md#descriptions-and-legacy-incident-triggers).

For programmatic generation from resource payloads, read [codegen contracts](references/codegen.md). This experimental package export produces source files in memory; it does not replace the import plan/apply/commit lifecycle.

```bash
git status --short
git diff --check
git diff
checkly test
```

Confirm that the generated project contains every resource that future deployments must preserve. Do not commit secrets generated from environment-backed or locked values.

### 3. Apply a specific plan but leave it pending

```bash
checkly import apply --plan-id <plan-id> --no-commit
```

`--plan-id` avoids interactive or implicit selection. `--no-commit` applies only and skips the trailing interactive commit prompt. Non-interactive agent/CI sessions also leave the plan pending automatically and print the exact later commit command.

If `--plan-id` is omitted:

- one candidate plan is selected automatically in non-interactive mode;
- multiple candidates cause a non-zero error that lists plan IDs and asks for `--plan-id`;
- no candidate is a successful no-op with an informational message.

Applying reserves the resources and changes live linkage state. Get explicit authorization before applying, then verify the CLI-reported plan ID and generated files.

### 4. Open and merge the generated-code PR

Keep the import plan pending while the generated code is under review. This protects against another deployment omitting the imported resources before the code reaches the branch used for deployments.

### 5. Preview and commit only after the code is durable

```bash
# Preview the permanent action
checkly import commit --plan-id <plan-id> --dry-run

# Request confirmation; in agent mode this returns a confirmation envelope
checkly import commit --plan-id <plan-id>
```

Commit is permanent even though it does not directly delete resources. After commit, the plan cannot be canceled and normal deploy semantics apply.

## Confirmation protocol for commit and cancel

In agent mode, `import commit` and `import cancel` without `--force` return exit code 3 and JSON with:

- `status: "confirmation_required"`
- a human-readable `changes` array
- a `confirmCommand`

Present `changes` to the user and run `confirmCommand` verbatim only after explicit approval. Do not append `--force` yourself or edit flags in the returned command.

When the CLI auto-resolves a single plan, it pins that plan into the confirmation command, for example:

**Warning:** `--force` skips confirmation and finalizes the import in the Checkly account. Run it only as an approved `confirmCommand`.

```text
checkly import commit --plan-id="<resolved-id>" --force
```

The added `--plan-id` is deliberate: it guarantees that the approved execution targets the same plan that was previewed.

## Command reference

### Create or preview a plan

```bash
checkly import plan [RESOURCE...]
```

| Flag | Meaning |
|------|---------|
| `--preview` | Preview generated code without creating an import plan. |
| `--root <path>` | Generated-code root; defaults to `__checks__`. |
| `--config, -c <path>` | Checkly configuration file. |

### Apply

```bash
checkly import apply --plan-id <id> --no-commit
```

| Flag | Meaning |
|------|---------|
| `--plan-id <id>` | Target a specific unapplied plan. |
| `--no-commit` | Apply only and leave the plan pending. |
| `--config, -c <path>` | Checkly configuration file. |

### Commit

```bash
checkly import commit --plan-id <id> --dry-run
checkly import commit --plan-id <id>
```

| Flag | Meaning |
|------|---------|
| `--plan-id <id>` | Target a specific applied, uncommitted plan. |
| `--dry-run` | Preview without committing or prompting. |
| `--force, -f` | Skip confirmation; use only through an approved `confirmCommand` or explicitly approved automation. |
| `--config, -c <path>` | Checkly configuration file. |

### Cancel

```bash
# Preview one cancellation
checkly import cancel --plan-id <id> --dry-run

# Request confirmation for one plan
checkly import cancel --plan-id <id>

# Preview every currently uncommitted plan
checkly import cancel --all --dry-run
```

| Flag | Meaning |
|------|---------|
| `--plan-id <id>` | Target one uncommitted plan. |
| `--all` | Target all currently uncommitted plans. |
| `--dry-run` | Preview without canceling or prompting. |
| `--force, -f` | Skip confirmation; use only after explicit approval. |
| `--config, -c <path>` | Checkly configuration file. |

`--all` and `--plan-id` are mutually exclusive. `--all` intentionally re-resolves the set of uncommitted plans at execution time, so repeat the dry run and review if the set may have changed.

## Failure handling

### Alert integration validation refuses the existing project

With CLI **10.5.0+**, normal `import plan` execution (including `--preview`) validates the existing local project before generating import code. The hidden `import` alias, including `checkly import --preview`, follows the same validation path. A managed alert channel whose account integration reports `entitled: false` blocks this path with `Integration not included in your plan`; this is not validation of every remote channel selected for import. Slack app connection and plan entitlement are separate checks. Missing integration/entitlement data is not proof of deliverability. Confirm the intended account and reported entitlement; never bypass validation by changing channel type or reference style. Obtain explicit approval before removing channels or changing plans, never automatically upgrade or pay, and review any subsequent deployment plan for alert deletions and coverage changes.

[Immutable import validation source](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/commands/import/plan.ts) and [entitlement source](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/constructs/alert-channel.ts).

### Explicit plan ID is missing

An unsatisfied `--plan-id` exits non-zero. Re-check the ID and plan stage; do not fall back to an implicit candidate.

### Multiple plans are available

Re-run with one of the candidate IDs:

```bash
checkly import apply --plan-id <id> --no-commit
checkly import commit --plan-id <id> --dry-run
checkly import cancel --plan-id <id> --dry-run
```

### Generated code conflicts with existing files

Commit or stash intentional local work first, regenerate the plan in a clean branch/worktree, and review every diff. Cancel the uncommitted plan if the generated output should be abandoned.

### A deploy happened after apply

Canceling removes the pending links but does not roll back changes already deployed to live resources. Inspect the deployed state and use an explicit corrective deployment only after review.

## Dashboard display settings

With CLI **10.4.0+**, dashboard import/codegen preserves `sortByStatus`, `showCheckRunLinks`, and `showGroupNames`, including explicit `false`; absent values are omitted. Review generated code before deploy. The documented defaults are `false`, `false`, `true` respectively, but the construct leaves omitted booleans `undefined`; do not assume removing a property resets an existing stored value. Set the intended values explicitly. [Immutable codegen source](https://github.com/checkly/checkly-cli/blob/34833c407768368d6ce64c759a979aec029b732f/packages/cli/src/constructs/dashboard-codegen.ts).

For CLI **10.6.0+** Rootly import safety, secret-literal review and maintenance cron preservation, read [generation contracts](references/codegen.md#rootly-and-maintenance-generation).

## Related skills

- See `checkly-deploy` for preview and deployment deletion safety.
- See `checkly-test` to validate generated checks.
- See `checkly-checks` and `checkly-monitors` for construct-specific review guidance.
