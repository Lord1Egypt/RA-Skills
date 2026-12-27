#!/usr/bin/env python3
"""smb-bookkeeper — invoice, expense, overdue-reminder and cash-flow tool.

SAMPLE v0.2.0. Stdlib only, no network, no API key, no account.
Data lives in plain JSON files the owner can open, copy and take anywhere.

One input (a small JSON file) -> a printable invoice (HTML or Markdown),
a quote, or a receipt. A JSON expense ledger, an overdue scanner that
drafts the next payment reminder (never sends it), and a simple
cash-flow view. Tax is always a user setting: a named tax + a rate the
owner types in, default 0% / no tax. No rate is ever hard-coded.

Money rules (v0.2.0): money rounds half-up (ROUND_HALF_UP), never
banker's rounding; quantities are kept exact, never rounded as money;
tax is computed per line on the discounted line amount; whether an
invoice is paid is derived from its balance, never from the status
string; money is never summed across currencies — a mixed-currency
ledger reports per-currency totals instead. Ledger commands exit 2
when the ledger has a problem (a skipped row, a duplicate number, a
"paid" invoice that still has a balance, an overpayment, a payment
with no paid date) — the report still prints, but the exit code says
do not trust it yet.

Usage:
    python3 scripts/bookkeeper.py --help
    python3 scripts/bookkeeper.py invoice --input samples/invoice-input.json --out out/invoice.html
    python3 scripts/bookkeeper.py receipt --input samples/invoice-input.json --out out/receipt.html --paid-date 2026-11-05 --amount-paid 4500
    python3 scripts/bookkeeper.py expense add --ledger samples/expenses.json --date 2026-11-11 --category Materials --amount 1200 --note "copper wire"
    python3 scripts/bookkeeper.py expense list --ledger samples/expenses.json --month 2026-11
    python3 scripts/bookkeeper.py expense export --ledger samples/expenses.json --out out/expenses.csv
    python3 scripts/bookkeeper.py overdue --invoices samples/invoices.json --as-of 2026-11-11
    python3 scripts/bookkeeper.py cashflow --invoices samples/invoices.json --expenses samples/expenses.json --month 2026-11 --as-of 2026-11-11
    python3 scripts/bookkeeper.py demo --outdir out/demo
    python3 scripts/bookkeeper.py verify
"""

from __future__ import annotations

import argparse
import csv
import datetime as _dt
import html
import json
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

VERSION = "0.2.0"

DISCLAIMER = (
    "This skill helps you create invoices and track money. It is not legal, "
    "tax, or financial advice. Tax rates, registration thresholds, and "
    "invoice requirements differ by country and change over time. Set your "
    "own tax rate, and confirm the rules for your business with your local "
    "tax authority (in Bangladesh: the National Board of Revenue, nbr.gov.bd) "
    "or a qualified accountant."
)

DISCLAIMER_BN = (
    "এই স্কিলটি ইনভয়েস তৈরি ও টাকার হিসাব রাখতে সাহায্য করে। এটি কোনো "
    "আইনি, কর বা আর্থিক পরামর্শ নয়। করের হার, নিবন্ধনের নিয়ম ও ইনভয়েসের "
    "প্রয়োজনীয়তা দেশভেদে আলাদা এবং সময়ের সঙ্গে বদলায়। নিজের করের হার "
    "নিজে বসান, এবং আপনার ব্যবসার নিয়ম সম্পর্কে স্থানীয় কর কর্তৃপক্ষের "
    "(বাংলাদেশে: জাতীয় রাজস্ব বোর্ড, nbr.gov.bd) বা একজন যোগ্য "
    "হিসাবরক্ষকের সঙ্গে যাচাই করুন।"
)

# For the record-keeping rules behind the disclaimer (what to keep, TIN/BIN
# on invoices, Mushak forms, retention), see the reference companion
# OpenAccountants' bd-bookkeeping skill (openaccountants/openaccountants,
# 484 stars, updated 2026-11-11): an English-language reference guide,
# explicitly "general reference only… not reviewed for any specific
# person's facts". It does not generate invoices — this skill does.

# ---------------------------------------------------------------------------
# Plain-language expense categories (not a chart of accounts).
# ---------------------------------------------------------------------------
EXPENSE_CATEGORIES = [
    "Materials", "Transport", "Tools", "Mobile/internet", "Meals",
    "Rent", "Labour", "Packaging", "Other",
]

# ---------------------------------------------------------------------------
# Reminder stages — the 5-stage consensus sequence from the research notes
# (§4): 3 days before due, on the due date, 7 / 14 / 30 days overdue,
# plus the early friendly nudge for 1-6 days overdue (the 1-3 day touch
# from the 7-touch version). Drafts only — the skill never sends anything.
# A reminder is drafted for the stage the invoice is in NOW; the report
# also prints the NEXT touch date, so the owner can diary it.
# ---------------------------------------------------------------------------
# (stage, name, tone)
STAGES = {
    "pre-due": ("Stage 1 — pre-due reminder", "Warm heads-up"),
    "due-today": ("Stage 2 — due today", "Polite, neutral"),
    "nudge": ("Stage 3 — friendly nudge (1-6 days overdue)", "Friendly, assumes oversight"),
    "7-day": ("Stage 4 — 7 days overdue", "Direct, professional"),
    "14-day": ("Stage 5 — 14 days overdue", "Firm"),
    "final": ("Stage 6 — final notice (30+ days overdue)", "Urgent, formal"),
}


def stage_for(days_overdue: int):
    """Return (stage_key, next_touch_date_offset_days) for an invoice.

    days_overdue = (as-of date - due date).days; negative = not yet due.
    next_touch offset is relative to the DUE date.
    """
    if days_overdue <= -4:
        return None, None  # not due soon enough for a reminder
    if days_overdue <= -1:
        return "pre-due", -3
    if days_overdue == 0:
        return "due-today", 0
    if 1 <= days_overdue <= 6:
        return "nudge", 7
    if 7 <= days_overdue <= 13:
        return "7-day", 14
    if 14 <= days_overdue <= 29:
        return "14-day", 30
    return "final", 37  # final notice gives a deadline 7 days out


def age_bucket(days_overdue: int) -> str:
    if days_overdue < 1:
        return "current"
    if days_overdue <= 30:
        return "1-30 days overdue"
    if days_overdue <= 60:
        return "31-60 days overdue"
    if days_overdue <= 90:
        return "61-90 days overdue"
    return "90+ days overdue"


# ---------------------------------------------------------------------------
# Reminder drafts — English + simple Bengali. {placeholders} are filled in
# by the overdue command. Bengali uses formal আপনি throughout and stays
# firm but never rude at the late stages.
# ---------------------------------------------------------------------------
DRAFTS_EN = {
    "pre-due": (
        "Heads-up: Invoice #{number} for {amount} due {due}",
        "Hi {client},\n\nA quick heads-up: invoice {number} for {amount} "
        "is due on {due}. If you have already paid, please ignore this "
        "message.\n\nThank you — {business}",
    ),
    "due-today": (
        "Invoice #{number} for {amount} due today",
        "Hi {client},\n\nInvoice {number} for {amount} is due today "
        "({due}). If you have already paid, please ignore this message.\n\n"
        "Thank you — {business}",
    ),
    "nudge": (
        "Gentle reminder: Invoice #{number} for {amount} was due {due}",
        "Hi {client},\n\nThis may have slipped through — invoice {number} "
        "for {amount} was due on {due} and I have not received the payment "
        "yet. I have attached the invoice again for ease.\n\nCould you let "
        "me know when it will be paid?\n\nThank you — {business}",
    ),
    "7-day": (
        "Invoice #{number} for {amount} — {days_overdue} days overdue",
        "Hi {client},\n\nInvoice {number} for {amount} was due on {due} "
        "and is now {days_overdue} days overdue. Could you share a payment date or an "
        "update? If there is a problem with the invoice, please tell me "
        "and I will fix it.\n\nThank you — {business}",
    ),
    "14-day": (
        "Invoice #{number} for {amount} — {days_overdue} days overdue, payment date needed",
        "Hi {client},\n\nInvoice {number} for {amount} was due on {due} "
        "and is now {days_overdue} days overdue. I need a confirmed payment date this "
        "week. {late_fee_line}Please reply with the date you will pay.\n\n"
        "{business}",
    ),
    "final": (
        "Final notice: Invoice #{number} for {amount} — {days_overdue} days overdue",
        "Hi {client},\n\nThis is a final notice. Invoice {number} for "
        "{amount} was due on {due} and remains unpaid {days_overdue} days later. If "
        "payment is not received by {deadline}, I will have to take the "
        "next step stated in our agreement (formal demand / collections). "
        "Please pay by {deadline} or contact me today.\n\n{business}",
    ),
}

DRAFTS_BN = {
    "pre-due": (
        "জানানো যাচ্ছে: ইনভয়েস #{number} — {amount}, পরিশোধের শেষ তারিখ {due}",
        "আসসালামু আলাইকুম, {client} — ইনভয়েস {number} বিলের {amount} আগামী "
        "{due} তারিখের মধ্যে পরিশোধের জন্য অনুরোধ করছি। ইতিমধ্যে পরিশোধ করে "
        "থাকলে এই বার্তাটি উপেক্ষা করবেন। "
        "ধন্যবাদ। — {business}",
    ),
    "due-today": (
        "ইনভয়েস #{number} — {amount}, আজই পরিশোধের শেষ তারিখ",
        "আসসালামু আলাইকুম, {client} — ইনভয়েস {number} বিলের {amount} আজ "
        "({due}) পরিশোধের শেষ তারিখ। ইতিমধ্যে পরিশোধ করে থাকলে এই বার্তাটি "
        "উপেক্ষা করবেন। ধন্যবাদ। — {business}",
    ),
    "nudge": (
        "মনে করিয়ে দিচ্ছি: ইনভয়েস #{number} — {amount}, শেষ তারিখ ছিল {due}",
        "আসসালামু আলাইকুম, {client} — ইনভয়েস {number} বিলের {amount} "
        "{due} তারিখে দেওয়ার কথা ছিল, এখনো পাইনি। হয়তো আপনার নজরে আসেনি, "
        "তাই আবার জানাচ্ছি। দয়া করে পরিশোধের তারিখটি জানাবেন। ধন্যবাদ। "
        "— {business}",
    ),
    "7-day": (
        "ইনভয়েস #{number} — {amount}, {days_overdue} দিন পেরিয়ে গেছে",
        "আসসালামু আলাইকুম, {client} — ইনভয়েস {number} বিলের {amount} "
        "{due} তারিখে দেওয়ার কথা ছিল, এখন {days_overdue} দিন পার হয়ে গেছে। দয়া করে "
        "পরিশোধের তারিখটি জানাবেন। বিলে কোনো ভুল থাকলে জানাবেন, ঠিক করে "
        "দেব। ধন্যবাদ। — {business}",
    ),
    "14-day": (
        "ইনভয়েস #{number} — {amount}, {days_overdue} দিন পেরিয়ে গেছে — পরিশোধের তারিখ জানান",
        "আসসালামু আলাইকুম, {client} — ইনভয়েস {number} বিলের {amount} "
        "{due} তারিখে দেওয়ার কথা ছিল, এখন {days_overdue} দিন পেরিয়ে গেছে। এই সপ্তাহের মধ্যে "
        "পরিশোধের নির্দিষ্ট তারিখটি জানাবেন। {late_fee_line}ধন্যবাদ। "
        "— {business}",
    ),
    "final": (
        "শেষ নোটিশ: ইনভয়েস #{number} — {amount}, {days_overdue} দিন পেরিয়ে গেছে",
        "আসসালামু আলাইকুম, {client} — এটি শেষ নোটিশ। ইনভয়েস {number} "
        "বিলের {amount} {due} তারিখে দেওয়ার কথা ছিল, {days_overdue} দিন পার হয়ে গেলেও "
        "পরিশোধ হয়নি। {deadline} তারিখের মধ্যে পরিশোধ না হলে চুক্তি অনুযায়ী "
        "পরবর্তী পদক্ষেপ নিতে হবে। দয়া করে {deadline} তারিখের মধ্যে পরিশোধ "
        "করবেন, অথবা আজই যোগাযোগ করবেন। — {business}",
    ),
}

# Bengali field labels for the invoice template (research notes §8.2).
LABELS_BN = {
    "invoice": "ইনভয়েস",
    "quote": "কোটেশন",
    "receipt": "রসিদ",
    "invoice_number": "ইনভয়েস নম্বর",
    "quote_number": "কোটেশন নম্বর",
    "po_number": "পিও নম্বর",
    "tax_id": "কর নিবন্ধন নম্বর (বিআইএন)",
    "issue_date": "তারিখ",
    "due_date": "পরিশোধের শেষ তারিখ",
    "valid_until": "বৈধ থাকবে",
    "business": "ব্যবসার নাম",
    "bill_to": "ক্রেতার নাম",
    "description": "বিবরণ",
    "qty": "পরিমাণ",
    "unit_price": "একক মূল্য",
    "amount": "টাকা",
    "subtotal": "উপমোট",
    "discount": "ছাড়",
    "tax": "কর",
    "total": "সর্বমোট পরিশোধযোগ্য",
    "paid": "পরিশোধিত টাকা",
    "balance": "বাকি",
    "overpaid": "অতিরিক্ত পরিশোধ",
    "payment_method": "পরিশোধের মাধ্যম",
    "payment_received": "পরিশোধের তারিখ",
    "terms": "শর্তাবলি",
    "notes": "মন্তব্য",
    "thank_you": "ধন্যবাদ",
}

LABELS_EN = {
    "invoice": "Invoice",
    "quote": "Quotation",
    "receipt": "Receipt",
    "invoice_number": "Invoice number",
    "quote_number": "Quote number",
    "po_number": "PO number",
    "tax_id": "Tax ID (BIN)",
    "issue_date": "Issue date",
    "due_date": "Due date",
    "valid_until": "Valid until",
    "business": "From",
    "bill_to": "Bill to",
    "description": "Description",
    "qty": "Qty",
    "unit_price": "Unit price",
    "amount": "Amount",
    "subtotal": "Subtotal",
    "discount": "Discount",
    "tax": "Tax",
    "total": "Total due",
    "paid": "Amount paid",
    "balance": "Balance due (বাকি)",
    "overpaid": "Overpaid by",
    "payment_method": "Payment method",
    "payment_received": "Payment received",
    "terms": "Terms",
    "notes": "Notes",
    "thank_you": "Thank you",
}

# ---------------------------------------------------------------------------
# Money and dates — Decimal throughout, never float, never a guessed rate.
# ---------------------------------------------------------------------------

def _q(amount: Decimal) -> Decimal:
    """Round money to 2 decimals, half-up (the way a shop owner rounds
    with a calculator), never banker's rounding. Absurdly large amounts
    raise ValueError (a named error, exit 2) instead of a traceback:
    Decimal.quantize raises decimal.InvalidOperation, which is NOT a
    ValueError subclass, so it must be caught here."""
    try:
        return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        raise ValueError(f"amount too large to represent as money: {amount!r}")


def to_money(value, field: str) -> Decimal:
    """Parse a JSON number into money (Decimal, 2 dp, ROUND_HALF_UP);
    rejects bools, strings, NaN, infinity, and amounts too large to
    represent at 2 decimals."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field}: expected a number, got {value!r}")
    try:
        amount = Decimal(str(value))
    except InvalidOperation:
        raise ValueError(f"{field}: not a valid amount: {value!r}")
    if amount.is_nan() or amount.is_infinite():
        raise ValueError(f"{field}: not a valid amount: {value!r}")
    return _q(amount)


def to_quantity(value, field: str) -> Decimal:
    """Parse a quantity. Quantities are NOT money: they are kept exact
    and never rounded to 2 decimals (a qty of 1.005 is 1.005, not 1.00).
    Only the line total is rounded, as money."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field}: expected a number, got {value!r}")
    try:
        qty = Decimal(str(value))
    except InvalidOperation:
        raise ValueError(f"{field}: not a valid quantity: {value!r}")
    if qty.is_nan() or qty.is_infinite():
        raise ValueError(f"{field}: not a valid quantity: {value!r}")
    return qty


def fmt_qty(qty: Decimal) -> str:
    """3, never 3.00; 2.5, never 2.50 — strip trailing zeros, keep real
    decimals. A professional invoice never shows '3.00' for a count."""
    qty = Decimal(qty)
    if qty == qty.to_integral_value():
        return format(qty, ",.0f")
    return format(qty.normalize(), "f")


def fmt_money(amount: Decimal, symbol: str) -> str:
    """৳4,500 for whole amounts, ৳4,500.50 when there are cents.
    Negative money prints the minus BEFORE the symbol (−৳4,100),
    the one convention used everywhere in this skill."""
    amount = Decimal(amount)
    if amount < 0:
        amount = -amount
        if amount == amount.to_integral_value():
            return f"−{symbol}{amount:,.0f}"
        return f"−{symbol}{amount:,.2f}"
    if amount == amount.to_integral_value():
        return f"{symbol}{amount:,.0f}"
    return f"{symbol}{amount:,.2f}"


_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def _bn_digits(value) -> str:
    """1987 -> ১৯৮৭. Bengali digits for Bengali text, so a Bengali
    invoice never mixes English digits into its sentences."""
    return str(value).translate(_BN_DIGITS)


def _bn_date(iso: str) -> str:
    """2026-11-02 -> ২০২৬-১১-০২ (same Gregorian date, Bengali digits)."""
    return _bn_digits(iso)


def validate_month(month: str) -> None:
    """--month must be a real calendar month, YYYY-MM. A raw prefix
    match would let '2026-1' silently merge October and November."""
    import re
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month or ""):
        raise ValueError(f"--month: expected YYYY-MM (e.g. 2026-11), got {month!r}")


def parse_date(value, field: str) -> _dt.date:
    if not isinstance(value, str):
        raise ValueError(f"{field}: expected a YYYY-MM-DD date, got {value!r}")
    try:
        return _dt.date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{field}: expected a YYYY-MM-DD date, got {value!r}")


def load_json(path: Path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        raise ValueError(f"file not found: {path}")
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path}: not valid JSON — {exc}")


def fail(message: str) -> int:
    print(f"error: {message}", file=sys.stderr)
    return 2


# ---------------------------------------------------------------------------
# Invoice model — one record covers quote, invoice and receipt.
# ---------------------------------------------------------------------------

def validate_invoice(inv: dict) -> list[str]:
    errors = []
    if not isinstance(inv, dict):
        return ["invoice input must be a JSON object"]
    doc_type = inv.get("type", "invoice")
    if doc_type not in ("invoice", "quote"):
        errors.append(f"type: must be 'invoice' or 'quote', got {doc_type!r}")
    for field in ("invoice_number", "issue_date"):
        if not inv.get(field):
            errors.append(f"{field}: required")
    if doc_type == "invoice" and not inv.get("due_date"):
        errors.append("due_date: required for an invoice (a real calendar date, not just 'Net 30')")
    if doc_type == "quote" and not inv.get("valid_until"):
        errors.append("valid_until: required for a quote (the date the quoted price expires)")
    business = inv.get("business") or {}
    if not business.get("name"):
        errors.append("business.name: required")
    client = inv.get("client") or {}
    if not client.get("name"):
        errors.append("client.name: required")
    items = inv.get("items")
    if not isinstance(items, list):
        errors.append("items: must be a list (may be empty — total is then 0)")
    else:
        for i, item in enumerate(items):
            if not isinstance(item, dict) or not item.get("description"):
                errors.append(f"items[{i}].description: required")
                continue
            try:
                qty = to_quantity(item.get("qty", 0), f"items[{i}].qty")
                if qty < 0:
                    errors.append(f"items[{i}].qty: must not be negative")
                price = to_money(item.get("unit_price", 0), f"items[{i}].unit_price")
                if price < 0:
                    errors.append(f"items[{i}].unit_price: must not be negative")
            except ValueError as exc:
                errors.append(str(exc))
    parsed_dates: dict[str, _dt.date] = {}
    for field in ("issue_date", "due_date", "valid_until", "paid_date"):
        if inv.get(field):
            try:
                parsed_dates[field] = parse_date(inv[field], field)
            except ValueError as exc:
                errors.append(str(exc))
    # Date sanity: a due date before the issue date, or a payment dated
    # before the work was even issued, is a data-entry mistake, not data.
    issue = parsed_dates.get("issue_date")
    if issue is not None:
        if parsed_dates.get("due_date") is not None and parsed_dates["due_date"] < issue:
            errors.append("due_date: must be on or after issue_date")
        if parsed_dates.get("valid_until") is not None and parsed_dates["valid_until"] < issue:
            errors.append("valid_until: must be on or after issue_date")
        if parsed_dates.get("paid_date") is not None and parsed_dates["paid_date"] < issue:
            errors.append("paid_date: must be on or after issue_date")
    for field in ("tax_id", "po_number", "terms"):
        if inv.get(field) is not None and not isinstance(inv[field], str):
            errors.append(f"{field}: must be text, got {inv[field]!r}")
    discount = inv.get("discount_percent", 0)
    try:
        d = to_money(discount, "discount_percent")
        if d < 0 or d > 100:
            errors.append("discount_percent: must be between 0 and 100")
    except ValueError as exc:
        errors.append(str(exc))
    tax = inv.get("tax") or {}
    if tax:
        if not tax.get("name"):
            errors.append("tax.name: required when a tax is given (e.g. 'VAT' — the name you use)")
        try:
            rate = to_money(tax.get("rate_percent", 0), "tax.rate_percent")
            if rate < 0 or rate > 100:
                errors.append("tax.rate_percent: must be between 0 and 100")
        except ValueError as exc:
            errors.append(str(exc))
        if tax.get("inclusive") not in (True, False, None):
            errors.append("tax.inclusive: must be true or false")
    try:
        paid = to_money(inv.get("amount_paid", 0), "amount_paid")
        if paid < 0:
            errors.append("amount_paid: must not be negative")
    except ValueError as exc:
        errors.append(str(exc))
    if inv.get("status") not in (None, "draft", "sent", "paid", "overdue"):
        errors.append(f"status: must be draft, sent, paid or overdue, got {inv.get('status')!r}")
    return errors


def apply_config(inv: dict, config: dict | None) -> dict:
    """Fill defaults from a country preset config; the invoice input wins.
    Only labels and business defaults come from the config — never a rate.
    Every field the config advertises is read here (v0.1.0 left
    numbering_prefix and default_terms unread, so editing them changed
    nothing, silently)."""
    if not config:
        return inv
    inv = dict(inv)
    if not inv.get("currency"):
        inv["currency"] = config.get("currency", "")
    if not inv.get("currency_symbol"):
        inv["currency_symbol"] = config.get("currency_symbol", "")
    if not inv.get("payment_methods") and config.get("payment_methods"):
        inv["payment_methods"] = config["payment_methods"]
    if config.get("payment_details") and not inv.get("payment_details"):
        inv["payment_details"] = config["payment_details"]
    if config.get("default_terms") and not inv.get("terms"):
        inv["terms"] = config["default_terms"]
    if config.get("tax_id") and not inv.get("tax_id"):
        inv["tax_id"] = config["tax_id"]
    tax = inv.get("tax") or {}
    if not tax.get("name") and config.get("tax_label"):
        # Only the label comes from the config — never a rate.
        inv["tax"] = dict(tax, name=config["tax_label"])
    return inv


def config_prefix_warning(inv: dict, config: dict | None) -> str | None:
    """Warn when the invoice number does not use the config's numbering
    prefix (e.g. config says INV-, the invoice says QT-…). A warning,
    not an error: quotes use their own prefix, and a one-off number is
    the owner's call — but a silent mismatch is how duplicates happen."""
    if not config or inv.get("type") == "quote":
        return None
    prefix = config.get("numbering_prefix")
    number = inv.get("invoice_number") or ""
    if prefix and number and not number.startswith(prefix):
        return (f"warning: invoice number {number!r} does not start with "
                f"the config numbering prefix {prefix!r} — check the number "
                f"before sending (a gap or duplicate looks like missing "
                f"income at tax time)")
    return None


def compute_invoice(inv: dict) -> dict:
    """Line totals, subtotal, discount, per-line tax, total, balance due.

    Tax is applied PER LINE on the discounted line amount, the way Wave /
    Xero / FreshBooks do it (see research notes §5.1): each line's
    discount and tax are rounded half-up to 2 decimals on that line,
    then summed. That matters when lines are small — three tiny lines
    tax less per line than one aggregate tax on their sum would.
    Tax rate always comes from the input — default 0% (no tax) when
    absent. Quantities are exact; only money rounds.
    """
    symbol = inv.get("currency_symbol", "")
    discount_pct = to_money(inv.get("discount_percent", 0), "discount_percent")
    tax = inv.get("tax") or {}
    rate = to_money(tax.get("rate_percent", 0), "tax.rate_percent") if tax else Decimal("0")
    inclusive = bool(tax.get("inclusive")) if tax else False
    lines = []
    subtotal = Decimal("0")
    discount = Decimal("0")
    taxable = Decimal("0")
    tax_amount = Decimal("0")
    for item in inv.get("items", []):
        qty = to_quantity(item.get("qty", 0), "qty")
        price = to_money(item.get("unit_price", 0), "unit_price")
        line_total = _q(qty * price)
        line_discount = _q(line_total * discount_pct / Decimal("100")) if discount_pct else Decimal("0")
        discounted = line_total - line_discount
        if rate > 0:
            if inclusive:
                # Price already includes tax: extract it (VAT = gross x rate/(100+rate)).
                line_tax = _q(discounted * rate / (Decimal("100") + rate))
            else:
                line_tax = _q(discounted * rate / Decimal("100"))
        else:
            line_tax = Decimal("0")
        lines.append({
            "description": item.get("description", ""),
            "qty": qty, "unit_price": price, "line_total": line_total,
            "discount": line_discount, "tax": line_tax,
            "discounted": discounted,
        })
        subtotal += line_total
        discount += line_discount
        taxable += discounted
        tax_amount += line_tax
    total = taxable if inclusive else taxable + tax_amount
    amount_paid = to_money(inv.get("amount_paid", 0), "amount_paid")
    return {
        "lines": lines, "subtotal": subtotal, "discount": discount,
        "discount_percent": discount_pct, "taxable": taxable,
        "tax_name": tax.get("name", "") if tax else "",
        "tax_rate": rate, "tax_inclusive": inclusive,
        "tax": tax_amount, "total": total, "amount_paid": amount_paid,
        "balance": total - amount_paid, "symbol": symbol,
    }


# ---------------------------------------------------------------------------
# Rendering — clean printable HTML (no external resources) + Markdown.
# ---------------------------------------------------------------------------

def _esc(value) -> str:
    return html.escape(str(value if value is not None else ""))


def render_invoice_html(inv: dict, comp: dict, lang: str, extra_meta: str = "") -> str:
    """Printable HTML for an invoice, quote or receipt. extra_meta is an
    extra line under the issue date (a receipt uses it for the payment
    date); receipts render through this same template instead of string
    surgery on the finished page."""
    labels = LABELS_BN if lang == "bn" else LABELS_EN
    doc_type = inv.get("type", "invoice")
    title = labels[doc_type]
    symbol = comp["symbol"]
    business = inv.get("business", {})
    client = inv.get("client", {})
    _date = _bn_date if lang == "bn" else (lambda s: s)
    rows = "".join(
        "<tr><td>{desc}</td><td class='num'>{qty}</td>"
        "<td class='num'>{price}</td><td class='num'>{total}</td></tr>".format(
            desc=_esc(line["description"]),
            qty=fmt_qty(line["qty"]),
            price=fmt_money(line["unit_price"], symbol),
            total=fmt_money(line["line_total"], symbol),
        ) for line in comp["lines"]
    )
    if not comp["lines"]:
        rows = ("<tr><td colspan='4'>— " +
                ("কোনো আইটেম নেই" if lang == "bn" else "No items") + " —</td></tr>")
    tax_row = ""
    if comp["tax_rate"] > 0:
        tax_label = f"{labels['tax']} — {_esc(comp['tax_name'])} ({comp['tax_rate']}%)"
        if comp["tax_inclusive"]:
            tax_label += " (" + ("অন্তর্ভুক্ত" if lang == "bn" else "included") + ")"
        tax_row = (f"<tr><td colspan='3'>{tax_label}</td>"
                   f"<td class='num'>{fmt_money(comp['tax'], symbol)}</td></tr>")
    discount_row = ""
    if comp["discount"] > 0:
        discount_row = (f"<tr><td colspan='3'>{labels['discount']} "
                        f"({comp['discount_percent']}%)</td><td class='num'>"
                        f"−{fmt_money(comp['discount'], symbol)}</td></tr>")
    quote_row = ""
    if inv.get("quote_number"):
        quote_row = (f"<p>{labels['quote_number']}: "
                     f"<strong>{_esc(inv['quote_number'])}</strong></p>")
    po_row = ""
    if inv.get("po_number"):
        po_row = (f"<p>{labels['po_number']}: "
                  f"<strong>{_esc(inv['po_number'])}</strong></p>")
    due_row = ""
    if inv.get("due_date"):
        due_row = (f"<p>{labels['due_date']}: <strong>{_date(_esc(inv['due_date']))}</strong></p>")
    valid_row = ""
    if inv.get("valid_until"):
        valid_row = (f"<p>{labels['valid_until']}: "
                     f"<strong>{_date(_esc(inv['valid_until']))}</strong></p>")
    # Paid / balance rows: invoices and receipts always show them (a
    # receipt must show what was paid and what is left); a quote never
    # does — nothing is owed on a proposal. An overpaid document never
    # shows a negative "Balance due" — the row becomes "Overpaid by
    # ৳X" instead (the caller still prints the loud warning that the
    # payment exceeds the total).
    paid_rows = ""
    if doc_type != "quote":
        if comp["balance"] < 0:
            balance_row = (
                f"<tr class='balance'><td colspan='3'>{labels['overpaid']}</td>"
                f"<td class='num'>{fmt_money(-comp['balance'], symbol)}</td></tr>")
        else:
            balance_row = (
                f"<tr class='balance'><td colspan='3'>{labels['balance']}</td>"
                f"<td class='num'>{fmt_money(comp['balance'], symbol)}</td></tr>")
        paid_rows = (
            f"<tr><td colspan='3'>{labels['paid']}</td>"
            f"<td class='num'>{fmt_money(comp['amount_paid'], symbol)}</td></tr>"
            f"{balance_row}")
    methods = ""
    if inv.get("payment_methods"):
        methods = ("<p><strong>{}</strong>: {}</p>".format(
            labels["payment_method"], _esc(", ".join(inv["payment_methods"]))))
    details = ""
    if inv.get("payment_details"):
        details = f"<p>{_esc(inv['payment_details'])}</p>"
    terms_row = ""
    if inv.get("terms"):
        terms_row = (f"<p><strong>{labels['terms']}:</strong> "
                     f"{_esc(inv['terms'])}</p>")
    notes = ""
    if inv.get("notes"):
        notes = f"<p><strong>{labels['notes']}:</strong> {_esc(inv['notes'])}</p>"
    lang_attr = "bn" if lang == "bn" else "en"
    # The number label follows the document: a quote's number is a
    # "Quote number", never an "Invoice number".
    num_label = labels["quote_number"] if doc_type == "quote" else labels["invoice_number"]
    tax_id_row = ""
    if inv.get("tax_id"):
        tax_id_row = (f"<br>{labels['tax_id']}: {_esc(inv['tax_id'])}")
    meta_extra = f"<p>{extra_meta}</p>" if extra_meta else ""
    disclaimer = DISCLAIMER_BN if lang == "bn" else DISCLAIMER
    return f"""<!DOCTYPE html>
<html lang="{lang_attr}">
<head><meta charset="utf-8">
<title>{_esc(title)} {_esc(inv.get('invoice_number', ''))} — {_esc(business.get('name', ''))}</title>
<style>
body{{font-family:system-ui,'Noto Sans Bengali',sans-serif;max-width:720px;margin:32px auto;padding:0 20px;color:#111}}
h1{{font-size:28px;margin:0 0 4px}} .meta p{{margin:2px 0}} .num{{text-align:right}}
table{{width:100%;border-collapse:collapse;margin:20px 0}}
th,td{{border-bottom:1px solid #ccc;padding:8px 4px;text-align:left}}
th.num,td.num{{text-align:right}} tfoot td{{font-weight:bold}}
tr.balance td{{font-weight:bold;font-size:18px}}
footer{{margin-top:28px;font-size:12px;color:#555;border-top:1px solid #ccc;padding-top:10px}}
@media print{{body{{margin:0;max-width:none}}}}
</style></head>
<body>
<h1>{_esc(title)}</h1>
<div class="meta">
<p>{num_label}: <strong>{_esc(inv.get('invoice_number', ''))}</strong></p>
{quote_row}{po_row}
<p>{labels['issue_date']}: {_date(_esc(inv.get('issue_date', '')))}</p>
{meta_extra}{due_row}{valid_row}
</div>
<p><strong>{labels['business']}:</strong> {_esc(business.get('name', ''))}
<br>{_esc(business.get('address', ''))}
<br>{_esc(business.get('email', ''))} {_esc(business.get('phone', ''))}{tax_id_row}</p>
<p><strong>{labels['bill_to']}:</strong> {_esc(client.get('name', ''))}
<br>{_esc(client.get('address', ''))}</p>
<table>
<thead><tr><th>{labels['description']}</th><th class="num">{labels['qty']}</th>
<th class="num">{labels['unit_price']}</th><th class="num">{labels['amount']}</th></tr></thead>
<tbody>{rows}</tbody>
<tfoot>
<tr><td colspan="3">{labels['subtotal']}</td><td class="num">{fmt_money(comp['subtotal'], symbol)}</td></tr>
{discount_row}{tax_row}
<tr><td colspan="3">{labels['total']}</td><td class="num">{fmt_money(comp['total'], symbol)}</td></tr>
{paid_rows}
</tfoot>
</table>
{methods}{details}{terms_row}{notes}
<p>{labels['thank_you']}!</p>
<footer>{_esc(disclaimer)}</footer>
</body>
</html>
"""


def render_invoice_md(inv: dict, comp: dict, lang: str) -> str:
    labels = LABELS_BN if lang == "bn" else LABELS_EN
    doc_type = inv.get("type", "invoice")
    symbol = comp["symbol"]
    business = inv.get("business", {})
    client = inv.get("client", {})
    _date = _bn_date if lang == "bn" else (lambda s: s)
    num_label = labels["quote_number"] if doc_type == "quote" else labels["invoice_number"]
    out = [f"# {labels[doc_type]} — {inv.get('invoice_number', '')}",
           "",
           f"**{num_label}:** {inv.get('invoice_number', '')}",
           f"**{labels['business']}:** {business.get('name', '')} — {business.get('address', '')}",
           f"**{labels['bill_to']}:** {client.get('name', '')}",
           f"**{labels['issue_date']}:** {_date(inv.get('issue_date', ''))}"]
    if inv.get("tax_id"):
        out.append(f"**{labels['tax_id']}:** {inv['tax_id']}")
    if inv.get("due_date"):
        out.append(f"**{labels['due_date']}:** {_date(inv['due_date'])}")
    if inv.get("valid_until"):
        out.append(f"**{labels['valid_until']}:** {_date(inv['valid_until'])}")
    if inv.get("quote_number"):
        out.append(f"**{labels['quote_number']}:** {inv['quote_number']}")
    if inv.get("po_number"):
        out.append(f"**{labels['po_number']}:** {inv['po_number']}")
    out += ["", "| " + labels["description"] + " | " + labels["qty"] + " | " +
            labels["unit_price"] + " | " + labels["amount"] + " |",
            "|---|---|---|---|"]
    for line in comp["lines"]:
        out.append(f"| {line['description']} | {fmt_qty(line['qty'])} | "
                   f"{fmt_money(line['unit_price'], symbol)} | "
                   f"{fmt_money(line['line_total'], symbol)} |")
    if not comp["lines"]:
        out.append("| — " + ("কোনো আইটেম নেই" if lang == "bn" else "No items") + " — | | | |")
    out += ["",
            f"**{labels['subtotal']}:** {fmt_money(comp['subtotal'], symbol)}"]
    if comp["discount"] > 0:
        out.append(f"**{labels['discount']} ({comp['discount_percent']}%):** "
                   f"−{fmt_money(comp['discount'], symbol)}")
    if comp["tax_rate"] > 0:
        out.append(f"**{labels['tax']} — {comp['tax_name']} ({comp['tax_rate']}%):** "
                   f"{fmt_money(comp['tax'], symbol)}")
    out += [f"**{labels['total']}:** {fmt_money(comp['total'], symbol)}"]
    # A quote is a proposal: nothing is owed on it yet, so it never
    # shows paid / balance rows (the HTML renderer agrees). An
    # overpaid document shows "Overpaid by ৳X" here too, never a
    # negative balance due.
    if doc_type != "quote":
        if comp["balance"] < 0:
            balance_line = (f"**{labels['overpaid']}:** "
                            f"{fmt_money(-comp['balance'], symbol)}")
        else:
            balance_line = (f"**{labels['balance']}:** "
                            f"{fmt_money(comp['balance'], symbol)}")
        out += [f"**{labels['paid']}:** {fmt_money(comp['amount_paid'], symbol)}",
                balance_line]
    if inv.get("payment_methods"):
        out.append(f"**{labels['payment_method']}:** {', '.join(inv['payment_methods'])}")
    if inv.get("terms"):
        out.append(f"**{labels['terms']}:** {inv['terms']}")
    out += ["", labels["thank_you"] + "!", "",
            DISCLAIMER_BN if lang == "bn" else DISCLAIMER]
    return "\n".join(out) + "\n"


def render_receipt_html(inv: dict, comp: dict, paid_date: str, lang: str) -> str:
    """A receipt is its own document, rendered from the same template as
    an invoice — never by string surgery on finished HTML (v0.1.0 built
    it with str.replace, which silently did nothing if the target line
    ever changed, and is why the demo receipt shipped without amounts).
    A receipt always shows what was paid and what is left; the caller
    refuses amount_paid == 0 before this is reached."""
    labels = LABELS_BN if lang == "bn" else LABELS_EN
    receipt = dict(inv)
    receipt["type"] = "receipt"
    _date = _bn_date if lang == "bn" else (lambda s: s)
    extra = (f"{labels['payment_received']}: {_date(paid_date)}")
    return render_invoice_html(receipt, comp, lang, extra_meta=extra)

# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_invoice(args) -> int:
    try:
        inv = load_json(Path(args.input))
        config = load_json(Path(args.config)) if args.config else None
    except ValueError as exc:
        return fail(str(exc))
    inv = apply_config(inv, config)
    errors = validate_invoice(inv)
    if errors:
        for err in errors:
            print(f"error: {err}", file=sys.stderr)
        return 2
    comp = compute_invoice(inv)
    prefix_warning = config_prefix_warning(inv, config)
    if prefix_warning:
        print(prefix_warning, file=sys.stderr)
    if comp["balance"] < 0:
        # Overpaying a document is a data-entry mistake until proven
        # otherwise — say so loudly, on both document commands.
        print(f"warning: amount paid exceeds the total by "
              f"{fmt_money(-comp['balance'], comp['symbol'])}", file=sys.stderr)
    lang = args.lang
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if args.format == "md":
        text = render_invoice_md(inv, comp, lang)
    else:
        text = render_invoice_html(inv, comp, lang)
    out_path.write_text(text, encoding="utf-8")
    doc_type = inv.get("type", "invoice")
    print(f"{doc_type} {inv.get('invoice_number')} -> {out_path}")
    print(f"  subtotal {fmt_money(comp['subtotal'], comp['symbol'])}"
          + (f"  discount −{fmt_money(comp['discount'], comp['symbol'])}"
             if comp["discount"] > 0 else ""))
    if comp["tax_rate"] > 0:
        print(f"  {comp['tax_name']} ({comp['tax_rate']}%): "
              f"{fmt_money(comp['tax'], comp['symbol'])}"
              + (" [included in prices]" if comp["tax_inclusive"] else ""))
    else:
        print("  tax: none (no tax set — set your own named tax + rate to add one)")
    if doc_type == "quote":
        # A quote is a proposal: the console summary must not state a
        # balance due either (the HTML/Markdown already hide it).
        print(f"  total {fmt_money(comp['total'], comp['symbol'])}"
              f"  (a quote — nothing is owed until the client accepts it)")
    else:
        # Never print a negative "balance due" — an overpaid invoice
        # owes nothing; the extra money is an overpayment, not a debt.
        balance_text = (f"overpaid by (অতিরিক্ত পরিশোধ) "
                        f"{fmt_money(-comp['balance'], comp['symbol'])}"
                        if comp["balance"] < 0 else
                        f"balance due (বাকি) "
                        f"{fmt_money(comp['balance'], comp['symbol'])}")
        print(f"  total {fmt_money(comp['total'], comp['symbol'])}"
              f"  paid {fmt_money(comp['amount_paid'], comp['symbol'])}"
              f"  {balance_text}")
    if not inv.get("items"):
        print("  warning: no line items — total is 0")
    elif all(line["qty"] == 0 for line in comp["lines"]):
        # Same ৳0 outcome as no items, same warning — a qty: 0 line
        # is almost always a data-entry mistake.
        print("  warning: all line quantities are 0 — total is 0")
    return 0


def cmd_receipt(args) -> int:
    try:
        inv = load_json(Path(args.input))
        paid_date = parse_date(args.paid_date, "--paid-date")
        amount_paid = to_money(args.amount_paid, "--amount-paid")
    except ValueError as exc:
        return fail(str(exc))
    if amount_paid < 0:
        return fail("--amount-paid: must not be negative")
    if amount_paid == 0:
        # A receipt confirms money received. A receipt for ৳0 is a
        # nonsense document (v0.1.0's demo shipped exactly that) —
        # refuse it and say why.
        return fail("--amount-paid: a receipt needs an amount greater than 0 "
                    "(nothing was paid yet — issue an invoice, not a receipt)")
    inv = dict(inv)
    inv["amount_paid"] = float(amount_paid)
    errors = validate_invoice(inv)
    if errors:
        for err in errors:
            print(f"error: {err}", file=sys.stderr)
        return 2
    if inv.get("issue_date"):
        issue_date = parse_date(inv["issue_date"], "issue_date")
        if paid_date < issue_date:
            return fail("--paid-date: must be on or after the invoice issue_date "
                        f"({inv['issue_date']})")
    comp = compute_invoice(inv)
    if comp["balance"] < 0:
        print(f"warning: amount paid exceeds the total by "
              f"{fmt_money(-comp['balance'], comp['symbol'])}", file=sys.stderr)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    text = render_receipt_html(inv, comp, args.paid_date, args.lang)
    out_path.write_text(text, encoding="utf-8")
    print(f"receipt for {inv.get('invoice_number')} -> {out_path}")
    # Same rule as the rendered receipt: never print a negative
    # "balance due" — overpayment is stated as overpayment.
    balance_text = (f"overpaid by (অতিরিক্ত পরিশোধ) "
                    f"{fmt_money(-comp['balance'], comp['symbol'])}"
                    if comp["balance"] < 0 else
                    f"balance due (বাকি) "
                    f"{fmt_money(comp['balance'], comp['symbol'])}")
    print(f"  total {fmt_money(comp['total'], comp['symbol'])}"
          f"  paid {fmt_money(comp['amount_paid'], comp['symbol'])}"
          f"  {balance_text}")
    return 0


def _load_ledger(path: Path):
    data = load_json(path)
    if not isinstance(data, list):
        raise ValueError(f"{path}: ledger must be a JSON list")
    return data


def _split_ledger_rows(rows):
    """Split a ledger list into (dict rows, skipped reasons). A ledger
    with one typo'd row must never kill the whole report with a
    traceback (v0.1.0: a string row crashed cmd_overdue / cmd_expense_list
    with AttributeError), and must never silently drop the row's money
    either. Callers print the skipped list loudly and exit 2."""
    valid, skipped = [], []
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            skipped.append(f"row {i + 1} is not an object "
                           f"(a {type(row).__name__}, {row!r}); it was skipped")
        else:
            valid.append(row)
    return valid, skipped


def _find_duplicates(rows):
    """Invoice numbers that appear twice. Counting both copies would
    double-count the money; the caller warns loudly and exits 2."""
    seen, dups = set(), set()
    for row in rows:
        num = row.get("invoice_number")
        if num is None:
            continue
        if num in seen:
            dups.add(num)
        else:
            seen.add(num)
    return sorted(dups, key=str)


def _currency_key(inv: dict):
    """Group money by (currency code, symbol). The code is the key —
    two currencies can share one symbol ($), and one currency can be
    written with two symbols."""
    return (inv.get("currency") or "", inv.get("currency_symbol") or "")


def _split_totals(by_currency: dict, default_symbol: str = "") -> str:
    """Format money that may span currencies. One currency: the usual
    '৳48,650'. Several: '৳5,000 + $100' plus a plain statement that
    the parts were NOT added together — taka plus dollars is not a
    number, and this skill has no FX to convert them. An empty total
    prints '0' (or '৳0' when the caller knows the currency)."""
    if not by_currency:
        return f"{default_symbol}0"
    if len(by_currency) == 1:
        (code, symbol), amount = next(iter(by_currency.items()))
        return fmt_money(amount, symbol)
    parts = [fmt_money(amount, key[1]) for key, amount in sorted(by_currency.items())]
    return " + ".join(parts) + (f" ({len(by_currency)} currencies — "
                                f"totals are per currency; this skill "
                                f"does not convert money)")


def _single_symbol(by_currency: dict) -> str:
    """The symbol to use for a bare total, or '' when the ledger is
    mixed-currency (a merged total then has no honest symbol)."""
    if len(by_currency) == 1:
        return next(iter(by_currency.keys()))[1]
    return ""


def cmd_expense_add(args) -> int:
    try:
        amount = to_money(args.amount, "--amount")
        exp_date = parse_date(args.date, "--date")
    except ValueError as exc:
        return fail(str(exc))
    if amount < 0:
        return fail("--amount: must not be negative")
    if args.category not in EXPENSE_CATEGORIES:
        return fail(f"--category: must be one of {', '.join(EXPENSE_CATEGORIES)}")
    path = Path(args.ledger)
    ledger = _load_ledger(path) if path.exists() else []
    _, skipped = _split_ledger_rows(ledger)
    if skipped:
        # Adding to a broken ledger would rewrite it and could lose the
        # broken row's money. Refuse and point at the row.
        for reason in skipped:
            print(f"error: {path}: {reason}", file=sys.stderr)
        return fail(f"{path}: fix the invalid ledger row(s) before adding — "
                    f"nothing was added")
    entry = {"date": exp_date.isoformat(), "category": args.category,
             "amount": float(amount), "note": args.note or ""}
    ledger.append(entry)
    ledger.sort(key=lambda e: e.get("date", ""))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    total = sum(to_money(e.get("amount", 0), "amount") for e in ledger)
    print(f"expense added to {path}: {exp_date.isoformat()} | {args.category} | "
          f"{fmt_money(amount, '')} | {args.note or '-'}")
    print(f"ledger now has {len(ledger)} expense(s), total {fmt_money(total, '')}")
    return 0


def cmd_expense_list(args) -> int:
    try:
        if args.month:
            validate_month(args.month)
        ledger = _load_ledger(Path(args.ledger))
    except ValueError as exc:
        return fail(str(exc))
    rows, skipped = _split_ledger_rows(ledger)
    if args.month:
        rows = [e for e in rows if str(e.get("date", "")).startswith(args.month)]
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return _skipped_exit(skipped, to_stdout=False)
    if not rows and not skipped:
        print("no expenses" + (f" in {args.month}" if args.month else "") +
              " — empty ledger")
        return 0
    total = Decimal("0")
    by_category: dict[str, Decimal] = {}
    for e in rows:
        amount = to_money(e.get("amount", 0), "amount")
        total += amount
        by_category[e.get("category", "Other")] = (
            by_category.get(e.get("category", "Other"), Decimal("0")) + amount)
    print(f"expenses ({len(rows)} rows" + (f", {args.month}" if args.month else "") + "):")
    for e in rows:
        print(f"  {e.get('date')}  {str(e.get('category')):16} "
              f"{fmt_money(to_money(e.get('amount', 0), 'amount'), ''):>12}  "
              f"{e.get('note', '')}")
    print(f"total: {fmt_money(total, '')}")
    print("by category: " + ", ".join(
        f"{cat} {fmt_money(amt, '')}" for cat, amt in sorted(by_category.items())))
    return _skipped_exit(skipped)


def _skipped_exit(skipped, to_stdout=True) -> int:
    """Loud skip summary + non-zero exit. A money report that quietly
    omits money is worse than one that refuses to run: the caller has
    printed the totals, and this exit code says they are incomplete.
    to_stdout=False keeps machine-readable (--json) output clean."""
    if not skipped:
        return 0
    print(f"⚠ skipped {len(skipped)} ledger row(s) — the totals above "
          f"exclude them; fix the ledger and re-run:", file=sys.stderr)
    for reason in skipped:
        print(f"  ⚠ {reason}", file=sys.stderr)
    if to_stdout:
        print(f"⚠ {len(skipped)} ledger row(s) skipped (see warnings) — "
              f"totals above are incomplete")
    return 2


def _problems_exit(problems, to_stdout=True) -> int:
    """Same contract as _skipped_exit, for ledger problems that do not
    drop rows but make the totals untrustworthy: duplicate numbers,
    a 'paid' invoice that still has a balance, an overpayment, a
    payment with no paid date. The report prints; exit 2 says fix the
    ledger before trusting it."""
    if not problems:
        return 0
    print(f"⚠ {len(problems)} ledger problem(s) — fix the ledger before "
          f"trusting these totals:", file=sys.stderr)
    for problem in problems:
        print(f"  ⚠ {problem}", file=sys.stderr)
    if to_stdout:
        print(f"⚠ {len(problems)} ledger problem(s) found (see warnings) — "
              f"check the ledger before trusting these totals")
    return 2


def cmd_expense_export(args) -> int:
    try:
        ledger = _load_ledger(Path(args.ledger))
    except ValueError as exc:
        return fail(str(exc))
    rows, skipped = _split_ledger_rows(ledger)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["date", "category", "amount", "note"])
        for e in rows:
            writer.writerow([e.get("date", ""), e.get("category", ""),
                             e.get("amount", ""), e.get("note", "")])
    print(f"exported {len(rows)} expense(s) to {out_path} (CSV — opens in any spreadsheet)")
    return _skipped_exit(skipped)


def _invoice_status(inv: dict, as_of: _dt.date) -> dict:
    """Derived state for one ledger invoice: totals, days overdue, stage.

    Paid-ness comes from the BALANCE, never from the status string: a
    'paid' invoice with ৳4,000 still owed is ৳4,000 owed, and the stored
    status is reported as a data error (see paid_label_wrong). The
    stored status is only a hint — drafts are the one case where it
    decides (an unsent invoice is not money owed yet), and the overdue
    state is derived from the due date and the balance, never read from
    a stored 'overdue' label that nothing ever updates.
    """
    comp = compute_invoice(inv)
    due = parse_date(inv["due_date"], "due_date") if inv.get("due_date") else None
    days_overdue = (as_of - due).days if due else None
    status = inv.get("status", "sent")
    balance = comp["balance"]
    is_draft = status == "draft"
    open_balance = Decimal("0") if is_draft else max(balance, Decimal("0"))
    paid_label_wrong = status == "paid" and balance > 0
    overpaid = balance < 0
    paid_no_date = comp["amount_paid"] > 0 and not inv.get("paid_date")
    if is_draft:
        derived = "draft"
    elif balance <= 0:
        derived = "paid"
    elif days_overdue is not None and days_overdue >= 1:
        derived = "overdue"
    else:
        derived = "sent"
    stage, next_offset = (None, None)
    if due is not None and open_balance > 0 and not is_draft:
        stage, next_offset = stage_for(days_overdue)
    return {"comp": comp, "due": due, "days_overdue": days_overdue,
            "status": status, "derived_status": derived,
            "open_balance": open_balance, "stage": stage,
            "next_offset": next_offset,
            "paid_label_wrong": paid_label_wrong,
            "overpaid": overpaid, "paid_no_date": paid_no_date}


def _ledger_data_warnings(inv: dict, st: dict) -> list[str]:
    """Per-invoice data problems that leave the row counted but the
    totals suspect. Each one is loud in the report and makes the
    command exit 2."""
    num = inv.get("invoice_number", "?")
    comp = st["comp"]
    symbol = comp["symbol"]
    warnings = []
    if st["paid_label_wrong"]:
        warnings.append(
            f"{num}: status says 'paid' but {fmt_money(comp['balance'], symbol)} "
            f"is still owed — counted as owed, fix the status or the payment")
    if st["overpaid"]:
        warnings.append(
            f"{num}: amount paid exceeds the total by "
            f"{fmt_money(-comp['balance'], symbol)} — check the payment")
    if st["paid_no_date"]:
        warnings.append(
            f"{num}: {fmt_money(comp['amount_paid'], symbol)} recorded as paid "
            f"but no paid_date — cash flow cannot tell which month it arrived in")
    return warnings


def _ledger_scan(invoices, as_of):
    """Validate every ledger row once and return (states, skipped,
    problems). states is a list of (inv, state) for rows that parsed.
    skipped holds the reasons for rows that did not parse at all;
    problems holds the data warnings for rows that parsed but are
    suspect. Duplicates are reported separately by the caller."""
    states, skipped, problems = [], [], []
    for inv in invoices:
        errors = validate_invoice(inv)
        if errors:
            skipped.append(
                f"{inv.get('invoice_number', '?')}: " + "; ".join(errors))
            continue
        st = _invoice_status(inv, as_of)
        states.append((inv, st))
        problems.extend(_ledger_data_warnings(inv, st))
    return states, skipped, problems


def draft_reminder(inv: dict, state: dict, lang: str, as_of: _dt.date) -> tuple[str, str, str] | None:
    """(subject, body, stage_name) for the invoice's current stage, or None.
    Day counts are the REAL days overdue, interpolated into every draft
    (v0.1.0 hard-coded the stage number, so an 8-day invoice was told
    '7 days overdue'). The final-notice deadline is never in the past:
    max(due + 37 days, as_of + 7 days) — a demand whose deadline already
    passed is worse than no demand."""
    stage = state["stage"]
    if stage is None:
        return None
    drafts = DRAFTS_BN if lang == "bn" else DRAFTS_EN
    subject_tpl, body_tpl = drafts[stage]
    comp = state["comp"]
    due = state["due"]
    next_touch = (due + _dt.timedelta(days=state["next_offset"])
                  if state["next_offset"] is not None else due)
    if stage == "final":
        deadline = max(due + _dt.timedelta(days=37),
                       as_of + _dt.timedelta(days=7))
    else:
        deadline = next_touch
    late_fee = ""
    if stage in ("14-day", "final"):
        late_fee = (("চুক্তিতে দেরি ফি থাকলে তা প্রযোজ্য হবে। " if lang == "bn"
                     else "If our agreement provides a late fee, it will apply. "))
    days = state["days_overdue"] if state["days_overdue"] is not None else 0
    days_text = _bn_digits(days) if lang == "bn" else str(days)
    values = {
        "client": (inv.get("client") or {}).get("name", ""),
        "number": inv.get("invoice_number", ""),
        "amount": fmt_money(comp["total"], comp["symbol"]),
        "due": due.isoformat() if due else "",
        "business": (inv.get("business") or {}).get("name", ""),
        "deadline": deadline.isoformat() if deadline else "",
        "late_fee_line": late_fee,
        "days_overdue": days_text,
    }
    return subject_tpl.format(**values), body_tpl.format(**values), STAGES[stage][0]


def cmd_overdue(args) -> int:
    try:
        invoices = _load_ledger(Path(args.invoices))
        as_of = parse_date(args.as_of, "--as-of") if args.as_of else _dt.date.today()
    except ValueError as exc:
        return fail(str(exc))
    rows, row_skipped = _split_ledger_rows(invoices)
    states, skipped, problems = _ledger_scan(rows, as_of)
    skipped = row_skipped + skipped
    duplicates = _find_duplicates(rows)
    if duplicates:
        problems.append(
            "duplicate invoice number(s) " + ", ".join(duplicates) +
            " — both copies are counted above; fix the ledger, a duplicate "
            "looks like missing income or an invented expense at tax time")
    open_rows = [(inv, st) for inv, st in states if st["open_balance"] > 0]
    overdue_rows = [(inv, st) for inv, st in open_rows
                    if st["days_overdue"] is not None and st["days_overdue"] >= 1]
    buckets: dict[str, list] = {}
    for inv, st in open_rows:
        buckets.setdefault(age_bucket(st["days_overdue"] or 0), []).append((inv, st))
    # Totals are per currency; a mixed-currency ledger has no single
    # merged total (taka plus dollars is not a number).
    owed_by_currency: dict = {}
    overdue_by_currency: dict = {}
    for inv, st in open_rows:
        key = _currency_key(inv)
        owed_by_currency[key] = owed_by_currency.get(key, Decimal("0")) + st["open_balance"]
    for inv, st in overdue_rows:
        key = _currency_key(inv)
        overdue_by_currency[key] = overdue_by_currency.get(key, Decimal("0")) + st["open_balance"]
    currencies = sorted({key[0] or key[1] for key in owed_by_currency})
    # A scalar total exists only when at most one currency is involved
    # (an empty ledger is 0, single-currency is the sum, mixed is None —
    # there is no honest merged number, see _split_totals).
    total_owed = (sum(owed_by_currency.values())
                  if len(owed_by_currency) <= 1 else None)
    total_overdue = (sum(overdue_by_currency.values())
                     if len(overdue_by_currency) <= 1 else None)
    exit_code = 0
    if args.json:
        out = {"as_of": as_of.isoformat(),
               "open_total": float(total_owed) if total_owed is not None else None,
               "overdue_total": float(total_overdue) if total_overdue is not None else None,
               "open_total_by_currency": {
                   (key[0] or key[1]): float(amount)
                   for key, amount in owed_by_currency.items()},
               "overdue_total_by_currency": {
                   (key[0] or key[1]): float(amount)
                   for key, amount in overdue_by_currency.items()},
               "currencies": currencies,
               "skipped": skipped,
               "duplicates": duplicates,
               "data_warnings": problems,
               "buckets": {b: len(v) for b, v in buckets.items()},
               "invoices": []}
        for inv, st in open_rows:
            draft = draft_reminder(inv, st, args.lang, as_of)
            next_touch = (st["due"] + _dt.timedelta(days=st["next_offset"])
                          if st["due"] is not None and st["next_offset"] is not None
                          else None)
            out["invoices"].append({
                "number": inv.get("invoice_number"),
                "client": (inv.get("client") or {}).get("name"),
                "currency": inv.get("currency") or "",
                "total": float(st["comp"]["total"]),
                "balance": float(st["open_balance"]),
                "due_date": inv.get("due_date"),
                "days_overdue": st["days_overdue"],
                "bucket": age_bucket(st["days_overdue"] or 0),
                "stage": st["stage"],
                "status": st["derived_status"],
                "next_touch": next_touch.isoformat() if next_touch else None,
                "next_touch_overdue": bool(next_touch and next_touch < as_of),
                "reminder_subject": draft[0] if draft else None,
                "reminder_body": draft[1] if draft else None,
            })
        print(json.dumps(out, ensure_ascii=False, indent=2))
        if skipped:
            exit_code = _skipped_exit(skipped, to_stdout=False)
        if problems:
            exit_code = _problems_exit(problems, to_stdout=False) or exit_code
        return exit_code
    print(f"overdue report — as of {as_of.isoformat()}")
    print(f"open invoices: {len(open_rows)}  |  owed to you (বাকি): "
          f"{_split_totals(owed_by_currency)}")
    print(f"overdue invoices: {len(overdue_rows)}  |  overdue total: "
          f"{_split_totals(overdue_by_currency)}")
    print("by age: " + ", ".join(
        f"{b}: {len(v)}" for b, v in sorted(buckets.items(),
                                            key=lambda kv: kv[0])))
    for inv, st in sorted(open_rows,
                          key=lambda r: (r[1]["days_overdue"] or 0), reverse=True):
        comp = st["comp"]
        if st["days_overdue"] is None:
            age = "(no due date)"
        elif st["days_overdue"] >= 1:
            _d = st["days_overdue"]
            age = f"({_d} day overdue)" if _d == 1 else f"({_d} days overdue)"
        elif st["days_overdue"] == 0:
            age = "(due today)"
        else:
            age = "(not yet due)"
        print(f"\n{inv.get('invoice_number')} — "
              f"{(inv.get('client') or {}).get('name', '')} — "
              f"total {fmt_money(comp['total'], comp['symbol'])} — "
              f"বাকি {fmt_money(st['open_balance'], comp['symbol'])} — "
              f"due {inv.get('due_date')} {age}")
        draft = draft_reminder(inv, st, args.lang, as_of)
        if draft:
            subject, body, stage_name = draft
            next_touch = (st["due"] + _dt.timedelta(days=st["next_offset"])
                          if st["next_offset"] is not None else None)
            if next_touch is None:
                touch_label = "—"
            elif next_touch < as_of:
                # A stale "next touch" is a job for today, not a date
                # in the past: say so plainly.
                touch_label = f"send now (was due {next_touch.isoformat()})"
            elif next_touch == as_of:
                touch_label = "today"
            else:
                touch_label = next_touch.isoformat()
            print(f"  [{stage_name}]  next touch: {touch_label}")
            print(f"  Subject: {subject}")
            for line in body.splitlines():
                print(f"  {line}")
    print("\nDrafts only — the skill never sends a reminder. You send it.")
    if skipped:
        exit_code = _skipped_exit(skipped)
    if problems:
        exit_code = _problems_exit(problems) or exit_code
    return exit_code


def cmd_cashflow(args) -> int:
    try:
        invoices = _load_ledger(Path(args.invoices))
        expenses = _load_ledger(Path(args.expenses))
        as_of = parse_date(args.as_of, "--as-of") if args.as_of else _dt.date.today()
        if args.month:
            validate_month(args.month)
    except ValueError as exc:
        return fail(str(exc))
    month = args.month or as_of.strftime("%Y-%m")
    inv_rows, inv_row_skipped = _split_ledger_rows(invoices)
    exp_rows, exp_row_skipped = _split_ledger_rows(expenses)
    states, skipped, problems = _ledger_scan(inv_rows, as_of)
    skipped = inv_row_skipped + exp_row_skipped + skipped
    duplicates = _find_duplicates(inv_rows)
    if duplicates:
        problems.append(
            "duplicate invoice number(s) " + ", ".join(duplicates) +
            " — both copies are counted above; fix the ledger")
    invoiced_by_currency: dict = {}
    received_by_currency: dict = {}
    owed_by_currency: dict = {}
    drafts_by_currency: dict = {}
    for inv, st in states:
        key = _currency_key(inv)
        owed_by_currency[key] = owed_by_currency.get(key, Decimal("0")) + st["open_balance"]
        if str(inv.get("issue_date", "")).startswith(month):
            if st["status"] == "draft":
                # A draft was never sent, so it is not invoiced — but
                # it is still work in progress, so it gets its own
                # line instead of vanishing (v0.1.0 counted it as
                # invoiced while reporting ৳0 owed for it).
                drafts_by_currency[key] = drafts_by_currency.get(key, Decimal("0")) + st["comp"]["total"]
            else:
                invoiced_by_currency[key] = invoiced_by_currency.get(key, Decimal("0")) + st["comp"]["total"]
        if inv.get("paid_date") and str(inv["paid_date"]).startswith(month):
            received_by_currency[key] = received_by_currency.get(key, Decimal("0")) + to_money(inv.get("amount_paid", 0), "amount_paid")
    spent = Decimal("0")
    for e in exp_rows:
        if str(e.get("date", "")).startswith(month):
            spent += to_money(e.get("amount", 0), "amount")
    all_keys = set(invoiced_by_currency) | set(received_by_currency) | set(owed_by_currency)
    single_currency = len(all_keys) <= 1
    symbol = _single_symbol({key: Decimal("0") for key in all_keys})
    invoiced = sum(invoiced_by_currency.values()) if single_currency else None
    received = sum(received_by_currency.values()) if single_currency else None
    owed = sum(owed_by_currency.values()) if single_currency else None
    drafts = sum(drafts_by_currency.values()) if len(drafts_by_currency) <= 1 else None
    net = (received - spent) if single_currency else None
    result = {"month": month, "as_of": as_of.isoformat(),
              "invoiced_in_month": float(invoiced) if invoiced is not None else None,
              "received_in_month": float(received) if received is not None else None,
              "expenses_in_month": float(spent),
              "net_cash_in_month": float(net) if net is not None else None,
              "owed_to_you_baki": float(owed) if owed is not None else None,
              "drafts_in_month": float(drafts) if drafts is not None else None,
              "invoiced_by_currency": {
                  (key[0] or key[1]): float(amount)
                  for key, amount in invoiced_by_currency.items()},
              "received_by_currency": {
                  (key[0] or key[1]): float(amount)
                  for key, amount in received_by_currency.items()},
              "owed_by_currency": {
                  (key[0] or key[1]): float(amount)
                  for key, amount in owed_by_currency.items()},
              "drafts_by_currency": {
                  (key[0] or key[1]): float(amount)
                  for key, amount in drafts_by_currency.items()},
              "currencies": sorted({key[0] or key[1] for key in all_keys}),
              "skipped": skipped,
              "duplicates": duplicates,
              "data_warnings": problems}
    exit_code = 0
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if skipped:
            exit_code = _skipped_exit(skipped, to_stdout=False)
        if problems:
            exit_code = _problems_exit(problems, to_stdout=False) or exit_code
        return exit_code
    print(f"cash flow — {month} (as of {as_of.isoformat()})")
    print(f"  invoiced this month:   {_split_totals(invoiced_by_currency, symbol)}")
    if drafts_by_currency:
        print(f"  drafts not yet sent:   {_split_totals(drafts_by_currency, symbol)} (not counted as invoiced)")
    print(f"  money in (paid):       {_split_totals(received_by_currency, symbol)}")
    print(f"  money out (expenses):  {fmt_money(spent, symbol)}")
    if net is None:
        print("  net cash this month:   — (cannot be computed across currencies)")
    else:
        print(f"  net cash this month:   {fmt_money(net, symbol)}")
    print(f"  owed to you (বাকি):    {_split_totals(owed_by_currency, symbol)}")
    print("  money you owe (bills to pay): not tracked in v0.2.0 — see README gaps.")
    if skipped:
        exit_code = _skipped_exit(skipped)
    if problems:
        exit_code = _problems_exit(problems) or exit_code
    return exit_code


def cmd_demo(args) -> int:
    """The 60-second demo: sample input -> invoice + receipt + expense +
    overdue report + cash flow, all into --outdir. Never touches samples/."""
    base = Path(__file__).resolve().parent.parent
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    steps = []
    inv = load_json(base / "samples" / "invoice-input.json")
    errors = validate_invoice(inv)
    if errors:
        return fail("sample invoice-input.json invalid: " + "; ".join(errors))
    comp = compute_invoice(inv)
    (outdir / "invoice-en.html").write_text(
        render_invoice_html(inv, comp, "en"), encoding="utf-8")
    steps.append(f"invoice EN -> {outdir / 'invoice-en.html'} "
                 f"(total {fmt_money(comp['total'], comp['symbol'])})")
    inv_bn = load_json(base / "samples" / "invoice-input-bn.json")
    comp_bn = compute_invoice(inv_bn)
    (outdir / "invoice-bn.html").write_text(
        render_invoice_html(inv_bn, comp_bn, "bn"), encoding="utf-8")
    steps.append(f"invoice BN -> {outdir / 'invoice-bn.html'} "
                 f"(total {fmt_money(comp_bn['total'], comp_bn['symbol'])})")
    # The demo receipt shows the documented partial payment — ৳4,500
    # paid on 2026-11-05 against a ৳5,175 total, বাকি ৳675. v0.1.0 built
    # it from the unpaid invoice, so the receipt confirmed "Payment
    # received" with no amount paid and no balance at all.
    receipt_inv = dict(inv)
    receipt_inv["amount_paid"] = 4500
    comp_receipt = compute_invoice(receipt_inv)
    (outdir / "receipt-en.html").write_text(
        render_receipt_html(receipt_inv, comp_receipt, "2026-11-05", "en"),
        encoding="utf-8")
    steps.append(f"receipt -> {outdir / 'receipt-en.html'} "
                 f"(paid {fmt_money(comp_receipt['amount_paid'], comp_receipt['symbol'])} "
                 f"of {fmt_money(comp_receipt['total'], comp_receipt['symbol'])}, "
                 f"বাকি {fmt_money(comp_receipt['balance'], comp_receipt['symbol'])})")
    demo_expenses = json.loads(
        (base / "samples" / "expenses.json").read_text(encoding="utf-8"))
    demo_expenses.append({"date": "2026-11-11", "category": "Materials",
                          "amount": 1200, "note": "copper wire, 20 m (demo)"})
    demo_ledger = outdir / "expenses-demo.json"
    demo_ledger.write_text(json.dumps(demo_expenses, ensure_ascii=False, indent=2),
                           encoding="utf-8")
    steps.append(f"expense added (demo copy) -> {demo_ledger} "
                 f"({len(demo_expenses)} rows)")
    print("smb-bookkeeper demo (sample data only — no real business):")
    for step in steps:
        print(f"  [ok] {step}")
    print("  [ok] overdue + cash flow: run these two next:")
    print(f"    python3 scripts/bookkeeper.py overdue --invoices samples/invoices.json --as-of 2026-11-11")
    print(f"    python3 scripts/bookkeeper.py cashflow --invoices samples/invoices.json --expenses {demo_ledger} --month 2026-11 --as-of 2026-11-11")
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bookkeeper.py",
        description="smb-bookkeeper v%s — invoice, expense, overdue-reminder "
                    "and cash-flow tool. Local only, no network, no API key. "
                    "Tax is always a setting you type in, never hard-coded." % VERSION)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("invoice", help="generate a printable invoice or quote (HTML or Markdown)")
    p.add_argument("--input", required=True, help="invoice JSON file (see samples/invoice-input.json)")
    p.add_argument("--out", required=True, help="output file (.html or .md)")
    p.add_argument("--config", help="country preset JSON (config/bd.json or config/us.json)")
    p.add_argument("--lang", choices=["en", "bn"], default="en", help="invoice language (default en)")
    p.add_argument("--format", choices=["html", "md"], default="html", help="output format (default html)")
    p.set_defaults(func=cmd_invoice)

    p = sub.add_parser("receipt", help="generate a payment receipt from an invoice JSON")
    p.add_argument("--input", required=True, help="invoice JSON file")
    p.add_argument("--out", required=True, help="output HTML file")
    p.add_argument("--paid-date", required=True, help="payment date, YYYY-MM-DD")
    p.add_argument("--amount-paid", required=True, type=float, help="amount received")
    p.add_argument("--lang", choices=["en", "bn"], default="en")
    p.set_defaults(func=cmd_receipt)

    p = sub.add_parser("expense", help="log and list expenses")
    esub = p.add_subparsers(dest="expense_command", required=True)
    q = esub.add_parser("add", help="add one expense to a JSON ledger (creates it if missing)")
    q.add_argument("--ledger", required=True)
    q.add_argument("--date", required=True, help="YYYY-MM-DD")
    q.add_argument("--category", required=True,
                   help="one of: " + ", ".join(EXPENSE_CATEGORIES))
    q.add_argument("--amount", required=True, type=float)
    q.add_argument("--note", default="")
    q.set_defaults(func=cmd_expense_add)
    q = esub.add_parser("list", help="list expenses, optionally for one month")
    q.add_argument("--ledger", required=True)
    q.add_argument("--month", help="YYYY-MM, e.g. 2026-11")
    q.add_argument("--json", action="store_true", help="machine-readable output")
    q.set_defaults(func=cmd_expense_list)
    q = esub.add_parser("export", help="export the ledger to CSV (opens in any spreadsheet)")
    q.add_argument("--ledger", required=True)
    q.add_argument("--out", required=True)
    q.set_defaults(func=cmd_expense_export)

    p = sub.add_parser("overdue", help="list overdue invoices with the next reminder draft (drafts only — never sends)")
    p.add_argument("--invoices", required=True, help="invoice ledger JSON (a list)")
    p.add_argument("--as-of", help="report date, YYYY-MM-DD (default today)")
    p.add_argument("--lang", choices=["en", "bn"], default="en", help="reminder language")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_overdue)

    p = sub.add_parser("cashflow", help="simple cash-flow view for one month")
    p.add_argument("--invoices", required=True)
    p.add_argument("--expenses", required=True)
    p.add_argument("--month", help="YYYY-MM (default: month of --as-of)")
    p.add_argument("--as-of", help="YYYY-MM-DD (default today)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_cashflow)

    p = sub.add_parser("demo", help="run the 60-second demo on the bundled sample data")
    p.add_argument("--outdir", default="out/demo")
    p.set_defaults(func=cmd_demo)

    p = sub.add_parser("verify", help="run the bundled test suite (tests/test_bookkeeper.py) and report pass/fail")
    p.add_argument("--verbose", "-v", action="store_true", help="list every test")
    p.set_defaults(func=cmd_verify)
    return parser


def cmd_verify(args) -> int:
    """Run the bundled unittest suite. This is the check that must pass
    before any version is called done: it replays the happy paths and
    every adversarial input from the v0.2.0 review (paid-but-owed,
    mixed currency, the three crash vectors, past final deadlines,
    silent drops, banker's rounding, aggregate tax, the empty demo
    receipt, drafts in cash flow, bad --month, wrong day counts,
    duplicates, date sanity, quote rendering)."""
    import unittest
    root = Path(__file__).resolve().parent.parent
    tests_dir = root / "tests"
    if not tests_dir.is_dir():
        return fail(f"tests directory not found: {tests_dir}")
    loader = unittest.TestLoader()
    suite = loader.discover(str(tests_dir), pattern="test_*.py",
                            top_level_dir=str(tests_dir))
    runner = unittest.TextTestRunner(
        verbosity=2 if args.verbose else 1, stream=sys.stdout)
    result = runner.run(suite)
    if result.wasSuccessful():
        print(f"verify: {result.testsRun} tests, all passed")
        return 0
    print(f"verify: {result.testsRun} tests, "
          f"{len(result.failures) + len(result.errors)} failed — fix before shipping")
    return 1


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except ValueError as exc:
        return fail(str(exc))
    except InvalidOperation as exc:
        # Safety net: every money path converts InvalidOperation to
        # ValueError already; this catches any that slips through, so
        # a huge amount is a named error (exit 2), never a traceback.
        return fail(f"invalid amount: {exc}")
    except BrokenPipeError:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
