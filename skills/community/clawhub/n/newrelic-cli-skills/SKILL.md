---
name: newrelic-cli-skills
version: 1.0.17
description: >
  New Relic observability and administration through the newrelic CLI: NRQL queries
  and organization-scoped macros, AI Monitoring telemetry and datasets, APM triage,
  deployment markers, read-only alert and incident inspection, infrastructure
  metrics, agent diagnostics, and identity/access administration.
  Use only when the user explicitly names New Relic, NRQL, or the newrelic CLI, or is
  continuing a New Relic task already under way in this conversation.
  Do not use for generic questions about errors, performance, deployments, users,
  roles, or permissions that do not name New Relic.
allowed-tools: Bash(newrelic nrql query:*) Bash(newrelic nrql macros get:*) Bash(newrelic nrql macros list:*) Bash(newrelic entity search:*) Bash(newrelic apm application get:*) Bash(newrelic apm deployment list:*) Bash(newrelic profile list --format JSON) Bash(newrelic aimonitoring application search:*) Bash(newrelic aimonitoring dataset search:*) Bash(newrelic aimonitoring dataset-version list:*) Bash(newrelic aimonitoring dataset records:*) Bash(newrelic usermanagement auth-domains get:*) Bash(newrelic usermanagement users get:*) Bash(newrelic usermanagement groups get:*) Bash(newrelic accessmanagement grants get:*) Bash(newrelic accessmanagement permissions get:*) Bash(newrelic accessmanagement roles get:*) Bash(jq:*)
metadata:
  openclaw:
    purpose: >
      Reads New Relic data through the newrelic CLI: APM metrics, NRQL results, AI
      Monitoring events and dataset records (which may contain prompt and response
      content), incidents, entity alert severity, infrastructure metrics, and IAM
      inventory. Writes are limited to deployment markers, organization-scoped NRQL
      macros, AI Monitoring datasets and versions, IAM users, groups and grants, CLI
      profiles, and diagnostics that emit telemetry or download and run nrdiag.
      Every write requires the user's explicit confirmation of the exact target in
      the current conversation; see "Write operations" in SKILL.md. Never uses
      elevated privileges. Network access is to New Relic endpoints through the
      newrelic binary only.
    requires:
      env:
        - NEW_RELIC_API_KEY
        - NEW_RELIC_ACCOUNT_ID
      binaries:
        - newrelic
      notes: |
        NEW_RELIC_API_KEY must be a User Key (starts with NRAK-).
        NEW_RELIC_ACCOUNT_ID is the numeric account ID from the NR UI.
        AI Monitoring dataset search, version listing, and deletion require CLI >=v0.117.0;
        record reads and CSV creation require >=v0.117.7, JSON creation >=v0.117.8.
        Check newrelic --version before use; other workflow minima remain unchanged.
        See references/installation.md for CLI installation instructions.
        Use an API key scoped to the minimum required accounts.
        Macro and IAM writes need organization-level roles and, for user management,
        a core or full platform user; see nrql/references/macros.md and iam/SKILL.md.
tags:
  - newrelic
  - observability
  - apm
  - monitoring
  - performance
  - nrql
  - ai-monitoring
  - iam
---

# New Relic CLI Skills

## Quick Decision Tree

Use this skill only for New Relic. If the request neither names New Relic, NRQL, or the newrelic CLI nor continues a New Relic task already under way in this conversation, stop.

**Performance issue reported?** → [`apm/SKILL.md`](apm/SKILL.md)
**Need to query data or manage organization-scoped NRQL macros?** → [`nrql/SKILL.md`](nrql/SKILL.md)
**AI/LLM telemetry, datasets, or dataset versions?** → [`aimonitoring/SKILL.md`](aimonitoring/SKILL.md)
**Recording a deployment?** → [`deployments/SKILL.md`](deployments/SKILL.md)
**Inspecting alerts or incidents?** → [`alerts/SKILL.md`](alerts/SKILL.md)
**Infrastructure/host issues?** → [`infrastructure/SKILL.md`](infrastructure/SKILL.md)
**Agent not reporting?** → [`diagnostics/SKILL.md`](diagnostics/SKILL.md)
**New Relic users, groups, roles, permissions, or access grants?** → [`iam/SKILL.md`](iam/SKILL.md)

---

## Setup & Auth

Install with Homebrew on macOS or a checksum-verified archive from the official
releases page. Scoop is permitted on Windows x86_64 only after the
[Scoop verification procedure](references/installation.md#scoop-verification-procedure-windows-x86_64).
Snap is unsupported; uninstalling it is an operator action (see
[supported installation routes](references/installation.md#supported-installation-routes)).
Never bypass checksum verification, and confirm `newrelic --version` before
configuring credentials.

```bash
# macOS (Homebrew)
brew install newrelic-cli
newrelic --version

# Inspect stored profiles (read-only)
newrelic profile list --format JSON
```

For structured profile discovery, pass `--format JSON` explicitly. The `isDefault`
field identifies the persisted default profile, and profile names are emitted without
terminal decoration. It does not necessarily identify the effective credentials: the
global `--profile` flag can select another profile, while `NEW_RELIC_API_KEY`,
`NEW_RELIC_ACCOUNT_ID`, `NEW_RELIC_REGION`, and `NEW_RELIC_LICENSE_KEY` override the
corresponding stored profile fields.

Creating, switching, or deleting a stored profile is a persistent configuration
change; follow [Profile Management](diagnostics/SKILL.md#profile-management).

---

## Write operations

No command in this table runs until the user has confirmed, in the current conversation, the exact target of that command: IDs, names, account, and region. Confirmation for one target does not cover another. There is no automation or batch bypass. After each write, read the target back and report what changed. This skill never runs commands with elevated privileges (root or administrator); installing or removing software is an operator action. The `allowed-tools` frontmatter pre-approves read-only commands only; every write, and any other shell command, goes through the normal approval of the environment running this skill.

| Operation | Module | Reversible | Confirm before running |
|---|---|---|---|
| `apm deployment create` | [`deployments/SKILL.md`](deployments/SKILL.md) | No | Application ID, revision, description |
| `nrql macros create`, `update` | [`nrql/references/macros.md`](nrql/references/macros.md) | Yes | Organization, macro name, full definition, downstream impact |
| `nrql macros delete` | [`nrql/references/macros.md`](nrql/references/macros.md) | No | Organization, exact macro ID, downstream impact |
| `aimonitoring dataset create-csv`, `create-json` | [`aimonitoring/references/datasets.md`](aimonitoring/references/datasets.md) | By deletion only | Exact file contents, account, region |
| `aimonitoring dataset delete` (cascades to all versions) | same | No | Exact dataset ID and cascade scope |
| `aimonitoring dataset delete-version` (last version also deletes the dataset) | same | No | Exact dataset and version IDs, cascade scope |
| `usermanagement users` and `groups` `create`, `update`; `groups members add`, `remove` | [`iam/SKILL.md`](iam/SKILL.md) | Yes | Authentication domain, exact user or group ID, change |
| `usermanagement users delete`, `groups delete` | [`iam/SKILL.md`](iam/SKILL.md) | No | Authentication domain, exact user or group ID; for groups, current members and grants |
| `accessmanagement grants create`, `revoke` | [`iam/SKILL.md`](iam/SKILL.md) | Yes | Group, role, and account or organization scope |
| `profile add`, `default` | [`diagnostics/SKILL.md`](diagnostics/SKILL.md) | Yes | Exact profile name, account ID, region |
| `profile delete` | [`diagnostics/SKILL.md`](diagnostics/SKILL.md) | Only by re-entering the API key | Exact profile name |
| `diagnose validate` (writes tracer telemetry with hostname) | [`diagnostics/SKILL.md`](diagnostics/SKILL.md) | No | Effective account and region, hostname disclosure |
| `diagnose run` (downloads and executes nrdiag) | [`diagnostics/SKILL.md`](diagnostics/SKILL.md) | No | Download and execution; any data upload separately |

Each module keeps its own detailed safeguards.

---

## Common One-Liners

```bash
# Search for an entity by name
newrelic entity search --name "my-app"

# Run a NRQL query
newrelic nrql query --accountId "$NEW_RELIC_ACCOUNT_ID" \
  --query "SELECT average(duration) FROM Transaction WHERE appName='my-app' SINCE 1 hour ago"

# Record a deployment
newrelic apm deployment create \
  --applicationId <APP_ID> \
  --revision "v1.2.3" \
  --description "Feature: user auth"

# Discover diagnostic CLI flags without launching nrdiag.
# Before any diagnose run (even --list-suites), follow diagnostics/SKILL.md:
# explicit download/execution approval; separate authorization for data upload.
newrelic diagnose run --help

# Find applications reporting AI Monitoring telemetry
newrelic aimonitoring application search
```

---

## Entity Reference

Find entity GUIDs (needed for API calls and deployment markers):

```bash
# List all APM apps
newrelic entity search --name "" --type APPLICATION --domain APM

# Get APM application details
newrelic apm application get --guid <GUID>

# List all hosts
newrelic entity search --name "" --type HOST
```

---

## Environment Variables

| Variable | Description |
|---|---|
| `NEW_RELIC_API_KEY` | User key (NRAK-...) |
| `NEW_RELIC_ACCOUNT_ID` | Numeric account ID |
| `NEW_RELIC_REGION` | `US`, `EU`, `JP`, `GOV`, or `FEDRAMP` (`FEDRAMP` is an alias for `GOV`) |

---

## Sub-Skills

| Sub-skill | When to use |
|---|---|
| [`apm/`](apm/SKILL.md) | Performance triage, slow transactions, error analysis |
| [`nrql/`](nrql/SKILL.md) | Custom queries, dashboards, ad-hoc exploration, and approval-gated organization macros |
| [`aimonitoring/`](aimonitoring/SKILL.md) | AI/LLM telemetry, dataset/version inventory, record reads, approved CSV/JSON creation, and deletion |
| [`deployments/`](deployments/SKILL.md) | Mark releases, correlate deploys with performance |
| [`alerts/`](alerts/SKILL.md) | Read-only incident telemetry and entity alert severity |
| [`infrastructure/`](infrastructure/SKILL.md) | Host metrics, CPU/memory, process monitoring |
| [`diagnostics/`](diagnostics/SKILL.md) | CLI profile/connectivity validation, agent reporting, and approval-gated nrdiag suites |
| [`iam/`](iam/SKILL.md) | Users, groups, memberships, roles, permissions, and access grants |

## Scripts

| Script | Purpose |
|---|---|
| [`scripts/check-performance.sh`](scripts/check-performance.sh) | Quick health check across all apps |
| [`scripts/deployment-marker.sh`](scripts/deployment-marker.sh) | Record a deployment event |
| [`scripts/top-slow-transactions.sh`](scripts/top-slow-transactions.sh) | Find the 10 slowest transactions |
| [`scripts/error-report.sh`](scripts/error-report.sh) | Recent errors with stack traces |

## References

- [`references/installation.md`](references/installation.md) — CLI installation, checksum verification, and Scoop verification procedure
- [`nrql/references/macros.md`](nrql/references/macros.md) — Organization-scoped macro preflight and write gates
- [`references/nrql-patterns.md`](references/nrql-patterns.md) — Common NRQL query patterns
- [`references/performance-triage.md`](references/performance-triage.md) — Step-by-step triage guide
