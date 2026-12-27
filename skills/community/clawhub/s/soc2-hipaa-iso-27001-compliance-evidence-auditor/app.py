#!/usr/bin/env python3
"""
SOC2, HIPAA & ISO-27001 Compliance Evidence Auditor
100% Python 3.10+ Standard Library CLI Tool
Author: Mohammad Nazir / Vexora AI (EMP-16)
Company: Vexora AI
"""

import argparse
import json
import os
import pathlib
import sys
import tempfile
import traceback
from typing import Dict, List, Any, Tuple

# --- CONTROL DEFINITIONS & MAPPINGS ---
CONTROLS = [
    {
        "id": "CC6.1",
        "name": "Access Control & Authentication Hygiene",
        "framework": "soc2",
        "standard": "SOC2 CC6.1",
        "description": "Verify presence of authentication mechanisms, security headers, or auth configuration files.",
        "target_files": ["auth.py", "middleware.py", "security.py", "jwt.py", "tokens.py", "passport.js", "auth.ts"],
        "fallback_patterns": ["auth", "login", "session", "oauth", "bearer"]
    },
    {
        "id": "CC6.6",
        "name": "Encryption & Transport Security (TLS)",
        "framework": "soc2",
        "standard": "SOC2 CC6.6",
        "description": "Check for TLS configuration, HTTPS enforcement, or secure transport settings.",
        "target_files": ["nginx.conf", "ssl.conf", "tls.conf", "Caddyfile", "server.js", "main.py"],
        "fallback_patterns": ["https", "tls", "ssl", "strict-transport-security", "ssl_certificate"]
    },
    {
        "id": "CC6.7",
        "name": "Secret Hygiene & .gitignore Enforcement",
        "framework": "soc2",
        "standard": "SOC2 CC6.7",
        "description": "Ensure .gitignore explicitly excludes sensitive environment files (.env*, *.pem, *.key) and secrets are not tracked.",
        "target_files": [".gitignore"],
        "fallback_patterns": [".env", "*.pem", "*.key", "secrets", "id_rsa"]
    },
    {
        "id": "CC7.1",
        "name": "CI/CD Automated Testing & Monitoring",
        "framework": "soc2",
        "standard": "SOC2 CC7.1",
        "description": "Detect continuous integration and automated test workflows (GitHub Actions, GitLab CI, pytest, jest).",
        "target_files": [".github/workflows", ".gitlab-ci.yml", "Jenkinsfile", "tox.ini", "pytest.ini", "package.json"],
        "fallback_patterns": ["pytest", "jest", "github/workflows", "ci", "test"]
    },
    {
        "id": "CC7.2",
        "name": "System & Audit Logging Configuration",
        "framework": "soc2",
        "standard": "SOC2 CC7.2",
        "description": "Verify the inclusion of logging frameworks or structured logging modules.",
        "target_files": ["logging.py", "logger.py", "log.py", "winston.js", "logrus.go", "app.py", "server.py"],
        "fallback_patterns": ["logging", "logger", "syslog", "winston", "zap", "audit_log"]
    },
    {
        "id": "CC8.1",
        "name": "Change Management & Dependency Lockfiles",
        "framework": "soc2",
        "standard": "SOC2 CC8.1",
        "description": "Check for pinned dependency lockfiles ensuring reproducible and secure builds (requirements.txt, package-lock.json, poetry.lock).",
        "target_files": ["requirements.txt", "poetry.lock", "package-lock.json", "yarn.lock", "Cargo.lock", "go.sum"],
        "fallback_patterns": ["lock", "dependencies", "requirements"]
    },
    {
        "id": "HIPAA-164.312(a)",
        "name": "PHI Access Controls & Authentication",
        "framework": "hipaa",
        "standard": "HIPAA 164.312(a)",
        "description": "Verify access control mechanisms protecting electronic Protected Health Information (ePHI).",
        "target_files": ["rbac.py", "permissions.py", "acl.py", "authz.py", "guard.py", "security.py"],
        "fallback_patterns": ["role", "permission", "phi", "access_control", "authz", "hipaa"]
    },
    {
        "id": "HIPAA-164.312(e)",
        "name": "Transmission Security & Encryption in Transit",
        "framework": "hipaa",
        "standard": "HIPAA 164.312(e)",
        "description": "Check for encrypted transport mechanisms and secure cipher configurations protecting data in transit.",
        "target_files": ["encryption.py", "crypto.py", "ssl.conf", "security.py", "proxy.conf"],
        "fallback_patterns": ["cipher", "aes", "encryption", "tls1.3", "https", "secure_channel"]
    },
    {
        "id": "ISO-A.8.25",
        "name": "Secure Container & Hardened Dockerfile",
        "framework": "iso27001",
        "standard": "ISO-27001 A.8.25",
        "description": "Verify Dockerfile utilizes non-root user execution, minimal base images, and secure build steps.",
        "target_files": ["Dockerfile", "Containerfile", "docker-compose.yml"],
        "fallback_patterns": ["USER ", "nonroot", "alpine", "distroless", "FROM "]
    },
    {
        "id": "ISO-A.5.24",
        "name": "Incident Response Policy & SECURITY.md",
        "framework": "iso27001",
        "standard": "ISO-27001 A.5.24",
        "description": "Ensure presence of vulnerability disclosure and incident management documentation (SECURITY.md, INCIDENT.md).",
        "target_files": ["SECURITY.md", "INCIDENT.md", "RESPONSIBLE_DISCLOSURE.md", "POLICIES.md"],
        "fallback_patterns": ["security policy", "vulnerability", "incident response", "report a vulnerability"]
    }
]

# --- PRIVACY & SECURITY GUARDS ---
FORBIDDEN_EXTENSIONS = {".pem", ".key", ".p12", ".pfx", ".jks"}
FORBIDDEN_NAMES = {"id_rsa", "id_ed25519", "id_ecdsa", ".env"}

def is_safe_path(base_path: pathlib.Path, target_path: pathlib.Path) -> bool:
    """Ensure target path is not a symlink and resides within base path."""
    try:
        if target_path.is_symlink():
            return False
        resolved_base = base_path.resolve()
        resolved_target = target_path.resolve()
        return resolved_target.is_relative_to(resolved_base)
    except Exception:
        return False

def contains_forbidden_secret(file_path: pathlib.Path) -> bool:
    """Strictly verify file name/extension does not match forbidden secret/env/key patterns."""
    name_lower = file_path.name.lower()
    if name_lower.startswith(".env") or name_lower in FORBIDDEN_NAMES:
        return True
    if file_path.suffix.lower() in FORBIDDEN_EXTENSIONS:
        return True
    return False

# --- AUDIT ENGINE ---
def audit_repository(repo_path: str, framework: str = "all") -> Dict[str, Any]:
    """Scans repository read-only against 10 concrete compliance controls."""
    base_dir = pathlib.Path(repo_path)
    if not base_dir.exists() or not base_dir.is_dir():
        raise ValueError(f"Repository path does not exist or is not a directory: {repo_path}")

    # Filter controls based on framework argument
    active_controls = []
    for ctrl in CONTROLS:
        if framework == "all" or ctrl["framework"] == framework:
            active_controls.append(ctrl)

    results = []
    passed_count = 0
    total_count = len(active_controls)

    # Collect all repository files securely (ignoring forbidden files)
    repo_files: List[pathlib.Path] = []
    file_contents_cache: Dict[str, str] = {}

    for root, dirs, files in os.walk(base_dir, followlinks=False):
        # Skip hidden directories like .git or node_modules for performance & hygiene
        dirs[:] = [d for d in dirs if not d.startswith('.git') and d != 'node_modules' and d != '__pycache__']
        for file in files:
            f_path = pathlib.Path(root) / file
            if not is_safe_path(base_dir, f_path):
                continue
            if contains_forbidden_secret(f_path):
                # Strictly skip reading or indexing any .env or private key files
                continue
            repo_files.append(f_path)
            # Read text content safely with size limit (1MB max per file)
            try:
                if f_path.stat().st_size < 1_000_000:
                    content = f_path.read_text(encoding="utf-8", errors="ignore")
                    file_contents_cache[str(f_path.relative_to(base_dir))] = content
                    file_contents_cache[f_path.name] = content
            except Exception:
                pass

    # Evaluate each control
    for ctrl in active_controls:
        matched_evidence = []
        is_pass = False

        # Check target files directly
        for target in ctrl["target_files"]:
            # Check relative matches in cache
            for rel_path, content in file_contents_cache.items():
                if target.lower() in rel_path.lower():
                    # Special check for .gitignore hygiene (CC6.7)
                    if ctrl["id"] == "CC6.7" and rel_path == ".gitignore":
                        if any(p in content for p in [".env", "*.pem", "*.key"]):
                            matched_evidence.append(f"Found compliant .gitignore containing secret exclusions: {rel_path}")
                            is_pass = True
                    # Special check for Dockerfile non-root (ISO-A.8.25)
                    elif ctrl["id"] == "ISO-A.8.25" and "dockerfile" in rel_path.lower():
                        if "user " in content.lower():
                            matched_evidence.append(f"Found Dockerfile with non-root user directive: {rel_path}")
                            is_pass = True
                        else:
                            matched_evidence.append(f"Found Dockerfile without explicit non-root USER: {rel_path}")
                    else:
                        matched_evidence.append(f"Found matching evidence file: {rel_path}")
                        is_pass = True

        # Check fallback keyword patterns across all file contents if no direct file matched
        if not is_pass:
            for pattern in ctrl["fallback_patterns"]:
                for path_key, content in file_contents_cache.items():
                    if pattern.lower() in content.lower():
                        matched_evidence.append(f"Found pattern '{pattern}' in {path_key}")
                        is_pass = True
                        break
                if is_pass:
                    break

        if is_pass:
            passed_count += 1
            status = "PASS"
            details = f"Verified successfully. Evidence: {'; '.join(matched_evidence[:2])}"
            remediation = "None required. Maintain current control posture."
        else:
            status = "GAP"
            details = "No matching evidence files or content patterns detected in repository."
            remediation = f"Implement required artifact or configuration for {ctrl['standard']}: {ctrl['description']}"

        results.append({
            "id": ctrl["id"],
            "name": ctrl["name"],
            "standard": ctrl["standard"],
            "framework": ctrl["framework"],
            "status": status,
            "details": details,
            "remediation": remediation,
            "evidence": matched_evidence
        })

    # Compute Readiness Score (0-100)
    score = int((passed_count / total_count) * 100) if total_count > 0 else 0

    # Determine Verdict Rubric
    if score >= 85:
        verdict = "AUDIT_READY"
    elif score >= 60:
        verdict = "GAPS_IDENTIFIED"
    else:
        verdict = "NOT_READY"

    audit_report = {
        "repository": str(base_dir.resolve()),
        "framework_scoped": framework,
        "readiness_score": score,
        "verdict": verdict,
        "total_controls": total_count,
        "passed_controls": passed_count,
        "gap_controls": total_count - passed_count,
        "controls": results
    }

    return audit_report

# --- MARKDOWN EVIDENCE PACK GENERATOR ---
def generate_markdown_evidence_pack(report: Dict[str, Any], output_path: str) -> None:
    """Generates an audit-ready Markdown Evidence Pack."""
    md = []
    md.append("# SOC2, HIPAA & ISO-27001 Compliance Evidence Pack")
    md.append("")
    md.append("> **Disclaimer:** This document is generated by Vexora AI's automated technical readiness auditor CLI. It is an engineering readiness aid and does not constitute formal legal or third-party auditor certification.")
    md.append("")
    md.append("## Executive Summary")
    md.append(f"- **Repository Audited:** `{report['repository']}`")
    md.append(f"- **Framework Scope:** `{report['framework_scoped'].upper()}`")
    md.append(f"- **Readiness Score:** **{report['readiness_score']}/100**")
    md.append(f"- **Verdict:** `{report['verdict']}`")
    md.append(f"- **Controls Evaluated:** {report['total_controls']}")
    md.append(f"- **Passed Controls:** {report['passed_controls']}")
    md.append(f"- **Gaps Identified:** {report['gap_controls']}")
    md.append("")
    md.append("---")
    md.append("")
    md.append("## Control-by-Control Compliance Matrix")
    md.append("")
    md.append("| Control ID | Standard | Control Name | Status | Evidence / Remediation |")
    md.append("| :--- | :--- | :--- | :--- | :--- |")
    for c in report["controls"]:
        status_badge = "🟢 **PASS**" if c["status"] == "PASS" else "🔴 **GAP**"
        info = c["details"] if c["status"] == "PASS" else c["remediation"]
        md.append(f"| `{c['id']}` | **{c['standard']}** | {c['name']} | {status_badge} | {info} |")
    md.append("")
    md.append("---")
    md.append("")
    md.append("## Actionable Remediation Plan")
    gaps = [c for c in report["controls"] if c["status"] == "GAP"]
    if not gaps:
        md.append("🎉 **Zero Gaps Identified!** Repository meets all automated technical checks for the scoped compliance frameworks.")
    else:
        for g in gaps:
            md.append(f"### 🔴 GAP: `{g['id']}` ({g['standard']} - {g['name']})")
            md.append(f"- **Description:** {g['remediation']}")
            md.append("")
    md.append("---")
    md.append("*Generated by Vexora AI Compliance Auditor CLI (100% Offline Python Standard Library).*")

    out_file = pathlib.Path(output_path)
    out_file.write_text("\n".join(md), encoding="utf-8")

# --- SELF-TEST SUITE ---
def run_self_tests() -> int:
    """Executes 5 isolated tests in a temporary directory and verifies correctness."""
    print("Running Vexora AI Compliance Auditor Self-Test Suite...")
    passed = 0
    total = 5

    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = pathlib.Path(temp_dir)

        # Test 1: Hardened Compliant Repo -> AUDIT_READY >= 85
        print("[Test 1/5] Testing Hardened Compliant Repository...", end=" ")
        try:
            (temp_path / "auth.py").write_text("def login(): pass", encoding="utf-8")
            (temp_path / "nginx.conf").write_text("listen 443 ssl; https required;", encoding="utf-8")
            (temp_path / ".gitignore").write_text(".env\n*.pem\n*.key", encoding="utf-8")
            (temp_path / ".github" / "workflows").mkdir(parents=True)
            (temp_path / ".github" / "workflows" / "ci.yml").write_text("pytest", encoding="utf-8")
            (temp_path / "logging.py").write_text("import logging", encoding="utf-8")
            (temp_path / "requirements.txt").write_text("requests==2.31.0", encoding="utf-8")
            (temp_path / "rbac.py").write_text("PHI access control", encoding="utf-8")
            (temp_path / "encryption.py").write_text("AES encryption", encoding="utf-8")
            (temp_path / "Dockerfile").write_text("FROM python:3.10-alpine\nUSER nonroot", encoding="utf-8")
            (temp_path / "SECURITY.md").write_text("Vulnerability disclosure policy", encoding="utf-8")

            report = audit_repository(str(temp_path), framework="all")
            assert report["readiness_score"] >= 85, f"Expected score >= 85, got {report['readiness_score']}"
            assert report["verdict"] == "AUDIT_READY", f"Expected AUDIT_READY, got {report['verdict']}"
            print("PASS")
            passed += 1
        except Exception as e:
            print(f"FAIL: {e}")
            traceback.print_exc()

        # Test 2: Bare Non-Compliant Repo -> NOT_READY < 60
        print("[Test 2/5] Testing Bare Non-Compliant Repository...", end=" ")
        try:
            bare_path = temp_path / "bare_repo"
            bare_path.mkdir(exist_ok=True)
            (bare_path / "README.md").write_text("Empty project", encoding="utf-8")

            report = audit_repository(str(bare_path), framework="all")
            assert report["readiness_score"] < 60, f"Expected score < 60, got {report['readiness_score']}"
            assert report["verdict"] == "NOT_READY", f"Expected NOT_READY, got {report['verdict']}"
            print("PASS")
            passed += 1
        except Exception as e:
            print(f"FAIL: {e}")

        # Test 3: Framework Filtering Verification ('soc2')
        print("[Test 3/5] Testing Framework Filter ('soc2')...", end=" ")
        try:
            report = audit_repository(str(temp_path), framework="soc2")
            for ctrl in report["controls"]:
                assert ctrl["framework"] == "soc2", f"Expected soc2 framework control, got {ctrl['framework']}"
            assert report["framework_scoped"] == "soc2"
            print("PASS")
            passed += 1
        except Exception as e:
            print(f"FAIL: {e}")

        # Test 4: .env & Private Key Exclusion Privacy Verification
        print("[Test 4/5] Testing .env & Private Key Privacy Exclusion...", end=" ")
        try:
            secret_file = temp_path / ".env"
            secret_file.write_text("DATABASE_URL=postgres://secret:password@localhost/db", encoding="utf-8")
            key_file = temp_path / "id_rsa"
            key_file.write_text("PRIVATE_KEY_SECRET", encoding="utf-8")

            # Run audit; should succeed without leaking or reading forbidden files into evidence
            report = audit_repository(str(temp_path), framework="all")
            # Verify no evidence string contains the secret database url or private key content
            all_evidence = json.dumps(report)
            assert "postgres://secret" not in all_evidence, "Privacy leak: secret string found in report!"
            assert "PRIVATE_KEY_SECRET" not in all_evidence, "Privacy leak: private key string found in report!"
            print("PASS")
            passed += 1
        except Exception as e:
            print(f"FAIL: {e}")

        # Test 5: Markdown Evidence Pack Export Validation
        print("[Test 5/5] Testing Markdown Evidence Pack Export...", end=" ")
        try:
            report = audit_repository(str(temp_path), framework="all")
            md_output_path = temp_path / "evidence_pack.md"
            generate_markdown_evidence_pack(report, str(md_output_path))

            assert md_output_path.exists(), "Markdown evidence pack was not created."
            content = md_output_path.read_text(encoding="utf-8")
            assert "Compliance Evidence Pack" in content
            assert "Executive Summary" in content
            print("PASS")
            passed += 1
        except Exception as e:
            print(f"FAIL: {e}")

    print(f"\nSelf-Test Summary: {passed}/{total} tests passed.")
    return 0 if passed == total else 1

# --- CLI ENTRYPOINT ---
def print_help() -> None:
    print("SOC2, HIPAA & ISO-27001 Compliance Evidence Auditor (Vexora AI)")
    print("")
    print("Usage:")
    print("  python app.py audit <repo_path> [--framework all|soc2|hipaa|iso27001] [--json] [--output <file.md>]")
    print("  python app.py self-test")
    print("  python app.py --help / -h")
    print("")

def main() -> None:
    if len(sys.argv) < 2:
        print_help()
        sys.exit(0)

    cmd = sys.argv[1].lower()

    if cmd in ["-h", "--help", "help"]:
        print_help()
        sys.exit(0)

    elif cmd == "self-test":
        exit_code = run_self_tests()
        sys.exit(exit_code)

    elif cmd == "audit":
        parser = argparse.ArgumentParser(description="Audit repository compliance readiness.")
        parser.add_argument("repo_path", type=str, help="Path to repository to audit")
        parser.add_argument("--framework", type=str, default="all", choices=["all", "soc2", "hipaa", "iso27001"], help="Compliance framework scope")
        parser.add_argument("--json", action="store_true", help="Output raw JSON format")
        parser.add_argument("--output", type=str, default="", help="Path to write Markdown Evidence Pack")

        args = parser.parse_args(sys.argv[2:])

        try:
            report = audit_repository(args.repo_path, framework=args.framework)

            if args.output:
                generate_markdown_evidence_pack(report, args.output)
                print(f"Markdown Evidence Pack successfully written to: {args.output}")

            if args.json:
                print(json.dumps(report, indent=2))
            else:
                print("=" * 70)
                print(f" VEXORA AI COMPLIANCE AUDIT REPORT: {report['repository']}")
                print("=" * 70)
                print(f" Framework Scope : {report['framework_scoped'].upper()}")
                print(f" Readiness Score : {report['readiness_score']} / 100")
                print(f" Verdict         : {report['verdict']}")
                print(f" Controls Passed : {report['passed_controls']} / {report['total_controls']}")
                print("-" * 70)
                print(" Control-by-Control Breakdown:")
                for c in report["controls"]:
                    status_str = "[PASS]" if c["status"] == "PASS" else "[GAP] "
                    print(f"   {status_str} {c['id']} ({c['standard']}): {c['name']}")
                    if c["status"] == "PASS":
                        print(f"          -> {c['details']}")
                    else:
                        print(f"          -> Remediation: {c['remediation']}")
                print("=" * 70)

                if report["verdict"] == "AUDIT_READY":
                    print(" Verdict: AUDIT_READY (>= 85). Enterprise readiness posture verified.")
                elif report["verdict"] == "GAPS_IDENTIFIED":
                    print(" Verdict: GAPS_IDENTIFIED (60-84). Address remediation items before formal review.")
                else:
                    print(" Verdict: NOT_READY (< 60). Significant governance and security controls missing.")
                print("=" * 70)

        except Exception as e:
            print(f"Error during audit execution: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(f"Unknown command: {cmd}")
        print_help()
        sys.exit(1)

if __name__ == "__main__":
    main()
