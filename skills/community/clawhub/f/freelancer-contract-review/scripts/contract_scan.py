#!/usr/bin/env python3
"""freelancer-contract-review: plain-language contract risk scan. Stdlib only.

Reads a contract from a local file, never uploads it anywhere, and flags
the 12 red flags and 8 missing clauses freelancers actually get hurt by.
Every finding carries a verbatim quote from the contract — a flag without
a quote is a guess, not a finding.

THIS IS NOT LEGAL ADVICE. It is a flag list for a non-lawyer. A human
still has to read the paper, and a high-value deal still needs a lawyer.

Commands: scan, nda, checklist.
Exit codes: 0 = no findings, 1 = findings, 2 = usage error.
"""

import argparse
import json
import re
import sys

VERSION = "0.1.0"
DISCLAIMER = ("NOT LEGAL ADVICE. This is a plain-language flag list, not a "
              "lawyer and not legal advice. Read the contract yourself; "
              "for a high-value deal, pay for a real review.")

# id, title, severity (walk-away | fixable), pattern, why, ask
PATTERN_RULES = [
    ("PAY-DISCRETION", "Payment at the client's sole discretion", "walk-away",
     r"sole discretion",
     "The client decides alone whether the work is good enough to pay for.",
     "Ask: payment is due within 14 days of delivery of each milestone's listed deliverables."),
    ("PAY-VAGUE", "Vague payment timing", "fixable",
     r"upon[^\n]{0,40}completion",
     "No date is given, so 'done' can be moved forever.",
     "Ask: add a date — payment due within 14 days of delivery."),
    ("PAY-LONG", "Net-60 / net-90 payment terms", "fixable",
     r"net[- ]?(60|90)\b",
     "Net-30 is standard. Net-60 or net-90 means the client uses your cash flow.",
     "Ask: net-15 or net-30 at most, plus a 1.5% per month late fee."),
    ("IP-EARLY", "IP transfers before you are paid", "walk-away",
     r"(ownership|right,? title|intellectual property)[^\n]{0,80}upon delivery|pass(es)? to (the )?client upon delivery",
     "You hand over ownership on delivery and chase the money after.",
     "Ask: IP transfers only upon receipt of final payment in full."),
    ("IP-GRAB", "Term-wide IP grab", "walk-away",
     r"created during the term|whether or not related to the services",
     "The client claims everything you make during the engagement, even unrelated work.",
     "Ask: limit IP to deliverables created for this project, and carve out your pre-existing tools, templates and know-how."),
    ("WFH-GRAB", "Work-made-for-hire grabs everything", "walk-away",
     r"work made for hire",
     "Work-for-hire is normal for deliverables, dangerous when it swallows your tools and background work too.",
     "Ask: limit it to deliverables created for this project, with a carve-out for pre-existing materials."),
    ("CONF-BLANKET", "Blanket confidentiality, no portfolio use", "fixable",
     r"confidential",
     "Confidentiality with no portfolio carve-out can stop you showing the work you did.",
     "Ask: add a portfolio licence — the right to show the work, even if you do not own it."),
    ("REV-UNLIMITED", "Unlimited revisions", "fixable",
     r"unlimited revisions|as many revisions as",
     "Unlimited revisions mean the project never ends and the fee never covers the work.",
     "Ask: cap revisions at two rounds; extra rounds billed at your day rate."),
    ("MOD-ONE-SIDED", "Client can change the terms alone", "fixable",
     r"(reserves the right to|may) (modify|amend|change)[^\n]{0,60}(at any time|sole discretion)",
     "The client can rewrite the deal after you have agreed to it.",
     "Ask: changes only by written agreement signed by both parties."),
    ("EXIT-ONE-SIDED", "Client can end it any time, owing nothing", "walk-away",
     r"terminat[^\n]{0,80}(at any time|without (further )?obligation|for convenience)",
     "The client can walk away whenever it wants and owe you nothing beyond approved work.",
     "Ask: 14-30 days notice plus a kill fee and payment for work completed."),
    ("NONCOMPETE-BROAD", "Over-broad non-compete", "walk-away",
     r"non[- ]?compete",
     "A non-compete that is worldwide, a year or longer, or covers unrelated work can block your next job.",
     "Ask: narrow it to the client's direct competitors, 6 months, one region — or remove it."),
    ("INDEMNITY-NO-CAP", "Indemnity with no cap", "walk-away",
     r"indemnif",
     "You promise to cover the client's losses with no limit stated.",
     "Ask: cap indemnity at the fees paid under this agreement, and only for your own fault."),
]

# id, title, present-if pattern, ask
MISSING_CHECKS = [
    ("M-SCOPE", "Scope of work", r"scope of work",
     "Ask: write the scope down — deliverables, what is included, what is not."),
    ("M-PAYMENT", "Payment schedule", r"payment schedule|milestone",
     "Ask: add a schedule — amount per milestone, due dates, late fee."),
    ("M-IP", "IP ownership clause", r"intellectual property|ip ownership",
     "Ask: say who owns what, and when ownership moves."),
    ("M-KILLFEE", "Kill fee", r"kill fee|cancellation fee",
     "Ask: add a kill fee — 25-50% of the remaining value if the client cancels."),
    ("M-REVISIONS", "Revision limit", r"(maximum|up to \d+|limited to \d+|two rounds|one round|three rounds)",
     "Ask: cap revisions at two rounds; extra rounds billed."),
    ("M-TIMELINE", "Timeline / deadline", r"timeline|deadline|delivery date",
     "Ask: add dates — start, milestones, final delivery."),
    ("M-LIABILITY", "Liability cap", r"liability",
     "Ask: cap liability at the fees paid under this agreement."),
    ("M-TERMINATION", "Termination terms", r"terminat",
     "Ask: add notice (14-30 days) and payment for work completed."),
]

NDA_CHECKS = [
    ("NDA-BROAD", "Confidentiality covers 'all information'", "fixable",
     r"all information",
     "Everything you hear counts as confidential, even public facts.",
     "Ask: limit it to information marked Confidential, or clearly identified as such."),
    ("NDA-LONG", "Confidentiality lasts too long", "fixable",
     r"(five|ten) years|perpetual|indefinite",
     "A 5-10 year or endless duty outlives the work by years.",
     "Ask: two years from disclosure is standard for a freelance NDA."),
    ("NDA-NONCOMPETE", "Non-compete smuggled into an NDA", "walk-away",
     r"non[- ]?compete",
     "An NDA should protect secrets, not stop you working.",
     "Ask: remove the non-compete entirely — it does not belong in an NDA."),
]

NDA_TEMPLATE = """MUTUAL NON-DISCLOSURE AGREEMENT (plain-English template)

{disclaimer}

Between [CLIENT NAME] ("Client") and [FREELANCER NAME] ("Contractor"),
dated [DATE].

1. What counts as confidential. Only information marked "Confidential"
   when shared, or identified in writing as confidential within 7 days.
   Public information, and anything either side already knew, is not
   confidential.
2. How long. Two (2) years from the date it is disclosed.
3. What each side may do. Use it only for this project. Do not share
   it with anyone who does not need it for the project.
4. Portfolio. The Contractor may show the work in a portfolio and
   describe the project in general terms, without disclosing
   confidential details.
5. Return or destroy. When the project ends, each side returns or
   destroys the other's confidential information on request.
6. No other deal. This agreement creates no employment, no
   partnership, and no restriction on other work. It does not stop
   either side working for anyone else.
7. Governing law. [JURISDICTION — fill in before signing.]

Signed: ______________________ (Client)    Date: __________
Signed: ______________________ (Contractor) Date: __________

{disclaimer}
"""


def read_text(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError as exc:
        print("error: cannot read %s: %s" % (path, exc), file=sys.stderr)
        return None


def find_quote(lines, pattern):
    """First source line for a pattern match. The pattern is searched
    over the contract with line breaks flattened, so a sentence that
    wraps across two lines still matches; the quote is always a real
    source line (trimmed, never reworded), chosen as the first line
    sharing a word with the match."""
    flat = " ".join(line.strip() for line in lines)
    match = re.search(pattern, flat, re.IGNORECASE)
    if not match:
        return None
    words = [w for w in re.findall(r"[A-Za-z]{4,}", match.group(0))]
    for line in lines:
        low = line.lower()
        if any(w.lower() in low for w in words):
            quote = line.strip()
            return quote[:200] if len(quote) > 200 else quote
    return match.group(0)[:200]


def scan_text(text, doc_type="contract"):
    lines = text.splitlines()
    lines = [line for line in lines if line.strip()]
    flat = " ".join(lines)
    findings = []
    lowered = text.lower()
    for rule_id, title, severity, pattern, why, ask in PATTERN_RULES:
        if rule_id == "CONF-BLANKET":
            if "confidential" in lowered and "portfolio" not in lowered:
                quote = find_quote(lines, r"confidential")
                findings.append({"id": rule_id, "title": title, "severity": severity,
                                 "quote": quote, "why": why, "ask": ask})
            continue
        if rule_id == "PAY-VAGUE":
            # Only a flag when no dated trigger exists anywhere in the text.
            if re.search(pattern, flat, re.IGNORECASE) and \
                    not re.search(r"within \d+ days", flat, re.IGNORECASE):
                quote = find_quote(lines, pattern)
                findings.append({"id": rule_id, "title": title, "severity": severity,
                                 "quote": quote, "why": why, "ask": ask})
            continue
        if rule_id == "INDEMNITY-NO-CAP":
            if "indemnif" in lowered and "cap" not in lowered:
                quote = find_quote(lines, r"indemnif")
                findings.append({"id": rule_id, "title": title, "severity": severity,
                                 "quote": quote, "why": why, "ask": ask})
            continue
        if rule_id == "NONCOMPETE-BROAD":
            if re.search(r"non[- ]?compete", flat, re.IGNORECASE) and \
                    re.search(r"worldwide|12 months|24 months|two years|all competitors", flat, re.IGNORECASE):
                quote = find_quote(lines, r"non[- ]?compete")
                findings.append({"id": rule_id, "title": title, "severity": severity,
                                 "quote": quote, "why": why, "ask": ask})
            continue
        if rule_id == "WFH-GRAB":
            if re.search(r"work made for hire", flat, re.IGNORECASE) and \
                    re.search(r"all work product|whether or not related", flat, re.IGNORECASE):
                quote = find_quote(lines, r"work made for hire")
                findings.append({"id": rule_id, "title": title, "severity": severity,
                                 "quote": quote, "why": why, "ask": ask})
            continue
        quote = find_quote(lines, pattern)
        if quote is not None:
            findings.append({"id": rule_id, "title": title, "severity": severity,
                             "quote": quote, "why": why, "ask": ask})
    if doc_type == "contract":
        for check_id, title, pattern, ask in MISSING_CHECKS:
            if not re.search(pattern, text, re.IGNORECASE):
                findings.append({"id": check_id, "title": "Missing: " + title.lower(),
                                 "severity": "fixable", "quote": None,
                                 "why": "The contract says nothing about this.",
                                 "ask": ask})
    else:  # nda
        for rule_id, title, severity, pattern, why, ask in NDA_CHECKS:
            quote = find_quote(lines, pattern)
            if quote is not None:
                findings.append({"id": rule_id, "title": title, "severity": severity,
                                 "quote": quote, "why": why, "ask": ask})
        if "return or destroy" not in lowered:
            findings.append({"id": "NDA-NO-RETURN", "title": "Missing: return or destroy",
                             "severity": "fixable", "quote": None,
                             "why": "The NDA never says what happens to the secrets when it ends.",
                             "ask": "Ask: add return-or-destroy on request when the project ends."})
    order = {"walk-away": 0, "fixable": 1}
    findings.sort(key=lambda f: (order[f["severity"]], f["id"]))
    return findings


def render_text(path, findings, doc_type):
    walk = sum(1 for f in findings if f["severity"] == "walk-away")
    lines = [DISCLAIMER, "",
             "Contract scan: %s (%s)" % (path, doc_type),
             "Findings: %d (%d walk-away, %d fixable)" % (len(findings), walk, len(findings) - walk),
             ""]
    if not findings:
        lines.append("No flags found by these checks. That means no flag matched —")
        lines.append("not that the contract is safe. Read it yourself.")
        return "\n".join(lines)
    for f in findings:
        lines.append("[%s] %s — %s" % (f["severity"].upper(), f["id"], f["title"]))
        if f["quote"]:
            lines.append('  Quote: "%s"' % f["quote"])
        lines.append("  Why: %s" % f["why"])
        lines.append("  %s" % f["ask"])
        lines.append("")
    lines.append("Checks run: 12 pattern rules + 8 missing-clause checks"
                 if doc_type == "contract" else
                 "Checks run: 3 NDA rules + return-or-destroy check")
    lines.append(DISCLAIMER)
    return "\n".join(lines)


def cmd_scan(args):
    text = read_text(args.file)
    if text is None:
        return 2
    findings = scan_text(text, args.type)
    if args.json:
        payload = {"file": args.file, "type": args.type, "version": VERSION,
                   "disclaimer": DISCLAIMER, "findings": findings}
        print(json.dumps(payload, indent=2))
    else:
        print(render_text(args.file, findings, args.type))
    return 1 if findings else 0


def cmd_nda(args):
    try:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(NDA_TEMPLATE.format(disclaimer=DISCLAIMER))
    except OSError as exc:
        print("error: cannot write %s: %s" % (args.output, exc), file=sys.stderr)
        return 2
    print("wrote mutual NDA template to %s" % args.output)
    print(DISCLAIMER)
    return 0


def cmd_checklist(args):
    print(DISCLAIMER)
    print("")
    print("12 RED FLAGS — walk away unless rewritten, or fix with one sentence:")
    for rule_id, title, severity, _pattern, _why, _ask in PATTERN_RULES:
        print("- [%s] %s — %s" % (severity, rule_id, title))
    print("")
    print("8 CLAUSES THAT MUST BE THERE:")
    for check_id, title, _pattern, _ask in MISSING_CHECKS:
        print("- %s — %s" % (check_id, title))
    print("")
    print(DISCLAIMER)
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="contract_scan.py",
        description="Plain-language contract risk scan for freelancers.",
        epilog=DISCLAIMER)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("scan", help="scan a contract file (.txt / .md)")
    p.add_argument("file")
    p.add_argument("--type", choices=["contract", "nda"], default="contract")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_scan)

    p = sub.add_parser("nda", help="write a plain-English mutual NDA template")
    p.add_argument("--output", required=True)
    p.set_defaults(func=cmd_nda)

    p = sub.add_parser("checklist", help="print the 12 flags + 8 clauses")
    p.set_defaults(func=cmd_checklist)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except SystemExit as exc:
        return int(exc.code or 0)
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
