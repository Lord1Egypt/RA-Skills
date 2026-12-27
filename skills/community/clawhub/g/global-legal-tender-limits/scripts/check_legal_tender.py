#!/usr/bin/env python3
"""Offline statutory legal tender & cash AML ceiling validator (Python 3 stdlib only, zero network)."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _to_dec(value: str | int | float | Decimal) -> Decimal:
    return Decimal(str(value))


def _fmt_dec(value: Decimal) -> str:
    text = format(value.normalize(), "f")
    return "0" if text in ("-0", "") else text


def _load_csv(filename: str) -> list[dict[str, str]]:
    with (DATA_DIR / filename).open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _load_json(filename: str) -> Any:
    with (DATA_DIR / filename).open("r", encoding="utf-8") as f:
        return json.load(f)


def _find_policy(jurisdiction_code: str, currency_code: str, inherited_from: str | None) -> dict[str, str] | None:
    policies = _load_csv("cash_acceptance_policies.csv")
    for row in policies:
        if row["jurisdiction_code"] == jurisdiction_code and row["currency_code"] == currency_code:
            return row
    if inherited_from:
        for row in policies:
            if row["jurisdiction_code"] == inherited_from and row["currency_code"] == currency_code:
                return row
    return None


def _build_policy_advisory(pol: dict[str, str] | None, total_amount: Decimal | None, currency_code: str) -> dict[str, Any] | None:
    if not pol:
        return None
    aml_raw = pol["aml_cash_limit_amount"].strip()
    aml_cur = pol["aml_cash_limit_currency"].strip()
    aml_op = pol["aml_cash_limit_operator"].strip()
    ret_raw = pol["retail_cash_mandatory_cap_amount"].strip()
    ret_cur = pol["retail_cash_mandatory_cap_currency"].strip()

    exceeds_aml = False
    if total_amount is not None and aml_raw and aml_cur == currency_code:
        aml_dec = _to_dec(aml_raw)
        exceeds_aml = (total_amount >= aml_dec) if aml_op == "lt" else (total_amount > aml_dec)

    exceeds_ret = False
    if total_amount is not None and ret_raw and ret_cur == currency_code:
        exceeds_ret = total_amount > _to_dec(ret_raw)

    return {
        "policy_jurisdiction_code": pol["jurisdiction_code"],
        "policy_status": pol["policy_status"],
        "retail_cash_mandatory": pol["retail_cash_mandatory"],
        "retail_cash_mandatory_cap_amount": _fmt_dec(_to_dec(ret_raw)) if ret_raw else None,
        "retail_cash_mandatory_cap_currency": ret_cur or None,
        "exceeds_retail_mandatory_cap": exceeds_ret if total_amount is not None else None,
        "aml_cash_limit_amount": _fmt_dec(_to_dec(aml_raw)) if aml_raw else None,
        "aml_cash_limit_currency": aml_cur or None,
        "aml_cash_limit_operator": aml_op or None,
        "aml_cash_limit_scope": pol["aml_cash_limit_scope"] or None,
        "exceeds_aml_cash_limit": exceeds_aml if total_amount is not None else None,
        "effective_date": pol["effective_date"] or None,
        "legal_basis": pol["legal_basis"] or None,
        "source_url": pol["source_url"] or None,
    }


def lookup(jurisdiction_code: str, currency_code: str | None = None) -> dict[str, Any]:
    j_code = jurisdiction_code.upper()
    c_code = currency_code.upper() if currency_code else None
    rows = [
        r for r in _load_csv("legal_tender_effective.csv")
        if r["jurisdiction_code"] == j_code and (c_code is None or r["currency_code"] == c_code)
    ]
    countries = _load_json("countries.json")
    country_meta = next((c for c in countries if c.get("code") == j_code), None)
    subdivs = sorted([c["code"] for c in countries if c.get("parent_code") == j_code and c.get("is_subdivision")])

    if not rows:
        mappings = [
            m for m in _load_json("country_currencies.json")
            if m.get("jurisdiction_code") == j_code and (c_code is None or m.get("currency_code") == c_code)
        ]
        return {
            "jurisdiction_code": j_code,
            "currency_code": c_code,
            "country": country_meta,
            "subdivisions": subdivs,
            "currency_mappings": mappings,
            "rules": [],
            "policy_advisory": _build_policy_advisory(_find_policy(j_code, c_code, None), None, c_code) if c_code else None,
        }

    inherited_from = rows[0]["inherited_from_code"] or None
    cur_for_policy = c_code or rows[0]["currency_code"]
    pol = _find_policy(j_code, cur_for_policy, inherited_from)
    return {
        "jurisdiction_code": j_code,
        "jurisdiction_name_en": rows[0]["jurisdiction_name_en"],
        "jurisdiction_name_zh": rows[0]["jurisdiction_name_zh"],
        "currency_code": cur_for_policy,
        "rule_origin": rows[0]["rule_origin"],
        "inherited_from_code": inherited_from,
        "rule_count": len(rows),
        "rules": [
            {
                "instrument_type": r["instrument_type"],
                "denomination": r["denomination"],
                "denomination_label": r["denomination_label"],
                "circulation_status": r["circulation_status"],
                "limit_type": r["limit_type"],
                "limit_scope": r["limit_scope"],
                "limit_group": r["limit_group"] or None,
                "limit_value": r["limit_value"] or None,
                "limit_unit": r["limit_unit"] or None,
                "legal_basis": r["legal_basis"],
                "effective_date": r["effective_date"] or None,
            }
            for r in rows
        ],
        "policy_advisory": _build_policy_advisory(pol, None, cur_for_policy),
    }


def check_payment(
    jurisdiction_code: str,
    currency_code: str,
    items: list[tuple[str, Decimal, int]],
    circulating_only: bool = False,
    include_policy: bool = False,
) -> dict[str, Any]:
    j_code = jurisdiction_code.upper()
    c_code = currency_code.upper()
    if not items:
        return {
            "valid": False,
            "jurisdiction_code": j_code,
            "currency_code": c_code,
            "total_amount": "0",
            "violations": [{"code": "EMPTY_PAYMENT", "message": "Payment must contain at least one banknote or coin item."}],
            "warnings": [],
        }

    rows = [
        r for r in _load_csv("legal_tender_effective.csv")
        if r["jurisdiction_code"] == j_code and r["currency_code"] == c_code
    ]
    if not rows:
        countries = _load_json("countries.json")
        subdivs = sorted([c["code"] for c in countries if c.get("parent_code") == j_code and c.get("is_subdivision")])
        cc_row = next(
            (m for m in _load_json("country_currencies.json") if m.get("jurisdiction_code") == j_code and m.get("currency_code") == c_code),
            None,
        )
        if subdivs:
            violation = {
                "code": "NO_RULES_FOUND",
                "subdivisions": subdivs,
                "message": f"Rules for ({j_code}, {c_code}) diverge at subdivision level. Query one of: {', '.join(subdivs)}.",
            }
        elif cc_row and cc_row.get("tender_status") == "customary_tender":
            violation = {
                "code": "NO_RULES_FOUND",
                "tender_status": "customary_tender",
                "message": f"({j_code}, {c_code}) is recorded as 'customary_tender' (not statutory legal tender).",
            }
        else:
            violation = {"code": "NO_RULES_FOUND", "message": f"No direct or inherited rules found for ({j_code}, {c_code})."}
        return {
            "valid": False,
            "jurisdiction_code": j_code,
            "currency_code": c_code,
            "rule_origin": None,
            "inherited_from_code": None,
            "total_amount": "0",
            "violations": [violation],
            "warnings": [],
        }

    rule_origin = rows[0]["rule_origin"]
    inherited_from = rows[0]["inherited_from_code"] or None
    rules_by_key = {(r["instrument_type"], _to_dec(r["denomination"]).normalize()): r for r in rows}

    violations: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    denom_counts: dict[tuple[str, Decimal], int] = defaultdict(int)
    total_amount = Decimal("0")

    for inst, denom, count in items:
        if count <= 0:
            violations.append({"code": "INVALID_COUNT", "message": f"Count must be positive for {inst} {_fmt_dec(denom)}, got {count}."})
            continue
        d_norm = denom.normalize()
        denom_counts[(inst, d_norm)] += count
        total_amount += d_norm * Decimal(count)

    group_counts: dict[str, int] = defaultdict(int)
    group_amounts: dict[str, Decimal] = defaultdict(Decimal)
    group_rule_sample: dict[str, dict[str, str]] = {}
    group_labels: dict[str, list[str]] = defaultdict(list)

    for (inst, d_norm), count in sorted(denom_counts.items(), key=lambda x: (x[0][0], x[0][1])):
        rule = rules_by_key.get((inst, d_norm))
        if rule is None:
            violations.append({
                "code": "UNKNOWN_DENOMINATION",
                "instrument_type": inst,
                "denomination": _fmt_dec(d_norm),
                "message": f"Denomination {inst} {_fmt_dec(d_norm)} is not defined in rules for ({j_code}, {c_code}).",
            })
            continue

        amount = d_norm * Decimal(count)
        ltype = rule["limit_type"]
        lscope = rule["limit_scope"]
        lgroup = rule["limit_group"].strip() or None
        lval = _to_dec(rule["limit_value"]) if rule["limit_value"].strip() else None
        lunit = rule["limit_unit"].strip() or None
        label = rule["denomination_label"]
        circ_status = rule.get("circulation_status") or "circulating"

        if circ_status == "withdrawn_still_legal_tender":
            target = violations if circulating_only else warnings
            target.append({
                "code": "WITHDRAWN_NOT_CIRCULATING" if circulating_only else "WITHDRAWN_STILL_LEGAL_TENDER",
                "instrument_type": inst,
                "denomination": _fmt_dec(d_norm),
                "denomination_label": label,
                "legal_basis": rule["legal_basis"],
                "message": f"{label} ({inst}) is withdrawn from active circulation in {j_code}.",
            })
        elif circ_status == "commemorative_legal_tender":
            target = violations if circulating_only else warnings
            target.append({
                "code": "COMMEMORATIVE_NOT_CIRCULATING" if circulating_only else "COMMEMORATIVE_LEGAL_TENDER",
                "instrument_type": inst,
                "denomination": _fmt_dec(d_norm),
                "denomination_label": label,
                "legal_basis": rule["legal_basis"],
                "message": f"{label} ({inst}) holds commemorative legal tender status in {j_code}.",
            })

        if ltype == "not_legal_tender":
            violations.append({
                "code": "NOT_LEGAL_TENDER",
                "instrument_type": inst,
                "denomination": _fmt_dec(d_norm),
                "denomination_label": label,
                "legal_basis": rule["legal_basis"],
                "message": f"{label} ({inst}) is NOT legal tender in {j_code}.",
            })
        elif ltype == "unlimited":
            continue
        elif ltype == "delegated_to_authority":
            warnings.append({
                "code": "DELEGATED_STATUTORY_LIMIT",
                "instrument_type": inst,
                "denomination": _fmt_dec(d_norm),
                "denomination_label": label,
                "legal_basis": rule["legal_basis"],
                "message": f"{label} ({inst}) acceptance limit in {j_code} is delegated to central bank directives.",
            })
        elif lscope == "per_denomination" and lval is not None:
            if ltype == "max_count" and Decimal(count) > lval:
                violations.append({
                    "code": "EXCEEDS_PER_DENOMINATION_COUNT",
                    "instrument_type": inst,
                    "denomination": _fmt_dec(d_norm),
                    "actual": str(count),
                    "limit": _fmt_dec(lval),
                    "unit": lunit,
                    "legal_basis": rule["legal_basis"],
                    "message": f"{label} count {count} exceeds per-denomination limit of {_fmt_dec(lval)} {lunit}.",
                })
            elif ltype == "max_amount" and amount > lval:
                violations.append({
                    "code": "EXCEEDS_PER_DENOMINATION_AMOUNT",
                    "instrument_type": inst,
                    "denomination": _fmt_dec(d_norm),
                    "actual": _fmt_dec(amount),
                    "limit": _fmt_dec(lval),
                    "unit": lunit,
                    "legal_basis": rule["legal_basis"],
                    "message": f"{label} total {_fmt_dec(amount)} {c_code} exceeds per-denomination limit of {_fmt_dec(lval)} {lunit}.",
                })
        elif lscope == "per_transaction_total" and lgroup is not None:
            group_counts[lgroup] += count
            group_amounts[lgroup] += amount
            group_rule_sample[lgroup] = rule
            group_labels[lgroup].append(f"{count}x{label}")

    for lgroup in sorted(group_rule_sample):
        rule = group_rule_sample[lgroup]
        ltype = rule["limit_type"]
        lval = _to_dec(rule["limit_value"])
        lunit = rule["limit_unit"]
        if ltype == "max_count" and Decimal(group_counts[lgroup]) > lval:
            violations.append({
                "code": "EXCEEDS_GROUP_COUNT",
                "limit_group": lgroup,
                "items": group_labels[lgroup],
                "actual": str(group_counts[lgroup]),
                "limit": _fmt_dec(lval),
                "unit": lunit,
                "legal_basis": rule["legal_basis"],
                "message": f"Group '{lgroup}' count {group_counts[lgroup]} exceeds combined limit of {_fmt_dec(lval)} {lunit}.",
            })
        elif ltype == "max_amount" and group_amounts[lgroup] > lval:
            violations.append({
                "code": "EXCEEDS_GROUP_AMOUNT",
                "limit_group": lgroup,
                "items": group_labels[lgroup],
                "actual": _fmt_dec(group_amounts[lgroup]),
                "limit": _fmt_dec(lval),
                "unit": lunit,
                "legal_basis": rule["legal_basis"],
                "message": f"Group '{lgroup}' total {_fmt_dec(group_amounts[lgroup])} {c_code} exceeds combined limit of {_fmt_dec(lval)} {lunit}.",
            })

    result: dict[str, Any] = {
        "valid": len(violations) == 0,
        "jurisdiction_code": j_code,
        "currency_code": c_code,
        "rule_origin": rule_origin,
        "inherited_from_code": inherited_from,
        "total_amount": _fmt_dec(total_amount),
        "violations": violations,
        "warnings": warnings,
    }

    if include_policy:
        pol = _find_policy(j_code, c_code, inherited_from)
        advisory = _build_policy_advisory(pol, total_amount, c_code)
        result["policy_advisory"] = advisory
        if advisory and advisory["exceeds_aml_cash_limit"] and advisory["policy_status"] == "in_force":
            op_sym = "<" if advisory["aml_cash_limit_operator"] == "lt" else "<="
            result["warnings"].append({
                "code": "AML_CASH_LIMIT_EXCEEDED",
                "actual": _fmt_dec(total_amount),
                "limit": advisory["aml_cash_limit_amount"],
                "operator": advisory["aml_cash_limit_operator"],
                "scope": advisory["aml_cash_limit_scope"],
                "legal_basis": advisory["legal_basis"],
                "message": (
                    f"Advisory: Total {_fmt_dec(total_amount)} {c_code} exceeds separate AML/tax cash threshold "
                    f"({op_sym} {advisory['aml_cash_limit_amount']} {advisory['aml_cash_limit_currency']}) in "
                    f"{advisory['policy_jurisdiction_code']}. This does not alter statutory denomination legal tender validity."
                ),
            })
    return result


def list_policies(status_filter: str | None = None) -> dict[str, Any]:
    rows = _load_csv("cash_acceptance_policies.csv")
    if status_filter:
        rows = [r for r in rows if r["policy_status"] == status_filter]
    return {
        "status_filter": status_filter or "all",
        "count": len(rows),
        "policies": [
            {
                "jurisdiction_code": r["jurisdiction_code"],
                "jurisdiction_name_en": r["jurisdiction_name_en"],
                "currency_code": r["currency_code"],
                "policy_status": r["policy_status"],
                "retail_cash_mandatory": r["retail_cash_mandatory"],
                "retail_cash_mandatory_cap": (
                    f"{r['retail_cash_mandatory_cap_amount']} {r['retail_cash_mandatory_cap_currency']}"
                    if r["retail_cash_mandatory_cap_amount"].strip() else None
                ),
                "aml_cash_limit": (
                    f"{('<' if r['aml_cash_limit_operator'] == 'lt' else '<=')} {r['aml_cash_limit_amount']} {r['aml_cash_limit_currency']}"
                    if r["aml_cash_limit_amount"].strip() else None
                ),
                "effective_date": r["effective_date"] or None,
                "legal_basis": r["legal_basis"],
            }
            for r in rows
        ],
    }


def _parse_item(spec: str, inst: str) -> tuple[str, Decimal, int]:
    if ":" not in spec:
        raise argparse.ArgumentTypeError(f"Expected DENOM:COUNT, got '{spec}'")
    denom_s, count_s = spec.split(":", 1)
    try:
        denom = Decimal(denom_s)
    except InvalidOperation as exc:
        raise argparse.ArgumentTypeError(f"Invalid denomination '{denom_s}' in '{spec}'") from exc
    if denom <= 0 or not denom.is_finite():
        raise argparse.ArgumentTypeError(f"Denomination must be positive finite number, got '{denom_s}'")
    try:
        count = int(count_s)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Invalid integer count '{count_s}' in '{spec}'") from exc
    return (inst, denom, count)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Offline statutory legal tender & cash AML ceiling validator.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_lookup = sub.add_parser("lookup", help="Look up statutory denomination caps and cash/AML policy.")
    p_lookup.add_argument("--jurisdiction", required=True)
    p_lookup.add_argument("--currency", default=None)

    p_check = sub.add_parser("check", help="Validate a cash payment using exact Decimal arithmetic.")
    p_check.add_argument("--jurisdiction", required=True)
    p_check.add_argument("--currency", required=True)
    p_check.add_argument("--coin", action="append", default=[])
    p_check.add_argument("--banknote", action="append", default=[])
    p_check.add_argument("--circulating-only", action="store_true")
    p_check.add_argument("--include-policy", action="store_true")

    p_pol = sub.add_parser("policies", help="List retail cash acceptance & AML cash ceiling policies.")
    p_pol.add_argument("--status", choices=["in_force", "enacted_pending"], default=None)

    args = parser.parse_args()
    if args.cmd == "lookup":
        print(json.dumps(lookup(args.jurisdiction, args.currency), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "policies":
        print(json.dumps(list_policies(args.status), ensure_ascii=False, indent=2))
        return 0

    items: list[tuple[str, Decimal, int]] = []
    for spec in args.banknote:
        items.append(_parse_item(spec, "banknote"))
    for spec in args.coin:
        items.append(_parse_item(spec, "coin"))
    res = check_payment(args.jurisdiction, args.currency, items, circulating_only=args.circulating_only, include_policy=args.include_policy)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
