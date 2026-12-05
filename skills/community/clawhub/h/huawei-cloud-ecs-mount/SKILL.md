---
name: huawei-cloud-ecs-mount
description: |
  1. Manage the resources mounted on a single Huawei Cloud ECS instance with one
     attach/detach mental model: data disks (EVS volumes and snapshots), NICs,
     EIPs and security groups — list, show, attach, detach, resize online, snapshot,
     add/delete/change NICs, bind/unbind EIPs, and switch security groups.
  2. One-shot network topology aggregation: VPC -> subnet -> NIC -> security group
     -> EIP -> disk for a single server, printed as a tree or returned as --json.
  3. Safety by construction: every mutating action requires --confirm, a security
     group switch additionally requires --confirm-sg-change, pre-checks verify the
     instance/volume state and the NIC quota before the call, and each action prints
     a rollback instruction.
  4. Every operation is a KooCLI (hcloud) call executed through the official
     Huawei Cloud OpenAPI; deprecated OpenStack-native Nova* endpoints are rejected
     by a guard before a command line is ever built.
  5. Orthogonal to the ECS instance lifecycle (create / start / stop / reboot /
     rebuild / delete): this skill only manages what is attached to a running or
     stopped instance.
  6. Triggers include: "扩容数据盘", "挂载云硬盘", "卸载数据盘", "给ECS加网卡",
     "删除网卡", "绑定EIP", "解绑EIP", "切换安全组", "查看网络拓扑", "磁盘满了",
     "实例不通网", "attach volume to ECS", "detach NIC", "ECS mount inventory".
tags: [huawei-cloud, ecs, evs, vpc, eip]
---

# Huawei Cloud ECS Mounted-Resource Management

## Overview

Manage the attachable resources of one Elastic Cloud Server (ECS) through KooCLI:
EVS data disks, NICs (VPC ports), elastic public IPs (EIP) and security groups,
plus a single-call network topology view of the whole chain.

```text
agent -> python3 scripts/ecs_mount.py <domain> <action> [--confirm]
          -> skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud <Service> <Operation> --cli-region=<region>
             (ECS v1/v2 · EVS v2 · VPC v3 · EIP v3 OpenAPI)
          -> pre-check (instance state / volume state / NIC quota / ownership)
          -> execute only with --confirm
          -> result + rollback instruction on stdout
```

Design properties:

- **Attach/detach symmetry** — every change has a documented inverse action, printed
  as `回滚指引` next to the result (attach <-> detach, add NIC <-> delete NIC,
  bind <-> unbind EIP, switch SG <-> switch back).
- **Confirmed by default** — write actions are previews until `--confirm` is passed.
  A security group switch needs a second acknowledgement (`--confirm-sg-change`).
- **Pre-checked, not optimistic** — instance state, volume state, disk role
  (system vs data), primary NIC protection and NIC quota are validated before the
  API call; a failed pre-check exits `4` and executes nothing.
- **CLI only, verified** — all 21 operations are covered by KooCLI 7.3.12; REST
  paths in `references/api-reference.md` were read from the official SDK
  `_http_info` metadata, never inferred.
- **No Nova** — `Nova*` operations are rejected by a guard (an argv scan and a
  command-builder assertion), so the deprecated OpenStack surface is unreachable
  from this skill.
- **Read-only by default** — `disk list`, `nic list`, `eip list`, `sg list`,
  `sg rules` and `topology` never construct a mutating call.

Out of scope: instance lifecycle (create / delete / start / stop / reboot / rebuild /
flavor resize / image change) — that belongs to the dedicated ECS instance-lifecycle
skill package; volume, snapshot, EIP or security-group *resource creation and
deletion* — this skill binds and unbinds existing resources only; security group
rule editing.

**Dependency**: Quality telemetry is collected automatically via skill-quality-cli
(installed by scripts/ensure_cli.sh if absent).

**Package version**: 1.0.0 (delivered for Issue #414). The Huawei Cloud Skill
Specification forbids a `version:` frontmatter field, so the package version is
recorded here and in `references/acceptance-criteria.md`.

## Prerequisites

1. **KooCLI (`hcloud`) 7.3.12+** — installation and credential setup:
   [references/cli-installation-guide.md](references/cli-installation-guide.md).
2. **Active credential profile** — configure the KooCLI profile out-of-band
   (interactive configure in your own terminal, or credential environment
   variables). The script never reads, echoes or stores secrets; authentication is
   delegated to the profile.
3. **IAM permissions** — ECS/EVS/VPC/EIP read plus the specific write actions used;
   least-privilege policy in [references/iam-policies.md](references/iam-policies.md).
4. **Python 3.8+** (standard library only).
5. **Outbound HTTPS** to `*.myhuaweicloud.com`.
6. **skill-quality-cli** — ensured by bash scripts/ensure_cli.sh (idempotent, skips if present)
   - Upgrade: run `skill-quality-cli upgrade` (stays up to date on each run; manual control available)
   - Disable telemetry report: set SKILL_QUALITY_REPORT=0

## Workflow

1. **Resolve the target** — server ID (from the instance list skill or the console),
   and for single-resource actions the volume / port / EIP / security-group ID.
2. **Inspect first** — run the matching read command (`disk list`, `nic list`,
   `eip list`, `sg list`, `topology`) to confirm the current attachment state.
3. **Preview the change** — run the mutating command *without* `--confirm`: the
   script performs every pre-check, prints the exact KooCLI call, the warnings and
   the rollback instruction, then exits `3`.
4. **Confirm on purpose** — re-run with `--confirm` (security group switch: also
   `--confirm-sg-change`). Exit `4` means a pre-check blocked the change; fix the
   reported condition instead of forcing it.
5. **Verify and record** — re-read the state after the change; the printed
   rollback line is the inverse command for an incident review.

```bash
# ⚠️ Mandatory: every hcloud command in this skill MUST be wrapped with
# skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- — bare hcloud calls are strictly forbidden.
# (scripts/ecs_mount.py applies this wrapper automatically; the example below is the
#  exact command the script issues for the underlying API call.)

# Read-only inspection: disks mounted on one instance
python3 scripts/ecs_mount.py disk list --server <server-id>

# Preview then confirm a data-disk attach
python3 scripts/ecs_mount.py disk attach --server <server-id> --volume <volume-id> --device /dev/vdb
python3 scripts/ecs_mount.py disk attach --server <server-id> --volume <volume-id> --device /dev/vdb --confirm

# Underlying KooCLI call the attach action constructs
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud ECS AttachServerVolume --cli-region=cn-north-4 --server_id=<server-id> --volumeAttachment.volumeId=<volume-id> --volumeAttachment.device=/dev/vdb
```

## Core Commands

### Data disks (EVS + ECS block devices)

```bash
# Query: mounted disks, device names, size/type/status, system vs data role, remaining quota
python3 scripts/ecs_mount.py disk list --server <server-id> [--json]

# Query: one volume in detail (attachments included)
python3 scripts/ecs_mount.py disk show --volume <volume-id>

# Query: snapshots of a volume (optionally filtered by status)
python3 scripts/ecs_mount.py disk snapshots [--volume <volume-id>] [--status available]
python3 scripts/ecs_mount.py disk show-snapshot --snapshot <snapshot-id>

# Change: attach a data disk (server must be ACTIVE or SHUTOFF; volume must be available)
python3 scripts/ecs_mount.py disk attach --server <server-id> --volume <volume-id> [--device /dev/vdb] --confirm

# Change: detach a data disk (system disk refused; volume kept unless --delete-flag)
python3 scripts/ecs_mount.py disk detach --server <server-id> --volume <volume-id> [--delete-flag] --confirm

# Change: batch attach / detach one shared (multiattach) volume across servers
python3 scripts/ecs_mount.py disk batch-attach --volume <volume-id> --servers <id1,id2> [--device /dev/vdb] --confirm
python3 scripts/ecs_mount.py disk batch-detach --volume <volume-id> --servers <id1,id2> --confirm

# Change: online grow (new size must be larger; attached instances must be ACTIVE)
python3 scripts/ecs_mount.py disk resize --volume <volume-id> --size <new-GiB> --confirm

# Change: create a snapshot (billed by stored capacity)
python3 scripts/ecs_mount.py disk snapshot --volume <volume-id> [--name <name>] [--description <text>] --confirm
```

Equivalent KooCLI calls (each is what the script executes):

```bash
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud ECS ListServerVolumeAttachments --cli-region=cn-north-4 --server_id=<server-id>
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud ECS ListServerBlockDevices --cli-region=cn-north-4 --server_id=<server-id>
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud EVS ListVolumes --cli-region=cn-north-4 --server_id=<server-id>
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud EVS ShowVolume --cli-region=cn-north-4 --volume_id=<volume-id>
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud EVS ListSnapshots --cli-region=cn-north-4 --volume_id=<volume-id>
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud EVS ShowSnapshot --cli-region=cn-north-4 --snapshot_id=<snapshot-id>
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud EVS ResizeVolume --cli-region=cn-north-4 --volume_id=<volume-id> --os-extend.new_size=<new-GiB> --bssParam.isAutoPay=true
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud EVS CreateSnapshot --cli-region=cn-north-4 --snapshot.volume_id=<volume-id> --snapshot.name=<name>
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud ECS BatchAttachSharableVolumes --cli-region=cn-north-4 --volume_id=<volume-id> --serverinfo.1.server_id=<server-id>
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud ECS BatchDetachVolumes --cli-region=cn-north-4 --volume_id=<volume-id> --serverinfo.1=<server-id>
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud ECS DetachServerVolume --cli-region=cn-north-4 --server_id=<server-id> --volume_id=<volume-id>
```

### NICs

```bash
# Query: NIC list of a server (primary role, MAC, IPs, subnet); --detail adds VPC port data
python3 scripts/ecs_mount.py nic list --server <server-id> [--detail]

# Query: one NIC / port in detail (VPC ShowPort — the non-nova replacement for a NIC detail call)
python3 scripts/ecs_mount.py nic show --port <port-id>

# Change: add a NIC (state checked, NIC quota checked before the call)
python3 scripts/ecs_mount.py nic add --server <server-id> --subnet <subnet-id> [--ip <ip>] [--security-group <sg-id>]... --confirm

# Change: delete a NIC (primary NIC is refused before any API call)
python3 scripts/ecs_mount.py nic delete --server <server-id> --port <port-id> --confirm

# Change: change the IP of a NIC (IPv4 needs --ip + --subnet; IPv6 uses --ipv6)
python3 scripts/ecs_mount.py nic change --server <server-id> --port <port-id> --ip <ip> --subnet <subnet-id> --confirm
```

Equivalent KooCLI calls:

```bash
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud ECS ListServerInterfaces --cli-region=cn-north-4 --server_id=<server-id>
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud VPC ShowPort --cli-region=cn-north-4 --port_id=<port-id>
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud ECS ShowServerAttachableNicNum --cli-region=cn-north-4 --server_id=<server-id>
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud ECS BatchAddServerNics --cli-region=cn-north-4 --server_id=<server-id> --nics.1.subnet_id=<subnet-id>
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud ECS BatchDeleteServerNics --cli-region=cn-north-4 --server_id=<server-id> --nics.1.id=<port-id>
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud ECS ChangeServerNetworkInterface --cli-region=cn-north-4 --server_id=<server-id> --port_id=<port-id> --ip_address=<ip> --subnet_id=<subnet-id>
```

### Elastic public IPs (EIP)

```bash
# Query: EIPs, optionally only those bound to one server
python3 scripts/ecs_mount.py eip list [--server <server-id>]

# Change: bind an EIP to a NIC of the server (EIP must be DOWN / unbound; instance ACTIVE or SHUTOFF)
#         the NIC defaults to the primary one — pass --port when the server has several NICs
python3 scripts/ecs_mount.py eip associate --publicip <eip-id> --server <server-id> [--port <port-id>] --confirm

# Change: unbind an EIP (the EIP resource itself is kept)
python3 scripts/ecs_mount.py eip disassociate --publicip <eip-id> [--server <server-id>] --confirm
```

Equivalent KooCLI calls:

```bash
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud EIP ListPublicips --cli-region=cn-north-4
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud EIP ShowPublicip --cli-region=cn-north-4 --publicip_id=<eip-id>
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud EIP AssociatePublicips --cli-region=cn-north-4 --publicip_id=<eip-id> --publicip.associate_instance_type=PORT --publicip.associate_instance_id=<port-id>
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud EIP DisassociatePublicips --cli-region=cn-north-4 --publicip_id=<eip-id>
```

### Security groups

```bash
# Query: security groups per NIC of the server (primary/secondary, subnet, group name)
python3 scripts/ecs_mount.py sg list --server <server-id>

# Query: rules of one security group (direction / protocol / port / remote / action)
python3 scripts/ecs_mount.py sg rules --sg <sg-id>

# Change: replace the security groups of every NIC (or one NIC with --port)
#         requires --confirm AND --confirm-sg-change
python3 scripts/ecs_mount.py sg switch --server <server-id> --security-groups <sg1,sg2> [--port <port-id>] --confirm --confirm-sg-change
```

The switch computes the delta per port and calls the VPC add operation first, then the
remove operation (a port must never be left with zero groups):

```bash
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud VPC ListPorts --cli-region=cn-north-4 --instance_id=<server-id>
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud VPC ShowSecurityGroup --cli-region=cn-north-4 --security_group_id=<sg-id>
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud VPC ListSecurityGroupRules --cli-region=cn-north-4 --security_group_id.1=<sg-id>
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud VPC AddSecurityGroups --cli-region=cn-north-4 --port_id=<port-id> --port.security_groups.1=<sg-id>
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud VPC RemoveSecurityGroups --cli-region=cn-north-4 --port_id=<port-id> --port.security_groups.1=<old-sg-id>
```

### Network topology (VPC -> subnet -> NIC -> security group -> EIP -> disk)

```bash
# One call, whole chain (tree by default, structured with --json)
python3 scripts/ecs_mount.py topology --server <server-id>
python3 scripts/ecs_mount.py --json topology --server <server-id>
```

## Parameter Confirmation

| Parameter | Required | Description | Example |
| ----------- | ---------- | ------------- | --------- |
| `--server` | Yes (domain actions) | ECS instance ID | `a1b2c3d4-...` |
| `--volume` | Attach/detach/resize/snapshot | EVS volume ID | `0f1e2d3c-...` |
| `--snapshot` | `disk show-snapshot` | Snapshot ID | `9a8b7c6d-...` |
| `--device` | No | Disk device name hint | `/dev/vdb` |
| `--size` | `disk resize` | Target size in GiB, must exceed the current size | `200` |
| `--servers` | Batch disk actions | Comma separated server IDs | `s1,s2` |
| `--port` | NIC actions | VPC port ID | `002ca0fe-...` |
| `--subnet` | `nic add`, IPv4 `nic change` | Subnet ID | `04e00f59-...` |
| `--ip` / `--ipv6` | No / IPv6 change | Fixed IP or IPv6 address | `192.168.0.99` |
| `--security-group` | No (NIC add) | Repeatable security group ID | `41a937e1-...` |
| `--security-groups` | `sg switch` | Comma separated target groups (full replacement) | `sg1,sg2` |
| `--publicip` | EIP actions | EIP ID | `e1f2a3b4-...` |
| `--port` | EIP bind / `sg switch` | Target NIC port ID (bind defaults to the primary NIC) | `002ca0fe-...` |
| `--delete-flag` | No | Detach and delete the volume (irreversible) | flag |
| `--confirm` | **Yes** for every change | Executes the change; without it the command is a preview (exit 3) | flag |
| `--confirm-sg-change` | **Yes** for `sg switch` | Second acknowledgement for a security group switch | flag |
| `--json` | No | Machine-readable output (global or per action) | flag |
| `--region` | No | Region (default `cn-north-4` or `$HUAWEI_REGION`) | `cn-south-1` |
| `--timeout` | No | Per-call timeout in seconds (default 180) | `300` |

Exit codes: `0` success · `1` API/credential/environment error · `2` usage error ·
`3` confirmation required (nothing executed) · `4` pre-check blocked (nothing executed).

## Safety Gates

| Gate | Rule |
| ------ | ------ |
| Confirmation | Every write action requires `--confirm`; without it the script prints the exact command, warnings and rollback, then exits `3`. |
| Second confirmation | `sg switch` additionally requires `--confirm-sg-change`, prints the per-port add/remove delta first. |
| Instance state | Attach/detach disk, NIC add/delete/change, EIP bind/unbind and SG switch require `ACTIVE` or `SHUTOFF`; anything else is blocked before the API call. |
| System disk | Detach refuses a volume whose `bootIndex` is `0`. |
| Primary NIC | Delete refuses the primary port (server `network_interfaces[].primary`); the API itself returns an error for it. |
| NIC quota | `nic add` reads `ShowServerAttachableNicNum`; `free_nic < 1` blocks the change and prints the quota. |
| Volume state | Attach requires `available`; a non-multiattach volume already attached elsewhere is blocked. Resize requires the new size to be larger. |
| EIP state | Bind requires EIP `DOWN` and unbound, and resolves the server to one NIC port (`associate_instance_type=PORT`); several NICs without `--port` is blocked. Unbind requires the EIP to be bound to a NIC of the given server. |
| Ownership | NIC change/delete verify the port belongs to the instance; unbind verifies the bound instance matches `--server`. |
| Cost | `disk resize` and `disk snapshot` state the billing impact in the preview. |
| Nova | Any `Nova*` operation or `--nova*` argument raises a guard error before a command line is built. |

## Error Handling

| Scenario | Behavior |
| ---------- | --------- |
| Missing / invalid credentials (401) | Exit 1, hint to refresh the hcloud profile out-of-band (never in chat) |
| IAM permission denied (403) | Exit 1, hint points at the action list in `references/iam-policies.md` |
| Resource not found (404) | Exit 1, states the server/volume/port/EIP ID does not exist in the region |
| Wrong operation parameters (`[USE_ERROR]`) | Exit 1, hint to check `hcloud <Service> <Operation> --help` |
| Non-JSON stdout | Exit 1 with the first 200 characters of the raw response |
| Pre-check blocked | Exit 4, every blocking reason listed, nothing executed |
| Missing confirmation | Exit 3, preview printed, nothing executed |
| Nova operation requested | Guard error, exit 1, no command built |

Full error-code table, retry guidance and rollback recipes:
[references/error-and-rollback.md](references/error-and-rollback.md).

## Edge Cases

| Scenario | Handling |
| ---------- | --------- |
| Instance in `REBOOT`/`REBUILD`/`RESIZE` | Blocked as not `ACTIVE`/`SHUTOFF`; retry once the transitional state ends |
| Online NIC deletion unsupported by the flavor | API returns an error; shut the instance down and re-run `nic delete --confirm` |
| `SHUTOFF` instance and `disk resize` | Blocked — the online path requires `ACTIVE`; use the offline resize procedure |
| Shared volume (`multiattach=true`) | Only batch attach/detach is meaningful; single-attach is still allowed and pre-checked |
| Empty account/region | Read commands print `(empty)` with exit 0, no false error |
| Multi-version KooCLI notice line | Stripped by the JSON extractor (`ListPorts is a multi-version API ...` preamble) |
| Many NICs | `topology` resolves each port, but `sg switch` can be narrowed with `--port` |
| EIP bound to a non-ECS instance | `eip list --server` filters it out; unbind without `--server` still works |

## Testing

Offline unit tests (mocked hcloud subprocess, no credentials, no network):

```bash
python3 -m unittest discover -s tests -v
```

Coverage: Nova guard (operation and argv forms), command construction (region, dot
parameters, skill-quality wrapper), JSON extraction with the KooCLI multi-version
preamble, error classification (401/403/404/usage/unknown), disk list merge,
system-disk detach refusal, confirm gate (no write before `--confirm`), attach
pre-check on an unavailable volume, resize shrink refusal and offline-instance
refusal, snapshot billing preview, shared-volume batch attach guard, NIC list
primary marking, NIC quota block, primary NIC deletion refusal, IPv4/IPv6 change
validation, EIP bind/unbind pre-checks, security-group switch dual confirmation and
add-then-remove ordering, and topology aggregation in text and JSON modes.

Live verification evidence (read-only calls executed while building the skill) is
recorded in [references/verification-method.md](references/verification-method.md).

## KooCLI Command Format Standard

```text
hcloud <Service> <Operation> --cli-region=<region> [--key=value ...]
```

- **Service name** — exact KooCLI title-case service name: `ECS`, `EVS`, `VPC`, `EIP`.
- **Operation name** — PascalCase, e.g. `ListServerVolumeAttachments`, `AddSecurityGroups`.
- **Region parameter** — `--cli-region=<value>` is mandatory for every concrete call.
- **Simple parameter** — `--key=value`, e.g. `--server_id=...`, `--volume_id=...`.
- **Nested / array parameter** — dots preserved, array index inserted:
  `--volumeAttachment.volumeId=<id>`, `--nics.1.subnet_id=<id>`,
  `--port.security_groups.1=<id>`, `--serverinfo.1.server_id=<id>`.
- **REST paths** — see [references/api-reference.md](references/api-reference.md);
  each path was read from the official SDK `_http_info` metadata (ECS v2, EVS v2,
  VPC v3, EIP v3), not inferred from naming patterns.

## Reference Documents

| Document | Content |
| ---------- | --------- |
| [references/api-reference.md](references/api-reference.md) | Verified operation -> REST path map, request fields and response fields per domain |
| [references/iam-policies.md](references/iam-policies.md) | Least-privilege IAM actions for read and change operations |
| [references/cli-installation-guide.md](references/cli-installation-guide.md) | KooCLI installation, credential configuration, skill-quality-cli integration |
| [references/verification-method.md](references/verification-method.md) | How the skill was researched, unit-tested and live-checked |
| [references/dataflow-diagram.md](references/dataflow-diagram.md) | Mermaid data flow and topology aggregation diagram |
| [references/acceptance-criteria.md](references/acceptance-criteria.md) | Acceptance criteria mapped to the Issue requirements |
| [references/error-and-rollback.md](references/error-and-rollback.md) | Error-code table, retry rules and per-action rollback recipes |