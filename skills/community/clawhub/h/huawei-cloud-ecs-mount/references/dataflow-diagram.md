# Data flow

## 1. One operation end to end (write path)

```mermaid
flowchart TD
    A[agent: ecs_mount.py disk attach --server S --volume V] --> B{argv nova guard}
    B -- nova token --> X[GuardError, exit 1, nothing executed]
    B -- clean --> C[pre-check: ShowServer state]
    C --> D[pre-check: ShowVolume status / attachments]
    D --> E[pre-check: ListServerVolumeAttachments duplicate]
    E -- blocker --> Y[print blockers, exit 4, nothing executed]
    E -- clean --> F{--confirm?}
    F -- no --> Z[print command + warnings + rollback, exit 3]
    F -- yes --> G["skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud ECS AttachServerVolume"]
    G --> H[OpenAPI ECS v2 POST /v1/{project_id}/cloudservers/{server_id}/attachvolume]
    H --> I[parse JSON, strip multi-version preamble]
    I --> J[print job_id + rollback instruction, exit 0]
```

Read paths skip the pre-check/confirm block: they call the list/show operation
directly and render a table or raw JSON.

## 2. Domain routing

```mermaid
flowchart LR
    CLI[ecs_mount.py] --> DISK[disk: EVS + ECS block devices]
    CLI --> NIC[nic: ECS interfaces + VPC ports]
    CLI --> EIP[eip: EIP v3]
    CLI --> SG[sg: VPC ports + security groups]
    CLI --> TOPO[topology: aggregate]

    DISK --> ECS[ECS v1/v2]
    DISK --> EVS[EVS v2]
    NIC --> ECS
    NIC --> VPC[VPC v3]
    EIP --> EIPAPI[EIP v3]
    SG --> VPC
    TOPO --> ECS
    TOPO --> EVS
    TOPO --> VPC
    TOPO --> EIPAPI
```

## 3. Topology aggregation

```mermaid
sequenceDiagram
    participant S as ecs_mount.py
    participant E as ECS API
    participant V as VPC API
    participant P as EIP API
    participant D as EVS API

    S->>E: ShowServer (state, primary NICs)
    S->>E: ListServerInterfaces (port_id, mac, fixed_ips)
    loop each port
        S->>V: ShowPort (vpc_id, virsubnet_id, security_groups)
        S->>V: ListSubnets vpc_id (once per VPC)
        S->>V: ShowSecurityGroup per group id
    end
    S->>V: ListVpcs (names / cidr)
    S->>P: ListPublicips (filter by resolved ports)
    S->>D: ListVolumes server_id
    S->>E: ListServerBlockDevices + ListServerVolumeAttachments
    S-->>S: assemble VPC -> subnet -> NIC -> SG -> EIP -> disk tree
```

The aggregation is strictly read-only: the test suite asserts that no write
operation appears in the `topology` call set.

## 4. Security-group switch (delta + ordering)

```mermaid
flowchart TD
    A[target groups T, ports P of server] --> B[for each port: current C]
    B --> C[add = T - C ; remove = C - T]
    C --> D{--confirm and --confirm-sg-change?}
    D -- no --> E[print per-port delta + rollback, exit 3]
    D -- yes --> F["VPC AddSecurityGroups port_id, port.security_groups.N"]
    F --> G["VPC RemoveSecurityGroups port_id, port.security_groups.N (old groups)"]
    G --> H[print plan + responses + rollback, exit 0]
```

Add-before-remove is deliberate: a port must never be left with zero security
groups. The rollback line lists the original group set per server.