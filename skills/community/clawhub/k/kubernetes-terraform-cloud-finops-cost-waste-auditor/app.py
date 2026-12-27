#!/usr/bin/env python3
"""
Kubernetes, Terraform & Cloud FinOps Cost-Waste Auditor
Zero-dependency, 100% offline IaC cost-efficiency scanner for K8s YAML and Terraform (.tf).
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys
import tempfile
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


PENALTIES = {
    "HIGH": 18,
    "MEDIUM": 10,
    "LOW": 5,
}

SKIP_DIRS = {
    ".git", ".terraform", "node_modules", "__pycache__", ".venv", "venv", "dist", "build",
}

FORBIDDEN_SUFFIXES = (".pem", ".key", ".p12", ".pfx", ".tfstate", ".tfvars")
FORBIDDEN_NAMES = {"id_rsa", "id_ed25519", "credentials", "secrets.yaml", "secrets.yml"}

OVERSIZED_INSTANCE_RE = re.compile(
    r'"([a-z0-9\-]+\.(?:2xlarge|4xlarge|8xlarge|12xlarge|16xlarge|24xlarge)|n2-standard-(?:16|32|64)|Standard_D(?:8|16|32)[a-z0-9_]*)"',
    re.IGNORECASE,
)


@dataclass
class FinOpsFinding:
    rule_id: str
    severity: str
    file: str
    estimated_monthly_savings_usd: int
    title: str
    recommendation: str


def _is_forbidden_file(file_path: pathlib.Path) -> bool:
    name_lower = file_path.name.lower()
    if name_lower.startswith(".env") or name_lower in FORBIDDEN_NAMES:
        return True
    if any(name_lower.endswith(suf) for suf in FORBIDDEN_SUFFIXES):
        return True
    return False


def _is_within_base(base_dir: pathlib.Path, target: pathlib.Path) -> bool:
    try:
        target.resolve().relative_to(base_dir.resolve())
        return True
    except ValueError:
        return False


def _collect_iac_files(base_dir: pathlib.Path) -> List[pathlib.Path]:
    collected: List[pathlib.Path] = []
    base_resolved = base_dir.resolve()
    for root, dirs, files in os.walk(base_resolved, followlinks=False):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not (pathlib.Path(root) / d).is_symlink()]
        for fname in files:
            fpath = pathlib.Path(root) / fname
            if fpath.is_symlink() or _is_forbidden_file(fpath):
                continue
            if not _is_within_base(base_resolved, fpath):
                continue
            ext = fpath.suffix.lower()
            if ext in {".tf", ".yaml", ".yml"}:
                collected.append(fpath)
    return sorted(collected)


def audit_repository(target_dir: pathlib.Path) -> Dict[str, Any]:
    base_dir = target_dir.resolve()
    if not base_dir.is_dir():
        raise FileNotFoundError(f"Directory not found: {base_dir}")

    iac_files = _collect_iac_files(base_dir)
    contents: Dict[str, str] = {}
    has_hpa_in_repo = False
    has_s3_lifecycle_resource = False

    for fpath in iac_files:
        if fpath.stat().st_size > 1_048_576:  # 1MB safety cap
            continue
        rel = fpath.relative_to(base_dir).as_posix()
        text = fpath.read_text(encoding="utf-8", errors="replace")
        contents[rel] = text
        if "HorizontalPodAutoscaler" in text:
            has_hpa_in_repo = True
        if "aws_s3_bucket_lifecycle_configuration" in text:
            has_s3_lifecycle_resource = True

    findings: List[FinOpsFinding] = []

    for rel, text in contents.items():
        lower = text.lower()
        ext = pathlib.Path(rel).suffix.lower()

        # --- Kubernetes YAML Checks ---
        if ext in {".yaml", ".yml"}:
            is_workload = bool(re.search(r"^\s*kind:\s*(Deployment|StatefulSet|DaemonSet)\b", text, re.MULTILINE))
            if is_workload:
                # FINOPS-001: Missing requests/limits
                if "requests:" not in lower or "limits:" not in lower:
                    findings.append(
                        FinOpsFinding(
                            rule_id="FINOPS-001",
                            severity="HIGH",
                            file=rel,
                            estimated_monthly_savings_usd=85,
                            title="Kubernetes workload missing CPU/Memory requests or limits",
                            recommendation="Define explicit resources.requests and resources.limits so Cluster Autoscaler right-sizes nodes cleanly.",
                        )
                    )

                # FINOPS-002: High static replicas without HPA
                rep_match = re.search(r"^\s*replicas:\s*(\d+)", text, re.MULTILINE)
                if rep_match and int(rep_match.group(1)) >= 6 and not has_hpa_in_repo:
                    findings.append(
                        FinOpsFinding(
                            rule_id="FINOPS-002",
                            severity="MEDIUM",
                            file=rel,
                            estimated_monthly_savings_usd=45,
                            title=f"High static replica count ({rep_match.group(1)}) without HorizontalPodAutoscaler",
                            recommendation="Add a HorizontalPodAutoscaler (HPA) to scale down replicas during off-peak traffic windows.",
                        )
                    )

                # FINOPS-007: Missing FinOps cost-allocation labels
                if not any(tag in lower for tag in ("cost-center", "owner:", "environment:", "env:")):
                    findings.append(
                        FinOpsFinding(
                            rule_id="FINOPS-007",
                            severity="LOW",
                            file=rel,
                            estimated_monthly_savings_usd=15,
                            title="Kubernetes workload missing FinOps cost-allocation labels",
                            recommendation="Add metadata.labels for owner, environment, and cost-center to enable Kubecost/OpenCost chargeback.",
                        )
                    )

        # --- Terraform (.tf) Checks ---
        if ext == ".tf":
            # FINOPS-003: Oversized compute instances without spot/preemptible
            inst_match = OVERSIZED_INSTANCE_RE.search(text)
            if inst_match and "spot" not in lower and "preemptible" not in lower:
                findings.append(
                    FinOpsFinding(
                        rule_id="FINOPS-003",
                        severity="HIGH",
                        file=rel,
                        estimated_monthly_savings_usd=120,
                        title=f"Oversized compute instance ({inst_match.group(1)}) without Spot/Preemptible or rightsizing",
                        recommendation="Rightsize instance family (e.g., Graviton/t4g/m6g) or enable Spot/Preemptible capacity for stateless tiers.",
                    )
                )

            # FINOPS-004: Legacy EBS gp2 volume type
            if re.search(r'type\s*=\s*"gp2"', text, re.IGNORECASE) or re.search(r'volume_type\s*=\s*"gp2"', text, re.IGNORECASE):
                findings.append(
                    FinOpsFinding(
                        rule_id="FINOPS-004",
                        severity="MEDIUM",
                        file=rel,
                        estimated_monthly_savings_usd=35,
                        title="Legacy AWS EBS gp2 volume detected",
                        recommendation="Migrate volume_type from 'gp2' to 'gp3' for ~20% lower storage cost and decoupled baseline IOPS.",
                    )
                )

            # FINOPS-005: NAT Gateway egress/idle cost trap
            if 'resource "aws_nat_gateway"' in text and "vpc_endpoint" not in lower:
                findings.append(
                    FinOpsFinding(
                        rule_id="FINOPS-005",
                        severity="HIGH",
                        file=rel,
                        estimated_monthly_savings_usd=95,
                        title="AWS NAT Gateway provisioned without S3/DynamoDB Gateway VPC Endpoints",
                        recommendation="Add free S3/DynamoDB Gateway VPC Endpoints to eliminate unnecessary NAT Gateway per-GB data processing fees.",
                    )
                )

            # FINOPS-006: S3/GCS bucket without lifecycle policy
            if ('resource "aws_s3_bucket"' in text or 'resource "google_storage_bucket"' in text):
                if "lifecycle_rule" not in lower and not has_s3_lifecycle_resource:
                    findings.append(
                        FinOpsFinding(
                            rule_id="FINOPS-006",
                            severity="MEDIUM",
                            file=rel,
                            estimated_monthly_savings_usd=40,
                            title="Cloud storage bucket missing lifecycle transition/expiration policy",
                            recommendation="Attach an Intelligent-Tiering, Glacier transition, or noncurrent-version expiration lifecycle rule.",
                        )
                    )

            # FINOPS-007: Missing FinOps cost-allocation tags
            if 'resource "' in text and not any(t in lower for t in ("cost-center", "cost_center", "owner", "environment", "env")):
                findings.append(
                    FinOpsFinding(
                        rule_id="FINOPS-007",
                        severity="LOW",
                        file=rel,
                        estimated_monthly_savings_usd=15,
                        title="Terraform resources missing FinOps cost-allocation tags",
                        recommendation="Add standard tags (owner, environment, cost_center) or configure provider default_tags.",
                    )
                )

    score = 100
    for f in findings:
        score -= PENALTIES.get(f.severity, 10)
    score = max(0, min(100, score))

    monthly_savings = sum(f.estimated_monthly_savings_usd for f in findings)
    annual_savings = monthly_savings * 12

    if score >= 85:
        verdict = "OPTIMIZED"
    elif score >= 60:
        verdict = "NEEDS_TUNING"
    else:
        verdict = "HIGH_WASTE"

    return {
        "scanned_path": str(base_dir),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "files_scanned": len(contents),
            "total_findings": len(findings),
            "efficiency_score": score,
            "verdict": verdict,
            "estimated_monthly_savings_usd": monthly_savings,
            "estimated_annual_savings_usd": annual_savings,
        },
        "findings": [asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        "# Cloud FinOps Cost-Waste Audit Report",
        "",
        f"- **Efficiency Score:** **{s['efficiency_score']} / 100** (`{s['verdict']}`)",
        f"- **IaC Files Scanned:** {s['files_scanned']}",
        f"- **Total Findings:** {s['total_findings']}",
        f"- **Estimated Monthly Savings:** **${s['estimated_monthly_savings_usd']:,} / mo**",
        f"- **Estimated Annual Savings:** **${s['estimated_annual_savings_usd']:,} / yr**",
        "",
        "## Findings & Remediation Plan",
        "",
        "| Rule | Severity | File | Est. Savings | Issue | Recommendation |",
        "| :--- | :---: | :--- | :---: | :--- | :--- |",
    ]
    if not report["findings"]:
        lines.append("| — | — | — | `$0/mo` | No FinOps waste detected | Keep enforcing cost-allocation tags and limits in CI. |")
    else:
        for f in report["findings"]:
            lines.append(
                f"| `{f['rule_id']}` | {f['severity']} | `{f['file']}` | `${f['estimated_monthly_savings_usd']}/mo` | {f['title']} | {f['recommendation']} |"
            )
    return "\n".join(lines) + "\n"


def run_self_test() -> int:
    print("[-] Running Kubernetes, Terraform & Cloud FinOps Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Optimized IaC Repo -> OPTIMIZED (100/100, $0 waste)
        clean_dir = tmp_dir / "clean_infra"
        clean_dir.mkdir()
        (clean_dir / "deploy.yaml").write_text(
            "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: web\n  labels:\n    owner: platform\n    environment: prod\nspec:\n  replicas: 2\n  template:\n    spec:\n      containers:\n      - name: app\n        resources:\n          requests:\n            cpu: 250m\n          limits:\n            cpu: 500m\n",
            encoding="utf-8",
        )
        (clean_dir / "main.tf").write_text(
            'resource "aws_ebs_volume" "data" {\n  type = "gp3"\n  tags = { owner = "platform", environment = "prod" }\n}\n',
            encoding="utf-8",
        )
        clean_rep = audit_repository(clean_dir)
        assert clean_rep["summary"]["verdict"] == "OPTIMIZED"
        assert clean_rep["summary"]["efficiency_score"] == 100
        assert clean_rep["summary"]["estimated_monthly_savings_usd"] == 0
        print("  [1] Optimized K8s + Terraform Repo : PASS (Score: 100, Waste: $0/mo)")

        # Test 2: Wasteful IaC Repo -> HIGH_WASTE & all 7 rules triggered
        waste_dir = tmp_dir / "waste_infra"
        waste_dir.mkdir()
        (waste_dir / "api.yaml").write_text(
            "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: api\nspec:\n  replicas: 8\n  template:\n    spec:\n      containers:\n      - name: api\n        image: nginx:latest\n",
            encoding="utf-8",
        )
        (waste_dir / "infra.tf").write_text(
            'resource "aws_instance" "big" {\n  instance_type = "m5.4xlarge"\n}\n'
            'resource "aws_ebs_volume" "old" {\n  volume_type = "gp2"\n}\n'
            'resource "aws_nat_gateway" "nat" {\n  allocation_id = "eipalloc-123"\n}\n'
            'resource "aws_s3_bucket" "logs" {\n  bucket = "my-raw-logs"\n}\n',
            encoding="utf-8",
        )
        waste_rep = audit_repository(waste_dir)
        rules = {f["rule_id"] for f in waste_rep["findings"]}
        assert waste_rep["summary"]["verdict"] == "HIGH_WASTE"
        assert {"FINOPS-001", "FINOPS-002", "FINOPS-003", "FINOPS-004", "FINOPS-005", "FINOPS-006", "FINOPS-007"}.issubset(rules)
        assert waste_rep["summary"]["estimated_monthly_savings_usd"] >= 400
        print(
            f"  [2] Wasteful IaC Detection (7 Rules): PASS (Score: {waste_rep['summary']['efficiency_score']}, Savings: ${waste_rep['summary']['estimated_monthly_savings_usd']}/mo)"
        )

        # Test 3: Privacy & Secret Exclusion (.env, .key, .tfstate, .tfvars)
        (waste_dir / ".env").write_text("AWS_SECRET_ACCESS_KEY=secret", encoding="utf-8")
        (waste_dir / "server.key").write_text("PRIVATE KEY", encoding="utf-8")
        (waste_dir / "terraform.tfstate").write_text('{"resources":[]}', encoding="utf-8")
        (waste_dir / "prod.tfvars").write_text('db_pass = "secret"', encoding="utf-8")
        files_seen = [p.name for p in _collect_iac_files(waste_dir)]
        assert ".env" not in files_seen and "server.key" not in files_seen and "terraform.tfstate" not in files_seen and "prod.tfvars" not in files_seen
        print("  [3] Secret & .tfstate Exclusion    : PASS (Skipped .env, .key, .tfstate, .tfvars)")

        # Test 4: Executive Markdown Report Rendering
        md = render_markdown(waste_rep)
        assert "FINOPS-003" in md and "Estimated Annual Savings" in md
        print(f"  [4] Executive Markdown Report      : PASS ({len(md.splitlines())} lines)")

        # Test 5: Isolated Zero-Stray-File Verification
        assert clean_rep["summary"]["files_scanned"] == 2
        print("  [5] Isolated Temp-Dir Cleanliness  : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cloud-finops-auditor",
        description="Zero-dependency offline Kubernetes, Terraform & Cloud FinOps Cost-Waste Auditor.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser("audit", help="Audit a Kubernetes/Terraform directory for cloud cost waste")
    p_audit.add_argument("--path", required=True, help="Directory containing .tf and/or .yaml/.yml files")
    p_audit.add_argument("--out", help="Optional JSON report output path")
    p_audit.add_argument("--md", help="Optional Markdown report output path")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "audit":
        report = audit_repository(pathlib.Path(args.path))
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(report, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(report), encoding="utf-8")
        print(json.dumps(report["summary"], indent=2))
        return 0 if report["summary"]["verdict"] != "HIGH_WASTE" else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
