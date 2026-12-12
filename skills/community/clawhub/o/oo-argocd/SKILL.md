---
name: oo-argocd
description: "Argo CD (argo-cd.readthedocs.io). Use this skill for ANY Argo CD request — reading, creating, updating, and deleting data. Whenever a task involves Argo CD, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "Argo CD"
  author: "OOMOL"
  version: "1.0.0"
  services: ["argocd"]
  icon: "https://static.oomol.com/logo/third-party/argocd.svg"
---

# Argo CD

Operate **Argo CD** through your OOMOL-connected account. This skill calls the `argocd` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected Argo CD. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "argocd" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "argocd" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `get_application` — Get one application's health, sync status, errors, managed resources, deployment history and the result of its last sync. After starting a sync or rollback, call this until operationInProgress is false, then read lastOperation; the statuses can take a few more seconds to catch up.
- `get_application_diff` — Show how the cluster differs from what the source asks for, field by field. Argo CD hides Secret values. Returns no resources when everything matches.
- `get_application_logs` — Read recent log lines from an application's pods, merged in time order. Pass a resource to read one pod, or every pod under a workload such as a Deployment.
- `get_resource_tree` — List every resource under an application, including the ReplicaSets and pods its workloads create, with their health. Use it to find which pod is failing.
- `get_revision_metadata` — Get the author, date and commit message of a Git revision an application deployed, to see who shipped what.
- `get_sync_windows` — Check whether a sync is allowed right now, and which sync windows (deploy freezes) apply.
- `list_application_events` — List recent events. Without resource, these are the application's own events, such as syncs and health changes. Pass a resource to see its cluster events, such as a pod's image pull errors and failed probes.
- `list_applications` — List applications with their health, sync status and container images. Filter by health or sync status to find what needs attention.
- `list_resource_actions` — List what can be run on one resource, such as restart or scale on a Deployment, or promote-full and abort on an Argo Rollout.
- `refresh_application` — Compare an application with its source now instead of waiting for the next check, and return the result. An application with auto-sync may deploy new commits it finds. [write]
- `rollback_application` — Start returning an application to an earlier deployment from its history. Argo CD refuses this while auto-sync is on; revert the change in Git instead. Resources added since are left in place. Call get_application until operationInProgress is false. [write]
- `run_resource_action` — Run an action on one resource, such as restarting a Deployment or promoting or aborting an Argo Rollout. Call list_resource_actions first to see what is available. With self-healing on, Argo CD may revert changes such as scale. [destructive]
- `sync_application` — Start deploying an application from its source. Resources removed from the source are left in place. Set dryRun to preview. The sync runs in the background: call get_application until operationInProgress is false. [write]
- `terminate_operation` — Stop an application's running sync or rollback. Changes already applied are not undone. [destructive]

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change Argo CD state — confirm the exact payload and effect with the user before running.**
- **Actions tagged `[destructive]` remove or overwrite data — always confirm the target and get explicit approval first.**

## First-time setup

These are **one-time** steps — do not repeat them on every call. Run a step only when a command fails for the matching reason.

- **`oo: command not found`** — install the oo CLI (other platforms: <https://cli.oomol.com/install-guide.md>):

  ```bash
  curl -fsSL https://cli.oomol.com/install.sh | bash    # macOS / Linux
  ```

  ```powershell
  irm https://cli.oomol.com/install.ps1 | iex           # Windows PowerShell
  ```

- **Not signed in / authentication error** — sign in to your OOMOL account once:

  ```bash
  oo auth login
  ```

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — Argo CD is not connected, or the connection expired or lacks a scope. Connect once (auth type: API key) at:

  ```text
  https://console.oomol.com/connections/argocd
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- Argo CD homepage: https://argo-cd.readthedocs.io
- API documentation: https://argo-cd.readthedocs.io/en/stable/developer-guide/api-docs/
