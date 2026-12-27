---
name: kubeshield-manifest-hardener
description: Local Kubernetes YAML manifest security & reliability auditor — catches privileged pods, :latest tags, missing CPU/memory limits, missing runAsNonRoot, and missing health probes offline.
---

# KubeShield — Kubernetes Manifest & Pod Security Hardener

Harden Kubernetes Deployments, StatefulSets, and Pods locally before running `kubectl apply`. **KubeShield** checks manifests offline for privilege escalations, OOM risks, and zero-downtime probe gaps.

## When to Use This Skill

Activate this skill whenever the user wants to:
- Audit Kubernetes YAML manifests (`0–100 Cluster Readiness Score`).
- Add `resources.limits`, `runAsNonRoot: true`, pinned image tags, and `livenessProbe`/`readinessProbe`.

---

## Step 1: Run the Deterministic K8s Manifest Auditor

```bash
python scripts/k8s_audit.py --path .
```

---

## Step 2: Patch Manifests & Re-Verify

1. Remove `privileged: true`, `hostNetwork: true`, and `:latest` tags.
2. Add `securityContext` (`runAsNonRoot: true`, `allowPrivilegeEscalation: false`), `resources.requests/limits`, and health probes.
3. Re-run `python scripts/k8s_audit.py --path .` to confirm `CLUSTER_READY`.
