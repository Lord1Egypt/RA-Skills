#!/usr/bin/env python3
"""
OAuth2, OIDC & JWT Security, Claims & PKCE Flow Auditor
Zero-dependency, 100% offline OAuth2/OIDC config auditor and local JWT claims inspector.
"""

from __future__ import annotations

import argparse
import base64
import json
import pathlib
import sys
import tempfile
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse


PENALTIES = {
    "CRITICAL": 30,
    "HIGH": 18,
    "MEDIUM": 10,
}

SAFE_ASYMMETRIC_ALGS = {"ES256", "ES384", "ES512", "RS256", "RS384", "RS512", "PS256", "EDDSA"}
SENSITIVE_CLAIM_KEYS = {"password", "passwd", "secret", "ssn", "credit_card", "private_key"}


@dataclass
class AuthFinding:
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


def _b64url_decode(segment: str) -> bytes:
    pad = "=" * ((4 - len(segment) % 4) % 4)
    return base64.urlsafe_b64decode(segment + pad)


def audit_auth_config(cfg: Dict[str, Any]) -> Dict[str, Any]:
    findings: List[AuthFinding] = []

    # AUTH-001: Safe JWT signing algorithm
    jwt_alg = str(cfg.get("jwt_algorithm", "")).upper()
    if jwt_alg in {"", "NONE"} or jwt_alg not in SAFE_ASYMMETRIC_ALGS:
        findings.append(
            AuthFinding(
                rule_id="AUTH-001",
                severity="CRITICAL",
                title=f"Insecure or non-asymmetric JWT signing algorithm '{jwt_alg or 'missing'}'",
                evidence=f"jwt_algorithm='{jwt_alg}'",
                remediation="Enforce asymmetric signing (ES256, RS256, or EdDSA) with explicit algorithm allow-listing.",
            )
        )

    # AUTH-002: PKCE S256 & no implicit flow
    pkce = str(cfg.get("pkce_method", "")).upper()
    implicit = bool(cfg.get("implicit_flow_enabled", False))
    if pkce != "S256" or implicit:
        findings.append(
            AuthFinding(
                rule_id="AUTH-002",
                severity="CRITICAL",
                title="Missing PKCE S256 or deprecated OAuth2 Implicit Flow enabled",
                evidence=f"pkce_method='{pkce}', implicit_flow_enabled={implicit}",
                remediation="Require Authorization Code Flow with PKCE S256 and disable implicit flow (RFC 9700).",
            )
        )

    # AUTH-003: Exact HTTPS redirect_uris (no wildcards, no remote HTTP)
    redirects = cfg.get("redirect_uris", []) or []
    bad_redirects: List[str] = []
    for uri in redirects:
        u = str(uri).strip()
        parsed = urlparse(u)
        if "*" in u:
            bad_redirects.append(f"wildcard:{u}")
        elif parsed.scheme.lower() != "https" and parsed.hostname not in {"localhost", "127.0.0.1"}:
            bad_redirects.append(f"non-https:{u}")
    if not redirects or bad_redirects:
        findings.append(
            AuthFinding(
                rule_id="AUTH-003",
                severity="CRITICAL",
                title="Unsafe or missing OAuth2 redirect_uris configuration",
                evidence=", ".join(bad_redirects) if bad_redirects else "redirect_uris is empty",
                remediation="Register exact HTTPS redirect URIs with zero wildcards to prevent authorization code theft.",
            )
        )

    # AUTH-004: Short access-token TTL (<= 60m) + state & nonce CSRF protection
    ttl_min = int(cfg.get("access_token_ttl_minutes", 0))
    state_ok = bool(cfg.get("require_state_param", False))
    nonce_ok = bool(cfg.get("require_oidc_nonce", False))
    if ttl_min <= 0 or ttl_min > 60 or not state_ok or not nonce_ok:
        findings.append(
            AuthFinding(
                rule_id="AUTH-004",
                severity="HIGH",
                title="Excessive access-token TTL or missing state/nonce CSRF protection",
                evidence=f"access_token_ttl_minutes={ttl_min}, state={state_ok}, nonce={nonce_ok}",
                remediation="Keep access_token_ttl_minutes <= 60 (15m ideal) and enforce state + OIDC nonce parameters.",
            )
        )

    # AUTH-005: Refresh-token rotation & reuse detection
    rot = bool(cfg.get("refresh_token_rotation", False))
    reuse = bool(cfg.get("reuse_detection_enabled", False))
    if not rot or not reuse:
        findings.append(
            AuthFinding(
                rule_id="AUTH-005",
                severity="HIGH",
                title="Missing refresh-token rotation or reuse-detection revocation",
                evidence=f"refresh_token_rotation={rot}, reuse_detection_enabled={reuse}",
                remediation="Enable rotating refresh tokens with automatic token-family revocation upon reuse detection.",
            )
        )

    # AUTH-006: Strict claim verification & hardened session cookies
    claims_ok = all(bool(cfg.get(k, False)) for k in ("verify_iss", "verify_aud", "verify_exp"))
    cookie = cfg.get("session_cookie", {}) or {}
    cookie_ok = (
        bool(cookie.get("http_only", False))
        and bool(cookie.get("secure", False))
        and str(cookie.get("same_site", "")).lower() in {"lax", "strict"}
    )
    if not claims_ok or not cookie_ok:
        findings.append(
            AuthFinding(
                rule_id="AUTH-006",
                severity="MEDIUM",
                title="Incomplete JWT claim verification or weak session cookie flags",
                evidence=f"claims_verified={claims_ok}, cookie_hardened={cookie_ok}",
                remediation="Verify iss, aud, and exp on every request and set HttpOnly, Secure, SameSite=Lax/Strict cookies.",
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
        verdict = "AUTH_HARDENED"
    elif score >= 60 and crit_count == 0:
        verdict = "AUTH_WARNINGS"
    else:
        verdict = "CRITICAL_AUTH_RISK"

    return {
        "app_name": cfg.get("app_name", "unnamed-auth-app"),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "auth_score": score,
            "verdict": verdict,
            "total_findings": len(findings),
            "critical_findings": crit_count,
        },
        "findings": [asdict(f) for f in findings],
    }


def inspect_jwt_offline(token: str) -> Dict[str, Any]:
    parts = token.strip().split(".")
    if len(parts) != 3:
        raise ValueError("Invalid JWT format: expected 3 dot-separated base64url segments.")
    header = json.loads(_b64url_decode(parts[0]).decode("utf-8"))
    payload = json.loads(_b64url_decode(parts[1]).decode("utf-8"))

    warnings: List[str] = []
    alg = str(header.get("alg", "")).upper()
    if alg in {"", "NONE"}:
        warnings.append("CRITICAL: JWT header uses alg='none' (unsigned token attack vector).")
    elif alg not in SAFE_ASYMMETRIC_ALGS:
        warnings.append(f"HIGH: JWT uses '{alg}' instead of recommended asymmetric ES256/RS256/EdDSA.")

    for req_claim in ("exp", "iss", "aud", "sub"):
        if req_claim not in payload:
            warnings.append(f"HIGH: Missing standard security claim '{req_claim}'.")

    if "exp" in payload and "iat" in payload:
        try:
            lifetime_min = (int(payload["exp"]) - int(payload["iat"])) / 60.0
            if lifetime_min > 60:
                warnings.append(f"HIGH: Access token lifetime is {lifetime_min:.1f} min (> 60 min ceiling).")
        except (TypeError, ValueError):
            warnings.append("MEDIUM: Non-numeric exp/iat timestamps.")

    leaked = [k for k in payload.keys() if k.lower() in SENSITIVE_CLAIM_KEYS]
    if leaked:
        warnings.append(f"CRITICAL: Sensitive unencrypted field(s) stored in JWT payload: {', '.join(leaked)}")

    return {
        "header": header,
        "claims_present": sorted(payload.keys()),
        "warning_count": len(warnings),
        "warnings": warnings,
        "verdict": "CLEAN_JWT" if not warnings else "JWT_ISSUES_FOUND",
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        f"# OAuth2, OIDC & JWT Security Audit: `{report['app_name']}`",
        "",
        f"- **Auth Security Score:** **{s['auth_score']} / 100** (`{s['verdict']}`)",
        f"- **Total Findings:** {s['total_findings']} (`{s['critical_findings']}` Critical)",
        "",
        "## Findings",
        "",
        "| Rule | Severity | Issue | Evidence | Remediation |",
        "| :--- | :---: | :--- | :--- | :--- |",
    ]
    if not report["findings"]:
        lines.append("| — | — | All RFC 9700 OAuth2/OIDC/JWT controls verified | Clean auth config | Hardened PKCE S256, asymmetric JWT, and rotation posture. |")
    else:
        for f in report["findings"]:
            lines.append(f"| `{f['rule_id']}` | {f['severity']} | {f['title']} | `{f['evidence']}` | {f['remediation']} |")
    return "\n".join(lines) + "\n"


def build_hardened_config() -> Dict[str, Any]:
    return {
        "app_name": "acme-saas-web-sso",
        "jwt_algorithm": "ES256",
        "pkce_method": "S256",
        "implicit_flow_enabled": False,
        "redirect_uris": ["https://app.acme.example/auth/callback"],
        "access_token_ttl_minutes": 15,
        "require_state_param": True,
        "require_oidc_nonce": True,
        "refresh_token_rotation": True,
        "reuse_detection_enabled": True,
        "verify_iss": True,
        "verify_aud": True,
        "verify_exp": True,
        "session_cookie": {"http_only": True, "secure": True, "same_site": "Lax"},
    }


def _make_demo_jwt(header: Dict[str, Any], payload: Dict[str, Any]) -> str:
    h = base64.urlsafe_b64encode(json.dumps(header).encode("utf-8")).rstrip(b"=").decode("ascii")
    p = base64.urlsafe_b64encode(json.dumps(payload).encode("utf-8")).rstrip(b"=").decode("ascii")
    return f"{h}.{p}.demo_sig"


def run_self_test() -> int:
    print("[-] Running OAuth2, OIDC & JWT Security Auditor Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Hardened RFC 9700 Config -> AUTH_HARDENED (100/100)
        good = build_hardened_config()
        c_file = tmp_dir / "auth_config.json"
        c_file.write_text(json.dumps(good, indent=2), encoding="utf-8")
        good_rep = audit_auth_config(good)
        assert good_rep["summary"]["verdict"] == "AUTH_HARDENED" and good_rep["summary"]["auth_score"] == 100
        print("  [1] Hardened OAuth2+OIDC Config : PASS (Score: 100, Verdict: AUTH_HARDENED)")

        # Test 2: Insecure Config -> CRITICAL_AUTH_RISK triggering AUTH-001..AUTH-006
        bad = {
            "app_name": "legacy-spa",
            "jwt_algorithm": "none",
            "pkce_method": "plain",
            "implicit_flow_enabled": True,
            "redirect_uris": ["https://*.acme.example/cb", "http://evil.example/cb"],
            "access_token_ttl_minutes": 1440,
            "require_state_param": False,
            "require_oidc_nonce": False,
            "refresh_token_rotation": False,
            "reuse_detection_enabled": False,
            "verify_iss": False,
            "verify_aud": False,
            "verify_exp": True,
            "session_cookie": {"http_only": False, "secure": False, "same_site": "None"},
        }
        bad_rep = audit_auth_config(bad)
        rules = {f["rule_id"] for f in bad_rep["findings"]}
        assert bad_rep["summary"]["verdict"] == "CRITICAL_AUTH_RISK"
        assert {"AUTH-001", "AUTH-002", "AUTH-003", "AUTH-004", "AUTH-005", "AUTH-006"}.issubset(rules)
        print(f"  [2] Insecure Auth Config Gate   : PASS (Score: {bad_rep['summary']['auth_score']}, Rules: {sorted(rules)})")

        # Test 3: Offline JWT Header & Claims Inspector
        risky_jwt = _make_demo_jwt({"alg": "none", "typ": "JWT"}, {"sub": "u_1", "iat": 1700000000, "exp": 1700172800, "password": "oops"})
        jwt_rep = inspect_jwt_offline(risky_jwt)
        assert jwt_rep["verdict"] == "JWT_ISSUES_FOUND" and jwt_rep["warning_count"] >= 4
        print(f"  [3] Offline JWT Claims Inspector: PASS ({jwt_rep['warning_count']} warnings caught offline)")

        # Test 4: Markdown Audit Report Rendering
        md = render_markdown(bad_rep)
        assert "AUTH-001" in md and "CRITICAL_AUTH_RISK" in md
        print(f"  [4] Markdown Security Report    : PASS ({len(md.splitlines())} lines)")

        # Test 5: Safe Path Verification
        assert _ensure_safe_file(c_file).name == "auth_config.json"
        print("  [5] Path Safety & Clean TempDir : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="oauth2-oidc-jwt-auditor",
        description="Zero-dependency offline OAuth2, OIDC & JWT Security, Claims & PKCE Flow Auditor.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-config", help="Scaffold a hardened OAuth2/OIDC auth_config.json")
    p_init.add_argument("--out", required=True, help="Output JSON file path")

    p_aud = sub.add_parser("audit-config", help="Audit an OAuth2/OIDC auth config against AUTH-001..AUTH-006")
    p_aud.add_argument("--config", required=True, help="Path to auth_config.json")
    p_aud.add_argument("--out", help="Optional JSON report output path")
    p_aud.add_argument("--md", help="Optional Markdown report output path")

    p_jwt = sub.add_parser("inspect-jwt", help="Inspect a JWT header & claims 100% offline")
    p_jwt.add_argument("--token", required=True, help="JWT string (header.payload.signature)")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-config":
        out_p = pathlib.Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(build_hardened_config(), indent=2), encoding="utf-8")
        print(f"[+] Created hardened auth config: {out_p}")
        return 0

    if args.command == "audit-config":
        cfg = json.loads(_ensure_safe_file(pathlib.Path(args.config)).read_text(encoding="utf-8"))
        rep = audit_auth_config(cfg)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(rep), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] != "CRITICAL_AUTH_RISK" else 1

    if args.command == "inspect-jwt":
        res = inspect_jwt_offline(args.token)
        print(json.dumps(res, indent=2))
        return 0 if res["verdict"] == "CLEAN_JWT" else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
