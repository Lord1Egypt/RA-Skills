#!/usr/bin/env python3
"""
Webhook Security, HMAC Replay & Idempotency Contract Auditor
Zero-dependency, 100% offline webhook security auditor and HMAC-SHA256 replay verifier.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import ipaddress
import json
import pathlib
import sys
import tempfile
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse


PENALTIES = {
    "CRITICAL": 30,
    "HIGH": 18,
    "MEDIUM": 10,
}

BLOCKED_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "::1", "169.254.169.254", "metadata.google.internal"}


@dataclass
class WebhookFinding:
    rule_id: str
    severity: str
    title: str
    evidence: str
    remediation: str


def _ensure_safe_file(path: pathlib.Path) -> pathlib.Path:
    if path.is_symlink():
        raise ValueError(f"Refusing to access symlinked file: {path}")
    resolved = path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"File not found: {resolved}")
    return resolved


def _is_ssrf_risk_url(url: str) -> Tuple_or_str:
    parsed = urlparse(url.strip())
    if parsed.scheme.lower() != "https":
        return f"Non-HTTPS scheme '{parsed.scheme or 'none'}'"
    host = (parsed.hostname or "").lower()
    if not host:
        return "Missing hostname in target_url"
    if host in BLOCKED_HOSTS or host.endswith(".local") or host.endswith(".internal"):
        return f"Blocked internal/metadata host '{host}'"
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            return f"Private/reserved IP target '{host}'"
    except ValueError:
        pass
    return ""


Tuple_or_str = str


def audit_contract(contract: Dict[str, Any]) -> Dict[str, Any]:
    findings: List[WebhookFinding] = []

    # WHK-001: Cryptographic signing & constant-time comparison
    algo = str(contract.get("signature_algorithm", "")).upper()
    const_time = bool(contract.get("constant_time_compare", False))
    if algo not in {"HMAC-SHA256", "HMAC-SHA512", "ED25519"} or not const_time:
        findings.append(
            WebhookFinding(
                rule_id="WHK-001",
                severity="CRITICAL",
                title="Missing strong webhook signature algorithm or constant-time verification",
                evidence=f"signature_algorithm='{algo}', constant_time_compare={const_time}",
                remediation="Sign raw request bodies with HMAC-SHA256/Ed25519 and verify using constant-time comparison (hmac.compare_digest).",
            )
        )

    # WHK-002: Replay-protection timestamp window <= 300s
    replay_win = int(contract.get("replay_window_sec", 0))
    if replay_win <= 0 or replay_win > 300:
        findings.append(
            WebhookFinding(
                rule_id="WHK-002",
                severity="CRITICAL",
                title=f"Missing or excessive timestamp replay window ({replay_win}s)",
                evidence=f"replay_window_sec={replay_win}",
                remediation="Include signed Unix timestamp in HMAC input and reject requests older than 300 seconds (5 minutes).",
            )
        )

    # WHK-003: HTTPS-only + SSRF private IP egress guard
    target_url = str(contract.get("target_url", ""))
    ssrf_block = bool(contract.get("ssrf_private_ip_blocked", False))
    url_issue = _is_ssrf_risk_url(target_url)
    if url_issue or not ssrf_block:
        findings.append(
            WebhookFinding(
                rule_id="WHK-003",
                severity="CRITICAL",
                title="HTTPS or SSRF private-IP protection gap on webhook target",
                evidence=f"{url_issue or 'target_url ok'}, ssrf_private_ip_blocked={ssrf_block}",
                remediation="Enforce HTTPS-only URLs and resolve DNS + block loopback/RFC1918/169.254.169.254 before dispatching.",
            )
        )

    # WHK-004: Idempotency deduplication store
    idem_on = bool(contract.get("idempotency_dedupe_enabled", False))
    dedupe_hrs = int(contract.get("dedupe_ttl_hours", 0))
    if not idem_on or dedupe_hrs < 24:
        findings.append(
            WebhookFinding(
                rule_id="WHK-004",
                severity="HIGH",
                title="Missing or short-lived idempotency event deduplication store",
                evidence=f"idempotency_dedupe_enabled={idem_on}, dedupe_ttl_hours={dedupe_hrs}",
                remediation="Store processed event IDs in a unique-indexed DB/Redis table for at least 24-72 hours.",
            )
        )

    # WHK-005: Bounded retries + Dead-Letter Queue
    max_ret = int(contract.get("max_retries", 0))
    dlq = bool(contract.get("dead_letter_queue_enabled", False))
    if not (1 <= max_ret <= 10) or not dlq:
        findings.append(
            WebhookFinding(
                rule_id="WHK-005",
                severity="HIGH",
                title="Unsafe retry bounds or missing Dead-Letter Queue (DLQ)",
                evidence=f"max_retries={max_ret}, dead_letter_queue_enabled={dlq}",
                remediation="Cap exponential backoff retries between 1 and 10 attempts and route exhausted events to a replayable DLQ.",
            )
        )

    # WHK-006: Dual-secret rotation & payload size cap
    dual_rot = bool(contract.get("dual_secret_rotation", False))
    max_kb = int(contract.get("max_payload_kb", 0))
    if not dual_rot or max_kb <= 0 or max_kb > 1024:
        findings.append(
            WebhookFinding(
                rule_id="WHK-006",
                severity="MEDIUM",
                title="Missing dual-secret rotation window or safe payload size limit",
                evidence=f"dual_secret_rotation={dual_rot}, max_payload_kb={max_kb}",
                remediation="Support overlapping active+previous signing secrets during rotation and cap payload size <= 1024 KB.",
            )
        )

    score = 100
    crit_count = 0
    for f in findings:
        score -= PENALTIES.get(f.severity, 10)
        if f.severity == "CRITICAL":
            crit_count += 1
    score = max(0, min(100, score))

    if score >= 85 and crit_count == 0:
        verdict = "WEBHOOK_HARDENED"
    elif score >= 60 and crit_count == 0:
        verdict = "SECURITY_GAPS"
    else:
        verdict = "UNSAFE_WEBHOOK"

    return {
        "webhook_name": contract.get("webhook_name", "unnamed-webhook"),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "trust_score": score,
            "verdict": verdict,
            "total_findings": len(findings),
            "critical_findings": crit_count,
        },
        "findings": [asdict(f) for f in findings],
    }


def compute_hmac_sha256(secret: str, timestamp: int, payload: str) -> str:
    signed_msg = f"{timestamp}.{payload}".encode("utf-8")
    return hmac.new(secret.encode("utf-8"), signed_msg, hashlib.sha256).hexdigest()


def verify_webhook_signature(
    secret: str,
    timestamp: int,
    payload: str,
    provided_signature: str,
    now_ts: Optional[int] = None,
    replay_window_sec: int = 300,
) -> Dict[str, Any]:
    current = int(now_ts if now_ts is not None else time.time())
    age = abs(current - int(timestamp))
    if age > replay_window_sec:
        return {
            "valid": False,
            "reason": "REPLAY_EXPIRED",
            "age_sec": age,
            "replay_window_sec": replay_window_sec,
        }
    expected = compute_hmac_sha256(secret, int(timestamp), payload)
    is_match = hmac.compare_digest(expected, provided_signature.strip().lower())
    return {
        "valid": is_match,
        "reason": "VALID" if is_match else "INVALID_SIGNATURE",
        "age_sec": age,
        "replay_window_sec": replay_window_sec,
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        f"# Webhook Security & Replay Audit: `{report['webhook_name']}`",
        "",
        f"- **Webhook Trust Score:** **{s['trust_score']} / 100** (`{s['verdict']}`)",
        f"- **Total Findings:** {s['total_findings']} (`{s['critical_findings']}` Critical)",
        "",
        "## Findings",
        "",
        "| Rule | Severity | Issue | Evidence | Remediation |",
        "| :--- | :---: | :--- | :--- | :--- |",
    ]
    if not report["findings"]:
        lines.append("| — | — | All webhook security controls verified | Clean contract | Hardened HMAC, replay window, SSRF, and idempotency posture. |")
    else:
        for f in report["findings"]:
            lines.append(f"| `{f['rule_id']}` | {f['severity']} | {f['title']} | `{f['evidence']}` | {f['remediation']} |")
    return "\n".join(lines) + "\n"


def build_hardened_contract() -> Dict[str, Any]:
    return {
        "webhook_name": "billing-events-v2",
        "target_url": "https://webhooks.acme.example/v2/billing",
        "signature_algorithm": "HMAC-SHA256",
        "constant_time_compare": True,
        "replay_window_sec": 300,
        "ssrf_private_ip_blocked": True,
        "idempotency_dedupe_enabled": True,
        "dedupe_ttl_hours": 72,
        "max_retries": 5,
        "dead_letter_queue_enabled": True,
        "dual_secret_rotation": True,
        "max_payload_kb": 256,
    }


def run_self_test() -> int:
    print("[-] Running Webhook Security, HMAC Replay & Idempotency Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Hardened Webhook Contract -> WEBHOOK_HARDENED (100/100)
        good = build_hardened_contract()
        c_file = tmp_dir / "contract.json"
        c_file.write_text(json.dumps(good, indent=2), encoding="utf-8")
        good_rep = audit_contract(good)
        assert good_rep["summary"]["verdict"] == "WEBHOOK_HARDENED" and good_rep["summary"]["trust_score"] == 100
        print("  [1] Hardened Webhook Contract   : PASS (Score: 100, Verdict: WEBHOOK_HARDENED)")

        # Test 2: Unsafe SSRF + Replay + No-HMAC Contract -> UNSAFE_WEBHOOK triggering WHK-001..WHK-006
        bad = {
            "webhook_name": "insecure-hook",
            "target_url": "http://169.254.169.254/latest/meta-data",
            "signature_algorithm": "MD5",
            "constant_time_compare": False,
            "replay_window_sec": 3600,
            "ssrf_private_ip_blocked": False,
            "idempotency_dedupe_enabled": False,
            "dedupe_ttl_hours": 0,
            "max_retries": 50,
            "dead_letter_queue_enabled": False,
            "dual_secret_rotation": False,
            "max_payload_kb": 5000,
        }
        bad_rep = audit_contract(bad)
        rules = {f["rule_id"] for f in bad_rep["findings"]}
        assert bad_rep["summary"]["verdict"] == "UNSAFE_WEBHOOK"
        assert {"WHK-001", "WHK-002", "WHK-003", "WHK-004", "WHK-005", "WHK-006"}.issubset(rules)
        print(f"  [2] Unsafe Webhook & SSRF Gate  : PASS (Score: {bad_rep['summary']['trust_score']}, Rules: {sorted(rules)})")

        # Test 3: Live Constant-Time HMAC-SHA256 + Replay Window Verification
        test_secret = "unit_test_signing_key_only"
        payload = '{"event":"invoice.paid","id":"evt_99"}'
        ts = 1766820000
        sig = compute_hmac_sha256(test_secret, ts, payload)
        ok_v = verify_webhook_signature(test_secret, ts, payload, sig, now_ts=ts + 45)
        tampered_v = verify_webhook_signature(test_secret, ts, payload + "x", sig, now_ts=ts + 45)
        expired_v = verify_webhook_signature(test_secret, ts, payload, sig, now_ts=ts + 600)
        assert ok_v["valid"] is True and ok_v["reason"] == "VALID"
        assert tampered_v["valid"] is False and tampered_v["reason"] == "INVALID_SIGNATURE"
        assert expired_v["valid"] is False and expired_v["reason"] == "REPLAY_EXPIRED"
        print("  [3] HMAC-SHA256 & Replay Guard  : PASS (VALID / INVALID_SIGNATURE / REPLAY_EXPIRED)")

        # Test 4: Markdown Audit Report Generation
        md = render_markdown(bad_rep)
        assert "WHK-003" in md and "UNSAFE_WEBHOOK" in md
        print(f"  [4] Markdown Security Report    : PASS ({len(md.splitlines())} lines)")

        # Test 5: Safe Path Verification
        assert _ensure_safe_file(c_file).name == "contract.json"
        print("  [5] Path Safety & Clean TempDir : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="webhook-security-auditor",
        description="Zero-dependency offline Webhook Security, HMAC Replay & Idempotency Contract Auditor.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-contract", help="Scaffold a hardened webhook contract.json")
    p_init.add_argument("--out", required=True, help="Output JSON file path")

    p_aud = sub.add_parser("audit-contract", help="Audit a webhook contract against WHK-001..WHK-006")
    p_aud.add_argument("--contract", required=True, help="Path to contract.json")
    p_aud.add_argument("--out", help="Optional JSON report output path")
    p_aud.add_argument("--md", help="Optional Markdown report output path")

    p_ver = sub.add_parser("verify-signature", help="Verify HMAC-SHA256 signature and timestamp replay window")
    p_ver.add_argument("--payload", required=True, help="Raw webhook JSON payload string")
    p_ver.add_argument("--timestamp", type=int, required=True, help="Signed Unix timestamp")
    p_ver.add_argument("--signature", required=True, help="Hex HMAC-SHA256 signature")
    p_ver.add_argument("--secret", required=True, help="Signing secret")
    p_ver.add_argument("--now", type=int, help="Optional current Unix timestamp for deterministic testing")
    p_ver.add_argument("--window", type=int, default=300, help="Replay window in seconds (default 300)")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-contract":
        out_p = pathlib.Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(build_hardened_contract(), indent=2), encoding="utf-8")
        print(f"[+] Created hardened webhook contract: {out_p}")
        return 0

    if args.command == "audit-contract":
        c_data = json.loads(_ensure_safe_file(pathlib.Path(args.contract)).read_text(encoding="utf-8"))
        rep = audit_contract(c_data)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(rep), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] != "UNSAFE_WEBHOOK" else 1

    if args.command == "verify-signature":
        res = verify_webhook_signature(
            args.secret, args.timestamp, args.payload, args.signature, now_ts=args.now, replay_window_sec=args.window
        )
        print(json.dumps(res, indent=2))
        return 0 if res["valid"] else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
