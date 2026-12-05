# Verification method and evidence

This page records what was actually executed while building the skill, so a
reviewer can distinguish claims from evidence.

## 1. Research method (Phase 2: CLI -> SDK -> API)

For every feature point the order was: KooCLI existence, then the official SDK
source, then the API reference page. No path or parameter was inferred from a
naming pattern.

1. **KooCLI 7.3.12 operation inventory** — `hcloud <Service> --help` for `ECS`,
   `EVS`, `VPC`, `EIP`; the 21 operations used by the skill all appear in the
   `Available Operations` list. `ShowServerInterface` does **not** exist under
   ECS (only `NovaShowServerInterface`), which is why NIC detail uses
   `VPC ShowPort`.
2. **Parameter validation** — `hcloud <Service> <Operation> --cli-region=<r> --help`
   for each operation; the parameter list in `references/api-reference.md` matches
   the printed `Params:` blocks (including the dot-notation array forms).
3. **REST path evidence** — the four SDK packages
   (`huaweicloudsdkecs`/`evs`/`vpc`/`eip` 3.1.224) were installed into a scratch
   directory and `_<operation>_http_info` was parsed for its
   `"method"` / `"resource_path"` pair.
4. **Response shapes** — the SDK model `attribute_map` of every response type used
   by the parser (`ServerVolumeAttachment`, `ServerBlockDevice`,
   `InterfaceAttachment`, `VolumeDetail`, `SnapshotDetail`, `Port`, `PrivateIpInfo`,
   `SecurityGroup`, `SecurityGroupRule`, `PublicipResp`, `VnicResp`) was dumped and
   matched against live responses.
5. **IAM actions** — taken from the official identity-policy reference pages for
   ECS / EVS / VPC / EIP (see `references/iam-policies.md`).

## 2. Live read-only probes

Executed against the project in `cn-north-4` with the session credential profile.
Only read operations were issued; no cloud resource was created, modified or
deleted while building this skill.

| Probe | Result |
| ----- | ------ |
| `hcloud ECS ListServersDetails --limit=3` | `count: 0` (the region has no ECS instances for this account) |
| `hcloud VPC ListSubnets --limit=1` | 1 subnet returned with `id`, `name`, `cidr`, `vpc_id`, `status` |
| `hcloud VPC ListVpcs --limit=1` | 1 VPC returned with `name`, `cidr`, `status` |
| `hcloud VPC ListPorts` | ports returned; first record confirmed `private_ips[].ip_address`, `security_groups[]`, `virsubnet_id`, `vpc_id`, `device_owner` |
| `hcloud VPC ListSecurityGroups --limit=1` | 1 group with `name`, `id`, `description`, `page_info.next_marker` |
| `hcloud VPC ListSecurityGroupRules --limit=1` | rule with `direction`, `protocol`, `multiport`, `remote_ip_prefix`, `action`, `priority`, `enabled` |
| `hcloud VPC ShowQuota` | quota object (`security_group`, `security_group_rule`, `vpc_contain_virsubnet`, ...) |
| `hcloud EIP ListPublicips --limit=1` | `total_count: 0` in this region |
| `hcloud EVS ListVolumes --limit=1` / `ListSnapshots --limit=1` | `count: 0, volumes: []` / `count: 0, snapshots: []` |
| `python3 scripts/ecs_mount.py nic show --port <real port>` | port detail rendered correctly from live data |
| `python3 scripts/ecs_mount.py sg rules --sg <real group>` | rule table rendered from live data |
| `python3 scripts/ecs_mount.py topology --server <nonexistent>` | exit 1 with `server ... not found` (error path exercised) |

Additional finding that shaped the implementation: v3 `ListPorts` /
`ListSecurityGroups` / `ListPublicips` / `ListVpcs` print a preamble line
(`<Operation> is a multi-version API, where the version (v3) is default.`) before
the JSON body. The parser strips it by locating the first decodable `{`/`[`; the
behaviour is covered by a unit test.

Another finding: `EIP AssociatePublicips` binds an EIP to a **NIC port**
(`associate_instance_type=PORT`, `associate_instance_id=<port-id>`), not to a
server ID. The script resolves the server to its primary NIC accordingly and
blocks the ambiguous multi-NIC case unless `--port` is given.

## 3. Operation and parameter validity (CLI gate)

The remote `huawei-cloud-cli-analysis` analyzer could not be fetched in this
environment (private repository token not available), so the same check was run
locally against KooCLI 7.3.12:

- every wrapped `hcloud <Service> <Operation>` line in `SKILL.md` was extracted
  (27 distinct operations) and its `--help` was executed: **27/27 exist**;
- every parameter name on those lines was compared with the printed `Params:`
  list after normalising array indices (`--nics.1.subnet_id` → `nics.[N].subnet_id`):
  **42/42 valid**, zero bad parameters.

This is equivalent to a clean analyzer verdict, with the caveat that it comes from
the local CLI rather than the upstream analyzer.

## 4. Offline unit tests

```bash
python3 -m unittest discover -s tests -v
```

- 39 test cases, all passing, no credentials and no network required.
- `subprocess.run` is replaced by a canned responder keyed by
  `(service, operation)`, so an unexpected API call fails the test.
- Every write path is asserted to make **no** write call before `--confirm`
  (confirmation gate) and to make no call at all when a pre-check blocks.
- The Nova guard is tested in both forms: a rejected operation name and a rejected
  `--nova-*` argument.

Coverage map:

| Area | Tested behaviours |
| ---- | ----------------- |
| Command building | region flag, dot-notation body params, skill-quality wrapper, missing `hcloud`, Nova rejection |
| Output parsing | preamble stripping, garbage input, end-to-end read with preamble, error classification, non-zero exit |
| Disks | list merge + system/data role, system-disk detach refusal, confirm gate, attach pre-check, resize shrink and offline-instance refusal, snapshot billing preview, non-shared batch attach refusal |
| NICs | primary marking, quota block, primary-port delete refusal, secondary delete, IPv4/IPv6 validation |
| EIPs | server-scoped list, bound-EIP refusal, `PORT` binding target, ambiguous-NIC block, explicit `--port`, unbound refusal |
| Security groups | name resolution, dual confirmation, add-then-remove ordering and delta, unknown-group block |
| Topology | full chain aggregation in text and JSON, no write operation in the read-only path |

## 5. What this package does not verify

- Live write execution: creating/attaching/detaching real disks, NICs, EIPs or
  security-group changes is **not** performed in the coding stage. The Issue
  owner already approved the dangerous operations, but functional validation with
  real resources remains the QA stage.
- `disk attach` / `resize` / `snapshot` on a real volume: no ECS instance or EVS
  volume exists in the validation project, so only the pre-check and command
  construction paths were exercised (unit tests) plus the equivalent read calls
  (live).
- Flavor-dependent online NIC deletion: the API may reject an online delete; the
  skill surfaces that error and the rollback/retry guidance, which needs a real
  instance to confirm end to end.

## 6. Reproduce

```bash
# static structure + frontmatter validation (creator pipeline)
bash <creator>/scripts/validate-skill.sh -s skills/compute/ecs/huawei-cloud-ecs-mount

# offline unit tests
cd skills/compute/ecs/huawei-cloud-ecs-mount && python3 -m unittest discover -s tests -v

# read-only smoke against a live project
python3 scripts/ecs_mount.py --help
python3 scripts/ecs_mount.py eip list
python3 scripts/ecs_mount.py topology --server <server-id>   # read-only full-chain topology
```