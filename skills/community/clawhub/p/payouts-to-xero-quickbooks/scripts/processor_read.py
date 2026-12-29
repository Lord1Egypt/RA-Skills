"""Read payment-processor exports into one shape. Supported: PayPal Activity Download, Stripe balance and payout
reconciliation exports (old and new column names), Shopify Payments transactions, Square transactions, and a
generic CSV with date, amount (gross), fee and net columns.

Row: {"date": date, "kind": sale|refund|payout|fee|dispute|adjustment|conversion|purchase|hold|transfer|other,
      "gross": float, "fee": float (a cost is negative), "net": float, "currency": str, "name": str, "ref": str,
      "payout_id": str, "payout_date": date|None, "raw_type": str, "line": int}
Standard library only."""
import csv
import io
import re
import unicodedata
from datetime import date

ALIASES = {
    "date": ("date", "created (utc)", "created_utc", "created", "transaction date", "date/time", "time created"),
    "time": ("time",),
    "type": ("type", "reporting_category", "transaction type", "category", "event type"),
    "status": ("status", "payout status", "transaction status"),
    "currency": ("currency", "currency code", "presentment currency"),
    "gross": ("gross", "amount", "total collected", "gross amount"),
    "fee": ("fee", "fees", "fee amount", "total fees"),
    "net": ("net", "net total", "net amount"),
    "name": ("name", "customer name", "customer", "customer_email", "customer email", "from email address", "description"),
    "ref": ("transaction id", "balance_transaction_id", "id", "order", "payment id", "invoice number", "charge_id", "source_id", "source"),
    "payout_id": ("automatic_payout_id", "payout id", "payout_id", "transfer id"),
    "payout_date": ("automatic_payout_effective_at", "payout date", "available on (utc)", "available_on_utc", "available on"),
    "impact": ("balance impact",),
    "balance": ("balance",),
    "desc": ("description", "item title", "subject", "note"),
}


def fold(s):
    return "".join(c for c in unicodedata.normalize("NFKD", str(s)) if not unicodedata.combining(c)).strip().lower()


def money(s):
    if s is None:
        return 0.0
    t = str(s).strip().replace("\u00a0", "").replace(" ", "").replace("\u2212", "-")
    if not t or t in ("-", "--"):
        return 0.0
    first = re.search(r"\d", t)
    neg = (t.startswith("(") and t.endswith(")")) or t.endswith("-") or bool(first and "-" in t[:first.start()])
    t = re.sub(r"[^\d.,]", "", t)
    if "," in t and "." in t:
        t = t.replace(",", "") if t.rfind(".") > t.rfind(",") else t.replace(".", "").replace(",", ".")
    elif "," in t:
        t = t.replace(",", ".") if re.search(r",\d{1,2}$", t) else t.replace(",", "")
    v = float(t) if t else 0.0
    return -v if neg else v


def detect(header):
    h = [fold(x) for x in header]
    joined = " | ".join(h)
    if "balance impact" in h and "gross" in h:
        return "PayPal"
    if "reporting_category" in h or "created (utc)" in h or "created_utc" in h or "balance_transaction_id" in h:
        return "Stripe"
    if "payout id" in h and "net" in h and ("transaction date" in h or "card brand" in h):
        return "Shopify"
    if "total collected" in h and "net total" in h:
        return "Square"
    if any(x in h for x in ("gross", "amount")) and "net" in h:
        return "Generic"
    raise ValueError("doesn't look like a PayPal, Stripe, Shopify or Square export (needs gross/amount, fee and net columns): "
                     + joined[:160])


def col(header, key):
    h = [fold(x) for x in header]
    for alias in ALIASES[key]:
        if alias in h:
            return h.index(alias)
    return None


def parse_date(s, order):
    s = s.strip()
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = re.match(r"(\d{1,2})[/.](\d{1,2})[/.](\d{2,4})", s)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        y += 2000 if y < 100 else 0
        return date(y, b, a) if order == "dmy" else date(y, a, b)
    mons = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
    m = re.match(r"([A-Za-z]{3})[a-z]*\.? (\d{1,2}),? (\d{4})", s) or None
    if m:
        return date(int(m.group(3)), mons[m.group(1).lower()], int(m.group(2)))
    m = re.match(r"(\d{1,2}) ([A-Za-z]{3})[a-z]*\.? (\d{4})", s)
    if m and m.group(2).lower() in mons:
        return date(int(m.group(3)), mons[m.group(2).lower()], int(m.group(1)))
    raise ValueError(f"unreadable date {s!r}")


def infer_order(values):
    nums = [re.match(r"(\d{1,2})[/.](\d{1,2})[/.]", v.strip()) for v in values]
    nums = [(int(m.group(1)), int(m.group(2))) for m in nums if m]
    if not nums:
        return "ymd", False
    if any(a > 12 for a, _ in nums):
        return "dmy", False
    if any(b > 12 for _, b in nums):
        return "mdy", False
    return "mdy", True


def kind_of(proc, t, gross):
    t = fold(t)
    if proc == "PayPal":
        if "currency conversion" in t:
            return "conversion"
        if "withdraw" in t or "transfer to bank" in t or "bank deposit to pp account" in t or "general credit card withdrawal" in t:
            return "payout" if gross < 0 else "transfer"
        if "hold" in t or "reserve" in t or "authorization" in t:
            return "hold"  # includes "Hold on Balance for Dispute Investigation" and its cancellation
        if "fee" in t and ("chargeback" in t or "dispute" in t):
            return "fee"
        if "refund" in t or "reversal" in t:
            return "refund"
        if "chargeback" in t or "dispute" in t:
            return "dispute"
        if "fee" in t:
            return "fee"
        if "payment" in t or "subscription" in t or "invoice" in t or "mobile" in t or "checkout" in t or "donation" in t:
            return "sale" if gross > 0 else "purchase"
        if "transfer" in t or "add funds" in t:
            return "transfer"
        return "sale" if gross > 0 else "other"
    if any(w in t for w in ("payout", "transfer")) and not any(w in t for w in ("reversal", "fail", "cancel", "return")):
        return "payout"
    if any(w in t for w in ("payout", "transfer")):
        return "adjustment"  # a failed or returned payout puts the money back in the balance
    if "refund" in t:
        return "refund"
    if "dispute" in t or "chargeback" in t:
        return "dispute"
    if t in ("stripe_fee", "fee", "application_fee", "tax", "network_cost") or t.endswith("_fee"):
        return "fee"
    if t in ("charge", "payment", "sale", "card", "charges", "payments") or "charge" in t:
        return "sale"
    if "adjust" in t or "reserve" in t:
        return "adjustment"
    return "sale" if gross > 0 else "other"


def read_processor(path, order=None):
    raw = open(path, "rb").read()
    text = None
    for enc in ("utf-8-sig", "utf-16", "cp1252"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    sep = "\t" if text.split("\n", 1)[0].count("\t") > text.split("\n", 1)[0].count(",") else ","
    rows = list(csv.reader(io.StringIO(text), delimiter=sep))
    hi = next((i for i, r in enumerate(rows[:15]) if len([c for c in r if c.strip()]) >= 3), None)
    if hi is None:
        raise ValueError("no header row found")
    header, body = rows[hi], [r for r in rows[hi + 1:] if any(c.strip() for c in r)]
    proc = detect(header)
    c = {k: col(header, k) for k in ALIASES}
    if proc == "Stripe" and c["gross"] is None:
        c["gross"] = col(header, "gross")
    get = lambda r, k: (r[c[k]].strip() if c[k] is not None and c[k] < len(r) else "")  # noqa: E731
    guessed = False
    if not order:
        order, guessed = infer_order([get(r, "date") for r in body])
    out, skipped = [], []
    for n, r in enumerate(body, hi + 2):
        try:
            d = parse_date(get(r, "date"), order)
        except ValueError as e:
            skipped.append(f"line {n}: {e}")
            continue
        status = fold(get(r, "status"))
        if proc == "PayPal" and (fold(get(r, "impact")) == "memo" or status in ("pending", "denied", "removed", "reversed")):
            skipped.append(f"line {n}: {get(r, 'type')} ({get(r, 'status') or 'memo'}) doesn't change the balance")
            continue
        gross, fee, net = money(get(r, "gross")), money(get(r, "fee")), money(get(r, "net"))
        if c["net"] is None:
            net = gross + fee
        # fee sign: PayPal writes fees negative; Stripe, Shopify and Square write them positive and subtract
        if abs((gross + fee) - net) < 0.005:
            fee_cost = fee
        elif abs((gross - fee) - net) < 0.005:
            fee_cost = -fee
        else:
            fee_cost = net - gross
            skipped.append(f"line {n}: gross {gross:.2f}, fee {fee:.2f} and net {net:.2f} don't add up; fee taken as {fee_cost:.2f}")
        kind = kind_of(proc, get(r, "type"), gross)
        pd = get(r, "payout_date")
        try:
            pdate = parse_date(pd, order) if pd else None
        except ValueError:
            pdate = None
        name = get(r, "name") or get(r, "desc")
        out.append({"date": d, "kind": kind, "gross": round(gross, 2), "fee": round(fee_cost, 2), "net": round(net, 2),
                    "currency": (get(r, "currency") or "").upper(), "name": name, "ref": get(r, "ref"),
                    "payout_id": get(r, "payout_id"), "payout_date": pdate, "raw_type": get(r, "type"), "line": n,
                    "balance": money(get(r, "balance")) if get(r, "balance") else None,
                    "payout_status": fold(get(r, "status")) if proc == "Shopify" else ""})
    return proc, out, skipped, (order, guessed)
