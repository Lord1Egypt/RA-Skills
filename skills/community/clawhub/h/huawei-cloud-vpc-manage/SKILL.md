---
name: huawei-cloud-vpc-manage
description: |
  Create, read, update, and delete Huawei Cloud VPCs and subnets using the hcloud (KooCLI) command line.
  Covers VPC create/list/show/update/delete and subnet create/list/show/update/delete (10 operations),
  all verified against the KooCLI VPC service. Use when an agent or operator needs to imperatively
  manage Huawei Cloud VPC network building blocks (VPC and subnet) from the shell.
  Triggers include: "创建VPC","删除VPC","查询VPC","修改VPC","创建子网","删除子网","查询子网","修改子网",
  "VPC增删改查","子网增删改查","创建虚拟私有云","create vpc","delete vpc","list vpcs","show vpc",
  "update vpc","create subnet","delete subnet","update subnet","vpc manage","manage vpc","vpc管理",
  "huawei cloud vpc","manage vpc".
tags: [huawei-cloud, vpc, subnet, network, manage]
---

# Huawei Cloud VPC Manage

## Overview

This skill manages the two core Huawei Cloud network building blocks — **VPC** (Virtual Private Cloud) and **subnet** — through the `hcloud` (KooCLI) command line. It supports the full CRUD set for both objects:

| Object | Create | List | Show | Update | Delete |
|--------|--------|------|------|--------|--------|
| VPC    | `CreateVpc` | `ListVpcs` | `ShowVpc` | `UpdateVpc` | `DeleteVpc` |
| Subnet | `CreateSubnet` | `ListSubnets` | `ShowSubnet` | `UpdateSubnet` | `DeleteSubnet` |

All ten operations were verified present in the KooCLI VPC service (`hcloud VPC <Operation> --help`, exit 0). No SDK/API fallback is required.

Scope is intentionally limited to VPC and subnet. Security groups, route tables, EIP, bandwidth, NAT gateways, peering, and ACLs are **out of scope**.

Applicable scenarios: scripted/imperative network provisioning, ad-hoc VPC/subnet lifecycle operations, and agent-driven network management from a shell.

## Prerequisites

- **KooCLI (hcloud)** installed and on PATH (verified with KooCLI 7.2.2).
- **Huawei Cloud credentials** via environment variables (`HUAWEICLOUD_SDK_AK` / `HUAWEICLOUD_SDK_SK`) or an active CLI profile (set up once with hcloud configure). `project_id` is auto-resolved from region + credentials and normally does not need to be passed.
- **IAM permissions** to manage VPC and subnet (see `references/iam-policies.md`).
- A target **region** (e.g. `cn-north-4`).

## Workflow

1. Confirm the target region; for show/update/delete also confirm the object IDs.
2. VPC: `ListVpcs`/`ShowVpc` to inspect, `CreateVpc` to create, `UpdateVpc` to rename/describe, `DeleteVpc` to remove.
3. Subnet: `ListSubnets`/`ShowSubnet` to inspect, `CreateSubnet` inside an existing VPC, `UpdateSubnet`, `DeleteSubnet`.
4. Order matters: create the VPC first, then its subnets. On teardown, delete subnets **before** the parent VPC.

## Core Commands

> Every command passes `--cli-region=<region>`. Replace `<...>` placeholders before running. Create/update/delete are mutating — confirm before running.

### VPC

List VPCs (read-only):
```bash
hcloud VPC ListVpcs --cli-region=cn-north-4 --limit=10
```
Show one VPC (read-only):
```bash
hcloud VPC ShowVpc --cli-region=cn-north-4 --vpc_id=<vpc_id>
```
Create a VPC:
```bash
hcloud VPC CreateVpc --cli-region=cn-north-4 --vpc.name=<vpc_name> --vpc.cidr=192.168.0.0/16
```
Update a VPC (name/description):
```bash
hcloud VPC UpdateVpc --cli-region=cn-north-4 --vpc_id=<vpc_id> --vpc.name=<new_name>
```
Delete a VPC (only after its subnets are gone):
```bash
hcloud VPC DeleteVpc --cli-region=cn-north-4 --vpc_id=<vpc_id>
```

### Subnet

List subnets (optionally filtered by VPC, read-only):
```bash
hcloud VPC ListSubnets --cli-region=cn-north-4 --vpc_id=<vpc_id>
```
Show one subnet (read-only):
```bash
hcloud VPC ShowSubnet --cli-region=cn-north-4 --subnet_id=<subnet_id>
```
Create a subnet inside a VPC:
```bash
hcloud VPC CreateSubnet --cli-region=cn-north-4 --subnet.vpc_id=<vpc_id> --subnet.cidr=192.168.1.0/24 --subnet.gateway_ip=192.168.1.1 --subnet.name=<subnet_name>
```
Update a subnet (name/description):
```bash
hcloud VPC UpdateSubnet --cli-region=cn-north-4 --vpc_id=<vpc_id> --subnet_id=<subnet_id> --subnet.name=<new_name>
```
Delete a subnet:
```bash
hcloud VPC DeleteSubnet --cli-region=cn-north-4 --vpc_id=<vpc_id> --subnet_id=<subnet_id>
```

## Parameter Confirmation

| Parameter | Required for | Description | Example |
|-----------|--------------|-------------|---------|
| `--cli-region` | all | Region to call the API in | cn-north-4 |
| `--vpc.name` | CreateVpc / UpdateVpc | VPC name (<=64 chars) | prod-vpc |
| `--vpc.cidr` | CreateVpc | VPC IPv4 CIDR (10.0.0.0/8-10.255.255.240/28, 172.16.0.0/12-172.31.255.240/28, 192.168.0.0/16-192.168.255.240/28) | 192.168.0.0/16 |
| `--vpc.description` | UpdateVpc | VPC description | test vpc |
| `--vpc_id` | Show/Update/Delete VPC; Subnet create/list/update/delete | VPC ID | 3f7dd03a-... |
| `--subnet.name` | CreateSubnet / UpdateSubnet | Subnet name (1-64 chars) | app-subnet |
| `--subnet.cidr` | CreateSubnet | Subnet CIDR within the VPC CIDR, mask <=28 | 192.168.1.0/24 |
| `--subnet.gateway_ip` | CreateSubnet | Gateway IP inside the subnet CIDR | 192.168.1.1 |
| `--subnet_id` | Show/Update/Delete Subnet | Subnet ID | abc123... |
| `--subnet.description` | UpdateSubnet | Subnet description | app tier |

> Notes: many VPC/subnet attributes are **immutable** after creation (e.g. VPC CIDR, subnet CIDR and gateway). `UpdateVpc` / `UpdateSubnet` mainly change name/description. `UpdateSubnet` requires `--subnet.name` even when only changing the description.

## KooCLI Command Format Standard

```
hcloud <Service> <Operation> --cli-region=<region> [--key=value ...]
```
- **Service**: `VPC` (uppercase).
- **Operation**: PascalCase, e.g. `CreateVpc`, `ListSubnets`.
- **Region**: always pass `--cli-region=<region>`.
- **Simple parameter**: `--key=value`, e.g. `--vpc_id=<id>`.
- **Nested body parameter**: `--vpc.name=<name>`, `--subnet.cidr=<cidr>`, `--subnet.gateway_ip=<ip>`.
- **Indexed parameter**: `--id.1=<id>` (used by list filters).

## Reference Documents

- `references/iam-policies.md` — IAM permissions for VPC/subnet CRUD.
- `references/cli-installation-guide.md` — KooCLI install and authentication.
- `references/verification-method.md` — How to verify each command.
- `references/dataflow-diagram.md` — Mermaid data-flow / lifecycle diagram.
- `references/acceptance-criteria.md` — Acceptance criteria.
