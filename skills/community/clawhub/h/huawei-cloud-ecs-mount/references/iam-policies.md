# IAM policies (least privilege)

Every action below is copied from the official Huawei Cloud identity-policy
reference pages (ECS `iam_11_0007`, EVS `iam_11_0013`, VPC `iam_11_0017`,
EIP `iam_11_0018`). Action names are not re-capitalised or normalised.

Two separate policies are provided so a read-only operator and a change operator
can be granted independently. Both use identity-policy syntax (`"Version": "5.0"`).

## P1 — read-only inventory and topology

Covers `disk list`, `disk show`, `disk snapshots`, `disk show-snapshot`,
`nic list`, `nic show`, `eip list`, `sg list`, `sg rules` and `topology`.

```json
{
  "Version": "5.0",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ecs:cloudServers:showServer",
        "ecs:cloudServers:listServerInterfaces",
        "ecs:cloudServers:listServerVolumeAttachments",
        "ecs:cloudServers:listServerBlockDevices",
        "evs:volumes:list",
        "evs:volumes:get",
        "evs:snapshots:list",
        "evs:snapshots:get",
        "vpc:ports:list",
        "vpc:ports:get",
        "vpc:securityGroups:list",
        "vpc:securityGroups:get",
        "vpc:securityGroupRules:list",
        "vpc:subnets:list",
        "vpc:vpcs:list",
        "eip:publicIps:list",
        "eip:publicIps:get"
      ]
    }
  ]
}
```

## P2 — attach / detach / switch operations

Add P1 plus the following. `evs:volumes:use` is the dependency reported by the
ECS API reference for `attachvolume` and `attachvolumes`.

```json
{
  "Version": "5.0",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ecs:cloudServers:attach",
        "ecs:cloudServers:detachVolume",
        "ecs:cloudServers:attachSharedVolume",
        "ecs:cloudServers:addNics",
        "ecs:cloudServerNics:delete",
        "ecs:cloudServers:changeNetworkInterface",
        "evs:volumes:use",
        "evs:volumes:resize",
        "evs:snapshots:create",
        "vpc:ports:update",
        "eip:publicIps:associateInstance",
        "eip:publicIps:disassociateInstance"
      ]
    }
  ]
}
```

## Operation → action map

| Script action | Required actions |
| ------------- | ---------------- |
| `disk list` | `ecs:cloudServers:listServerVolumeAttachments`, `ecs:cloudServers:listServerBlockDevices`, `evs:volumes:list` |
| `disk show` | `evs:volumes:get` |
| `disk snapshots` / `disk show-snapshot` | `evs:snapshots:list` / `evs:snapshots:get` |
| `disk attach` | `ecs:cloudServers:attach`, `evs:volumes:use`, `ecs:cloudServers:showServer`, `evs:volumes:get` |
| `disk detach` | `ecs:cloudServers:detachVolume`, `ecs:cloudServers:listServerVolumeAttachments`, `ecs:cloudServers:listServerBlockDevices` |
| `disk batch-attach` / `batch-detach` | `ecs:cloudServers:attachSharedVolume` / `ecs:cloudServers:detachVolume`, `evs:volumes:use` |
| `disk resize` | `evs:volumes:resize`, `evs:volumes:get`, `ecs:cloudServers:showServer` |
| `disk snapshot` | `evs:snapshots:create`, `evs:volumes:get` |
| `nic list` | `ecs:cloudServers:listServerInterfaces`, `ecs:cloudServers:showServer`, `ecs:cloudServers:showServer` (NIC quota) |
| `nic show` | `vpc:ports:get` |
| `nic add` | `ecs:cloudServers:addNics`, `ecs:cloudServers:showServer` (quota) |
| `nic delete` | `ecs:cloudServerNics:delete`, `ecs:cloudServers:listServerInterfaces`, `ecs:cloudServers:showServer` |
| `nic change` | `ecs:cloudServers:changeNetworkInterface` |
| `eip list` | `eip:publicIps:list`, `ecs:cloudServers:listServerInterfaces`, `ecs:cloudServers:showServer` |
| `eip associate` / `disassociate` | `eip:publicIps:associateInstance` / `eip:publicIps:disassociateInstance`, `eip:publicIps:get`, `ecs:cloudServers:listServerInterfaces` |
| `sg list` | `vpc:ports:get`, `vpc:securityGroups:get`, `ecs:cloudServers:listServerInterfaces` |
| `sg rules` | `vpc:securityGroupRules:list` |
| `sg switch` | `vpc:ports:update`, `vpc:ports:get`, `vpc:securityGroups:get` |
| `topology` | P1 in full (ECS + EVS + VPC + EIP reads) |

## Minting the policy

Use the console path IAM → 身份策略 → 创建自定义身份策略 and paste the JSON, or
`hcloud IAM CreatePolicyV5` with the same document. Grant it to the user or agency
that owns the credential profile used by KooCLI.

Notes:

- Enterprise-project scoped resources additionally honour
  `g:EnterpriseProjectId`; the policy above is project-agnostic (`"Resource": "*"`
  by omission), which is acceptable for a single-tenant operations account. For
  multi-tenant use, add `Resource` URNs for the specific instance/volume/port.
- A denied action surfaces as HTTP 403; the script prints the hint pointing here.
- Never write AK/SK into this file or anywhere in the package — the profile is
  configured out of band.