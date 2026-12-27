#!/usr/bin/env python3
"""Making Tax Digital for Income Tax: HMRC categories, update periods and deadlines, and the rules that suggest a
category for a bank transaction. Categories follow HMRC's 'Making Tax Digital for Income Tax: quarterly update
direction' (updated 27 March 2026). Standard library only.
"""
import json, re
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

DIRECTION = "HMRC quarterly update direction, updated 27 March 2026"
VAT_THRESHOLD = Decimal("90000")

# code: (kind, HMRC wording). kind: income, expense, or finance (residential finance costs: always reported apart)
CATEGORIES = {
    "self-employment": {
        "turnover": ("income", "Turnover"),
        "other_income": ("income", "Other business income"),
        "cost_of_goods": ("expense", "Cost of goods bought for resale or goods used"),
        "subcontractors": ("expense", "Construction industry - payments to subcontractors"),
        "staff": ("expense", "Wages, salaries, and other staff costs"),
        "car_van_travel": ("expense", "Car, van, and travel expenses"),
        "premises": ("expense", "Rent, rates, power, and insurance costs"),
        "repairs": ("expense", "Repairs and maintenance of property and equipment"),
        "office": ("expense", "Phone, fax, stationery, and other office costs"),
        "advertising": ("expense", "Advertising"),
        "entertainment": ("expense", "Business entertainment costs"),
        "loan_interest": ("expense", "Interest on bank and other loans"),
        "bank_charges": ("expense", "Bank, credit card and other financial charges"),
        "professional_fees": ("expense", "Accountancy, legal and other professional fees"),
        "other_expenses": ("expense", "Other business expenses"),
    },
    "uk-property": {
        "rent_income": ("income", "Total rent"),
        "other_property_income": ("income", "Other income from property"),
        "lease_premiums": ("income", "Premiums for the grant of a lease"),
        "reverse_premiums": ("income", "Reverse premiums and inducements"),
        "rent_rates_insurance": ("expense", "Rent, rates, insurance and ground rents"),
        "property_repairs": ("expense", "Property repairs and maintenance"),
        "nonres_finance": ("expense", "Non-residential property finance costs"),
        "property_fees": ("expense", "Legal, management and other professional fees"),
        "services": ("expense", "Costs of services provided, including wages"),
        "property_travel": ("expense", "Travel expenses"),
        "other_property_expenses": ("expense", "Other allowable property expenses"),
        "res_finance": ("finance", "Residential property finance costs"),
        "res_finance_bf": ("finance", "Residential finance costs brought forward"),
    },
    "foreign-property": {
        "foreign_rent": ("income", "Total rents and other receipts"),
        "foreign_premiums": ("income", "Premiums for the grant of a lease"),
        "foreign_expenses": ("expense", "Allowable property expenses (rent, repairs, legal fees, cost of services provided)"),
    },
}
STATUSES = ("business", "personal", "transfer", "duplicate", "receipt-matched", "ignore")


def money(x):
    return Decimal(str(x).replace(",", "").replace("£", "").strip() or "0").quantize(Decimal("0.01"), ROUND_HALF_UP)


def fmt(d):
    return f"£{d:,.2f}" if d >= 0 else f"-£{-d:,.2f}"


# ---------- tax year, periods and deadlines ----------
def tax_year_start(label):
    """'2026-27' or '2026' -> date(2026, 4, 6)."""
    return date(int(str(label)[:4]), 4, 6)


def periods(label, calendar=False):
    """Cumulative update periods: [(n, start, end, deadline)]. Standard: 6 Apr - 5 Jul/Oct/Jan/Apr. Calendar
    quarters: 1 Apr - 30 Jun/30 Sep/31 Dec/31 Mar. Deadlines are the same either way: 7 Aug, 7 Nov, 7 Feb, 7 May."""
    y = tax_year_start(label).year
    start = date(y, 4, 1) if calendar else date(y, 4, 6)
    ends = ([date(y, 6, 30), date(y, 9, 30), date(y, 12, 31), date(y + 1, 3, 31)] if calendar
            else [date(y, 7, 5), date(y, 10, 5), date(y + 1, 1, 5), date(y + 1, 4, 5)])
    deadlines = [date(y, 8, 7), date(y, 11, 7), date(y + 1, 2, 7), date(y + 1, 5, 7)]
    return [(i + 1, start, e, d) for i, (e, d) in enumerate(zip(ends, deadlines))]


def quarter_of(d, label, calendar=False):
    """Which quarter a date falls in (1-4), or None if outside the tax year."""
    ps = periods(label, calendar)
    if d < ps[0][1] or d > ps[-1][2]:
        return None
    prev_end = ps[0][1] - timedelta(days=1)
    for n, _, end, _ in ps:
        if prev_end < d <= end:
            return n
        prev_end = end


# ---------- rules that suggest a category ----------
# (regex on the description, direction: in/out/any, status, self-employment code, property code, note, check?)
# check=True means the suggestion needs a person to confirm it.
R = r"(?i)"
RULES = [
    (R + r"\b(to savings|from savings|internal transfer|own account|moved (to|from)|savings pot|to pot|from pot|isa transfer)\b", "any", "transfer",
     "", "", "money moved between your own accounts: not income or an expense", False),
    (R + r"\b(transfer|tfr|trf)\b", "any", "transfer", "", "",
     "a transfer: excluded if it's between your own accounts; if a customer or tenant paid you this way, it's income", True),
    (R + r"\b(credit card payment|card repayment|amex|american express|barclaycard|payment received.{0,10}thank you)\b", "any", "transfer", "", "",
     "paying off a credit card: count the card's own purchases instead (load that card's statement)", True),
    (R + r"\b(paye|hmrc employer|nest pension|employer pension)\b", "out", "business", "staff", "services",
     "employer PAYE or pension for staff", True),
    (R + r"\b(hmrc|self assessment|inland revenue|tax payment)\b", "any", "personal", "", "",
     "income tax payments and refunds aren't business income or expenses", False),
    (R + r"\b(drawings|to me|salary to self|owner draw)\b", "any", "personal", "", "",
     "money taken out for yourself (drawings): not an expense", False),
    (R + r"\bmortgage\b", "out", "business", "", "res_finance",
     "mortgage payment: only the INTEREST counts, as residential finance costs. Split the row: the interest from the "
     "lender's statement here, the rest as personal (capital)", True),
    (R + r"\b(loan repayment|funding circle|iwoca|start up loans|bounce back)\b", "out", "business", "loan_interest", "nonres_finance",
     "loan repayment: only the interest is an expense. Split off the capital as personal", True),
    (R + r"\b(interest)\b", "in", "personal", "", "",
     "bank interest received is savings income, reported elsewhere on the tax return, not in this update", False),
    (R + r"\b(overdraft interest|interest charged|loan interest)\b", "out", "business", "loan_interest", "nonres_finance", "interest paid", False),
    (R + r"\b(monthly fee|account fee|maintenance fee|service charge|bank charge|overdraft fee|card fee|non-sterling|"
     r"transaction fee|stripe fee|sumup fee|paypal fee|zettle fee|square fee|merchant fee)\b", "out", "business", "bank_charges",
     "other_property_expenses", "bank or card-processing charges", False),
    (R + r"\b(stripe|sumup|square|zettle|izettle|paypal|shopify|etsy|ebay|amazon payments|gocardless|takepayments)\b", "in", "business",
     "turnover", "other_property_income", "card or online sales payout", False),
    (R + r"\b(openrent|letting agent|lettings|property management|foxtons|purplebricks|haart|your move|countrywide|rightmove|zoopla)\b", "in",
     "business", "", "rent_income", "rent passed on by the letting agent or platform", False),
    (R + r"\b(openrent|letting agent|lettings|property management|foxtons|purplebricks|haart|your move|countrywide)\b", "out",
     "business", "", "property_fees", "letting agent or management fees", False),
    (R + r"\brent\b", "in", "business", "turnover", "rent_income", "rent received", False),
    (R + r"\b(rent|ground rent|service charge)\b", "out", "business", "premises", "rent_rates_insurance",
     "rent paid: business premises (or ground rent for a let property). Rent for your own home is personal", True),
    (R + r"\b(tesco|sainsbury|asda|morrisons|aldi|lidl|waitrose|co-?op food|iceland|m&s food|ocado|netflix|spotify|disney|"
     r"deliveroo|just eat|uber eats|apple\.com/bill|itunes|playstation|xbox|steam|gym|puregym|the gym group|nursery|school)\b",
     "out", "personal", "", "", "usually personal spending: change it if this was for the business", True),
    (R + r"\b(council tax)\b", "out", "personal", "", "rent_rates_insurance",
     "council tax: personal for your own home; a landlord's cost only for empty or let property where you pay it", True),
    (R + r"\b(shell|bp|esso|texaco|jet|gulf|murco|fuel|petrol|diesel|ev charg|podpoint|bp pulse|tesla supercharg|ringgo|paybyphone|"
     r"parking|ncp|dart charge|congestion|ulez|tfl|trainline|lner|avanti|gwr|national rail|uber|bolt|addison lee|dvla|kwik fit|halfords)\b",
     "out", "business", "car_van_travel", "property_travel", "fuel, parking or travel", False),
    (R + r"\b(screwfix|toolstation|wickes|b&q|b ?and ?q|travis perkins|jewson|city plumbing|plumbase|selco|howdens|cef|edmundson|"
     r"wolseley|builders merchant|topps tiles|magnet trade)\b", "out", "business", "cost_of_goods", "property_repairs",
     "trade supplier: materials for jobs (or repairs to a let property)", False),
    (R + r"\b(vodafone|o2|three|ee limited|ee ltd|giffgaff|bt group|bt\b|sky broadband|virgin media|plusnet|talktalk|royal mail|post office|"
     r"staples|viking|ryman|microsoft|google workspace|gsuite|adobe|dropbox|zoom|xero|quickbooks|freeagent|sage|canva|godaddy|ionos|"
     r"wix|squarespace|123-?reg)\b", "out", "business", "office", "other_property_expenses", "phone, internet, post, stationery or software", False),
    (R + r"\b(facebk|facebook ads|meta ads|google ads|adwords|vistaprint|checkatrade|rated people|mybuilder|yell|bark\.com|nextdoor ads|"
     r"instagram ads|tiktok ads|linkedin ads)\b", "out", "business", "advertising", "other_property_expenses", "advertising", False),
    (R + r"\b(accountants?|accountancy|bookkeep\w*|solicitors?|law firm|legal|lawyers?|conveyanc\w*|surveyors?|architects?)\b", "out", "business",
     "professional_fees", "property_fees", "accountancy, legal or other professional fees", False),
    (R + r"\b(insurance|aviva|axa|direct line|hiscox|simply business|admiral|zurich|rsa|allianz|policy expert)\b", "out", "business",
     "premises", "rent_rates_insurance", "insurance: business or landlord insurance counts; home, life or private car insurance doesn't", True),
    (R + r"\b(british gas|octopus|edf|ovo|e\.?on|scottish power|sse|bulb|utilita|so energy|thames water|severn trent|united utilities|"
     r"anglian water|yorkshire water|southern water|welsh water|dwr cymru|business rates)\b", "out", "business", "premises", "services",
     "energy, water or rates: for a business premises (or bills a landlord pays for tenants). Home bills are personal", True),
    (R + r"\b(gas safe|gas safety|epc|eicr|electrical safety|inventory|deposit protection|tds|dps|mydeposits|landlord licen)\b", "out",
     "business", "other_expenses", "other_property_expenses", "landlord compliance costs (certificates, deposit scheme, licence)", False),
    (R + r"\b(plumber|electrician|handyman|cleaner|cleaning|gardener|decorator|roofer|locksmith|pest control)\b", "out", "business",
     "repairs", "property_repairs", "repairs, maintenance or cleaning", True),
    (R + r"\b(restaurant|pub|bar|cafe|coffee|costa|starbucks|pret|greggs|mcdonald|nando)\b", "out", "personal", "entertainment", "",
     "food and drink: your own meals are personal; meals for clients are business entertainment", True),
]


def load_config(path):
    cfg = json.load(open(path, encoding="utf-8"))
    cfg.setdefault("tax_year", "2026-27")
    cfg.setdefault("calendar_quarters", False)
    cfg.setdefault("accounts", {})
    cfg.setdefault("rules", [])
    cfg.setdefault("subcontractors", [])
    ids = set()
    for b in cfg.get("businesses", []):
        if b.get("type") not in CATEGORIES:
            raise ValueError(f"business {b.get('id')}: type must be one of {', '.join(CATEGORIES)}")
        ids.add(b["id"])
    if not ids:
        raise ValueError("business.json needs at least one business (a sole trade, a UK property business or foreign property)")
    for acct, bid in cfg["accounts"].items():
        if bid not in ids | {"personal"}:
            raise ValueError(f"account '{acct}' maps to '{bid}', which isn't a business id or 'personal'")
    return cfg


def btype(cfg, bid):
    return next((b["type"] for b in cfg["businesses"] if b["id"] == bid), None)


def suggest(desc, amount, account, cfg, hint=""):
    """-> (business id, status, category code, note, check). Custom rules first, then subcontractors, then the
    built-in rules, then the bank's own category hint, then a default that always asks for a check."""
    direction = "in" if amount > 0 else "out"
    default_b = cfg["accounts"].get(account) or (cfg["businesses"][0]["id"] if len(cfg["businesses"]) == 1 else "")
    if default_b == "personal":
        return "", "personal", "", f"from the {account} account, set as personal in business.json", False
    for r in cfg["rules"]:
        if re.search(r["match"], desc, re.I) and r.get("direction", "any") in ("any", direction):
            b = r.get("business", default_b)
            return b, r.get("status", "business"), r.get("category", ""), r.get("note", "your rule: " + r["match"]), bool(r.get("check"))
    for other in cfg["accounts"]:
        if other != account and other.lower() in desc.lower():
            return "", "transfer", "", f"to or from your own {other} account", False
    for name in cfg["subcontractors"]:
        if name.lower() in desc.lower() and direction == "out":
            return default_b, "business", "subcontractors", f"subcontractor {name} (CIS)", False
    t = btype(cfg, default_b)
    for rx, d, status, se, prop, note, check in RULES:
        rx = rx[:-2] + r"(?:s|es)?\b" if rx.endswith(r")\b") else rx  # plurals: ELECTRICIANS, CLEANERS
        if d in ("any", direction) and re.search(rx, desc):
            if status != "business":
                return (default_b if status == "personal" and (se or prop) else ""), status, "", note, check
            code = se if t == "self-employment" else prop if t == "uk-property" else ("foreign_rent" if direction == "in" else "foreign_expenses")
            if not code:
                return "", "personal", "", note + " (not a cost of this kind of business)", True
            return default_b, "business", code, note, check or not default_b
    if hint in ("own_transfer_in", "own_transfer_out", "card_payment"):
        return "", "transfer", "", "the bank marks this as a transfer between your own accounts", False
    if hint in ("tax", "loan_proceeds"):
        return "", "personal", "", f"the bank marks this as {hint.replace('_', ' ')}: not business income or an expense", True
    if not default_b:
        return "", "business", "", "which business is this for? (no account mapping in business.json)", True
    if direction == "in":
        code = {"self-employment": "turnover", "uk-property": "rent_income", "foreign-property": "foreign_rent"}[t]
        return default_b, "business", code, "money in with no matching rule: confirm it's income (not a loan, refund or gift)", True
    code = {"self-employment": "other_expenses", "uk-property": "other_property_expenses", "foreign-property": "foreign_expenses"}[t]
    return default_b, "business", code, "not recognised: choose the category, or mark it personal", True
