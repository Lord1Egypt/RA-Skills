# Kubernetes HPA, PDB & Multi-AZ Zero-Downtime Auditor

A **zero-dependency, 100% offline** Python 3.10+ Kubernetes High-Availability (HA) and zero-downtime deployment auditor for SRE and DevOps teams.

## Key Features
- **6 Kubernetes Availability Rules (`K8S-001` to `K8S-006`):** Catches single-replica SPOFs, missing `PodDisruptionBudget`, missing multi-AZ `topologySpreadConstraints`, broken HPAs without CPU requests, missing `readinessProbe` / `preStop` hooks, and short termination grace periods.
- **Ready-to-Apply YAML Snippets:** Emits production `PodDisruptionBudget` and zone-spreading YAML alongside Markdown (`k8s_ha_audit.md`) and JSON (`k8s_ha_audit.json`) reports.

## Quick Start
```bash
# 1. Verify all 5 built-in isolated self-tests pass
python3 app.py --self-test

# 2. Create a starter Kubernetes cluster JSON
python3 app.py --init-sample k8s_cluster.json

# 3. Audit cluster HA and export reports
python3 app.py --input k8s_cluster.json --output-md k8s_ha_audit.md --output-json k8s_ha_audit.json
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
