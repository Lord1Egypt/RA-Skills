"""Read Amazon order history files: the "Request your data" download (Retail.OrderHistory.N.csv, one row per item,
in a zip or folder), the older Order History Reports (Items and Orders CSVs) and refund/return CSVs. Columns are
found by name, so files from other Amazon sites and small format changes still read. Standard library only.
"""
import csv
import io
import os
import re
import zipfile
from datetime import datetime, timezone

NA = {"", "not available", "not applicable", "n/a", "na", "none", "null", "-"}

ALIASES = {  # canonical -> header names seen in Amazon files (lower case, spaces normalised)
    "order_id": ["order id", "orderid", "order number"],
    "date": ["order date", "orderdate", "order placed date"],
    "product": ["product name", "title", "item title", "product title"],
    "asin": ["asin", "asin/isbn"],
    "qty": ["quantity", "item quantity", "original quantity"],
    "unit": ["unit price", "purchase price per unit", "ourprice", "listed ppu"],
    "unit_tax": ["unit price tax"],
    "subtotal": ["shipment item subtotal", "item subtotal"],
    "tax": ["shipment item subtotal tax", "item subtotal tax", "item tax"],
    "shipping": ["shipping charge", "item shipping & handling"],
    "discount": ["total discounts", "item promotion"],
    "total": ["total owed", "item total", "item net total"],
    "currency": ["currency", "basecurrencycode"],
    "status": ["order status", "item status", "refund status", "reversal status", "status"],
    "ship_status": ["shipment status"],
    "ship_date": ["ship date", "shipment date"],
    "payment": ["payment instrument type", "payment - last 4 digits", "payment instrument"],
    "website": ["website", "marketplace"],
    "category": ["category", "amazon-internal product category", "segment"],
    "seller": ["seller", "seller name", "sellerofrecord"],
    "condition": ["product condition", "condition", "item condition"],
    "po": ["purchase order number"],
    "refund": ["amountrefunded", "amount refunded", "refund amount", "refund item net total", "refund net total",
               "refund payment amount", "refund_amount"],
    "refund_date": ["refundcompletiondate", "refund completion date", "refund date", "creation date", "return request date"],
}


def norm(h):
    return re.sub(r"\s+", " ", (h or "").replace("\ufeff", "").strip().strip('"').lower())


def money(v):
    """'1,234.56', '$12.99', '12,99 €', '(5.00)', 'Not Available' -> float or None."""
    s = (v or "").strip()
    if norm(s) in NA:
        return None
    neg = s.startswith("(") and s.endswith(")") or s.startswith("-")
    s = re.sub(r"[^\d.,]", "", s)
    if not s:
        return None
    if "," in s and "." in s:
        s = s.replace(",", "") if s.rfind(".") > s.rfind(",") else s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".") if len(s.rsplit(",", 1)[1]) == 2 else s.replace(",", "")
    try:
        x = float(s)
    except ValueError:
        return None
    return -x if neg else x


def when(v, tz=None):
    """ISO with Z (current download) or mm/dd/yy (old reports) -> datetime (naive, in tz when given)."""
    s = (v or "").strip()
    if norm(s) in NA:
        return None
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::(\d{2}))?)?", s)
    if m:
        y, mo, d, h, mi, se = (int(x) if x else 0 for x in m.groups())
        dt = datetime(y, mo, d, h, mi, se)
        if m.group(4) and (s.endswith("Z") or "+00" in s):
            dt = dt.replace(tzinfo=timezone.utc)
            dt = (dt.astimezone(tz) if tz else dt).replace(tzinfo=None)
        return dt
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", s)
    if m:
        mo, d, y = (int(x) for x in m.groups())
        return datetime(y + 2000 if y < 100 else y, mo, d)
    return None


def _files(path):
    """Yield (name, text) for every CSV in a file, folder or zip (zips inside zips too)."""
    if os.path.isdir(path):
        for root, _, fs in os.walk(path):
            for f in sorted(fs):
                yield from _files(os.path.join(root, f))
    elif zipfile.is_zipfile(path):
        z = zipfile.ZipFile(path)
        for n in sorted(z.namelist()):
            low = n.lower()
            if low.endswith(".csv"):
                yield n, z.read(n).decode("utf-8-sig", "replace")
            elif low.endswith(".zip"):
                inner = zipfile.ZipFile(io.BytesIO(z.read(n)))
                for m in sorted(inner.namelist()):
                    if m.lower().endswith(".csv"):
                        yield n + "/" + m, inner.read(m).decode("utf-8-sig", "replace")
    elif path.lower().endswith(".csv"):
        with open(path, encoding="utf-8-sig", errors="replace") as f:
            yield path, f.read()


def _map(header):
    h = [norm(x) for x in header]
    out = {}
    for key, names in ALIASES.items():
        for n in names:
            if n in h:
                out[key] = h.index(n)
                break
    return out


def kind(cols):
    if "refund" in cols and "order_id" in cols:
        return "refunds"
    if "order_id" in cols and ("product" in cols or "asin" in cols) and any(k in cols for k in ("total", "unit", "subtotal")):
        return "items"
    if "order_id" in cols and "total" in cols:
        return "orders"
    return None


def read(paths, tz=None):
    """-> {'items': [...], 'refunds': [...], 'files': [(name, kind, rows)], 'skipped': [names], 'digital': [names]}"""
    res = {"items": [], "refunds": [], "orders": [], "files": [], "skipped": [], "digital": []}
    for p in paths:
        if not os.path.exists(p):
            raise FileNotFoundError(p)
        for name, text in _files(p):
            rows = list(csv.reader(io.StringIO(text)))
            if not rows:
                continue
            cols = _map(rows[0])
            k = kind(cols)
            h = [norm(x) for x in rows[0]]
            if "digital" in name.lower() and not ("order id" in h and ("total owed" in h or "unit price" in h)):
                res["digital"].append(os.path.basename(name))  # Kindle, apps, video: different columns, not read
                continue
            if not k:
                res["skipped"].append(os.path.basename(name))
                continue
            got = 0
            for r in rows[1:]:
                if not any(x.strip() for x in r):
                    continue
                g = {key: (r[i] if i < len(r) else "") for key, i in cols.items()}
                rec = {"file": os.path.basename(name), "src": p + "::" + name}
                for key in ("order_id", "product", "asin", "currency", "status", "ship_status", "payment", "website",
                            "category", "seller", "condition", "po"):
                    v = g.get(key, "").strip()
                    rec[key] = "" if norm(v) in NA else v
                for key in ("unit", "unit_tax", "subtotal", "tax", "shipping", "discount", "total", "refund"):
                    rec[key] = money(g.get(key, ""))
                q = money(g.get("qty", ""))
                rec["qty"] = int(q) if q else 1
                rec["date"] = when(g.get("date", ""), tz)
                rec["ship_date"] = when(g.get("ship_date", ""), tz)
                rec["refund_date"] = when(g.get("refund_date", ""), tz)
                rec["per_shipment"] = "subtotal" in cols and norm(rows[0][cols["subtotal"]]).startswith("shipment")
                res[k].append(rec)
                got += 1
            res["files"].append((os.path.basename(name), k, got))
    return res


def mark_shared(items):
    """Shipment Item Subtotal / Tax cover the whole shipment: flag items sharing an order and ship date with others."""
    n = {}
    for r in items:
        k = (r["src"], r["order_id"], r["ship_date"])
        n[k] = n.get(k, 0) + 1
    for r in items:
        r["shared"] = r.get("per_shipment") and n[(r["src"], r["order_id"], r["ship_date"])] > 1
    return sum(1 for r in items if r["shared"] and r["total"] is None)


def item_total(r):
    """What the item cost: Amazon's own total when given, else built from its parts (in a shared shipment: unit
    price x quantity, as the subtotal is the shipment's)."""
    if r["total"] is not None:
        return r["total"]
    base = r["subtotal"] if r["subtotal"] is not None and not r.get("shared") else ((r["unit"] or 0) * r["qty"])
    return round(base + (item_tax(r) or 0) + (r["shipping"] or 0) - abs(r["discount"] or 0), 2)


def item_tax(r):
    if r["tax"] is not None and not r.get("shared"):
        return r["tax"]
    return round(r["unit_tax"] * r["qty"], 2) if r["unit_tax"] is not None else None


def dedupe(items):
    """Overlapping downloads repeat items. Identical rows inside one file are kept (two of the same thing can ship
    together); across files, a row is kept only as many times as the file holding it most often."""
    def key(r):
        return (r["order_id"], r["asin"], r["product"], r["qty"], r["unit"], r["total"], r["subtotal"],
                r["date"].date() if r["date"] else None, r["ship_date"].date() if r["ship_date"] else None)
    per_file = {}
    for r in items:
        c = per_file.setdefault(key(r), {})
        c[r["src"]] = c.get(r["src"], 0) + 1
    keep = {k: max(c.values()) for k, c in per_file.items()}
    out, dropped = [], 0
    for r in items:
        k = key(r)
        if keep[k] > 0:
            keep[k] -= 1
            out.append(r)
        else:
            dropped += 1
    return out, dropped
