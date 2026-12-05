# Error handling, retry rules and rollback recipes

## 1. Error classes printed by the script

The script classifies a failed call into one of these hints (`references` in the
message point here):

| Class | Typical trigger | What to do |
| ----- | --------------- | ---------- |
| `auth` | HTTP 401, expired/invalid token, `APIGW.0301` | Refresh the KooCLI profile out of band (`hcloud configure`); never paste credentials into chat |
| `permission` | HTTP 403, `not authorized` | Grant the action from `references/iam-policies.md`; 403 on a NIC delete of the primary port also surfaces here from the API |
| `not_found` | HTTP 404, `not found` | The server/volume/port/EIP ID does not exist in this region — check region and ID |
| `use_error` | `[USE_ERROR] ...` from KooCLI | Wrong operation or parameter name — check `hcloud <Service> <Operation> --help` |
| `network` | timeout, connection failure | Retry once, then verify connectivity to `*.myhuaweicloud.com` |
| `unknown` | anything else | Read the raw response excerpt; compare with the API reference page |

Exit codes: `0` success, `1` any of the above, `2` usage error, `3` confirmation
required, `4` pre-check blocked.

## 2. Business-level conditions worth knowing

| Condition | Where it appears | Handling |
| --------- | ---------------- | -------- |
| Delete of the primary NIC | `BatchDeleteServerNics` → HTTP 400/403 | Prevented by pre-check; if forced externally, the API rejects it — remove another NIC instead |
| Attach a volume that is not `available` | `AttachServerVolume` → HTTP 400 | Wait for the volume to leave `in-use`/`attaching`, or detach it first |
| Detach the system disk | `DetachServerVolume` → HTTP 400 | Prevented by pre-check (`bootIndex=0`) |
| Resize smaller or below current size | `ResizeVolume` → HTTP 400 | Only grow; shrinking requires a new volume and data migration |
| Security group switch leaves a port with zero groups | `RemoveSecurityGroups` → HTTP 400 | Add the new groups before removing the old ones (the script always does) |
| EIP already bound | `AssociatePublicips` → HTTP 400/409 | Unbind first (`eip disassociate`) |
| EIP bound to a port that is not the target | `eip associate` pre-check | Pick the right `--port`, or unbind from the other port |
| Instance in a transitional state (`REBOOT`, `REBUILD`, `RESIZE`, `MIGRATING`) | pre-check exit 4 | Wait for `ACTIVE`/`SHUTOFF`; do not force |

## 3. Retry rules

- **No automatic retry** inside the script: a mutating call that fails may have
  partially applied (for example `sg switch` adds before it removes). Re-read the
  state, then re-run idempotently.
- Safe to retry: all read operations, `eip disassociate` (idempotent when already
  unbound is reported as a blocker), `disk batch-detach` after verifying the
  attachment list.
- Retry only after inspecting: `disk attach`, `nic add`, `sg switch`.

## 4. Rollback recipes

Each mutating command prints its inverse as `回滚指引`. The canonical recipes:

| Action | Rollback |
| ------ | -------- |
| `disk attach --server S --volume V --device D` | `disk detach --server S --volume V --confirm` (re-attach later with `--device D`) |
| `disk detach --server S --volume V` | `disk attach --server S --volume V --device <original device> --confirm` |
| `disk detach ... --delete-flag` | **No rollback** — the volume and its data are deleted; restore from a snapshot if one exists |
| `disk batch-attach --volume V --servers A,B` | `disk batch-detach --volume V --servers A,B --confirm` |
| `disk batch-detach --volume V --servers A,B` | `disk batch-attach --volume V --servers A,B --confirm` |
| `disk resize --volume V --size N` | **Irreversible** (no shrink); snapshot first, or create a new volume of the original size and copy data |
| `disk snapshot --volume V` | Keep it, or delete it in the EVS console / `hcloud EVS DeleteSnapshot` (snapshot deletion is out of this skill's scope) |
| `nic add --server S --subnet T` | `nic delete --server S --port <new port id from the response> --confirm` (IP may differ on re-add) |
| `nic delete --server S --port P` | `nic add --server S --subnet <P's subnet> [--ip <P's old IP>] --confirm` — a static IP may no longer be free |
| `nic change --server S --port P --ip new --subnet T` | `nic change --server S --port P --ip <old ip> --subnet T --confirm` |
| `eip associate --publicip E --server S [--port P]` | `eip disassociate --publicip E --confirm` |
| `eip disassociate --publicip E` | `eip associate --publicip E --server S [--port P] --confirm` |
| `sg switch --server S --security-groups T` | `sg switch --server S --security-groups <original groups> --confirm --confirm-sg-change` |

## 5. Incident checklist

1. Capture the printed `[错误]` line (class + message) and the exit code.
2. Re-read the affected resource (`disk list`, `nic list`, `eip list`, `sg list`)
   before any retry — a partial change is visible in the read view.
3. For a partial `sg switch`, run `sg switch` again with the **original** group
   set; the delta computation makes the second run converge.
4. Record the rollback command used and the resulting state.
5. If the failure is permission-related, do not try alternative credentials — fix
   the IAM policy.