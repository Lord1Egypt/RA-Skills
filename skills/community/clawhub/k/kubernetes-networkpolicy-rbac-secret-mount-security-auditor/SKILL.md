---
name: kubernetes-networkpolicy-rbac-secret-mount-security-auditor
description: Zero-dependency offline Kubernetes NetworkPolicy, RBAC least-privilege, and pod secret-mount security auditor. Scans cluster RBAC bindings, namespace network policies, ServiceAccount token automounts, and pod security contexts against 6 CIS/NSA rules (K8SSEC-001 to K8SSEC-006) with ready-to-apply Default-Deny YAML and Markdown/JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Kubernetes NetworkPolicy, RBAC & Secret Security Auditor

## Purpose
An enterprise-grade, 100% offline, zero-dependency Python 3.10+ Kubernetes cluster security auditor focused on lateral-movement defense, RBAC least-privilege, and secret-exposure prevention. Evaluates `ClusterRoleBinding`/`RoleBinding` manifests, namespace `NetworkPolicy` isolation, `ServiceAccount` token automount settings, and pod secret-mount configurations against 6 deterministic CIS/NSA rules (`K8SSEC-001` to `K8SSEC-006`) without touching live clusters or kubeconfig credentials.

## Capabilities
1. **RBAC Blast-Radius & Privilege Audit:** Detects `cluster-admin` bindings on application ServiceAccounts, wildcard `*` RBAC verbs/resources, and `secrets`/`pods/exec` over-grants.
2. **Zero-Trust Namespace Isolation Audit:** Verifies default-deny ingress and egress `NetworkPolicy` coverage across every production namespace.
3. **6 Deterministic CIS/NSA Kubernetes Rules (`K8SSEC-001` to `K8SSEC-006`):**
   - `K8SSEC-001` (**CRITICAL**, `-25` pts): Application ServiceAccount bound to `cluster-admin` or wildcard `*` RBAC rules.
   - `K8SSEC-002` (**HIGH**, `-15` pts): Production namespace missing Default-Deny `NetworkPolicy` (unrestricted lateral movement).
   - `K8SSEC-003` (**HIGH**, `-15` pts): Over-privileged RBAC granting cluster-wide `secrets` read or `pods/exec` access.
   - `K8SSEC-004` (**MEDIUM**, `-10` pts): `automountServiceAccountToken` left `true` on workloads that do not call the Kubernetes API.
   - `K8SSEC-005` (**MEDIUM**, `-10` pts): Secrets injected via plain environment variables instead of mounted volumes or external secret CSI drivers.
   - `K8SSEC-006` (**LOW**, `-5` pts): Workload using the `default` namespace ServiceAccount instead of a dedicated least-privilege ServiceAccount.
4. **Hardened Default-Deny YAML & Dual Exports:** Generates `k8s_security_audit.md` and `k8s_security_audit.json`.

## Usage

### Run Built-In Verification Suite (5 Isolated Tests)
```bash
python3 app.py --self-test
```

### Generate Sample Kubernetes Security Spec JSON
```bash
python3 app.py --init-sample k8s_sec_spec.json
```

### Audit RBAC, NetworkPolicies & Secrets
```bash
python3 app.py --input k8s_sec_spec.json --output-md k8s_security_audit.md --output-json k8s_security_audit.json
```

## Security & Privacy Scope
- **100% Offline & Zero External Network Calls:** Uses only Python 3.10+ standard library modules (`argparse`, `dataclasses`, `json`, `pathlib`, `sys`, `tempfile`).
- **Local Scoped File Access Only:** Reads only the user-specified `--input` JSON file and writes only to user-specified output paths.
- **No Credential or Secret Access:** Never accesses kubeconfig files, cluster tokens, environment variables, or live Kubernetes APIs.
