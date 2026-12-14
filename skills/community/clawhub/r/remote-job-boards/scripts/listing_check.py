#!/usr/bin/env python3
"""Scan a job listing or recruiter message for common scam signs.

Usage:
  python3 scripts/listing_check.py --file listing.txt --company "Acme Corp" \
      --sender recruiter@acme-careers.co --url https://acme-jobs.example/apply
  cat message.txt | python3 scripts/listing_check.py --company Acme

Standard library only. It reads text and domains; it never opens a URL.
A clean result is "no flags found", never "safe": still do the manual checks.
Exit code: 0 no red flags, 2 at least one red flag, 1 bad input.
"""
import argparse
import json
import re
import sys
from urllib.parse import urlparse

FREE_MAIL = {"gmail.com", "googlemail.com", "outlook.com", "hotmail.com",
             "live.com", "yahoo.com", "ymail.com", "aol.com", "icloud.com",
             "proton.me", "protonmail.com", "mail.com", "gmx.com", "zoho.com",
             "yandex.com", "msn.com"}
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd",
              "cutt.ly", "rb.gy", "shorturl.at", "t.ly"}

# (id, severity, advice, regex). Matched case-insensitively on the text.
RULES = [
    ("pay-to-hire", "red", "A real employer does not charge you to hire you.",
     r"\b(registration|training|onboarding|processing|application|background[- ]check|starter[- ]kit|security|software)\s+(fee|deposit|charge)\b"
     r"|\bpay (for )?(your own |the )?(training|equipment|laptop|background check|starter kit|software licen[sc]e)\b"),
    ("equipment-reimbursement", "red",
     "Buying equipment from their 'vendor' and being repaid is a classic scam.",
     r"\b(buy|purchase|order)\b.{0,80}\b(equipment|laptop|computer|devices?|software)\b.{0,100}\b(vendor|supplier|reimburs\w*|refund\w*|pay you back|repaid)\b"
     r"|\breimburs\w*\b.{0,80}\b(equipment|laptop|computer)\b.{0,80}\b(vendor|supplier)\b"),
    ("check-deposit", "red",
     "A cheque you deposit and send part back is a fake-cheque scam.",
     r"\b(deposit|cash)\b.{0,30}\b(this |the |a |your )?(check|cheque)\b"
     r"|\b(send|wire|transfer|zelle)\b.{0,40}\b(back|the (rest|balance|difference|remaining))\b.{0,40}\b(vendor|check|cheque|funds?)?"
     r"|\bmobile deposit\b"),
    ("offer-before-interview", "red",
     "An offer with no interview is not how real hiring works.",
     r"\byou('| ha)ve been (selected|hired|chosen)\b|\bno interview (is )?(needed|required|necessary)\b"
     r"|\bhired (without|with no) (an )?interview\b|\bcongratulations,? you (got|are hired|have the job)\b"),
    ("wallet-or-seed", "red",
     "A hiring step must never need your wallet, seed phrase or private key.",
     r"\bseed phrase\b|\brecovery phrase\b|\bprivate key\b|\bconnect (your |a )?wallet\b|\bwallet (address )?verification\b"),
    ("run-unknown-code", "red",
     "Do not run scripts or install tools from an unverified recruiter, even for a 'test'.",
     r"\b(run|execute)\b.{0,25}\b(this|the following|attached) (script|command|binary|exe)\b"
     r"|\binstall\b.{0,30}\b(this|our) (extension|plugin|app|software|tool)\b.{0,40}\b(test|assessment|interview)\b"
     r"|\bcurl\b[^\n]{0,80}\|\s*(ba)?sh\b|\bnpm (i|install) [^\n]{0,60}\b(to|for) (the )?(test|assessment)\b"),
    ("bank-or-login-details", "red",
     "Never give a bank login, card number or password to apply.",
     r"\bbank (login|password|credentials|account (number|details|login))\b|\bonline banking\b|\bcard number\b|\bcvv\b|\bpassword\b.{0,20}\bto (apply|verify|start)\b"),
    ("chat-app-only", "amber",
     "A recruiter who only works through a chat app, with no company email, is a warning.",
     r"\b(telegram|whatsapp|signal|wechat|line app|text us)\b"),
    ("id-documents-early", "amber",
     "ID documents belong after a real offer, and only through the company's own system.",
     r"\b(ssn|social security( number)?|passport( copy| scan)?|driver'?s licen[sc]e|national id|id card)\b"),
    ("rushed", "amber", "Pressure to move fast is a lever scammers use.",
     r"\b(urgent(ly)?|immediate(ly)? (start|hire|hiring)|act now|respond (within|in) (24|12|2) ?(hours|hrs|h)|limited (slots|spots|positions)|start today|reply (right )?now)\b"),
    ("too-good", "amber", "Big pay for no skills is a lure.",
     r"\bno (prior )?experience (needed|required|necessary)\b.{0,200}\$\s?\d{2,}"
     r"|\$\s?\d{2,}\s?(/|per )\s?(hr|hour)\b.{0,200}\bno (prior )?experience\b"
     r"|\bearn\b.{0,20}\$\s?\d{3,}\s?(/|per )\s?(day|week)\b"),
    ("vague-employer", "amber", "No company name, site or contact person is thin.",
     r"\b(confidential (company|employer|client)|company name (withheld|confidential))\b"),
]
COMPILED = [(i, sev, adv, re.compile(rx, re.I | re.S)) for i, sev, adv, rx in RULES]


def slug(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def apex_label(host):
    """Second-level label of a hostname: careers.acme.co.uk -> acme."""
    host = host.lower().strip(".")
    parts = host.split(".")
    if len(parts) < 2:
        return host
    if len(parts) >= 3 and parts[-2] in {"co", "com", "org", "net", "gov", "ac"} and len(parts[-1]) == 2:
        return parts[-3]
    return parts[-2]


def apex_domain(host):
    parts = host.lower().strip(".").split(".")
    if len(parts) >= 3 and parts[-2] in {"co", "com", "org", "net", "gov", "ac"} and len(parts[-1]) == 2:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def lev(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def deconfuse(s):
    return s.replace("rn", "m").replace("0", "o").replace("1", "l").replace("vv", "w")


def domain_findings(host, company, role):
    """role: 'sender' or 'link'. Returns list of (id, severity, message)."""
    f = []
    host = host.lower().strip(".")
    if host.startswith("xn--") or ".xn--" in host:
        f.append(("punycode-domain", "red", "%s uses an encoded (lookalike-character) domain." % host))
    if host in SHORTENERS:
        f.append(("short-link", "amber", "%s is a link shortener; ask for the full address." % host))
        return f
    if role == "sender" and apex_domain(host) in FREE_MAIL:
        f.append(("free-mail-sender", "amber", "Recruiter writes from a free mail address (%s); a company recruiter normally uses a company domain." % host))
        return f
    if company:
        c = slug(company)
        label = apex_label(host)
        lab = slug(label)
        if c and lab:
            if lab == c:
                pass
            elif c in lab or lab in c and len(lab) >= 4:
                f.append(("domain-has-extras", "amber", "%s contains '%s' but is not the plain company domain; check it against the real careers page." % (host, company)))
            elif lev(lab, c) <= 2 or deconfuse(lab) == deconfuse(c) or lev(deconfuse(lab), deconfuse(c)) <= 1:
                f.append(("lookalike-domain", "red", "%s looks like '%s' with a typo; real company pages do not look like this." % (host, company)))
            else:
                f.append(("domain-mismatch", "amber", "%s does not match company '%s'. An agency or hiring platform can explain this; confirm it." % (host, company)))
    return f


def find_urls(text):
    return re.findall(r"https?://[^\s<>\")']+", text, re.I)


def check(text, company="", sender="", urls=None):
    findings = []
    for rid, sev, adv, rx in COMPILED:
        m = rx.search(text)
        if m:
            snippet = re.sub(r"\s+", " ", m.group(0)).strip()[:90]
            findings.append({"id": rid, "severity": sev, "evidence": snippet, "advice": adv})
    if sender:
        host = sender.split("@")[-1].strip().lower()
        for rid, sev, msg in domain_findings(host, company, "sender"):
            findings.append({"id": rid, "severity": sev, "evidence": host, "advice": msg})
    seen = set()
    for u in list(urls or []) + find_urls(text):
        host = (urlparse(u if "//" in u else "//" + u).hostname or "").lower()
        if not host or host in seen:
            continue
        seen.add(host)
        for rid, sev, msg in domain_findings(host, company, "link"):
            findings.append({"id": rid, "severity": sev, "evidence": host, "advice": msg})
    reds = [x for x in findings if x["severity"] == "red"]
    ambers = [x for x in findings if x["severity"] == "amber"]
    if reds:
        verdict = "WALK AWAY"
    elif len(ambers) >= 2:
        verdict = "VERIFY FIRST"
    elif ambers:
        verdict = "CHECK ONE THING"
    else:
        verdict = "NO FLAGS FOUND"
    return {"verdict": verdict, "red": len(reds), "amber": len(ambers),
            "findings": findings,
            "note": "No flags found is not a safe verdict. Run the manual checks: careers page on the real domain, interviewer email on that domain, real company page and people."}


def render(res):
    lines = ["Verdict: %s (%d red, %d amber)" % (res["verdict"], res["red"], res["amber"])]
    for f in res["findings"]:
        lines.append("- [%s] %s: \"%s\" -> %s" % (f["severity"], f["id"], f["evidence"], f["advice"]))
    if res["verdict"] == "NO FLAGS FOUND":
        lines.append(res["note"])
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--file", help="text file with the listing or message (default: stdin)")
    ap.add_argument("--company", default="", help="company name the listing claims")
    ap.add_argument("--sender", default="", help="recruiter email address")
    ap.add_argument("--url", action="append", default=[], help="apply or careers link (repeatable)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        text = open(a.file, encoding="utf-8").read() if a.file else sys.stdin.read()
    except OSError as e:
        print("error: %s" % e, file=sys.stderr)
        return 1
    if not text.strip() and not a.sender and not a.url:
        print("error: nothing to check", file=sys.stderr)
        return 1
    res = check(text, a.company, a.sender, a.url)
    print(json.dumps(res, indent=1) if a.json else render(res), end="")
    return 2 if res["red"] else 0


if __name__ == "__main__":
    sys.exit(main())
