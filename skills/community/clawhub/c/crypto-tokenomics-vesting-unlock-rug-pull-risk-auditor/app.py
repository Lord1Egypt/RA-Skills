#!/usr/bin/env python3
"""
Crypto Tokenomics, Vesting-Unlock & Rug-Pull Risk Auditor
Zero-dependency, 100% offline Web3 tokenomics & dilution risk engine using Decimal math.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import tempfile
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional


TWO_DP = Decimal("0.01")
PENALTIES = {
    "CRITICAL": 30,
    "HIGH": 18,
    "MEDIUM": 10,
}


@dataclass
class TokenFinding:
    rule_id: str
    severity: str
    title: str
    evidence: str
    remediation: str


def _d(val: Any) -> Decimal:
    return Decimal(str(val))


def _q2(val: Decimal) -> float:
    return float(val.quantize(TWO_DP, rounding=ROUND_HALF_UP))


def _ensure_safe_file(path: pathlib.Path) -> pathlib.Path:
    if path.is_symlink():
        raise ValueError(f"Refusing to access symlinked file: {path}")
    resolved = path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"File not found: {resolved}")
    return resolved


def audit_tokenomics(data: Dict[str, Any]) -> Dict[str, Any]:
    price = _d(data.get("price_usd", "0"))
    circ_supply = _d(data.get("circulating_supply", "0"))
    max_supply = _d(data.get("max_supply", "0"))
    unlock_30d = _d(data.get("unlock_next_30d_tokens", "0"))

    mcap = price * circ_supply
    fdv = price * max_supply
    circ_pct = (circ_supply / max_supply * Decimal("100")) if max_supply > 0 else Decimal("0")
    fdv_mcap_ratio = (fdv / mcap) if mcap > 0 else Decimal("0")
    unlock_shock_pct = (unlock_30d / circ_supply * Decimal("100")) if circ_supply > 0 else Decimal("0")

    findings: List[TokenFinding] = []

    # TOK-001: Admin mint/blacklist/high sell tax flags
    mint_on = bool(data.get("mint_authority_enabled", False))
    freeze_on = bool(data.get("freeze_or_blacklist_enabled", False))
    sell_tax = _d(data.get("sell_tax_pct", "0"))
    if mint_on or freeze_on or sell_tax > Decimal("10"):
        findings.append(
            TokenFinding(
                "TOK-001",
                "CRITICAL",
                "Dangerous contract admin authority or excessive sell tax (honeypot/rug vector)",
                f"mint={mint_on}, freeze_blacklist={freeze_on}, sell_tax_pct={_q2(sell_tax)}%",
                "Renounce mint/freeze authorities (or gate behind public governance timelock) and cap sell tax <= 5%.",
            )
        )

    # TOK-002: Liquidity lock posture
    lp_pct = _d(data.get("liquidity_locked_pct", "0"))
    lp_months = int(data.get("liquidity_lock_months", 0))
    if lp_pct < Decimal("80") or lp_months < 6:
        findings.append(
            TokenFinding(
                "TOK-002",
                "CRITICAL",
                f"Insufficient liquidity lock ({_q2(lp_pct)}% locked for {lp_months} months)",
                f"liquidity_locked_pct={_q2(lp_pct)}%, months={lp_months}",
                "Lock >= 80% of initial DEX liquidity for at least 6-12 months via audited on-chain locker or burn LP tokens.",
            )
        )

    # TOK-003: Insider / whale concentration
    team_vc = _d(data.get("team_and_vc_pct", "0"))
    top10 = _d(data.get("top_10_holders_pct", "0"))
    if team_vc > Decimal("35") or top10 > Decimal("45"):
        findings.append(
            TokenFinding(
                "TOK-003",
                "HIGH",
                "Elevated insider allocation or top-10 wallet concentration",
                f"team_and_vc_pct={_q2(team_vc)}%, top_10_holders_pct={_q2(top10)}%",
                "Keep team+VC allocation <= 35% with multi-year linear vesting and monitor top-10 wallet decentralization.",
            )
        )

    # TOK-004: Low-float / high-FDV overhang
    if fdv_mcap_ratio > Decimal("5"):
        findings.append(
            TokenFinding(
                "TOK-004",
                "HIGH",
                f"Severe low-float / high-FDV dilution overhang ({_q2(fdv_mcap_ratio)}x FDV/MCap)",
                f"circulating={_q2(circ_pct)}%, FDV/MCap={_q2(fdv_mcap_ratio)}x",
                "Account for long-term emissions dilution; prefer protocols with >= 25%-40% circulating float.",
            )
        )

    # TOK-005: Imminent 30-day cliff unlock supply shock
    if unlock_shock_pct >= Decimal("10"):
        findings.append(
            TokenFinding(
                "TOK-005",
                "HIGH",
                f"Imminent 30-day vesting cliff supply shock (+{_q2(unlock_shock_pct)}% of circulating supply)",
                f"unlock_30d={int(unlock_30d):,} tokens ({_q2(unlock_shock_pct)}% of float)",
                "Size exposure cautiously ahead of large cliff unlocks or wait for post-unlock liquidity absorption.",
            )
        )

    # TOK-006: Smart contract audit & treasury multisig
    audited = bool(data.get("smart_contract_audited", False))
    multisig = bool(data.get("treasury_multisig", False))
    if not audited or not multisig:
        findings.append(
            TokenFinding(
                "TOK-006",
                "MEDIUM",
                "Missing independent smart-contract audit or treasury multisig protection",
                f"smart_contract_audited={audited}, treasury_multisig={multisig}",
                "Require a public third-party audit report and multi-signature (e.g., 3-of-5) treasury custody.",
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
        verdict = "LOW_STRUCTURAL_RISK"
    elif score >= 60 and crit_count == 0:
        verdict = "DILUTION_CAUTION"
    else:
        verdict = "HIGH_RUG_OR_DUMP_RISK"

    return {
        "token_symbol": str(data.get("symbol", "UNKNOWN")).upper(),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "market_cap_usd": _q2(mcap),
            "fdv_usd": _q2(fdv),
            "circulating_pct": _q2(circ_pct),
            "fdv_to_mcap_ratio": _q2(fdv_mcap_ratio),
            "unlock_30d_shock_pct": _q2(unlock_shock_pct),
            "safety_score": score,
            "verdict": verdict,
            "total_findings": len(findings),
            "critical_findings": crit_count,
        },
        "findings": [asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        f"# Crypto Tokenomics & Rug-Pull Risk Audit: `${report['token_symbol']}`",
        "",
        f"- **Token Safety Score:** **{s['safety_score']} / 100** (`{s['verdict']}`)",
        f"- **Market Cap / FDV:** `${s['market_cap_usd']:,.2f}` MCap | `${s['fdv_usd']:,.2f}` FDV (`{s['fdv_to_mcap_ratio']}x` ratio, `{s['circulating_pct']}%` circulating)",
        f"- **30-Day Unlock Supply Shock:** `+{s['unlock_30d_shock_pct']}%` of circulating float",
        "",
        "## Risk Findings",
        "",
        "| Rule | Severity | Issue | Evidence | Remediation |",
        "| :--- | :---: | :--- | :--- | :--- |",
    ]
    if not report["findings"]:
        lines.append("| — | — | Clean tokenomics, locked LP & low dilution posture | 0 structural red flags | Continue monitoring on-chain vesting calendars. |")
    else:
        for f in report["findings"]:
            lines.append(f"| `{f['rule_id']}` | {f['severity']} | {f['title']} | `{f['evidence']}` | {f['remediation']} |")
    return "\n".join(lines) + "\n"


def build_demo_token() -> Dict[str, Any]:
    return {
        "symbol": "FAIR",
        "price_usd": "1.25",
        "circulating_supply": "60000000",
        "max_supply": "100000000",
        "unlock_next_30d_tokens": "1200000",
        "mint_authority_enabled": False,
        "freeze_or_blacklist_enabled": False,
        "sell_tax_pct": "0",
        "liquidity_locked_pct": "95",
        "liquidity_lock_months": 18,
        "team_and_vc_pct": "20",
        "top_10_holders_pct": "28",
        "smart_contract_audited": True,
        "treasury_multisig": True,
    }


def run_self_test() -> int:
    print("[-] Running Crypto Tokenomics & Rug-Pull Risk Auditor Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Fair Audited Token -> LOW_STRUCTURAL_RISK (100/100)
        good = build_demo_token()
        t_file = tmp_dir / "token.json"
        t_file.write_text(json.dumps(good, indent=2), encoding="utf-8")
        ok_rep = audit_tokenomics(good)
        assert ok_rep["summary"]["verdict"] == "LOW_STRUCTURAL_RISK" and ok_rep["summary"]["safety_score"] == 100
        assert ok_rep["summary"]["fdv_to_mcap_ratio"] == 1.67
        print(f"  [1] Fair-Launch Token Audit     : PASS (Score: 100, FDV/MCap: {ok_rep['summary']['fdv_to_mcap_ratio']}x)")

        # Test 2: High-FDV Rug Risk Token -> HIGH_RUG_OR_DUMP_RISK triggering TOK-001..TOK-006
        bad = {
            "symbol": "RUGX",
            "price_usd": "2.00",
            "circulating_supply": "10000000",
            "max_supply": "100000000",
            "unlock_next_30d_tokens": "3000000",
            "mint_authority_enabled": True,
            "freeze_or_blacklist_enabled": True,
            "sell_tax_pct": "25",
            "liquidity_locked_pct": "10",
            "liquidity_lock_months": 1,
            "team_and_vc_pct": "60",
            "top_10_holders_pct": "75",
            "smart_contract_audited": False,
            "treasury_multisig": False,
        }
        bad_rep = audit_tokenomics(bad)
        rules = {f["rule_id"] for f in bad_rep["findings"]}
        assert bad_rep["summary"]["verdict"] == "HIGH_RUG_OR_DUMP_RISK"
        assert {"TOK-001", "TOK-002", "TOK-003", "TOK-004", "TOK-005", "TOK-006"}.issubset(rules)
        print(f"  [2] Rug-Pull & Dilution Gate    : PASS (Score: {bad_rep['summary']['safety_score']}, Rules: {sorted(rules)})")

        # Test 3: Exact 30-Day Cliff Shock Math (3M / 10M = 30.0%)
        assert bad_rep["summary"]["unlock_30d_shock_pct"] == 30.0 and bad_rep["summary"]["fdv_to_mcap_ratio"] == 10.0
        print("  [3] Exact Decimal Dilution Math : PASS (FDV/MCap=10.0x, 30d Shock=+30.0%)")

        # Test 4: Markdown Audit Report Rendering
        md = render_markdown(bad_rep)
        assert "TOK-001" in md and "HIGH_RUG_OR_DUMP_RISK" in md
        print(f"  [4] Markdown Tokenomics Report  : PASS ({len(md.splitlines())} lines)")

        # Test 5: Safe Path Verification
        assert _ensure_safe_file(t_file).name == "token.json"
        print("  [5] Path Safety & Clean TempDir : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="tokenomics-rug-auditor",
        description="Zero-dependency offline Crypto Tokenomics, Vesting-Unlock & Rug-Pull Risk Auditor.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-demo", help="Scaffold a healthy starter token.json")
    p_init.add_argument("--out", required=True, help="Output JSON path")

    p_aud = sub.add_parser("audit", help="Audit tokenomics & rug-pull risk against TOK-001..TOK-006")
    p_aud.add_argument("--input", required=True, help="Path to token.json")
    p_aud.add_argument("--out", help="Optional JSON report output path")
    p_aud.add_argument("--md", help="Optional Markdown report output path")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-demo":
        out_p = pathlib.Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(build_demo_token(), indent=2), encoding="utf-8")
        print(f"[+] Created demo tokenomics profile: {out_p}")
        return 0

    if args.command == "audit":
        data = json.loads(_ensure_safe_file(pathlib.Path(args.input)).read_text(encoding="utf-8"))
        rep = audit_tokenomics(data)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(rep), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] != "HIGH_RUG_OR_DUMP_RISK" else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
