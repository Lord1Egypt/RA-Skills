# Kubernetes NetworkPolicy, RBAC & Secret Security Auditor

A **zero-dependency, 100% offline** Python 3.10+ CIS/NSA Kubernetes security auditor for RBAC least-privilege, namespace isolation, and pod secret-mount hygiene.

## Key Features
- **6 CIS/NSA Security Rules (`K8SSEC-001` to `K8SSEC-006`):** Catches `cluster-admin`/wildcard RBAC bindings, unisolated namespaces missing Default-Deny NetworkPolicies, cluster-wide `secrets`/`pods/exec` over-grants, unnecessary SA token automounts, plain env-var secrets, and shared `default` ServiceAccounts.
- **Hardened YAML & Reports:** Outputs ready-to-apply Default-Deny NetworkPolicy YAML alongside Markdown (`k8s_security_audit.md`) and JSON (`k8s_security_audit.json`) reports.

## Quick Start
```bash
# 1. Verify all 5 built-in isolated self-tests pass
python3 app.py --self-test

# 2. Create a starter Kubernetes security spec JSON
python3 app.py --init-sample k8s_sec_spec.json

# 3. Audit cluster security and export reports
python3 app.py --input k8s_sec_spec.json --output-md k8s_security_audit.md --output-json k8s_security_audit.json
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
