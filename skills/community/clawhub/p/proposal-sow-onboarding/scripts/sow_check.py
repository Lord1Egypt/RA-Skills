#!/usr/bin/env python3
"""Check a proposal, SOW, or change-order draft for structural grounding.

Checks required sections, placeholder prices, unconfirmed prices,
the revision cap, change control, and IP conditioned on payment.
It cannot verify that a price is fair, a scope is complete, or a
claim is true. Those are the drafter's judgment calls.

Usage:
    python3 scripts/sow_check.py check drafts/acme-sow.md
    python3 scripts/sow_check.py check drafts/acme-proposal.md --type proposal
    python3 scripts/sow_check.py check drafts/change-01.md --type change-order
    python3 scripts/sow_check.py check drafts/acme-sow.md --rates rates.md --json

Exit codes: 0 = clean, 1 = findings, 2 = usage error.
Stdlib only. No network. The file never leaves the machine.
"""

import argparse
import json
import re
import sys
from pathlib import Path

DISCLAIMER = "not legal advice"

REQUIRED = {
    "proposal": [
        "problem",
        "recommended approach",
        "options",
        "open questions",
        "next step",
    ],
    "sow": [
        "background",
        "objectives",
        "scope",
        "out of scope",
        "timeline",
        "client responsibilities",
        "assumptions",
        "fees",
        "change control",
        "revision",
        "intellectual property",
        "termination",
        "signatures",
    ],
    "change-order": [
        "original scope",
        "request",
        "category",
        "new scope",
        "fee impact",
        "timeline impact",
        "approval",
    ],
}

PLACEHOLDER_RE = re.compile(
    r"\$\s*[Xx_]+|\[PRICE\]|\bTODO\b|\bTBD\b|\bXXX\b", re.IGNORECASE
)
PRICE_RE = re.compile(r"\$[\d,]+(?:\.\d{2})?|\b(?:USD|EUR|GBP)\s*[\d,]+")
CONFIRM_RE = re.compile(r"\bCONFIRM\b")
SIGNED_RE = re.compile(r"STATUS:\s*SIGNED", re.IGNORECASE)


def detect_type(text):
    head = text[:2000].lower()
    if "statement of work" in head:
        return "sow"
    if "change order" in head:
        return "change-order"
    if "proposal" in head:
        return "proposal"
    return None


def check_file(path, doc_type, rates_path):
    findings = {"errors": [], "warnings": [], "info": []}
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return None, ["cannot read file: %s" % exc]
    lowered = text.lower()
    # Collapse whitespace so wrapped lines still match phrases like
    # "Change Order" when "Change" ends one line and "Order" starts
    # the next. Line-based checks below still use the raw text.
    normalized = re.sub(r"\s+", " ", lowered)

    if doc_type is None:
        doc_type = detect_type(text)
    if doc_type is None:
        return None, ["cannot detect document type; pass --type"]

    for section in REQUIRED[doc_type]:
        if section not in normalized:
            findings["errors"].append("missing section: %s" % section)

    if DISCLAIMER not in normalized:
        findings["errors"].append("missing disclaimer: 'not legal advice'")

    for lineno, line in enumerate(text.splitlines(), 1):
        if PLACEHOLDER_RE.search(line):
            findings["errors"].append(
                "line %d: placeholder text: %s" % (lineno, line.strip()[:80])
            )

    price_lines = [
        (lineno, line)
        for lineno, line in enumerate(text.splitlines(), 1)
        if PRICE_RE.search(line)
    ]
    unconfirmed = 0
    for lineno, line in price_lines:
        if CONFIRM_RE.search(line):
            unconfirmed += 1
    if price_lines:
        if not CONFIRM_RE.search(normalized) and "rates" not in normalized:
            findings["warnings"].append(
                "prices present but no pricing basis stated "
                "(no rates file reference, no CONFIRM marker)"
            )
    if unconfirmed:
        findings["warnings"].append(
            "%d unconfirmed price line(s) marked CONFIRM" % unconfirmed
        )

    if doc_type == "sow":
        if not re.search(r"two\s*\(?2\)?\s*rounds", normalized):
            findings["errors"].append(
                "revision cap missing: expected 'two (2) rounds' wording"
            )
        if "change order" not in normalized:
            findings["errors"].append(
                "change control missing: expected 'Change Order' wording"
            )
        if "full payment" not in normalized or "assign" not in normalized:
            findings["errors"].append(
                "IP conditioned on payment missing: expected assignment "
                "on 'full payment'"
            )

    if SIGNED_RE.search(text):
        findings["info"].append(
            "STATUS: SIGNED present: do not edit; use the change-order flow"
        )

    if rates_path is not None:
        rates = Path(rates_path)
        if not rates.exists():
            findings["errors"].append("rates file not found: %s" % rates_path)
        else:
            rates_text = rates.read_text(encoding="utf-8", errors="replace")
            if not PRICE_RE.search(rates_text):
                findings["warnings"].append(
                    "rates file has no prices: %s" % rates_path
                )

    return (doc_type, unconfirmed, findings), None


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Check a proposal, SOW, or change-order draft."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="check one draft file")
    check.add_argument("file")
    check.add_argument(
        "--type",
        choices=["proposal", "sow", "change-order"],
        default=None,
    )
    check.add_argument("--rates", default=None)
    check.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    result, error = check_file(Path(args.file), args.type, args.rates)
    if error:
        print("error: %s" % "; ".join(error), file=sys.stderr)
        return 2
    doc_type, unconfirmed, findings = result
    failed = bool(findings["errors"] or findings["warnings"])

    if args.json:
        print(
            json.dumps(
                {
                    "file": args.file,
                    "type": doc_type,
                    "ok": not failed,
                    "unconfirmed_prices": unconfirmed,
                    "errors": findings["errors"],
                    "warnings": findings["warnings"],
                    "info": findings["info"],
                },
                indent=2,
            )
        )
    else:
        print("%s [%s]" % (args.file, doc_type))
        for label, items in (
            ("ERROR", findings["errors"]),
            ("WARNING", findings["warnings"]),
            ("INFO", findings["info"]),
        ):
            for item in items:
                print("  %s: %s" % (label, item))
        print(
            "  unconfirmed prices: %d" % unconfirmed
        )
        print("  result: %s" % ("CLEAN" if not failed else "FINDINGS"))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
