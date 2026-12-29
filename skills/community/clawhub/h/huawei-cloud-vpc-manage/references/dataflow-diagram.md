# Data Flow / Lifecycle Diagram

```mermaid
flowchart TD
    A["hcloud VPC &lt;Operation&gt; --cli-region=&lt;region&gt;"] --> B{Operation}
    B -->|CreateVpc| C["Create VPC"]
    C --> D["CreateSubnet (inside VPC)"]
    B -->|ListVpcs / ShowVpc| E["Read VPC (read-only)"]
    B -->|ListSubnets / ShowSubnet| F["Read subnet (read-only)"]
    B -->|UpdateVpc| G["Update VPC (name / description)"]
    B -->|UpdateSubnet| H["Update subnet (name / description)"]
    B -->|DeleteSubnet| I["Delete subnet"]
    B -->|DeleteVpc| J["Delete VPC"]

    D --> I
    I --> J

    style C fill:#ccffcc,stroke:#333
    style D fill:#ccffcc,stroke:#333
    style E fill:#cce5ff,stroke:#333
    style F fill:#cce5ff,stroke:#333
    style G fill:#fff3cc,stroke:#333
    style H fill:#fff3cc,stroke:#333
    style I fill:#ffcccc,stroke:#333
    style J fill:#ffcccc,stroke:#333
```

Legend: green = create, blue = read, yellow = update, red = delete.
Lifecycle ordering: create VPC → create subnets → (use) → delete subnets → delete VPC.
