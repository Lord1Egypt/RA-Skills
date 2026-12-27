# Security and installation review

This ClawHub Skill contains Markdown instructions and references (MIT-0).
The separate [npm CLI](https://www.npmjs.com/package/taskforce-loop-engineering/v/0.16.41)
is executable software (Apache-2.0). Reading the Skill, installing the CLI
and approving a recurring integration are three separate decisions.

## Verify the release before running it

Use a fresh directory and a current npm CLI. Inspect the pinned
[release](https://github.com/ambitioncn/taskforce-loop-engineering/releases/tag/v0.16.41)
and [publishing workflow](https://github.com/ambitioncn/taskforce-loop-engineering/blob/v0.16.41/.github/workflows/release.yml).
Check the package name, version, registry, repository, commit and SHA-512 integrity.

```sh
set -eu
pkg=taskforce-loop-engineering@0.16.41
npm config get registry
npm view "$pkg" name version repository.url gitHead dist.integrity dist.attestations --json
git ls-remote https://github.com/ambitioncn/taskforce-loop-engineering.git 'refs/tags/v0.16.41' 'refs/tags/v0.16.41^{}'
npm pack --ignore-scripts "$pkg"
expected=$(npm view "$pkg" dist.integrity)
node -e 'const fs=require("node:fs"), crypto=require("node:crypto")
const bytes=fs.readFileSync("taskforce-loop-engineering-0.16.41.tgz")
const actual="sha512-"+crypto.createHash("sha512").update(bytes).digest("base64")
if (actual!==process.argv[1]) throw Error("integrity mismatch")' "$expected"
```

Compare `gitHead` with the commit behind the tag (the `^{}` line for an
annotated tag). Integrity checks compare bytes with registry metadata.
For provenance, inspect the npm package's attestation and verify the source
is `ambitioncn/taskforce-loop-engineering`, workflow `.github/workflows/release.yml`,
and the same commit. To verify registry signatures and attestations locally,
use a separate disposable project with no credentials or existing dependencies.

```sh
npm init -y
npm install --ignore-scripts --no-audit --no-fund taskforce-loop-engineering@0.16.41
npm audit signatures
```

Require a verified attestation for the package. If it is missing, verification
fails or the source differs, stop before running the CLI. A matching digest
alone cannot establish publisher identity. External platform CLIs and workers
have their own release and authorization requirements.

## Consent and access

1. Run the relevant [platform plan](../SKILL.md#persistent-changes-require-explicit-user-consent)
   without `--confirm-install`. Inspect `--json` for `plan_only`, `readOnly: true`
   and `writesEnabled: false`. Planning may query installed platform tools.
2. Show the user the actual host, workspace, queue, worker, scheduler,
   notification destination and Dashboard exposure. Obtain explicit user
   approval for that plan before repeating the same command with
   `--confirm-install`. Stop if any target changes. Ask separately before
   overwrites, enabling linger or exposing the Dashboard on the Tailnet.
3. Workers use the invoking account's permissions and may read and write
   workspace files, run commands and use authenticated platform tools.
   Scope observation cannot prevent or undo writes. Protect queue records,
   logs, handoffs and evidence as potentially sensitive data. Never paste
   credentials into task text or checkpoints.

## Why background activity is expected

The recurring check lets queued work resume across sessions. A confirmed
Linux integration enables a user timer for OpenClaw or Hermes and configures
a Dashboard service tied to the gateway. WorkBuddy on macOS uses a per-user
LaunchAgent and installs a user Skill shared across workspaces. The scheduler
checks the queue every minute. Review the [installed files and consent rules](../SKILL.md#persistent-changes-require-explicit-user-consent).
On Linux, `--enable-linger` can keep all of that user's services available
after logout. Handoff limits preserve the recorded project history.

## Network and removal

The Dashboard defaults to `127.0.0.1:4174`. Viewing has no application
login. Optional Tailnet access relies on Tailscale access controls. Decisions
require a separately configured operator token. Platform calls, workers and
notifications can send task content or results to configured services.
Verify the original conversation and account before allowing delivery.

Pause new work with `loop-engineering queue-pause --queue <queue> --root <workspace>`.
Pausing leaves the scheduler installed. Let active workers finish, back up
the runtime and review the platform manager's `uninstall-plan` before
`uninstall --confirm-uninstall`. Follow the [removal commands](../SKILL.md#persistent-changes-require-explicit-user-consent)
and verify the timer or LaunchAgent is gone. Queue evidence remains on disk.
Check shared Dashboard ownership and any separately enabled lingering before
changing them. Removing the npm CLI alone leaves installed jobs behind.
