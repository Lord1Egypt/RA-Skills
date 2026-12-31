---
name: kubernetes-hpa-pod-disruption-multi-az-zero-downtime-auditor
description: Zero-dependency offline Kubernetes High-Availability (HA), HPA autoscaling, PodDisruptionBudget (PDB), and multi-AZ zero-downtime deployment auditor. Audits workloads against 6 SRE availability rules (K8S-001 to K8S-006) catching single-replica SPOFs, missing PDBs, missing topologySpreadConstraints, broken HPAs, and missing preStop graceful drain hooks with Markdown, JSON, and YAML remediation snippets.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Kubernetes HPA, PDB & Multi-AZ Zero-Downtime Auditor

## Purpose
An enterprise-grade, 100% offline, zero-dependency Python 3.10+ Kubernetes High-Availability (HA) and zero-downtime SRE auditor. Evaluates Deployment, HorizontalPodAutoscaler (HPA), PodDisruptionBudget (PDB), and multi-AZ spreading configurations against 6 deterministic availability rules (`K8S-001` to `K8S-006`) and outputs ready-to-apply YAML remediation snippets without touching kubeconfig credentials or live clusters.

## Capabilities
1. **Cluster HA & Resilience Scoring (0-100):** Evaluates every workload for single-point-of-failure (SPOF) replica counts, voluntary eviction protection, and multi-AZ fault tolerance.
2. **6 Deterministic Kubernetes SRE Rules (`K8S-001` to `K8S-006`):**
   - `K8S-001` (**CRITICAL**, `-25` pts): Single-replica SPOF (`replicas < 2` or `hpa_min_replicas < 2`) or unsafe `maxUnavailable` rolling update.
   - `K8S-002` (**HIGH**, `-15` pts): Missing `PodDisruptionBudget` (`PDB`) leaving workloads exposed during node upgrades/drains.
   - `K8S-003` (**HIGH**, `-15` pts): Missing `topologySpreadConstraints` or `podAntiAffinity` for multi-AZ resilience.
   - `K8S-004` (**MEDIUM**, `-10` pts): Broken HPA configuration (HPA enabled without CPU requests or `maxReplicas <= minReplicas`).
   - `K8S-005` (**MEDIUM**, `-10` pts): Missing `readinessProbe` or `preStop` graceful-drain lifecycle hook (causes 502s during rollouts).
   - `K8S-006` (**LOW**, `-5` pts): Short `terminationGracePeriodSeconds` (`< 30s`) cutting off in-flight connections.
3. **Production YAML Remediation Snippets & Dual Exports:** Exports `k8s_ha_audit.md` and `k8s_ha_audit.json`.

## Usage

### Run Built-In Verification Suite (5 Isolated Tests)
```bash
python3 app.py --self-test
```

### Generate Sample Kubernetes Cluster Spec JSON
```bash
python3 app.py --init-sample k8s_cluster.json
```

### Audit Workloads & Export Markdown + JSON Reports
```bash
python3 app.py --input k8s_cluster.json --output-md k8s_ha_audit.md --output-json k8s_ha_audit.json
```

## Security & Privacy Scope
- **100% Offline & Zero External Network Calls:** Uses only Python 3.10+ standard library modules (`argparse`, `dataclasses`, `json`, `pathlib`, `sys`, `tempfile`).
- **Local Scoped File Access Only:** Reads only the user-specified `--input` JSON file and writes only to user-specified output paths.
- **No Credential or Secret Access:** Never accesses kubeconfig files, cluster tokens, environment variables, or live Kubernetes APIs.
