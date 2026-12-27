# Compacting one local-ydb VDisk

Use this workflow for a request to reclaim obsolete LogoBlobs on a storage group, including after a Hive reassignment. Check that the selected server advertises `local_ydb_compact_vdisk`. If it does not, limit the investigation to read-only checks and report the missing capability.

## Choose the operation

- Hive Reassign Groups changes where future tablet writes go. Old blobs can remain readable on previous groups.
- FULL LogoBlobs compaction can reclaim obsolete blobs. Live historical data, unchanged sizes, and temporary additional space use are all possible.
- A table-level `ALTER TABLE … COMPACT`, VDisk defragmentation and a smaller group count are separate operations. In particular, `local_ydb_reduce_storage_groups` rebuilds the stack. Never substitute it for reclamation.

## Inspect and plan

Before requesting a plan, verify the target and the allowed credential path.
VDisk monitoring uses a separate client from the viewer JSON checks.
Even with `confirm: false`, a configured password can be sent over unencrypted
HTTP to a private Docker address. Stop unless that network and endpoint are
approved for the credential.

1. Confirm the profile and tenant. For an installed plugin pass an absolute `configPath` unless the MCP server already has one. Run `local_ydb_healthcheck` and `local_ydb_storage_placement`. Record the group, VDisk placement, group allocation, physical disk free space, and an application read you can repeat.
2. Check the recovery plan and available working space. On a non-replicated deployment verify a usable backup before maintenance. A red per-group percentage alone cannot establish that a physical disk is full or that obsolete blobs exist.
3. Record the selected VDisk's LSM counters if available. Request a read-only plan from `local_ydb_compact_vdisk` with the profile, one numeric `groupId` and `confirm: false`. Inspect the root storage views and placement. Require one READY VDisk in an operational `none` group in `<tenantPath>:<storagePoolKind>`.
4. Verify the monitoring path and VDisk identity. Use loopback for `8765/tcp`, including with a trusted monitoring proxy. For an unpublished port the static container must be on just one private Docker network. Match `network` and the static RFC 1918 IPv4 address in Docker IPAM with the selected profile's `monitoringBaseUrl`. On SSH targets verify reachability from the remote Docker host. Reject public port bindings and stop on ambiguity, decommissioning, relocation or insufficient headroom.

## Approval for one group

Stop after the plan. Show the group, exact VDisk, recovery readiness, working
space, both byte counters and the absence of an undo. The optional HugeChunk
estimate in `estimatedReclaimableBytes` may be null and cannot predict the PDisk
delta. A `planId` identifies the target but never grants permission.

Only after explicit approval for that group, repeat the reviewed arguments
with that `planId` and `confirm: true` once. Reconnecting the network or changing
the VDisk or mapping requires a new plan and approval. A single MCP process
rejects overlapping operations on the same host and static container.
Coordinate other maintenance separately.

## Observe and verify

- Treat `submitted` as acknowledgement only. The monitoring GET with `action=compact` **changes storage**. Never use that URL for a probe, retry, or preview. A timeout or unexpected response means `unknown`. Do not resubmit automatically.
- Observe only with `confirm: false` on the same group during the agreed window. `busy` covers queued and in-progress requests. Wait for idle, verify identity, and compare `groupAllocatedBytes` and `pdiskAvailableBytes` with the baseline after counters settle. An idle sample alone cannot prove a particular request completed.
- A short run can finish between polls. If you miss the busy state, compare the selected VDisk's cumulative `LsmCompactionBytesRead` and `LsmCompactionBytesWritten` from the node's `/counters/counters=vdisks/json` before and after the request. Match the pool, group, PDisk and VDisk instance. Treat a restart or concurrent maintenance as inconclusive. The `SpaceInHugeChunksCouldBeFreedViaCompaction` estimate can lag even after space is released. Never use an unchanged estimate as a reason to run again.
- Repeat the application read and healthcheck. Report measured changes or an inconclusive outcome. There is no undo for a submitted compaction. Stop on uncertainty or degraded health. Review the next group separately.

## Implementation references

YDB 26.1.1.22 implements the [VDisk monitoring action](https://github.com/ydb-platform/ydb/blob/1b5929795302af7040599fec22c55c59dcaaf792/ydb/core/blobstorage/vdisk/skeleton/skeleton_mon_dbmainpage.cpp#L40-L77) and [queue indicators](https://github.com/ydb-platform/ydb/blob/1b5929795302af7040599fec22c55c59dcaaf792/ydb/core/blobstorage/vdisk/skeleton/skeleton_compactionstate.cpp#L114-L151). The [DSTool implementation](https://github.com/ydb-platform/ydb/blob/1b5929795302af7040599fec22c55c59dcaaf792/ydb/apps/dstool/lib/dstool_cmd_vdisk_compact.py) also supports broader requests that include Blocks and Barriers. This tool targets LogoBlobs only.
