# IAM Policies for VPC / Subnet CRUD

This skill performs VPC and subnet create/read/update/delete via the `hcloud` (KooCLI) VPC service.
The calling identity needs IAM permissions covering the VPC resources **vpcs** and **subnets**.

## Recommended: built-in system policy

The simplest correct grant is the built-in Huawei Cloud system policy **"VPC FullAccess"**.
Assign it to the user / agency that hcloud uses. This guarantees the exact action set is correct.

## Least-privilege (custom policy) — template

To scope down, create a custom identity policy that allows only the actions used by this skill.
Huawei Cloud IAM actions follow the `service:resource:action` form. The template below expresses
the intended scope; **verify each action string against the official 《权限及授权项说明》
(Permissions and Supported Actions) for VPC in the IAM console before production use** — the exact
action names were not programmatically verifiable in this authoring environment, so they are
provided as a template rather than an asserted literal set. When in doubt, use **VPC FullAccess**.

Intended coverage:
- vpcs: create, delete, update, get, list
- subnets: create, delete, update, get, list

Policy skeleton (IAM 5.0 identity policy):

```json
{
  "Version": "5.0",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "vpc:vpcs:create",
        "vpc:vpcs:delete",
        "vpc:vpcs:update",
        "vpc:vpcs:get",
        "vpc:vpcs:list",
        "vpc:subnets:create",
        "vpc:subnets:delete",
        "vpc:subnets:update",
        "vpc:subnets:get",
        "vpc:subnets:list"
      ]
    }
  ]
}
```

> ⚠️ Confirm the `Action` strings above in the IAM console (权限及授权项说明) before relying on this
> policy; otherwise assign the built-in **VPC FullAccess** system policy, which is always correct.

## Read-only variant

For query-only use, grant only `get`/`list` actions, or assign the built-in **VPC ReadOnlyAccess**.
