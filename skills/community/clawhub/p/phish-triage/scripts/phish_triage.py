#!/usr/bin/env python3
"""phish-triage: give one saved suspicious email a plain-English verdict.

Usage:
    python3 scripts/phish_triage.py <email.eml | email.txt | email.md>
    python3 scripts/phish_triage.py <email.eml> --json
    python3 scripts/phish_triage.py <email.eml> --brands config/known-brands.json

Verdicts: SAFE (score 0-2), SUSPICIOUS (3-5), PHISHING (6+). The score
is a sum of fixed weights, so the same email always gets the same
verdict and the evidence list shows exactly why.

Safety rules, by design:
- The script never fetches a URL, never opens an attachment, never
  sends anything. It contains no network code at all.
- A SAFE verdict means "no phishing signals found in the checks
  run", never "this email is proven clean". What could not be
  checked is printed next to the verdict.
- Nothing is deleted, moved or reported. The script only reads the
  file you hand it and prints a verdict.

Python standard library only. No API key, no network, no setup.
"""

import argparse
import json
import re
import sys
from email import message_from_bytes
from email.utils import parseaddr
from html.parser import HTMLParser
from pathlib import Path

VERSION = "0.1.0"

# Weights. Strong signals are worth 3, medium 2, weak 1.
WEIGHT_STRONG = 3
WEIGHT_MEDIUM = 2
WEIGHT_WEAK = 1
PHISHING_MIN = 6
SUSPICIOUS_MIN = 3

DANGEROUS_EXTENSIONS = {
    "exe", "scr", "bat", "cmd", "js", "jse", "vbs", "vbe", "ps1",
    "msi", "iso", "img", "dmg", "com", "pif", "hta", "jar", "apk",
    "vhd", "vhdx",
}
ARCHIVE_EXTENSIONS = {"zip", "rar", "7z", "tar", "gz"}

CREDENTIAL_PHRASES = [
    "verify your account",
    "confirm your password",
    "update your login",
    "sign in to verify",
    "password expired",
    "password will expire",
    "unusual sign-in",
    "unusual login",
    "confirm your identity",
    "validate your account",
    "account verification required",
    "your account has been locked",
]

PAYMENT_PHRASES = [
    "update bank details",
    "new bank details",
    "new payment instructions",
    "change of bank account",
    "updated bank account",
    "new account details for payment",
    "wire the outstanding",
    "remit payment to",
]

URGENCY_PHRASES = [
    "urgent",
    "act now",
    "immediately",
    "within 24 hours",
    "account will be closed",
    "account will be suspended",
    "final notice",
    "last warning",
]

GENERIC_GREETINGS = [
    "dear customer",
    "dear user",
    "dear valued customer",
    "dear sir/madam",
    "hello customer",
]

URL_RE = re.compile(r"https?://[^\s<>'\"()]+", re.IGNORECASE)
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+", re.IGNORECASE)


def levenshtein(a, b):
    """Plain edit distance between two short strings."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(
                prev[j] + 1,
                cur[j - 1] + 1,
                prev[j - 1] + (0 if ca == cb else 1),
            ))
        prev = cur
    return prev[-1]


def registrable_domain(host):
    """Naive registrable domain: the last two labels.

    Approximate for multi-part public suffixes such as co.uk; the
    limitation is documented in docs/triage-rules.md.
    """
    host = host.strip().lower().rstrip(".")
    if host.startswith("www."):
        host = host[4:]
    labels = [label for label in host.split(".") if label]
    if len(labels) >= 2:
        return ".".join(labels[-2:])
    return host


def domain_of(address):
    """Registrable domain of an email address, or '' if unparseable."""
    _, addr = parseaddr(address or "")
    if "@" not in addr:
        return ""
    return registrable_domain(addr.rsplit("@", 1)[1])


def host_of_address(address):
    """Full lowercase host of an email address, or '' if unparseable."""
    _, addr = parseaddr(address or "")
    if "@" not in addr:
        return ""
    return addr.rsplit("@", 1)[1].strip().lower()


def host_of_url(url):
    """Lowercase host of a URL, without port or userinfo."""
    text = url.split("://", 1)[-1]
    text = text.split("/", 1)[0]
    if "@" in text:
        text = text.rsplit("@", 1)[1]
    return text.split(":", 1)[0].lower()


class LinkParser(HTMLParser):
    """Collect (visible text, href) pairs from an HTML body."""

    def __init__(self):
        super().__init__()
        self.links = []
        self._href = None
        self._text = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.links.append(("".join(self._text).strip(), self._href))
            self._href = None
            self._text = []


def load_brands(path):
    """Load the brand config. Missing file means an empty brand list."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"brands": [], "allowlist_domains": [],
                "free_mail_domains": [], "suspicious_tlds": [],
                "url_shorteners": []}
    data.setdefault("brands", [])
    data.setdefault("allowlist_domains", [])
    data.setdefault("free_mail_domains", [])
    data.setdefault("suspicious_tlds", [])
    data.setdefault("url_shorteners", [])
    return data


def parse_email_file(path):
    """Parse a saved .eml/.txt/.md file into one flat record."""
    raw = Path(path).read_bytes()
    msg = message_from_bytes(raw)
    text_parts = []
    html_parts = []
    attachments = []
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            filename = part.get_filename()
            if filename:
                attachments.append({
                    "filename": filename,
                    "content_type": ctype,
                })
                continue
            try:
                payload = part.get_payload(decode=True)
                content = payload.decode(
                    part.get_content_charset() or "utf-8", "replace"
                ) if payload else ""
            except (LookupError, ValueError):
                content = ""
            if ctype == "text/plain":
                text_parts.append(content)
            elif ctype == "text/html":
                html_parts.append(content)
    else:
        ctype = msg.get_content_type()
        try:
            payload = msg.get_payload(decode=True)
            content = payload.decode(
                msg.get_content_charset() or "utf-8", "replace"
            ) if payload else ""
        except (LookupError, ValueError):
            content = ""
        if ctype == "text/html":
            html_parts.append(content)
        else:
            text_parts.append(content)
    # A .txt/.md file with no mail headers parses as one text part;
    # the From/Subject fields will simply be empty.
    return {
        "from": str(msg.get("From", "") or ""),
        "reply_to": str(msg.get("Reply-To", "") or ""),
        "return_path": str(msg.get("Return-Path", "") or ""),
        "subject": str(msg.get("Subject", "") or ""),
        "auth_results": str(msg.get("Authentication-Results", "") or ""),
        "received_count": len(msg.get_all("Received", [])),
        "body_text": "\n".join(text_parts),
        "body_html": "\n".join(html_parts),
        "attachments": attachments,
    }


def collect_links(record):
    """All links: (visible text, href) from HTML plus bare URLs in text."""
    links = []
    parser = LinkParser()
    if record["body_html"]:
        parser.feed(record["body_html"])
        links.extend(parser.links)
    body = record["body_text"] + "\n" + record["subject"]
    for url in URL_RE.findall(body):
        links.append((url, url))
    seen = set()
    unique = []
    for text, href in links:
        key = (text, href)
        if key not in seen:
            seen.add(key)
            unique.append((text, href))
    return unique


def brand_claimed_in_display_name(display_name, brands):
    """The brand name a display name claims, or None."""
    name = display_name.lower()
    for brand in brands:
        if brand["name"].lower() in name:
            return brand
    return None


def is_lookalike(sender_host, sender_domain, brand):
    """True when a sender host imitates a brand's official domain.

    The full host is checked, not just the registrable part, so a
    brand name used as a subdomain of an unrelated domain
    (paypal.com.evil.example) is caught. A subdomain of the
    brand's own official domain (mail.paypal.com) is not.
    """
    core = brand["domains"][0].split(".")[0].lower()
    if sender_domain in [d.lower() for d in brand["domains"]]:
        return False
    for label in sender_host.split("."):
        parts = [label] + label.split("-")
        for part in parts:
            if part == core:
                return True  # brand name as a subdomain of another domain
            if core in part and part != core:
                return True  # paypal-support, paypalsecure, ...
            if len(part) >= 4 and levenshtein(part, core) <= 2:
                return True  # paypa1, micros0ft, ...
    return False


def triage(record, config):
    """Score one parsed email. Returns the full verdict dict."""
    brands = config.get("brands", [])
    allowlist = {d.lower() for d in config.get("allowlist_domains", [])}
    free_mail = {d.lower() for d in config.get("free_mail_domains", [])}
    shorteners = {d.lower() for d in config.get("url_shorteners", [])}
    bad_tlds = {t.lower() for t in config.get("suspicious_tlds", [])}

    signals = []
    could_not_check = []

    def add(check, weight, evidence):
        signals.append({"check": check, "weight": weight,
                        "evidence": evidence})

    from_domain = domain_of(record["from"])
    display_name, _addr = parseaddr(record["from"])
    body = (record["body_text"] + "\n" + record["body_html"]).lower()
    links = collect_links(record)
    claimed = brand_claimed_in_display_name(display_name or "", brands)

    # --- Authentication results -------------------------------------
    auth = record["auth_results"].lower()
    if not auth:
        could_not_check.append(
            "email authentication (SPF/DKIM/DMARC): no "
            "Authentication-Results header in this copy, so the "
            "sender cannot be verified from headers alone"
        )
    else:
        failed = [name for name in ("spf", "dkim", "dmarc")
                  if f"{name}=fail" in auth]
        if failed:
            add("auth_fail", WEIGHT_STRONG,
                f"Authentication-Results shows failed checks: "
                f"{', '.join(failed)}")
        passed = [name for name in ("spf", "dkim", "dmarc")
                  if f"{name}=pass" in auth]
        if passed and not failed:
            signals.append({"check": "auth_pass", "weight": 0,
                            "evidence": "Authentication-Results shows "
                            f"passed checks: {', '.join(passed)}"})

    # --- Sender identity --------------------------------------------
    if claimed and from_domain:
        official = [d.lower() for d in claimed["domains"]]
        if from_domain not in official and from_domain not in allowlist:
            add("display_name_spoof", WEIGHT_STRONG,
                f"display name claims {claimed['name']} but the sender "
                f"domain is {from_domain}, not "
                f"{', '.join(official)}")
    if from_domain and from_domain not in allowlist:
        sender_host = host_of_address(record["from"])
        for brand in brands:
            if is_lookalike(sender_host, from_domain, brand):
                add("lookalike_domain", WEIGHT_STRONG,
                    f"sender domain {from_domain} looks like an "
                    f"imitation of {brand['name']} "
                    f"({brand['domains'][0]})")
                break
    if from_domain in free_mail and claimed:
        add("free_mail_brand_claim", WEIGHT_STRONG,
            f"sender uses a free mailbox ({from_domain}) while "
            f"claiming to be {claimed['name']}")

    reply_domain = domain_of(record["reply_to"])
    if reply_domain and from_domain and reply_domain != from_domain:
        add("reply_to_mismatch", WEIGHT_MEDIUM,
            f"Reply-To goes to {reply_domain} but the mail claims "
            f"to come from {from_domain}")
    return_domain = domain_of(record["return_path"])
    if return_domain and from_domain and return_domain != from_domain:
        add("return_path_mismatch", WEIGHT_MEDIUM,
            f"Return-Path goes to {return_domain} but the mail "
            f"claims to come from {from_domain}")

    # --- Links -------------------------------------------------------
    for text, href in links:
        if not href.lower().startswith("http"):
            continue
        href_host = host_of_url(href)
        href_domain = registrable_domain(href_host)
        text_domain = ""
        text_urls = URL_RE.findall(text)
        if text_urls:
            text_domain = registrable_domain(host_of_url(text_urls[0]))
        elif "." in text and " " not in text.strip():
            text_domain = registrable_domain(text.strip())
        if text_domain and text_domain != href_domain:
            add("link_text_mismatch", WEIGHT_STRONG,
                f"link shows {text.strip()[:60]} but goes to "
                f"{href_domain}")
        if href_host.startswith("xn--") or ".xn--" in href_host:
            add("punycode_domain", WEIGHT_MEDIUM,
                f"link host uses punycode (xn--): {href_host}")
        if re.match(r"^\d+\.\d+\.\d+\.\d+$", href_host):
            add("ip_literal_url", WEIGHT_MEDIUM,
                f"link points at a raw IP address: {href_host}")
        if "@" in href.split("://", 1)[-1].split("/", 1)[0]:
            add("credentials_in_url", WEIGHT_STRONG,
                "link hides a username/password before the @ sign")
        if href_domain in shorteners:
            add("url_shortener", WEIGHT_WEAK,
                f"link uses a URL shortener ({href_domain}) so the "
                f"real destination is hidden")
        tld = href_domain.rsplit(".", 1)[-1] if "." in href_domain else ""
        if tld in bad_tlds:
            add("suspicious_tld", WEIGHT_WEAK,
                f"link uses a .{tld} domain, a TLD often used in "
                f"phishing")
    if not links:
        could_not_check.append(
            "links: this copy contains no links to check"
        )

    # --- Attachments --------------------------------------------------
    for att in record["attachments"]:
        name = att["filename"]
        ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        if ext in DANGEROUS_EXTENSIONS:
            add("dangerous_attachment", WEIGHT_STRONG,
                f"attachment {name} is an executable-type file; "
                f"never open it from this mail")
        elif ext in ARCHIVE_EXTENSIONS:
            add("archive_attachment", WEIGHT_WEAK,
                f"attachment {name} is an archive; open it only if "
                f"you were expecting it")

    # --- QR-code lure --------------------------------------------------
    # December 2026 holiday campaigns hid the destination inside a QR
    # code in a PDF attachment, so no URL ever appeared in the mail for
    # a filter (or this script) to check. The script never decodes a
    # QR code; it flags the pattern and says what it could not check.
    if "qr code" in body or "scan the code" in body or "scan to" in body:
        has_pdf = any(a["filename"].lower().endswith(".pdf")
                      for a in record["attachments"])
        add("qr_code_lure", WEIGHT_MEDIUM,
            "mail asks you to scan a QR code"
            + (" in a PDF attachment" if has_pdf else "")
            + "; the destination is hidden inside the image and "
              "cannot be checked from this copy — do not scan it "
              "with a personal phone")
        could_not_check.append(
            "QR code destination: this script does not decode QR "
            "codes, so where the code leads is unverified"
        )

    # --- Language -----------------------------------------------------
    has_link = bool(links)
    found = [p for p in CREDENTIAL_PHRASES if p in body]
    if found and has_link:
        add("credential_harvest", WEIGHT_MEDIUM,
            f"mail asks you to verify or log in ({found[0]}) and "
            f"includes a link")
    found_pay = [p for p in PAYMENT_PHRASES if p in body]
    if found_pay:
        add("payment_redirect", WEIGHT_MEDIUM,
            f"mail asks for a payment change ({found_pay[0]}); "
            f"verify any bank-detail change by phone, never by "
            f"replying to this mail")
    found_urg = [p for p in URGENCY_PHRASES if p in body]
    if found_urg:
        add("urgency_pressure", WEIGHT_WEAK,
            f"mail pushes urgency ({found_urg[0]})")
    if claimed:
        found_greet = [g for g in GENERIC_GREETINGS if g in body]
        if found_greet:
            add("generic_greeting", WEIGHT_WEAK,
                f"mail opens with a generic greeting "
                f"({found_greet[0]}) while claiming to be "
                f"{claimed['name']}")

    score = sum(s["weight"] for s in signals)
    if score >= PHISHING_MIN:
        verdict = "PHISHING"
        meaning = ("Treat this mail as a phishing attempt. Do not "
                   "click anything, do not reply, do not download "
                   "the attachment. Delete it, or report it to "
                   "your IT person or email provider.")
    elif score >= SUSPICIOUS_MIN:
        verdict = "SUSPICIOUS"
        meaning = ("Something about this mail does not add up. Do "
                   "not click or reply yet. Check it through a "
                   "channel you already trust — the company's real "
                   "site or a phone number you already have — "
                   "before acting on anything it asks.")
    else:
        verdict = "SAFE"
        meaning = ("No phishing signals were found in the checks "
                   "run. That is not proof the mail is clean — it "
                   "only means nothing in this copy raised a flag. "
                   "If you were not expecting it, still check the "
                   "sender through a known channel.")
    return {
        "verdict": verdict,
        "score": score,
        "from": record["from"],
        "subject": record["subject"],
        "signals": signals,
        "could_not_check": could_not_check,
        "meaning": meaning,
        "links": [{"text": t, "href": h} for t, h in links],
        "attachments": record["attachments"],
    }


def human_report(result):
    """Plain-English report for the owner."""
    lines = [
        f"Verdict: {result['verdict']} (score {result['score']})",
        f"From: {result['from'] or '(unknown)'}",
        f"Subject: {result['subject'] or '(none)'}",
        "",
        result["meaning"],
        "",
        "Evidence:",
    ]
    if result["signals"]:
        for sig in result["signals"]:
            lines.append(f" - [{sig['weight']}] {sig['evidence']}")
    else:
        lines.append(" - none: no check raised a flag")
    lines.append("")
    lines.append("What could not be checked:")
    if result["could_not_check"]:
        for item in result["could_not_check"]:
            lines.append(f" - {item}")
    else:
        lines.append(" - nothing: every listed check ran")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Triage one saved suspicious email "
                    "(SAFE / SUSPICIOUS / PHISHING)."
    )
    parser.add_argument("email_file", help="saved .eml, .txt or .md file")
    parser.add_argument("--json", action="store_true",
                        help="print the verdict as JSON")
    parser.add_argument("--brands", default=None,
                        help="path to a known-brands JSON config")
    args = parser.parse_args(argv)

    path = Path(args.email_file)
    if not path.is_file():
        print(f"error: no such file: {args.email_file}", file=sys.stderr)
        return 1
    if args.brands:
        brands_path = Path(args.brands)
    else:
        brands_path = Path(__file__).resolve().parent.parent / "config" \
            / "known-brands.json"
    config = load_brands(brands_path)
    try:
        record = parse_email_file(path)
    except (OSError, ValueError) as exc:
        print(f"error: could not read {args.email_file}: {exc}",
              file=sys.stderr)
        return 1
    result = triage(record, config)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(human_report(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
