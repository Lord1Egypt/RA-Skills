"""Checks that need no rule files: invoice arithmetic (mirroring the EN 16931 calculation rules), identifier
check digits (IBAN, SIREN, SIRET) and France's 2026 invoice mentions. Each finding is a dict:
{id, level (error|warning|info), title, detail, field}. Standard library only.
"""
import re
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")


def r2(v):
    return v.quantize(CENT, rounding=ROUND_HALF_UP)


def money(v):
    return "-" if v is None else f"{v:,.2f}"


def _f(fid, level, title, detail, field=None, fix=None):
    return {"id": fid, "level": level, "title": title, "detail": detail, "field": field, "fix": fix}


def arithmetic(s):
    """The totals rules of EN 16931 (BR-CO-10 to BR-CO-17, BR-S-08), recomputed from the invoice's own figures."""
    out = []
    lines = [l["BT-131"] for l in s["lines"] if l["BT-131"] is not None]
    allow = [a["amount"] for a in s["doc_ac"] if not a["charge"] and a["amount"] is not None]
    charge = [a["amount"] for a in s["doc_ac"] if a["charge"] and a["amount"] is not None]

    def check(rule, got, want, what):
        if got is not None and want is not None and r2(got) != r2(want):
            out.append(_f(rule, "error", what, f"the invoice says {money(got)}; its own figures give {money(want)} "
                          f"(difference {money(got - want)})"))

    if lines:
        check("BR-CO-10", s["BT-106"], sum(lines), "Sum of the line amounts (BT-106) doesn't match the lines")
    if allow or s["BT-107"] is not None:
        check("BR-CO-11", s["BT-107"] or Decimal(0), sum(allow, Decimal(0)), "Total allowances (BT-107) don't match")
    if charge or s["BT-108"] is not None:
        check("BR-CO-12", s["BT-108"] or Decimal(0), sum(charge, Decimal(0)), "Total charges (BT-108) don't match")
    if s["BT-106"] is not None:
        check("BR-CO-13", s["BT-109"], s["BT-106"] - (s["BT-107"] or 0) + (s["BT-108"] or 0),
              "Total without VAT (BT-109) isn't lines - allowances + charges")
    if s["vat"]:
        vsum = sum((v["BT-117"] or Decimal(0)) for v in s["vat"])
        check("BR-CO-14", s["BT-110"] if s["BT-110"] is not None else Decimal(0), vsum,
              "Total VAT (BT-110) isn't the sum of the VAT breakdown")
    if s["BT-109"] is not None:
        check("BR-CO-15", s["BT-112"], s["BT-109"] + (s["BT-110"] or 0), "Total with VAT (BT-112) isn't total without VAT + VAT")
    if s["BT-112"] is not None:
        check("BR-CO-16", s["BT-115"], s["BT-112"] - (s["BT-113"] or 0) + (s["BT-114"] or 0),
              "Amount due (BT-115) isn't total with VAT - paid + rounding")
    for v in s["vat"]:
        cat, rate, base, tax = v["BT-118"], v["BT-119"], v["BT-116"], v["BT-117"]
        if None in (rate, base, tax):
            continue
        want = r2(base * rate / 100)
        if abs(tax - want) > CENT:
            out.append(_f("BR-CO-17", "error", f"VAT for category {cat} at {rate}% isn't base x rate",
                          f"{money(base)} x {rate}% = {money(want)}, but the invoice says {money(tax)}", "BT-117"))
        lines_cat = sum((l["BT-131"] for l in s["lines"]
                         if l["BT-151"] == cat and l["BT-131"] is not None and _same(l["BT-152"], rate)), Decimal(0))
        acs = sum(((a["amount"] if a["charge"] else -a["amount"]) for a in s["doc_ac"]
                   if a["category"] == cat and a["amount"] is not None and _same(a["rate"], rate)), Decimal(0))
        if s["lines"] and r2(base) != r2(lines_cat + acs):
            out.append(_f(f"{CAT_RULE.get(cat, 'BR-' + str(cat))}-08", "error",
                          f"Taxable amount for category {cat} at {rate}% doesn't match the lines",
                          f"the breakdown says {money(base)}; lines {money(lines_cat)} plus allowances/charges "
                          f"{money(acs)} give {money(lines_cat + acs)}", "BT-116"))
    return out


def line_amounts(s):
    """Each line's amount (BT-131) against quantity x net price / base quantity + line charges - allowances.
    EN 16931 has no rule for this (Peppol's PEPPOL-EN16931-R120 has), so a mismatch is a warning. Whole-unit rounding
    (e.g. HUF) and a base quantity the amount ignores are accepted."""
    out = []
    for ln in s["lines"]:
        qty, price, got = ln["BT-129"], ln["BT-146"], ln["BT-131"]
        if None in (qty, price, got):
            continue
        ac = ln.get("ac") or 0
        want = r2(qty * price / (ln.get("BT-149") or 1) + ac)
        alt = (want, r2(qty * price + ac))  # some files put a base quantity that the amount doesn't use
        if all(abs(r2(got) - w) > CENT and not (got == got.to_integral_value() and w.to_integral_value(ROUND_HALF_UP) == got)
               for w in alt):
            out.append(_f("LINE-AMOUNT", "warning", f"Line {ln['BT-126'] or '?'}: the amount isn't quantity x price",
                          f"{qty} x {money(price)}" + (f" per {ln['BT-149']}" if ln.get("BT-149") not in (None, 1) else "")
                          + (f" {'+' if ln['ac'] > 0 else '-'} {money(abs(ln['ac']))} line charges/allowances" if ln.get("ac") else "")
                          + f" = {money(want)}, but the line says {money(got)}", "BT-131",
                          "Ask the seller which figure is right (quantity, price or amount) and to reissue the invoice"))
    return out


CAT_RULE = {"S": "BR-S", "Z": "BR-Z", "E": "BR-E", "AE": "BR-AE", "K": "BR-IC", "G": "BR-G", "O": "BR-O",
            "L": "BR-IG", "M": "BR-IP"}


def _same(a, b):
    return (a or Decimal(0)) == (b or Decimal(0))


# ---------------------------------------------------------------- identifiers

def luhn(digits):
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = int(ch)
        if i % 2:
            n *= 2
            n -= 9 if n > 9 else 0
        total += n
    return total % 10 == 0


def siren_ok(v):
    return bool(re.fullmatch(r"\d{9}", v)) and luhn(v)


def siret_ok(v):
    if not re.fullmatch(r"\d{14}", v):
        return False
    if v.startswith("356000000"):  # La Poste establishments use a different rule
        return sum(int(c) for c in v) % 5 == 0
    return luhn(v)


def iban_ok(v):
    v = re.sub(r"\s", "", v).upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{8,30}", v):
        return False
    n = "".join(str(int(c, 36)) for c in v[4:] + v[:4])
    return int(n) % 97 == 1


def identifiers(s):
    out = []
    iban = s.get("BT-84")
    if iban and re.match(r"^[A-Za-z]{2}\d{2}", iban.replace(" ", "")) and not iban_ok(iban):
        out.append(_f("IBAN", "error", "The bank account (BT-84) looks like an IBAN but its check digits are wrong",
                      f"{iban}: a typo in the account number would send the payment nowhere", "BT-84",
                      "Sending: copy the IBAN again from your bank details (RIB) and reissue. Receiving: don't pay "
                      "until the seller confirms the account by phone, on a number you already know (wrong bank "
                      "details can also be invoice fraud)"))
    for who, bt in (("seller", "BT-30"), ("buyer", "BT-47")):
        p = s[who]
        v = (p.get("legal_id") or "").replace(" ", "")
        scheme = p.get("legal_scheme")
        french = scheme in ("0002", "0009") or (p.get("country") == "FR" and v.isdigit() and len(v) in (9, 14))
        if not french:
            continue
        if len(v) == 9 and v.isdigit():
            if not siren_ok(v):
                out.append(_f("SIREN", "error", f"The {who}'s SIREN ({bt}) fails its check digit",
                              f"{v} is not a valid SIREN: a typo, or a made-up number", bt))
            if scheme == "0009":
                out.append(_f("SIREN", "warning", f"The {who}'s identifier ({bt}) is 9 digits but uses scheme 0009 (SIRET)",
                              "scheme 0002 is for the 9-digit SIREN", bt))
        elif len(v) == 14 and v.isdigit():
            if not siret_ok(v):
                part = "valid" if siren_ok(v[:9]) else "also invalid"
                out.append(_f("SIRET", "error", f"The {who}'s SIRET ({bt}) fails its check digit",
                              f"{v} is not a valid SIRET (its SIREN part {v[:9]} is {part})", bt))
            if scheme == "0002":
                out.append(_f("SIREN", "warning", f"The {who}'s identifier ({bt}) is a 14-digit SIRET sent with scheme 0002 (SIREN)",
                              f"send the SIREN ({v[:9]}) with scheme 0002, or keep the SIRET with scheme 0009", bt))
        else:
            out.append(_f("SIREN", "error", f"The {who}'s French identifier ({bt}) is not 9 (SIREN) or 14 (SIRET) digits",
                          f"'{v or '(empty)'}'", bt))
    return out


# ---------------------------------------------------------------- France 2026

BT8 = {"3": "on the invoice date (VAT on debits)", "5": "on the invoice date (VAT on debits)",
       "35": "on the delivery date", "29": "on the delivery date",
       "432": "on payment (VAT on receipts)", "72": "on payment (VAT on receipts)"}


def is_french(s):
    return s["seller"].get("country") == "FR" and s["buyer"].get("country") in ("FR", None)


LEVELS = {"MINIMUM": "minimum", "BASIC WL": "basicwl", "BASIC": "en16931", "EN 16931": "en16931", "COMFORT": "en16931",
          "EXTENDED": "extended", "XRECHNUNG": "xrechnung"}


def container(info):
    """A Factur-X/ZUGFeRD PDF declares its profile in the metadata; it should match the XML (BT-24)."""
    out = []
    level = (info.get("xmp_level") or "").upper().strip()
    want = LEVELS.get(level)
    if want and info.get("family") not in (want, "unknown") and not (want == "en16931" and info.get("family") == "peppol"):
        out.append(_f("PDF-PROFILE", "warning", "The PDF's metadata and the invoice XML disagree about the profile",
                      f"the PDF says {level}, the XML says {info.get('spec')}: receivers may reject or misread it"))
    if info.get("source") == "pdf" and not level:
        out.append(_f("PDF-PROFILE", "warning", "The PDF doesn't declare a Factur-X or ZUGFeRD profile in its metadata",
                      "the invoice XML is inside, but software that looks for the declaration may treat the file as "
                      "an ordinary PDF", None, "Export it again as Factur-X/ZUGFeRD from the invoicing software"))
    if info.get("spec_id") and "kosit:standard:xrechnung_" in info["spec_id"]:
        out.append(_f("XR-VERSION", "warning", "This is an old XRechnung version (before 3.0)",
                      f"{info['spec_id']}: German public buyers have required XRechnung 3.0 since February 2024", "BT-24"))
    return out


def france_mentions(s):
    """What the invoice carries for the four French mentions, for the report's table."""
    sir = (s["buyer"].get("legal_id") or "").replace(" ", "")
    d = s.get("delivery")
    return [("Buyer SIREN (BT-47)", f"{sir} (check digit {'OK' if siren_ok(sir[:9]) else 'fails'})" if sir else "missing"),
            ("Category of operation (BT-23)", s.get("BT-23") or "missing"),
            ("Delivery address (BG-15)", ", ".join(v for v in d.values() if v) if d else "none given"),
            ("VAT due point (BT-8)", s.get("BT-8") or "not given")]


def france(s, info):
    """France's e-invoicing reform (in force 1 Sep 2026): the four new mentions, per the DGFiP data list."""
    out = []
    fam = info.get("family")
    if fam == "minimum":
        out.append(_f("FR-PROFILE", "error", "Factur-X MINIMUM is not usable as an invoice under the French reform",
                      "it carries no line or VAT detail; the sender needs BASIC, EN 16931 or EXTENDED"))
    elif fam == "basicwl":
        out.append(_f("FR-PROFILE", "warning", "Factur-X BASIC WL is only accepted for a transition period in France",
                      "it has no invoice lines; ask the sender to move to BASIC, EN 16931 or EXTENDED"))
    buyer = s["buyer"]
    if buyer.get("country") in ("FR", None):
        if not buyer.get("legal_id"):
            out.append(_f("FR-SIREN", "warning", "The buyer's SIREN (BT-47) is missing",
                          "a new mandatory mention for invoices between French businesses (issuers: large and mid-size "
                          "companies from 1 Sep 2026, SMEs and micro-enterprises from 1 Sep 2027)", "BT-47"))
        elif buyer.get("legal_scheme") not in (None, "0002"):
            out.append(_f("FR-SIREN", "info", f"The buyer's identifier uses scheme {buyer.get('legal_scheme')}",
                          "the French reform expects the SIREN with scheme 0002", "BT-47"))
    cat = s.get("BT-23") or ""
    peppol = "peppol" in cat.lower() or fam == "peppol"
    if peppol:
        out.append(_f("FR-CATEGORY", "info", "Category of operation: carried as the Peppol France profile defines",
                      f"BT-23 holds the Peppol process id ({cat}); check the goods/services category with your platform"))
    elif not re.match(r"^[BSM]\d", cat):
        out.append(_f("FR-CATEGORY", "warning", "The category of operation (BT-23) is missing or not B/S/M",
                      f"BT-23 is '{cat or 'empty'}'; the French 'cadre de facturation' starts with B (goods), "
                      "S (services) or M (mixed), e.g. B1, S1, M1", "BT-23"))
    if cat[:1] in ("B", "M") and not s.get("delivery"):
        out.append(_f("FR-DELIVERY", "info", "No delivery address (BG-15)",
                      "required when the goods are delivered somewhere other than the buyer's address", "BG-15"))
    code = s.get("BT-8")
    if code:
        out.append(_f("FR-DEBITS", "info", f"VAT due {BT8.get(code, 'code ' + code)} (BT-8 = {code})",
                      "if the seller opted for VAT on debits, BT-8 must say so", "BT-8"))
    elif cat[:1] in ("S", "M"):
        out.append(_f("FR-DEBITS", "info", "No VAT point code (BT-8)",
                      "for services, if the seller opted for VAT on debits the invoice must say so in BT-8", "BT-8"))
    return out
