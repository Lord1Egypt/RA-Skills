# API Reference — verified operations, REST paths and response fields

Every REST path below was read from the official SDK `_http_info` metadata
(`huaweicloudsdkecs` v2, `huaweicloudsdkevs` v2, `huaweicloudsdkvpc` v3,
`huaweicloudsdkeip` v3, SDK 3.1.224) and cross-checked against the KooCLI 7.3.12
operation list. IAM actions come from the official identity-policy reference
pages (links at the end). Nothing here is inferred from naming patterns.

Path placeholders: `{project_id}` is resolved by KooCLI from the credential
profile; `{server_id}`, `{volume_id}`, `{port_id}`, `{publicip_id}` are passed as
`--` parameters.

## ECS (server side)

| KooCLI operation | Method | REST path | IAM action | Purpose |
| ---------------- | ------ | --------- | ---------- | ------- |
| `ListServerVolumeAttachments` | GET | `/v1/{project_id}/cloudservers/{server_id}/os-volume_attachments` | `ecs:cloudServers:listServerVolumeAttachments` | Volume attachment records (`volumeId`, `device`) |
| `ListServerBlockDevices` | GET | `/v1/{project_id}/cloudservers/{server_id}/block_device` | `ecs:cloudServers:listServerBlockDevices` | Block-device view (`bootIndex`, `size`, `bus`) |
| `ListServerInterfaces` | GET | `/v1/{project_id}/cloudservers/{server_id}/os-interface` | `ecs:cloudServers:listServerInterfaces` | NIC list (`port_id`, `mac_addr`, `fixed_ips`, `port_state`) |
| `ShowServer` | GET | `/v1/{project_id}/cloudservers/{server_id}` | `ecs:cloudServers:showServer` | Instance state + `network_interfaces[].primary` |
| `ShowServerAttachableNicNum` | GET | `/v1/{project_id}/cloudservers/{server_id}/os-interface_extension` | `ecs:cloudServers:showServer` | NIC quota (`attachableQuantity.free_nic`) |
| `AttachServerVolume` | POST | `/v1/{project_id}/cloudservers/{server_id}/attachvolume` | `ecs:cloudServers:attach` (+ `evs:volumes:use`) | Attach a data disk |
| `DetachServerVolume` | DELETE | `/v1/{project_id}/cloudservers/{server_id}/detachvolume/{volume_id}` | `ecs:cloudServers:detachVolume` | Detach a data disk (`delete_flag` deletes it) |
| `BatchAttachSharableVolumes` | POST | `/v1/{project_id}/batchaction/attachvolumes/{volume_id}` | `ecs:cloudServers:attachSharedVolume` (+ `evs:volumes:use`) | Attach one shared volume to many servers |
| `BatchDetachVolumes` | POST | `/v1/{project_id}/batchaction/detachvolumes/{volume_id}` | `ecs:cloudServers:detachVolume` | Detach one shared volume from many servers |
| `BatchAddServerNics` | POST | `/v1/{project_id}/cloudservers/{server_id}/nics` | `ecs:cloudServers:addNics` | Add NICs |
| `BatchDeleteServerNics` | POST | `/v1/{project_id}/cloudservers/{server_id}/nics/delete` | `ecs:cloudServerNics:delete` | Delete NICs (primary NIC is rejected) |
| `ChangeServerNetworkInterface` | POST | `/v1/{project_id}/cloudservers/{server_id}/os-interface/{port_id}/change-network-interface` | `ecs:cloudServers:changeNetworkInterface` | Change a NIC IP |

Request field notes:

- `AttachServerVolume`: `volumeAttachment.volumeId` (required),
  `volumeAttachment.device` (optional), `volumeAttachment.count` (dry-run only).
- `BatchAttachSharableVolumes`: `serverinfo.N.server_id` (required),
  `serverinfo.N.device` (optional); `volume_id` is a path parameter.
- `BatchDetachVolumes`: `serverinfo.N` is an array of server IDs.
- `BatchAddServerNics`: `nics.N.subnet_id`, `nics.N.ip_address`,
  `nics.N.security_groups.N.id`.
- `BatchDeleteServerNics`: `nics.N.id` (port ID). The API returns HTTP 400 when the
  ID is the primary NIC; this skill blocks that case before the call.

Response shapes used by the script:

- `volumeAttachments[]`: `id`, `serverId`, `volumeId`, `device`.
- block devices `volumeAttachments[]`: `volumeId`, `device`, `size`, `bootIndex`,
  `bus`; plus `attachableQuantity`.
- `interfaceAttachments[]`: `port_id`, `mac_addr`, `net_id`, `fixed_ips[]`
  (`ip_address`, `subnet_id`), `port_state`.
- `server`: `status`, `addresses`, `network_interfaces[]` (`port_id`, `primary`),
  `OS-EXT-AZ:availability_zone`.

## EVS (volumes and snapshots)

| KooCLI operation | Method | REST path | IAM action | Purpose |
| ---------------- | ------ | --------- | ---------- | ------- |
| `ListVolumes` | GET | `/v2/{project_id}/cloudvolumes/detail` | `evs:volumes:list` | Volumes of a server (`--server_id`) or by status |
| `ShowVolume` | GET | `/v2/{project_id}/cloudvolumes/{volume_id}` | `evs:volumes:get` | Volume detail incl. `attachments[]`, `multiattach` |
| `ListSnapshots` | GET | `/v2/{project_id}/cloudsnapshots/detail` | `evs:snapshots:list` | Snapshots (filter by `--volume_id`, `--status`) |
| `ShowSnapshot` | GET | `/v2/{project_id}/cloudsnapshots/{snapshot_id}` | `evs:snapshots:get` | One snapshot |
| `CreateSnapshot` | POST | `/v2/{project_id}/cloudsnapshots` | `evs:snapshots:create` | Create a snapshot (`snapshot.volume_id`, `snapshot.name`, `snapshot.force`) |
| `ResizeVolume` | POST | `/v2.1/{project_id}/cloudvolumes/{volume_id}/action` | `evs:volumes:resize` | Online grow (`os-extend.new_size`, `bssParam.isAutoPay`) |

Response shapes: `volumes[]` carries `id`, `name`, `size`, `status`,
`volume_type`, `multiattach`, `bootable`, `attachments[]` (`server_id`, `device`,
`attachment_id`); `snapshots[]` carries `id`, `name`, `status`, `size`,
`volume_id`, `created_at`.

`ResizeVolume` returns `job_id` / `order_id` — the resize is asynchronous.

## VPC (ports and security groups)

| KooCLI operation | Method | REST path | IAM action | Purpose |
| ---------------- | ------ | --------- | ---------- | ------- |
| `ListPorts` | GET | `/v3/{project_id}/ports` | `vpc:ports:list` | Ports (`--instance_id`, `--device_id`, `--vpc_id`, `--status`) |
| `ShowPort` | GET | `/v3/{project_id}/ports/{port_id}` | `vpc:ports:get` | Port detail: `vpc_id`, `virsubnet_id`, `security_groups`, `private_ips` |
| `ListSecurityGroups` | GET | `/v3/{project_id}/vpc/security-groups` | `vpc:securityGroups:list` | Security group inventory |
| `ShowSecurityGroup` | GET | `/v3/{project_id}/vpc/security-groups/{security_group_id}` | `vpc:securityGroups:get` | One group (`name`, `description`) |
| `ListSecurityGroupRules` | GET | `/v3/{project_id}/vpc/security-group-rules` | `vpc:securityGroupRules:list` | Rules of a group (`--security_group_id.1`) |
| `AddSecurityGroups` | PUT | `/v3/{project_id}/ports/{port_id}/insert-security-groups` | `vpc:ports:update` | Append groups to a port |
| `RemoveSecurityGroups` | PUT | `/v3/{project_id}/ports/{port_id}/remove-security-groups` | `vpc:ports:update` | Remove groups from a port |
| `ListSubnets` | GET | `/v1/{project_id}/subnets` (VPC v2 API) | `vpc:subnets:list` | Subnets of a VPC (`--vpc_id`) |
| `ListVpcs` | GET | `/v3/{project_id}/vpc/vpcs` | `vpc:vpcs:list` | VPC inventory (`name`, `cidr`) |

Notes:

- `AddSecurityGroups` / `RemoveSecurityGroups` request body is
  `{"port": {"security_groups": ["<id>"]}}`; KooCLI renders it as
  `--port.security_groups.1=<id>`.
- A port must keep at least one security group, so a switch adds the new groups
  first and removes the old ones afterwards.
- `ListPorts` on v3 has no `limit` parameter; paging uses `page_info.next_marker`
  (the script follows the marker up to 20 pages).

## EIP (elastic public IPs)

| KooCLI operation | Method | REST path | IAM action | Purpose |
| ---------------- | ------ | --------- | ---------- | ------- |
| `ListPublicips` | GET | `/v3/{project_id}/eip/publicips` | `eip:publicIps:list` | EIP inventory (`public_ip_address`, `status`, `vnic`) |
| `ShowPublicip` | GET | `/v3/{project_id}/eip/publicips/{publicip_id}` | `eip:publicIps:get` | One EIP (`status`, `associate_instance_id`) |
| `AssociatePublicips` | POST | `/v3/{project_id}/eip/publicips/{publicip_id}/associate-instance` | `eip:publicIps:associateInstance` | Bind (`publicip.associate_instance_type=PORT`, `publicip.associate_instance_id=<port-id>`) |
| `DisassociatePublicips` | POST | `/v3/{project_id}/eip/publicips/{publicip_id}/disassociate-instance` | `eip:publicIps:disassociateInstance` | Unbind (empty body) |

**Binding target is a NIC port, not a server ID.** The official parameter
reference for `associate_instance_id` states "ECS 的网卡ID" and the accepted
`associate_instance_type` values are `PORT`, `NATGW`, `ELB`, `ELBV1`, `VPN`.
The script therefore resolves `--server` to the primary NIC (`--port` overrides)
before calling the API.

## Deprecated OpenStack-native operations — never used

KooCLI still exposes them, but the ECS API reference marks them deprecated. Every
one has a v2/v3 replacement, so this skill refuses them twice (argv scan and
command builder):

| Deprecated operation | Replacement used here |
| -------------------- | --------------------- |
| `NovaListServerInterfaces` | `ECS ListServerInterfaces` |
| `NovaShowServerInterface` | `VPC ShowPort` |
| `NovaShowServerVolume` | `ECS ListServerBlockDevices` / `ListServerVolumeAttachments` |
| `NovaAttachVolume` / `NovaDetachVolume` | `ECS AttachServerVolume` / `DetachServerVolume` |
| `NovaAttachInterface` / `NovaDetachInterface` | `ECS BatchAddServerNics` / `BatchDeleteServerNics` |
| `NovaAssociateSecurityGroup` / `NovaDisassociateSecurityGroup` | `VPC AddSecurityGroups` / `RemoveSecurityGroups` |

## Sources

- ECS identity-policy reference: <https://support.huaweicloud.com/usermanual-permissions/iam_11_0007.html>
- EVS identity-policy reference: <https://support.huaweicloud.com/usermanual-permissions/iam_11_0013.html>
- VPC identity-policy reference: <https://support.huaweicloud.com/usermanual-permissions/iam_11_0017.html>
- EIP identity-policy reference: <https://support.huaweicloud.com/usermanual-permissions/iam_11_0018.html>
- API Explorer: <https://console.huaweicloud.com/apiexplorer/#/openapi>
- SDK path evidence: `huaweicloudsdk*/{service}_client.py` → `_<operation>_http_info`
  → `"resource_path"`.