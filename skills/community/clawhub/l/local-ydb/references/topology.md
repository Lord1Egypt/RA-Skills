# Topology Reference

## Baseline Docker Topology

Common single-host `local-ydb` topology:

- static/root node container: `ydb-local`
- YDB image: `ghcr.io/ydb-platform/local-ydb:26.1.1.6`
- persistent data volume or bind mount at `/ydb_data`
- local domain: `/local`
- tenant database: `/local/<tenant>`
- dynamic tenant nodes: `ydb-dyn-<tenant>`, optionally more nodes with unique ports
- monitoring backend: `127.0.0.1:8765`

`/local` is the root local domain. It can run a database, but it does not get a GraphShard tablet just because `YDB_FEATURE_FLAGS=enable_graph_shard` is enabled.

## Image identity

The manual Linux amd64 examples use the GHCR manifest for patch `26.1.1.6`,
verified on 2026-12-24. Use this same digest for static, dynamic and backup
helpers. Compare the digest with the approved release. Check that the local
image reports `linux/amd64` and record its image ID before starting a container.
Stop if the image is missing or differs. Image pulls need separate
approval. Do not mix tagged and digest-based definitions on an existing stack.

```bash
docker image inspect --format '{{.Os}}/{{.Architecture}} {{.Id}}' ghcr.io/ydb-platform/local-ydb@sha256:896fe405a7966c9515443dbf03ce1deb0da0358f1b6cfa4576955d4ab68732a6
```

For toolkit operations that require a tag, select the exact patch from the
approved registry and verify its image ID. Floating `:26.1` is unreliable.
Do not pass a digest to `local_ydb_upgrade_version`.

## Static Node

Start with the unconfirmed `local_ydb_bootstrap` plan for a tenant, or
`local_ydb_bootstrap_root_database` for a root-only database. Review the
network, storage, listeners and rollback with the operator before any launch.

The manual example below is only for a disposable development machine with
synthetic data. It enables anonymous access without TLS. Use a new empty volume
and a dedicated network without other clients. Verify both are unused.
Loopback does not isolate a service from other users on the host. For shared
systems or real data, follow [auth hardening](auth-hardening.md) first.
Never connect an existing data volume to this example.

```bash
docker container run --platform=linux/amd64 --pull=never -d --name ydb-local \
  --no-healthcheck \
  --network ydb-net \
  --restart unless-stopped \
  -p 127.0.0.1:2136:2136 \
  -p 127.0.0.1:2137:2137 \
  -p 127.0.0.1:8765:8765 \
  -v ydb-local-data:/ydb_data \
  -e GRPC_PORT=2136 \
  -e MON_PORT=8765 \
  -e GRPC_TLS_PORT= \
  -e YDB_GRPC_ENABLE_TLS=0 \
  -e YDB_ANONYMOUS_CREDENTIALS=1 \
  -e YDB_LOCAL_SURVIVE_RESTART=1 \
  -e YDB_FEATURE_FLAGS=enable_graph_shard \
  ghcr.io/ydb-platform/local-ydb@sha256:896fe405a7966c9515443dbf03ce1deb0da0358f1b6cfa4576955d4ab68732a6
```

Notes:

- `2136` is the root/static gRPC endpoint for host apps using `/local`.
- `2137` is useful when dynamic tenant nodes share `ydb-local`'s network namespace and host apps use `/local/<tenant>`.
- In a hardened deployment, keep gRPC ports Docker-internal unless direct host access is explicitly required.
- `8765` should be loopback-only if exposed externally through HTTPS reverse proxy.
- `--no-healthcheck` may be required in non-TLS topology because the image healthcheck can expect `/ydb_certs/ca.pem`.
- For bind mounts, use placeholders such as `/path/to/ydb-data:/ydb_data` in reusable docs.
- For side-by-side rebuilds or rehearsals, use a separate profile with distinct container names, Docker network, Docker volume, and monitoring/gRPC/IC ports rather than mutating a broken stack in place.

## GraphShard Tenant

Create `/local/<tenant>` through the public CMS gRPC API, not SQL. Minimal request shape:

```text
path: /local/<tenant>
resources.storageUnits: [{unitKind: "hdd", count: "1"}]
options: {planResolution: 50, coordinators: 1, mediators: 1}
```

The tenant can remain in `PENDING_RESOURCES` until at least one dynamic node is started for it.

Field-proven behavior on `ghcr.io/ydb-platform/local-ydb:26.1.1.6`:

- `ydbd admin database /local/<tenant> create hdd:1` can return `OK` and `admin database ... status` can report `State: PENDING_RESOURCES`.
- That is not a failure. Start the first dynamic node after `status` succeeds; the tenant can move to `RUNNING` only after the dynamic node registers.

When the documented CMS proto recipe is version-sensitive, pin the upstream `ydb-platform/ydb` commit used for matching proto shapes in project docs.

## Dynamic Nodes

Generated `local-ydb` config may advertise the static node as `localhost:19001`. Treat IC port `19001` as reserved by the static node when validating every shared-network topology. Dynamic node containers therefore often need to share the `ydb-local` network namespace.

For `ghcr.io/ydb-platform/local-ydb:26.1.1.6`, the generated static-node `config.yaml` can also contain:

```yaml
grpc_config:
  ca: /ydb_certs/ca.pem
  cert: /ydb_certs/cert.pem
  key: /ydb_certs/key.pem
```

The static container has those files. For the disposable non-TLS setup above,
the dynamic container reads the original configuration through a read-only
mount and uses a private copy without the three TLS file paths. Do not use
this workaround for a TLS-enabled cluster. Confirm the tenant and the plan
from `local_ydb_start_dynamic_node` before any manual launch.

```bash
docker container run --platform=linux/amd64 --pull=never -d --name ydb-dyn-example \
  --no-healthcheck \
  --network container:ydb-local \
  --restart unless-stopped \
  -v ydb-local-data:/ydb_data:ro \
  -e GRPC_PORT=2137 \
  -e MON_PORT=8766 \
  -e GRPC_TLS_PORT= \
  -e YDB_GRPC_ENABLE_TLS=0 \
  --entrypoint /bin/bash \
  ghcr.io/ydb-platform/local-ydb@sha256:896fe405a7966c9515443dbf03ce1deb0da0358f1b6cfa4576955d4ab68732a6 \
  -c '
    set -euo pipefail
    umask 077
    cfg=$(mktemp)
    sed \
      -e "/^  ca: \/ydb_certs\/ca\.pem$/d" \
      -e "/^  cert: \/ydb_certs\/cert\.pem$/d" \
      -e "/^  key: \/ydb_certs\/key\.pem$/d" \
      /ydb_data/cluster/kikimr_configs/config.yaml > "$cfg"
    exec /ydbd server \
      --yaml-config "$cfg" \
      --tcp \
      --node-broker grpc://127.0.0.1:2136 \
      --grpc-port 2137 \
      --mon-port 8766 \
      --ic-port 19002 \
      --tenant /local/example \
      --node-host 127.0.0.1 \
      --node-address 127.0.0.1 \
      --node-resolve-host 127.0.0.1 \
      --node-domain local
  '
```

Additional nodes need unique `--grpc-port`, `--mon-port`, and `--ic-port` values. Dynamic node IDs are assigned by NodeBroker. Scripts should discover IDs through `/viewer/json/nodelist`, not hardcode observed values.

### Declarative node count and runtime drift

`profile.dynamicNodeCount` is the total configured tenant-node count, including the primary node. It defaults to `1` and accepts `1..11`; root-only bootstrap ignores it.

For node index `i`:

- index `1` uses `dynamicContainer` and the base `dynamicGrpc`, `dynamicMonitoring`, and `dynamicIc` ports;
- indices `2..N` use `<dynamicContainer>-<i>` and each base port plus `i - 1`;
- every gRPC, monitoring, and IC listener must be in range and unique across the shared static-container network namespace, including the static node's reserved IC port `19001`.
- every configured dynamic container name must be distinct from the static container name.

Tenant bootstrap publishes static gRPC and every configured dynamic gRPC port on loopback through the static container. One-off nodes do not alter those immutable bindings. Bootstrap and restart both reject a static container created for a smaller configured count before dynamic-node mutation. Restart's check-only preflight covers the image reference and ID, network, data mount, environment, restart policy, healthcheck, and exact loopback bindings without changing container state. A mismatch must be rebuilt deliberately with destroy followed by bootstrap.

Tenant bootstrap and restart reconcile the complete configured set in index order. Readiness requires the exact Docker container to report `Running=true` and `Restarting=false`, then retain the same container ID and `RestartCount` for two consecutive checks while its IC port is present in nodelist. A matching port alone cannot prove which container registered it. Bootstrap and restart unconditionally remove and recreate each configured dynamic container, so a running, restarting, or stale suffix cannot short-circuit reconciliation. `local_ydb_start_dynamic_node` remains primary-only and idempotent. `local_ydb_add_dynamic_nodes` is runtime scaling: its default first index is `dynamicNodeCount + 1`, any explicit `startIndex` must be greater than `dynamicNodeCount`, and those higher suffixes are one-off nodes rather than declarative topology.

Bootstrap, one-off add, and standalone primary start validate container names and the complete shared-network port set before returning or executing their plans. In particular, standalone start cannot bypass the static IC `19001` reservation. Storage reduction and version upgrade inspect the exact gRPC, monitoring, and IC ports of every one-off suffix before dump or destroy and abort the rebuild if a complete container definition cannot be recovered.

Removal always protects the primary container. Without `containers`, `nodeIds`, or `startIndex`, only one-off suffixes from `dynamicNodeCount + 1` are eligible; no one-offs means the operation fails with `found 0`. Explicit containers and node IDs use suffix `2` as their default lower bound, while explicit `startIndex` overrides both defaults. Removing a configured suffix is therefore allowed only through deliberate targeting and creates runtime drift. The next tenant bootstrap, restart, storage rebuild, or version rebuild restores the configured node. Rollback guidance names bootstrap/restart for configured targets and add with matching suffixes/ports for one-off targets. Restart reports missing configured names and unexpected suffixes above the configured count; it recreates configured nodes, preserves unexpected container identity, attempts every previously-running unexpected node even after a restart failure, leaves stopped unexpected nodes stopped, and never removes them.

Inventory does not retain a removed configured container definition. Restart and auth-hardening rollback guidance therefore uses `local_ydb_restart_stack` or `local_ydb_bootstrap` after restoring static config rather than claiming that `docker start` can recover a removed configured node.

## Adding Dynamic Nodes After Mandatory Auth

Before adding nodes, inspect the selected container and compare it with the
approved profile. Limit output to the necessary fields. Full command lines,
environment variables and mount sources can disclose credentials or host paths.

```bash
docker ps --filter name=ydb-dyn-example --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'

docker inspect ydb-dyn-example \
  --format '{{.Image}} {{.HostConfig.NetworkMode}} {{range .Mounts}}{{.Destination}} {{.RW}} {{end}}'
```

For a mandatory-auth local-ydb dynamic node, `--auth-token-file` expects an `NKikimrProto.TAuthConfig` text protobuf, not a raw token file. The two startup fields are:

```text
StaffApiUserToken: "<allowed-node-sid>"
NodeRegistrationToken: "<allowed-node-sid>"
```

Start one new node first, verify it reaches `nodelist`, then start the next. Preserve logs from failed attempts until the replacement is healthy.

If a dynamic-node container has stale flags or a stale image, stop and present a recreation plan. Capture its identity and rollback settings and get approval before replacing it. Starting the old container preserves the stale command.

## Storage Pools

Check `local_ydb_storage_placement` and confirm physical placement through
BSC before considering cleanup. Follow the [authenticated controller checks](storage-migration.md#discovery-commands)
for `ReadStoragePool` (pool configuration and `NumGroups`) and `QueryBaseConfig`
(actual group-to-PDisk placement). Tenant status alone cannot prove placement.

## Upstream YDB Lookup

Search upstream code when behavior is unclear. Keep search terms stable: symbol names, proto fields, endpoint names, CLI subcommands, config keys, error strings, or feature flags.

Examples:

```bash
gh api 'search/code?q="CreateDatabaseRequest"+repo:ydb-platform/ydb' \
  --jq '.items[] | [.path, .html_url] | @tsv'

gh api 'search/code?q=GraphShard+repo:ydb-platform/ydb' \
  --jq '.items[] | [.path, .html_url] | @tsv'

gh api 'search/code?q="register_dynamic_node_allowed_sids"+repo:ydb-platform/ydb' \
  --jq '.items[] | [.path, .html_url] | @tsv'

gh api 'search/code?q="GraphShard is not enabled on the database"+repo:ydb-platform/ydb' \
  --jq '.items[] | [.path, .html_url] | @tsv'

gh api repos/ydb-platform/ydb/contents/ydb/public/api/protos/ydb_cms.proto \
  --jq '.content'
```

Read matching files through the GitHub API and decode content locally when needed. Prefer the exact upstream commit referenced by project docs when reproducing old behavior.
