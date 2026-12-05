# Acceptance criteria — mapping to Issue #414

Eight criteria were defined in the Issue. Each row states where the capability
lives and how it is evidenced.

## 1. Publishable as an independent skill

- Directory: `skills/compute/ecs/huawei-cloud-ecs-mount/` with `SKILL.md`,
  `scripts/`, `references/`, `templates/`, `tests/`.
- Package version **1.0.0**, recorded in `SKILL.md` (Overview) and here; the
  specification forbids a `version:` frontmatter key, so it is not in YAML.
- `SKILL.md` has valid YAML frontmatter (`name`, `description` with triggers,
  `tags`), no `version` field, and is under 500 lines.
- Structure validation: `bash validate-skill.sh -s <skill-path>` — 0 FAIL.
- The package is self-contained: no import of another skill's scripts.

## 2. Data disks

| Capability | Command | Evidence |
| ---------- | ------- | -------- |
| Query block-device / volume attachment relation | `disk list --server` | merges `ListServerBlockDevices` + `ListServerVolumeAttachments` + `EVS ListVolumes`; unit test asserts the merge and system/data role |
| Attach | `disk attach --server --volume [--device] --confirm` | pre-check (state, volume `available`, not already attached) then `AttachServerVolume` |
| Detach | `disk detach --server --volume [--delete-flag] --confirm` | system disk refused (`bootIndex=0`), `DetachServerVolume` |
| Online grow | `disk resize --volume --size --confirm` | `EVS ResizeVolume`, new size must be larger, attached instances must be `ACTIVE`, billing warning |
| Snapshot | `disk snapshot --volume [--name] --confirm` | `EVS CreateSnapshot`, billing warning, rollback/orphan note |
| Batch shared volume | `disk batch-attach` / `disk batch-detach --volume --servers` | requires `multiattach=true`; `BatchAttachSharableVolumes` / `BatchDetachVolumes` |

## 3. NICs

| Capability | Command | Evidence |
| ---------- | ------- | -------- |
| List / detail | `nic list [--detail]`, `nic show --port` | `ECS ListServerInterfaces` + `VPC ShowPort` (the non-nova detail path) |
| Add | `nic add --server --subnet [--ip] [--security-group] --confirm` | state check + `ShowServerAttachableNicNum` quota check, then `BatchAddServerNics` |
| Delete | `nic delete --server --port --confirm` | primary NIC refused before the call; `BatchDeleteServerNics` |
| Change | `nic change --server --port --ip --subnet --confirm` | `ChangeServerNetworkInterface`, IPv4/IPv6 exclusivity enforced |
| State validation before change | all of the above | `_precheck_server_writable` requires `ACTIVE`/`SHUTOFF`, otherwise exit 4 |

## 4. EIP

| Capability | Command | Evidence |
| ---------- | ------- | -------- |
| Bind | `eip associate --publicip --server [--port] --confirm` | EIP must be `DOWN`/unbound; target resolved to a NIC port (`associate_instance_type=PORT`), which matches the API's documented contract; `AssociatePublicips` |
| Unbind | `eip disassociate --publicip [--server] --confirm` | verifies the bound port belongs to the server (when given); `DisassociatePublicips` |

## 5. Security groups

| Capability | Command | Evidence |
| ---------- | ------- | -------- |
| Query instance security groups | `sg list --server` | per-NIC groups with names (`VPC ShowPort` + `ShowSecurityGroup`) |
| Query rules | `sg rules --sg` | `ListSecurityGroupRules` |
| Switch with double confirmation | `sg switch --server --security-groups ... --confirm --confirm-sg-change` | per-port delta printed; add-then-remove via `AddSecurityGroups` / `RemoveSecurityGroups`; unit test asserts both the dual-confirmation gate and the ordering |

## 6. Network topology in one call

```bash
python3 scripts/ecs_mount.py topology --server <server-id>
```

Renders: `ECS -> VPC (cidr) -> subnet (cidr) -> NIC (mac/ip/primary) -> security
groups -> EIP -> disks (device/size/type/status/system)`. `--json` returns the
same tree as structured data. A single command performs every lookup; the test
suite covers the aggregation and asserts no write operation is issued.

## 7. No deprecated OpenStack-native nova interface

- Guard 1: `reject_nova_intent(argv)` rejects any `--nova*` argument before
  argparse runs, with exit 1.
- Guard 2: `build_command()` raises `GuardError` if the service or operation name
  starts with `nova` (case-insensitive), so no nova command line can be built.
- Replacements are documented in `references/api-reference.md`
  (e.g. NIC detail uses `VPC ShowPort` instead of `NovaShowServerInterface`).
- Unit tests cover both guard forms.

## 8. No functional overlap with the ECS instance-lifecycle skill

Scope split:

| Concern | Owner |
| ------- | ----- |
| Create / delete / start / stop / reboot / rebuild / flavor resize / image change / password reset / console | `huawei-cloud-ecs-lifecycle` (separate skill package) |
| Data disk / NIC / EIP / security group attach-detach, volume grow, snapshot, topology | `huawei-cloud-ecs-mount` (this skill) |

Cross-reference rules:

- This skill never issues an instance lifecycle operation; the write operations it
  constructs are exactly `AttachServerVolume`, `DetachServerVolume`,
  `BatchAttachSharableVolumes`, `BatchDetachVolumes`, `BatchAddServerNics`,
  `BatchDeleteServerNics`, `ChangeServerNetworkInterface`, `ResizeVolume`,
  `CreateSnapshot`, `AssociatePublicips`, `DisassociatePublicips`,
  `AddSecurityGroups`, `RemoveSecurityGroups`.
- The lifecycle skill continues to own instance-level actions; this skill only
  needs the instance to exist and be in `ACTIVE`/`SHUTOFF` to attach or detach.
- The lifecycle skill's read-only helpers (`ListServerVolumeAttachments`,
  `ListSubnets`, ...) do not cover mutations, so there is no behavioural overlap —
  only a shared read surface, which is intentional (both need the instance state).

## Known deviations to report at QA

- The package ships offline unit tests under `tests/`. The creator packaging rule
  prefers test evidence as `templates/test-vars.json` only; this package keeps the
  runnable tests because the Issue explicitly requires "离线单测覆盖各域与错误路径".
  The structure validator reports a WARN (not FAIL) for the test tree.
- Live write verification is deferred to QA: no ECS instance or EVS volume exists
  in the validation project, so pre-check and command construction are covered by
  unit tests while read paths were verified live.