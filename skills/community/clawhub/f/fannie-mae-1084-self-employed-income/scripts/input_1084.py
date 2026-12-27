"""Functions for cash_flow_1084.py (moved out to keep the script under the size limit; edit them here)."""
from collections import OrderedDict
from decimal import Decimal, ROUND_HALF_UP
from rules_1084 import (FORM_1084, FORMS, GUIDE, INFO_FIELDS, LINES, MILEAGE_DEPRECIATION, SCHEDULE1, SOURCE_KIND,
                       DOC_NOTES)
import csv, io, json

CENT = Decimal("0.01")

ZERO = Decimal("0")

def d(x):
    if x is None or x == "":
        return ZERO
    s = str(x).strip().replace(",", "").replace("$", "")
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()")
    v = Decimal(s)
    return (-v if neg else v).quantize(CENT, ROUND_HALF_UP)

def money(v):
    v = v.quantize(CENT, ROUND_HALF_UP)
    return f"${v:,.2f}" if v >= 0 else f"(${-v:,.2f})"

def truthy(v):
    return str(v).strip().lower() in ("1", "true", "yes", "y", "x")

# ---------- input ----------
def load(path):
    raw = open(path, encoding="utf-8-sig").read()
    if raw.lstrip()[:1] == "{":
        data = json.loads(raw)
    else:
        data = {}
        rows = list(csv.reader(io.StringIO(raw)))
        head = [h.strip().lower() for h in rows[0]]
        if head[:5] != ["year", "form", "business", "field", "value"]:
            raise ValueError("CSV input needs the columns year, form, business, field, value")
        recs = OrderedDict()
        for r in rows[1:]:
            if not any(x.strip() for x in r):
                continue
            year, form, business, field, value = [x.strip() for x in (r + [""] * 5)[:5]]
            if form == "borrower":
                data["borrower"] = value
                continue
            key = (form, business, year)
            recs.setdefault(key, {"business": business, "year": int(year)} if business else {"year": int(year)})
            recs[key][field] = value
        for (form, _, _), rec in recs.items():
            data.setdefault(form, []).append(rec)
    known = set(FORMS) | {"form_1040", "borrower", "note"}
    unknown = [k for k in data if k not in known]
    if unknown:
        raise ValueError(f"unknown form(s): {', '.join(unknown)} (expected {', '.join(sorted(known))})")
    for form in FORMS:
        fields = {f for fm, f, *_ in LINES if fm == form} | INFO_FIELDS
        for rec in data.get(form, []):
            bad = [k for k in rec if k not in fields]
            if bad:
                raise ValueError(f"{form} {rec.get('business', '')} {rec.get('year', '')}: unknown field(s) {', '.join(bad)}; "
                                 f"allowed: {', '.join(sorted(fields - {'note'}))}")
    return data
