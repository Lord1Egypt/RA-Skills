# truenas-aiops CLI reference

> Exercised against live TrueNAS SCALE 25.04 and 26 appliances over both the
> REST and WebSocket transports; see docs/VERIFICATION.md for the gaps.

## Setup & diagnostics

```bash
truenas-aiops init                      # interactive onboarding wizard
truenas-aiops doctor [--skip-auth]      # config + secret store + connectivity (/system/info)
truenas-aiops mcp                       # start the MCP server (stdio transport)
```

## Secrets (encrypted store ~/.truenas-aiops/secrets.enc)

```bash
truenas-aiops secret set <target> [--stdin] [--value <key>]   # store API key (hidden prompt if no --value)
truenas-aiops secret list                            # names only — values never shown
truenas-aiops secret rm <target>
truenas-aiops secret migrate                         # import legacy plaintext .env (TRUENAS_<T>_APIKEY)
truenas-aiops secret rotate-password                 # re-encrypt under a new master password
```

## Read commands

```bash
truenas-aiops overview [--target <t>]    # pools (capacity/health), alerts by level, running services
truenas-aiops system [--target <t>]      # version / hostname / memory / cores / uptime
truenas-aiops diagnose pool-health       # RCA: pool state / error counters / capacity (worst first)
truenas-aiops diagnose alerts            # RCA: active alerts by level + datasets near full
truenas-aiops pool list
truenas-aiops pool get <pool_id>
truenas-aiops pool status <pool_id>      # health + scan + topology summary
truenas-aiops pool scrub-status <pool_id>
truenas-aiops pool capacity              # size / allocated / free / used% per pool
truenas-aiops dataset list
truenas-aiops dataset get <dataset_id>   # e.g. tank/data
truenas-aiops snapshot list [--dataset <tank/data>] [--limit 200]
truenas-aiops disk list
truenas-aiops disk smart                 # S.M.A.R.T. self-test results per disk
truenas-aiops alert list
truenas-aiops service list
truenas-aiops replication list
truenas-aiops replication cloudsync
```

## Write commands (governed; risk tier in parentheses)

```bash
truenas-aiops pool scrub-start <pool_name>            # (medium) start an integrity scrub
truenas-aiops dataset create <tank/path> [--dry-run]  # (medium) create a ZFS dataset
truenas-aiops snapshot create <dataset> <name>        # (medium) records inverse snapshot_delete undo
truenas-aiops snapshot delete <dataset@name> [--dry-run]   # (high) double confirm — IRREVERSIBLE
truenas-aiops service restart <service> [--dry-run]   # (medium) double confirm — smb/nfs/ssh/...
```

## Common options

- `--target, -t <name>` — target name from `config.yaml` (omit to use the default/first target)
- `--dry-run` — print the API call that would be made, change nothing
- Destructive commands (`snapshot delete`, `service restart`) require two confirmations


## Sensitive credential input

Use `truenas-aiops secret set <target>` for the existing hidden terminal prompt.
For automation use `truenas-aiops secret set <target> --stdin` with redirected input
and inject the master password through the existing runtime environment variable.
`--stdin` and `--value` are mutually exclusive. The legacy `--value` option remains
compatible and emits a warning on stderr; its value can appear in shell history
or process listings. Never put real credentials into a shell command.
