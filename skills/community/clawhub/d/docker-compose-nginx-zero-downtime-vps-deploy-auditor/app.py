#!/usr/bin/env python3
"""
Docker Compose, Nginx & Zero-Downtime VPS Deploy Auditor
Zero-dependency, 100% offline Python 3.10+ DevOps & SRE auditor for self-hosted VPS stacks.
Audits Docker Compose YAML, Nginx reverse-proxy configs, and host-hardening flags against
6 deterministic SRE rules (VPS-001 to VPS-006) and outputs Markdown and JSON reports.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import pathlib
import re
import sys
import tempfile
from typing import Any, Dict, List, Optional

SENSITIVE_PORTS = ("5432", "3306", "6379", "27017", "9200", "5672")
PUBLIC_PORT_RE = re.compile(
    r"^\s*-\s*['\"]?(?:0\.0\.0\.0:)?(?P<port>" + "|".join(SENSITIVE_PORTS) + r"):(?P<target>\d+)['\"]?",
    re.MULTILINE,
)
LATEST_TAG_RE = re.compile(r"^\s*image:\s*['\"]?([^\s'\"#]+:latest)['\"]?", re.MULTILINE)


@dataclasses.dataclass
class Finding:
    rule_id: str
    severity: str
    penalty: int
    title: str
    detail: str
    recommendation: str


def build_sample_deployment() -> Dict[str, Any]:
    return {
        "deployment_name": "Vexora SaaS Production VPS (Ubuntu 24.04)",
        "ssh_root_login_disabled": True,
        "ufw_firewall_enabled": True,
        "tls_auto_renew": True,
        "backup_cron_enabled": False,
        "zero_downtime_strategy": "rolling_restart",
        "compose_yaml": (
            "services:\n"
            "  web:\n"
            "    image: ghcr.io/acme/saas-api:latest\n"
            "    ports:\n"
            "      - \"127.0.0.1:8000:8000\"\n"
            "  db:\n"
            "    image: postgres:16.4-alpine\n"
            "    ports:\n"
            "      - \"5432:5432\"\n"
            "    restart: unless-stopped\n"
        ),
        "nginx_conf": (
            "server {\n"
            "    listen 443 ssl;\n"
            "    server_name app.example.com;\n"
            "    location / {\n"
            "        proxy_pass http://127.0.0.1:8000;\n"
            "    }\n"
            "}\n"
        ),
    }


def analyze_deployment(data: Dict[str, Any]) -> Dict[str, Any]:
    dep_name = str(data.get("deployment_name", "Unnamed VPS Deployment"))
    compose_yaml = str(data.get("compose_yaml", ""))
    nginx_conf = str(data.get("nginx_conf", ""))
    ssh_root_disabled = bool(data.get("ssh_root_login_disabled", False))
    ufw_enabled = bool(data.get("ufw_firewall_enabled", False))
    tls_auto_renew = bool(data.get("tls_auto_renew", False))
    backup_cron = bool(data.get("backup_cron_enabled", False))
    zd_strategy = str(data.get("zero_downtime_strategy", "none")).lower().strip()

    compose_lower = compose_yaml.lower()
    nginx_lower = nginx_conf.lower()

    findings: List[Finding] = []

    # VPS-001: Exposed DB/cache ports or weak host perimeter
    exposed_ports = sorted({m.group("port") for m in PUBLIC_PORT_RE.finditer(compose_yaml)})
    perimeter_issues: List[str] = []
    if exposed_ports:
        perimeter_issues.append(f"sensitive internal port(s) exposed on 0.0.0.0: {', '.join(exposed_ports)}")
    if not ssh_root_disabled:
        perimeter_issues.append("SSH PermitRootLogin is not disabled")
    if not ufw_enabled:
        perimeter_issues.append("UFW/iptables host firewall is not enabled")

    if perimeter_issues:
        findings.append(
            Finding(
                rule_id="VPS-001",
                severity="CRITICAL",
                penalty=25,
                title="Exposed Database Ports or Unhardened VPS Perimeter",
                detail="; ".join(perimeter_issues).capitalize() + ".",
                recommendation="Bind internal DB/Redis ports to 127.0.0.1 (or internal Docker network only), disable SSH root login, and enable UFW allowing only 22/80/443.",
            )
        )

    # VPS-002: Missing container healthchecks or restart policy
    has_healthcheck = "healthcheck:" in compose_lower
    has_restart = bool(re.search(r"restart:\s*(always|unless-stopped|on-failure)", compose_lower))
    hc_issues: List[str] = []
    if not has_healthcheck:
        hc_issues.append("no Docker healthcheck: block found")
    if not has_restart:
        hc_issues.append("no restart: unless-stopped/always policy found")
    if hc_issues:
        findings.append(
            Finding(
                rule_id="VPS-002",
                severity="HIGH",
                penalty=15,
                title="Missing Container Healthchecks or Restart Policy",
                detail="; ".join(hc_issues).capitalize() + ".",
                recommendation="Define healthcheck (HTTP /healthz probe) and restart: unless-stopped on every production service.",
            )
        )

    # VPS-003: Mutable :latest tags or missing memory/CPU limits
    latest_imgs = sorted(set(LATEST_TAG_RE.findall(compose_yaml)))
    has_limits = ("mem_limit:" in compose_lower) or ("limits:" in compose_lower and "memory:" in compose_lower)
    img_issues: List[str] = []
    if latest_imgs:
        img_issues.append(f"mutable :latest image tag(s): {', '.join(latest_imgs)}")
    if not has_limits:
        img_issues.append("missing container memory/CPU resource limits (OOM host-crash risk)")
    if img_issues:
        findings.append(
            Finding(
                rule_id="VPS-003",
                severity="HIGH",
                penalty=15,
                title="Mutable :latest Images or Unbounded Container Memory",
                detail="; ".join(img_issues).capitalize() + ".",
                recommendation="Pin immutable version/SHA image tags and set deploy.resources.limits.memory on every container.",
            )
        )

    # VPS-004: Nginx TLS & security header hardening
    nginx_gaps: List[str] = []
    if "ssl_protocols" not in nginx_lower or "tlsv1.3" not in nginx_lower:
        nginx_gaps.append("missing ssl_protocols TLSv1.2 TLSv1.3")
    if "strict-transport-security" not in nginx_lower:
        nginx_gaps.append("missing Strict-Transport-Security (HSTS) header")
    if "x-content-type-options" not in nginx_lower:
        nginx_gaps.append("missing X-Content-Type-Options nosniff header")
    if "server_tokens off" not in nginx_lower:
        nginx_gaps.append("missing server_tokens off")
    if "proxy_read_timeout" not in nginx_lower:
        nginx_gaps.append("missing explicit proxy_read_timeout")

    if nginx_gaps:
        findings.append(
            Finding(
                rule_id="VPS-004",
                severity="MEDIUM",
                penalty=10,
                title="Nginx TLS & Reverse-Proxy Security Header Gaps",
                detail=f"Nginx config missing hardening directives: {', '.join(nginx_gaps)}.",
                recommendation="Enforce TLSv1.2/1.3, disable server_tokens, add HSTS + nosniff headers, and set explicit proxy timeouts.",
            )
        )

    # VPS-005: Zero-downtime graceful shutdown & Nginx upstream failover
    has_grace_period = "stop_grace_period:" in compose_lower
    has_upstream_failover = ("upstream " in nginx_lower) and ("proxy_next_upstream" in nginx_lower)
    zd_issues: List[str] = []
    if not has_grace_period:
        zd_issues.append("missing stop_grace_period in Docker Compose for in-flight request draining")
    if not has_upstream_failover:
        zd_issues.append("Nginx lacks upstream block with proxy_next_upstream failover")
    if zd_strategy in ("none", "", "down_up"):
        zd_issues.append(f"deploy strategy '{zd_strategy or 'none'}' causes downtime")

    if zd_issues:
        findings.append(
            Finding(
                rule_id="VPS-005",
                severity="MEDIUM",
                penalty=10,
                title="Zero-Downtime Cutover & Graceful Drain Gaps",
                detail="; ".join(zd_issues).capitalize() + ".",
                recommendation="Configure stop_grace_period: 30s, use Nginx upstream + proxy_next_upstream, and run blue-green or rolling container swaps with nginx -s reload.",
            )
        )

    # VPS-006: Backups & TLS certificate auto-renewal
    ops_gaps: List[str] = []
    if not backup_cron:
        ops_gaps.append("automated off-site database/volume backups are disabled")
    if not tls_auto_renew:
        ops_gaps.append("TLS certificate auto-renewal (Certbot/Caddy timer) is disabled")
    if ops_gaps:
        findings.append(
            Finding(
                rule_id="VPS-006",
                severity="LOW",
                penalty=5,
                title="Missing Automated Backups or TLS Auto-Renewal",
                detail="; ".join(ops_gaps).capitalize() + ".",
                recommendation="Schedule encrypted daily off-site backups (restic/pg_dump) and verify certbot renew systemd timer.",
            )
        )

    score = max(0, 100 - sum(f.penalty for f in findings))
    if score >= 90:
        grade = "A (Production-Hardened Zero-Downtime VPS)"
    elif score >= 75:
        grade = "B (Solid Stack — Minor Hardening Needed)"
    elif score >= 55:
        grade = "C (Downtime & Security Exposure Risks)"
    else:
        grade = "D (Critical VPS Production & Security Gaps)"

    hardened_nginx_snippet = (
        "server_tokens off;\n"
        "ssl_protocols TLSv1.2 TLSv1.3;\n"
        "add_header Strict-Transport-Security \"max-age=63072000; includeSubDomains; preload\" always;\n"
        "add_header X-Content-Type-Options \"nosniff\" always;\n"
        "proxy_read_timeout 60s;\n"
        "proxy_next_upstream error timeout http_502 http_503 http_504;"
    )

    return {
        "deployment_name": dep_name,
        "readiness_score": score,
        "grade": grade,
        "summary": {
            "exposed_sensitive_ports": exposed_ports,
            "mutable_latest_images": latest_imgs,
            "has_healthcheck": has_healthcheck,
            "has_resource_limits": has_limits,
            "has_graceful_shutdown": has_grace_period,
            "has_nginx_upstream_failover": has_upstream_failover,
            "ssh_root_login_disabled": ssh_root_disabled,
            "ufw_firewall_enabled": ufw_enabled,
            "tls_auto_renew": tls_auto_renew,
            "backup_cron_enabled": backup_cron,
        },
        "hardened_nginx_snippet": hardened_nginx_snippet,
        "findings": [dataclasses.asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines: List[str] = [
        f"# Docker Compose, Nginx & Zero-Downtime VPS Deploy Audit — {report['deployment_name']}",
        "",
        f"**Production Readiness Score:** `{report['readiness_score']}/100` — **{report['grade']}**",
        "",
        "## 1. Infrastructure Control Matrix",
        "| Control | Status |",
        "| --- | --- |",
        f"| Sensitive DB/Cache Ports Exposed (`0.0.0.0`) | {', '.join(s['exposed_sensitive_ports']) if s['exposed_sensitive_ports'] else 'NONE (Safe)'} |",
        f"| Mutable `:latest` Images | {', '.join(s['mutable_latest_images']) if s['mutable_latest_images'] else 'NONE (Pinned)'} |",
        f"| Container Healthchecks | {'PASS' if s['has_healthcheck'] else 'MISSING'} |",
        f"| Memory / CPU Resource Limits | {'PASS' if s['has_resource_limits'] else 'MISSING'} |",
        f"| Graceful Shutdown (`stop_grace_period`) | {'PASS' if s['has_graceful_shutdown'] else 'MISSING'} |",
        f"| Nginx Upstream Failover | {'PASS' if s['has_nginx_upstream_failover'] else 'MISSING'} |",
        f"| SSH Root Disabled / UFW Firewall | {'PASS' if (s['ssh_root_login_disabled'] and s['ufw_firewall_enabled']) else 'NEEDS HARDENING'} |",
        f"| TLS Auto-Renew / Automated Backups | {'PASS' if (s['tls_auto_renew'] and s['backup_cron_enabled']) else 'INCOMPLETE'} |",
        "",
        "## 2. SRE Audit Findings (`VPS-001` to `VPS-006`)",
    ]
    if not report["findings"]:
        lines.append("- **PASS:** Zero Docker Compose, Nginx, or VPS zero-downtime issues detected (`100/100`).")
    else:
        for f in report["findings"]:
            lines.append(
                f"- **[{f['rule_id']}] {f['severity']} (-{f['penalty']} pts) — {f['title']}:** "
                f"{f['detail']} *Action:* {f['recommendation']}"
            )

    lines.extend(
        [
            "",
            "## 3. Recommended Hardened Nginx Snippet",
            "```nginx",
            report["hardened_nginx_snippet"],
            "```",
        ]
    )
    return "\n".join(lines) + "\n"


def run_self_tests() -> int:
    print("Running 5 isolated self-tests for Docker Compose, Nginx & Zero-Downtime VPS Deploy Auditor...")
    passed = 0

    # Test 1: Fully hardened zero-downtime stack -> 100/100
    t1 = {
        "deployment_name": "Hardened Blue-Green VPS",
        "ssh_root_login_disabled": True,
        "ufw_firewall_enabled": True,
        "tls_auto_renew": True,
        "backup_cron_enabled": True,
        "zero_downtime_strategy": "blue_green",
        "compose_yaml": (
            "services:\n"
            "  web:\n"
            "    image: ghcr.io/acme/api:v2.4.1\n"
            "    restart: unless-stopped\n"
            "    stop_grace_period: 30s\n"
            "    mem_limit: 512m\n"
            "    healthcheck:\n"
            "      test: [\"CMD\", \"curl\", \"-f\", \"http://localhost:8000/healthz\"]\n"
            "    ports:\n"
            "      - \"127.0.0.1:8000:8000\"\n"
            "  db:\n"
            "    image: postgres:16.4-alpine\n"
            "    restart: unless-stopped\n"
            "    ports:\n"
            "      - \"127.0.0.1:5432:5432\"\n"
        ),
        "nginx_conf": (
            "upstream app_backend {\n"
            "    server 127.0.0.1:8000;\n"
            "    server 127.0.0.1:8001 backup;\n"
            "}\n"
            "server {\n"
            "    listen 443 ssl;\n"
            "    server_tokens off;\n"
            "    ssl_protocols TLSv1.2 TLSv1.3;\n"
            "    add_header Strict-Transport-Security \"max-age=63072000\" always;\n"
            "    add_header X-Content-Type-Options \"nosniff\" always;\n"
            "    location / {\n"
            "        proxy_pass http://app_backend;\n"
            "        proxy_read_timeout 60s;\n"
            "        proxy_next_upstream error timeout http_502 http_503;\n"
            "    }\n"
            "}\n"
        ),
    }
    r1 = analyze_deployment(t1)
    assert r1["readiness_score"] == 100, f"Expected 100, got {r1['readiness_score']} ({r1['findings']})"
    passed += 1
    print("  [PASS] Test 1: Hardened blue-green Docker Compose + Nginx VPS scores 100/100")

    # Test 2: Sample deployment triggers all 6 rules (VPS-001 to VPS-006)
    r2 = analyze_deployment(build_sample_deployment())
    rules2 = {f["rule_id"] for f in r2["findings"]}
    expected_all = {"VPS-001", "VPS-002", "VPS-003", "VPS-004", "VPS-005", "VPS-006"}
    assert expected_all == rules2, f"Expected {expected_all}, got {rules2}"
    assert r2["readiness_score"] == 20
    passed += 1
    print("  [PASS] Test 2: All 6 VPS SRE rules (VPS-001 to VPS-006) caught on unhardened sample")

    # Test 3: Localhost-bound DB port (127.0.0.1:5432:5432) is NOT falsely flagged
    assert r1["summary"]["exposed_sensitive_ports"] == []
    assert r2["summary"]["exposed_sensitive_ports"] == ["5432"]
    passed += 1
    print("  [PASS] Test 3: Public 5432 vs safe 127.0.0.1:5432 port binding distinguished accurately")

    # Test 4: Mutable :latest image detection
    assert r2["summary"]["mutable_latest_images"] == ["ghcr.io/acme/saas-api:latest"]
    assert r1["summary"]["mutable_latest_images"] == []
    passed += 1
    print("  [PASS] Test 4: Mutable :latest tag detection verified")

    # Test 5: Isolated TemporaryDirectory Markdown & JSON export
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        md_p = tmp / "vps_deploy_audit.md"
        js_p = tmp / "vps_deploy_audit.json"
        md_p.write_text(render_markdown(r2), encoding="utf-8")
        js_p.write_text(json.dumps(r2, indent=2), encoding="utf-8")
        assert md_p.exists() and "```nginx" in md_p.read_text(encoding="utf-8")
        assert json.loads(js_p.read_text(encoding="utf-8"))["readiness_score"] == 20
    passed += 1
    print("  [PASS] Test 5: Isolated Markdown & JSON report exports verified")

    print(f"\nALL {passed}/5 SELF-TESTS PASSED.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Docker Compose, Nginx & Zero-Downtime VPS Deploy Auditor (100% Offline)"
    )
    parser.add_argument("--input", type=str, help="Path to input VPS deployment JSON file")
    parser.add_argument("--output-md", type=str, help="Optional path to write Markdown report")
    parser.add_argument("--output-json", type=str, help="Optional path to write JSON report")
    parser.add_argument("--init-sample", type=str, help="Write a sample VPS deployment JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run 5 isolated built-in self-tests")

    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    if args.init_sample:
        out_p = pathlib.Path(args.init_sample)
        out_p.write_text(json.dumps(build_sample_deployment(), indent=2), encoding="utf-8")
        print(f"Sample VPS deployment written to {out_p}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    in_p = pathlib.Path(args.input)
    if not in_p.exists():
        print(f"Error: Input file not found: {in_p}", file=sys.stderr)
        return 1

    data = json.loads(in_p.read_text(encoding="utf-8"))
    report = analyze_deployment(data)
    md_text = render_markdown(report)

    if args.output_md:
        pathlib.Path(args.output_md).write_text(md_text, encoding="utf-8")
    if args.output_json:
        pathlib.Path(args.output_json).write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not args.output_md and not args.output_json:
        print(md_text)
    else:
        print(
            f"VPS deploy audit complete: {report['deployment_name']} | Readiness Score: {report['readiness_score']}/100 ({report['grade']})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
