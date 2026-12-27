# Kubernetes, Terraform & Cloud FinOps Cost-Waste Auditor

A 100% offline, zero-dependency static FinOps auditor for Kubernetes YAML (`*.yaml`, `*.yml`) and Terraform (`*.tf`) repositories. Catch over-provisioned compute, missing K8s resource limits, legacy `gp2` EBS volumes, NAT Gateway egress traps, missing storage lifecycle rules, and missing cost-allocation tags before deployment.

## Features

- **7 Cloud FinOps Rules (`FINOPS-001` to `FINOPS-007`)**
- **Monthly & Annual USD Savings Estimator**
- **Deterministic 0–100 FinOps Efficiency Score (`OPTIMIZED`, `NEEDS_TUNING`, `HIGH_WASTE`)**
- **Strict Secret & State Guard:** Automatically skips `.env*`, `*.pem`, `*.key`, `*.tfstate`, `*.tfvars`, and symlinks.
- **Zero External Dependencies:** Pure Python 3.10+ standard library.

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Audit your infrastructure folder
python3 app.py audit --path ./infra --out ./finops_report.json --md ./finops_report.md
```
