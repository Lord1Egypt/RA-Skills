---
name: kubernetes-terraform-cloud-finops-cost-waste-auditor
description: Zero-dependency offline Kubernetes, Terraform, and Cloud FinOps cost-waste auditor. Scans IaC repositories read-only (strictly excluding secrets and .tfstate files) against 7 FinOps waste rules (FINOPS-001 to FINOPS-007), estimates monthly and annual USD cloud savings, computes a deterministic 0-100 FinOps Efficiency Score, and generates executive Markdown and JSON remediation reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Kubernetes, Terraform & Cloud FinOps Cost-Waste Auditor

An enterprise-grade, 100% offline, zero-dependency static FinOps auditor for platform engineers, DevOps teams, and SREs. Scans Kubernetes manifests (`*.yaml`, `*.yml`) and Terraform configurations (`*.tf`) locally to uncover cloud bill waste before it reaches production—without requiring AWS, GCP, Azure, or Kubernetes cluster credentials.

## When to Use This Skill

- Before merging Terraform or Kubernetes PRs that provision compute, storage, networking, or autoscaling resources.
- During quarterly Cloud FinOps reviews to identify easy 20%–45% monthly infrastructure savings.
- As a deterministic CI/CD cost-efficiency gate with zero external API calls or paid SaaS dependencies.

## FinOps Cost-Waste Rule Matrix (FINOPS-001 to FINOPS-007)

| Rule ID | Target | Severity | Est. Savings / Finding | What It Detects |
| :--- | :--- | :--- | :---: | :--- |
| `FINOPS-001` | Kubernetes YAML | High | `$85/mo` | `Deployment`, `StatefulSet`, or `DaemonSet` missing `resources.requests` or `resources.limits` (causes over-provisioning and cluster autoscaler bloat). |
| `FINOPS-002` | Kubernetes YAML | Medium | `$45/mo` | High static replica count (`replicas >= 6`) without any `HorizontalPodAutoscaler` manifest in the repository. |
| `FINOPS-003` | Terraform (`.tf`) | High | `$120/mo` | Oversized compute instance types (`2xlarge`, `4xlarge`, `8xlarge`, `n2-standard-16`, `Standard_D8`) without spot/preemptible or autoscaling config. |
| `FINOPS-004` | Terraform (`.tf`) | Medium | `$35/mo` | Legacy AWS EBS `gp2` volumes (upgrading to `gp3` cuts cost ~20%) or large storage volumes (`>= 500` GB) without retention controls. |
| `FINOPS-005` | Terraform (`.tf`) | High | `$95/mo` | High-cost network egress/idle traps such as `aws_nat_gateway` or standalone `aws_eip` without VPC endpoint cost optimization notes. |
| `FINOPS-006` | Terraform (`.tf`) | Medium | `$40/mo` | Object storage buckets (`aws_s3_bucket`, `google_storage_bucket`) without lifecycle transition or expiration policies. |
| `FINOPS-007` | K8s & Terraform | Low | `$15/mo` | Missing FinOps cost-allocation tags/labels (`cost-center`, `owner`, `environment`, or `env`). |

## Deterministic Scoring & Verdicts

- Base score starts at `100` and deducts per finding (`High: -18`, `Medium: -10`, `Low: -5`), clamped to `[0, 100]`.
- **Verdicts:**
  - `OPTIMIZED`: Score >= `85`
  - `NEEDS_TUNING`: Score `60` to `84`
  - `HIGH_WASTE`: Score < `60`

## CLI Usage

### 1. Audit an Infrastructure Repository
```bash
python3 app.py audit --path ./infra --out ./finops_report.json --md ./finops_report.md
```

### 2. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Read-Only Scan:** Zero cloud SDKs, zero network calls, and zero cluster/IAM credentials needed.
- **Strict Secret & State Exclusion:** Automatically skips symlinks (`followlinks=False`), `.env*`, `*.pem`, `*.key`, `*.tfstate`, `*.tfvars`, and SSH key filenames so sensitive credentials or Terraform state files are never read or cached.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
