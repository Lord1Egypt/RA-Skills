# Storage Migration Reference

## Risk Model

Storage changes are high risk when they touch live tenants, PDisks, storage pools, Docker volumes, or bind-mounted data directories. Use read-only discovery first, then present impact and rollback before mutation.

Prefer this order:

1. Inspect current containers, mounts, image tags, tenant names, and ports.
2. Capture YDB config and BSC placement with `ReadStoragePool` and `QueryBaseConfig`.
3. Verify tenant metadata and small table reads before any move.
4. Dump data to a separate, access-controlled destination after approval.
5. Rebuild separately. Before restoring, require authentication on the replacement and verify the dump and its permissions.
6. Switch clients only after metadata reads, placement, grants and anonymous denial checks pass.
7. Retain the old storage until the rollback hold is closed and the owner approves cleanup.

## Discovery Commands

Use `local_ydb_inventory` and `local_ydb_storage_placement` first. For manual
checks use the approved Docker host and context. If connecting over SSH,
verify the host key first. Restrict inspection to the selected stack.
A failed read leaves the inventory incomplete.

```bash
docker inspect --format '{{.Name}} {{.Image}} {{range .Mounts}}{{.Type}} {{.Destination}} {{end}}' ydb-local ydb-dyn-example
df -h /path/to/confirmed-storage
```

Do not export a full container inspection, which can include environment
secrets. The manual examples use a non-root operator account, a protected
temporary directory and an operator-owned password file (0400 or 0600).
If access is denied, stop and request the scoped check from the owner.
Never log credentials, use shell tracing or relax permissions.

Check the tenant and controller placement on the selected source.

```bash
(
set -euo pipefail
umask 077
password_file=/path/to/root.password
[[ -f "$password_file" && ! -L "$password_file" && -O "$password_file" && -r "$password_file" ]] || exit 1
mode=$(stat -c '%a' "$password_file" 2>/dev/null || stat -f '%Lp' "$password_file")
[[ "$mode" == 400 || "$mode" == 600 ]] || exit 1
password_input=$(mktemp)
trap 'unlink "$password_input"' EXIT
trap "exit 130" INT
trap "exit 143" TERM
cat -- "$password_file" >"$password_input"
test -s "$password_input"
docker exec -i --user "$(id -u):$(id -g)" ydb-local bash -c '
  set -euo pipefail
  umask 077
  credentials_dir=$(mktemp -d)
  cleanup() {
    if [[ -f "$credentials_dir/root.password" ]]; then unlink "$credentials_dir/root.password"; fi
    rmdir -- "$credentials_dir"
  }
  trap cleanup EXIT
  trap "exit 130" INT
  trap "exit 143" TERM
  cat >"$credentials_dir/root.password"
  test -s "$credentials_dir/root.password"
  /ydb -e grpc://localhost:2136 -d /local/example \
    --user root \
    --password-file "$credentials_dir/root.password" \
    scheme ls /local/example
  /ydbd --server localhost:2136 \
    --user root \
    --password-file "$credentials_dir/root.password" \
    admin blobstorage config invoke --proto "Command { ReadStoragePool { BoxId: 1 } }"
  /ydbd --server localhost:2136 \
    --user root \
    --password-file "$credentials_dir/root.password" \
    admin blobstorage config invoke \
      --proto "Command { QueryBaseConfig { RetrieveDevices: true SuppressNodes: true } }"
' <"$password_input"
)
```

Treat monitoring/UI `StorageGroups` as advisory only. Use `ReadStoragePool` for pool config and `NumGroups`; use `QueryBaseConfig { RetrieveDevices: true SuppressNodes: true }` for actual `Group -> PDisk` placement.

## Single-Disk Rebuild Pattern

For a move to one disk or bind mount, plan a dump, a fresh single-disk stack, authentication, restore, verification and a separate cleanup. Do not try to live-move non-empty tenant groups with `ReassignGroupDisk` for this goal unless the user accepts the risk after rehearsal.

Example layout for the approved replacement:

- active static/root node and tenant data in one bind mount: `/path/to/ydb-data:/ydb_data`
- static PDisk path inside YDB: `/ydb_data/pdisks/1`
- tenant: `/local/example`
- dump path: a new private directory under `/path/to/ydb-dump`

## Dump

Obtain approval for the exact tenant, private backup destination and client
pause. Stop writers for a consistent dump. Use a fresh directory under an
operator-owned, private backup root. The helper uses the verified Linux
amd64 image from [Topology](topology.md#image-identity). Verify the local
image and platform on each host before reading any credentials.
The CLI password goes to the helper through stdin only after a complete read.

```bash
(
set -euo pipefail
umask 077
image=ghcr.io/ydb-platform/local-ydb@sha256:896fe405a7966c9515443dbf03ce1deb0da0358f1b6cfa4576955d4ab68732a6
identity=$(docker image inspect --format '{{.Os}}/{{.Architecture}} {{.Id}}' "$image")
[[ "$identity" =~ ^linux/amd64[[:space:]]sha256:[0-9a-f]{64}$ ]] || exit 1
printf 'Backup helper image: %s\n' "$identity"
password_file=/path/to/root.password
[[ -f "$password_file" && ! -L "$password_file" && -O "$password_file" && -r "$password_file" ]] || exit 1
mode=$(stat -c '%a' "$password_file" 2>/dev/null || stat -f '%Lp' "$password_file")
[[ "$mode" == 400 || "$mode" == 600 ]] || exit 1
password_input=$(mktemp)
trap 'unlink "$password_input"' EXIT
trap "exit 130" INT
trap "exit 143" TERM
cat -- "$password_file" >"$password_input"
test -s "$password_input"
BASE=$(mktemp -d /path/to/ydb-dump/example-XXXXXXXX)

docker container run --platform=linux/amd64 --pull=never --rm -i \
  --read-only --cap-drop=ALL --security-opt=no-new-privileges \
  --user "$(id -u):$(id -g)" --tmpfs /tmp:rw,noexec,nosuid,nodev,mode=1777 -e HOME=/tmp \
  --network container:ydb-local \
  --mount "type=bind,src=$BASE,dst=/dump" \
  --entrypoint /bin/bash \
  "$image" \
  -c '
    set -euo pipefail
    umask 077
    credentials_dir=$(mktemp -d)
    cleanup() {
      if [[ -f "$credentials_dir/root.password" ]]; then unlink "$credentials_dir/root.password"; fi
      rmdir -- "$credentials_dir"
    }
    trap cleanup EXIT
    trap "exit 130" INT
    trap "exit 143" TERM
    cat >"$credentials_dir/root.password"
    test -s "$credentials_dir/root.password"
    /ydb -e grpc://localhost:2137 -d /local/example --user root --password-file "$credentials_dir/root.password" \
      tools dump -p . -o /dump/tenant
  ' <"$password_input"
printf 'Dump name: %s\n' "${BASE##*/}"
)
```

Adjust endpoint, database, and dump path to the live topology. Whole-tenant dump can be unreliable for some layouts; use table-level dumps when whole-tenant dump is unsupported, too broad, or fails on a rehearsed copy.

## Fresh Rebuild

Leave the original stack and its volumes intact. Prepare a separate
recovery profile with a new empty volume or an approved, empty private
bind mount, a dedicated network, different ports and distinct container
names. Plan `local_ydb_bootstrap` with `confirm: false`. Review the image,
mounts, isolation and rollback before approving the new stack.

Create the replacement tenant through CMS and verify its dynamic node.
Complete [auth hardening and rotation](auth-hardening.md#rollout-sequence)
on the empty target. Verify that anonymous access fails and that the
target credentials work. Keep client traffic blocked.

## Restore

Use `local_ydb_list_dumps` and check the backup against the approved source,
expected destination, integrity evidence and ACLs. Stop on an incomplete
dump, unknown provenance, existing destination objects or a failed auth check.
Require separate approval of the restore plan. The helper below runs on the
target host. Replace the example backup directory with the one produced above.
Use the target's own password file. Mount only that backup, read-only.
The example assumes the approved target is `ydb-recovery` and that the
private directory named `fixture` contains a verified, complete dump.

```bash
(
set -euo pipefail
umask 077
image=ghcr.io/ydb-platform/local-ydb@sha256:896fe405a7966c9515443dbf03ce1deb0da0358f1b6cfa4576955d4ab68732a6
identity=$(docker image inspect --format '{{.Os}}/{{.Architecture}} {{.Id}}' "$image")
[[ "$identity" =~ ^linux/amd64[[:space:]]sha256:[0-9a-f]{64}$ ]] || exit 1
printf 'Backup helper image: %s\n' "$identity"
password_file=/path/to/root.password
[[ -f "$password_file" && ! -L "$password_file" && -O "$password_file" && -r "$password_file" ]] || exit 1
mode=$(stat -c '%a' "$password_file" 2>/dev/null || stat -f '%Lp' "$password_file")
[[ "$mode" == 400 || "$mode" == 600 ]] || exit 1
password_input=$(mktemp)
trap 'unlink "$password_input"' EXIT
trap "exit 130" INT
trap "exit 143" TERM
cat -- "$password_file" >"$password_input"
test -s "$password_input"
BASE=/path/to/ydb-dump/fixture
[[ ! -L "$BASE" && -d "$BASE/tenant" && ! -L "$BASE/tenant" ]] || exit 1
unsafe=$(find "$BASE/tenant" \( -type l -o -name incomplete \) -print -quit)
[[ -z "$unsafe" ]] || exit 1
docker container run --platform=linux/amd64 --pull=never --rm -i \
  --read-only --cap-drop=ALL --security-opt=no-new-privileges \
  --user "$(id -u):$(id -g)" --tmpfs /tmp:rw,noexec,nosuid,nodev,mode=1777 -e HOME=/tmp \
  --network container:ydb-recovery \
  --mount "type=bind,src=$BASE/tenant,dst=/dump/tenant,readonly" \
  --entrypoint /bin/bash \
  "$image" \
  -c '
    set -euo pipefail
    umask 077
    credentials_dir=$(mktemp -d)
    cleanup() {
      if [[ -f "$credentials_dir/root.password" ]]; then unlink "$credentials_dir/root.password"; fi
      rmdir -- "$credentials_dir"
    }
    trap cleanup EXIT
    trap "exit 130" INT
    trap "exit 143" TERM
    cat >"$credentials_dir/root.password"
    test -s "$credentials_dir/root.password"
    /ydb -e grpc://localhost:2137 -d /local/example --user root --password-file "$credentials_dir/root.password" \
      tools restore -p . -i /dump/tenant
  ' <"$password_input"
)
```

After restore, check object ownership, grants, authenticated reads and anonymous denial before switching clients. If validation fails, keep the target isolated and resume service on the unchanged source after approval.

## Verification Before Cleanup

Do not delete old storage until all checks pass. Replace `/path/to/root.password` with an existing protected credential file accessible to the CLI; the temporary files used by the previous commands have already been removed.

```bash
/ydb -e grpc://localhost:2137 -d /local/example --user root --password-file /path/to/root.password \
  scheme ls /local/example

/ydb -e grpc://localhost:2137 -d /local/example --user root --password-file /path/to/root.password \
  scheme describe /local/example/known_table

/ydb -e grpc://localhost:2137 -d /local/example --user root --password-file /path/to/root.password \
  sql -s "SELECT COUNT(*) AS c FROM known_table;"

/ydbd --server localhost:2136 --user root --password-file /path/to/root.password \
  admin blobstorage config invoke \
    --proto 'Command { QueryBaseConfig { RetrieveDevices: true SuppressNodes: true } }'
```

Also verify:

- tenant is `RUNNING`
- all expected dynamic nodes are `Up`
- `GraphShardExists` is `true` when GraphShard is required
- anonymous monitoring access returns `401` in hardened deployments
- direct public YDB gRPC is not exposed unless that was the approved topology
- old Docker volumes and bind-mounted disk paths are still present until rollback is no longer needed

## Cleanup

Keep the original storage until the operator explicitly closes the rollback
hold. Use [the storage checks](verification.md#storage) for bind mounts and
Docker volumes. For a known candidate, inspect all consumers, including stopped
containers and other profiles. If use or ownership is uncertain, stop.
Present the exact target and the recovery plan and require separate cleanup
approval. Recheck both the selected path and named volume afterwards.

## Pitfalls

- `ReassignGroupDisk` success and `OperatingStatus: FULL` do not prove tenant metadata survived.
- Removing an apparently unused PDisk file can break root or scheme state if it still stores shared metadata.
- UI storage counts can disagree with BSC placement. Prefer `QueryBaseConfig` for physical placement.
- Adding a PDisk path is a BSC runtime operation, not only a config-file edit. Capture current `HostConfig`, use the server-accepted `DefineHostConfig` shape, and verify the new PDisk appears before allocating groups to it.
- Changes to `host_configs` or expected slot counts in generated config may not immediately change BSC runtime state for an existing static disk.
- `DecommitGroups` is not a tenant allocation shrink operation.
- `storage_units_to_remove` needs server-side implementation verification before live use.
- Whole-tenant dump/restore and table-level dump/restore have different path semantics; test on a copy first.
