# Acceptance Criteria

- **SKILL.md** has valid YAML frontmatter: `name: huawei-cloud-vpc-manage` (matches directory),
  a `description` with feature summary + trigger words, `tags` with <=5 entries, and no `version` field.
- All **10 operations** (VPC create/list/show/update/delete, subnet create/list/show/update/delete)
  are documented with real, executable `hcloud` commands that all include `--cli-region`.
- **Read-only** commands (`ListVpcs`, `ListSubnets`) execute successfully against the account.
- **Create/Update/Delete** commands require explicit user confirmation before running (mutating).
- A full **VPC + subnet lifecycle** (create VPC -> create subnet -> update -> delete subnet -> delete VPC)
  is verified in a test region, and all created resources are cleaned up afterwards.
- **No hardcoded AK/SK** anywhere in the skill; credentials come from env vars or CLI profile.
- Scope is limited to **VPC and subnet**; security group / route table / EIP / bandwidth / NAT are excluded.
