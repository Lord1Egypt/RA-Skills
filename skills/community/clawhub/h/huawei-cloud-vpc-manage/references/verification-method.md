# Verification Method

All ten commands are KooCLI VPC operations verified present via `hcloud VPC <Operation> --cli-region=cn-north-4 --help` (exit 0).

## Read-only verification (safe, no resources created)

```bash
hcloud VPC ListVpcs --cli-region=cn-north-4 --limit=1
hcloud VPC ListSubnets --cli-region=cn-north-4 --limit=1
```

## CRUD verification (creates REAL resources — confirm with the user before each mutating step)

1. Create VPC:
   ```bash
   hcloud VPC CreateVpc --cli-region=cn-north-4 --vpc.name=verify-vpc --vpc.cidr=192.168.0.0/16
   ```
2. Show VPC (confirm it exists, capture `vpc_id`):
   ```bash
   hcloud VPC ShowVpc --cli-region=cn-north-4 --vpc_id=<vpc_id>
   ```
3. Create subnet inside the VPC:
   ```bash
   hcloud VPC CreateSubnet --cli-region=cn-north-4 --subnet.vpc_id=<vpc_id> --subnet.cidr=192.168.1.0/24 --subnet.gateway_ip=192.168.1.1 --subnet.name=verify-subnet
   ```
4. List subnets of the VPC:
   ```bash
   hcloud VPC ListSubnets --cli-region=cn-north-4 --vpc_id=<vpc_id>
   ```
5. Update subnet (rename):
   ```bash
   hcloud VPC UpdateSubnet --cli-region=cn-north-4 --vpc_id=<vpc_id> --subnet_id=<subnet_id> --subnet.name=verify-subnet2
   ```
6. Update VPC (rename):
   ```bash
   hcloud VPC UpdateVpc --cli-region=cn-north-4 --vpc_id=<vpc_id> --vpc.name=verify-vpc2
   ```
7. Delete subnet:
   ```bash
   hcloud VPC DeleteSubnet --cli-region=cn-north-4 --vpc_id=<vpc_id> --subnet_id=<subnet_id>
   ```
8. Delete VPC (after its subnets are gone):
   ```bash
   hcloud VPC DeleteVpc --cli-region=cn-north-4 --vpc_id=<vpc_id>
   ```

Always delete subnets before the parent VPC. After a lifecycle test, re-run `ListVpcs`/`ListSubnets`
to confirm the test resources are gone.
