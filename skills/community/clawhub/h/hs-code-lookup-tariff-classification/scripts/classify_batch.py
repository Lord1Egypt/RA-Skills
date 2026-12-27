#!/usr/bin/env python3
"""Turn a product catalog into a classification worksheet: one row per product, with the facts that decide its
code, the questions to settle, and candidate headings and codes from the schedule.

    python classify_batch.py products.csv [--hts hts.json] [--out worksheet.csv]

Reads Shopify product exports (one row per variant, grouped by Handle), Amazon listing or inventory files (tab or
comma separated, template rows above the header are skipped), WooCommerce exports, and any CSV, TSV or .xlsx with a
product name column. Columns are found by name: title / name / product; description / body / details; material /
fabric / composition; category / type / tags; SKU / id; and any HS, HTS, harmonized, tariff or commodity code
already in use. HTML is stripped. Identical products are marked "same as row N" so each is classified once.

The worksheet's last columns (code, confidence, gri, reasoning, rulings, broker_questions) are for the classifier
to fill in; then run check_codes.py on it. Nothing here decides a code. Standard library only.
"""
import argparse, csv, html, io, os, re, sys, zipfile
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hts_data import digits, find_schedule, fmt
from hts_search import Searcher
from textmatch import chief_material, construction, flags_for, gender, materials

COLS = {
    "handle": ("handle",),
    "title": ("title", "name", "product name", "product title", "item name", "item_name", "item-name", "product",
              "product_name", "description of goods", "goods description", "item"),
    "desc": ("body (html)", "body html", "body", "description", "product description", "product_description",
             "item-description", "item_description", "short description", "details", "long description",
             "bullet_point1", "bullet point 1", "features"),
    "desc2": ("short description", "bullet_point2", "bullet point 2", "product details"),
    "material": ("material", "material_type", "material type", "fabric", "fabric_type", "fabric type", "composition",
                 "material composition", "outer material", "metal type", "metal_type"),
    "category": ("product category", "category", "categories", "type", "product type", "item_type", "item type",
                 "item_type_keyword", "department", "tags"),
    "sku": ("variant sku", "sku", "seller-sku", "seller_sku", "item_sku", "id", "product id", "asin", "part number",
            "style", "style number", "item number"),
    "code": ("hs code", "hs_code", "hts code", "hts_code", "hts", "harmonized code", "harmonized system code",
             "variant hs code", "harmonized tariff code", "tariff code", "tariff number", "commodity code",
             "customs code", "meta: _hs_code", "meta: hs_code", "hs tariff number"),
    "origin": ("country of origin", "country_of_origin", "origin", "coo", "country/region of origin",
               "variant country of origin", "made in"),
    "option": ("option1 value", "option2 value", "option3 value", "attribute 1 value(s)", "attribute 2 value(s)"),
}


def strip_html(s):
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", str(s or ""))
    s = re.sub(r"<br\s*/?>|</p>|</li>", ". ", s)
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    return re.sub(r"\s+", " ", s).strip(" .")


def xlsx_rows(path):
    z = zipfile.ZipFile(path)
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(ns + "si"):
            shared.append("".join(t.text or "" for t in si.iter(ns + "t")))
    sheet = sorted(n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", n))[0]
    rows = []
    for r in ET.fromstring(z.read(sheet)).iter(ns + "row"):
        row = {}
        for c in r.findall(ns + "c"):
            ref = re.match(r"[A-Z]+", c.get("r")).group()
            col = sum((ord(ch) - 64) * 26 ** k for k, ch in enumerate(reversed(ref)))
            t, v = c.get("t"), c.find(ns + "v")
            if t == "inlineStr":
                val = "".join(x.text or "" for x in c.iter(ns + "t"))
            elif v is None:
                val = ""
            elif t == "s":
                val = shared[int(v.text)]
            else:
                val = v.text or ""
                if re.fullmatch(r"\d+\.0", val):
                    val = val[:-2]
            row[col] = val
        rows.append([row.get(k, "") for k in range(1, max(row, default=0) + 1)])
    return rows


def read_table(path):
    if path.lower().endswith((".xlsx", ".xlsm")):
        return xlsx_rows(path)
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    first = "\n".join(text.splitlines()[:8])
    delim = "\t" if first.count("\t") > first.count(",") else ";" if first.count(";") > first.count(",") else ","
    return list(csv.reader(io.StringIO(text), delimiter=delim))


def find_header(rows):
    best, best_i = None, None
    for i, r in enumerate(rows[:12]):
        m = match_cols(r)
        if "title" in m or "desc" in m:
            score = len(m)
            if best is None or score > best:
                best, best_i = score, i
    if best_i is None:
        sys.exit("ERROR   no product name or description column found (looked for title, name, product, description...)")
    return best_i, match_cols(rows[best_i])


def match_cols(header):
    h = [str(x).strip().lower() for x in header]
    out, used = {}, set()
    for exact in (True, False):
        for key, names in COLS.items():
            if key in out and key != "option":
                continue
            for n in names:
                hits = [i for i, x in enumerate(h) if i not in used and (x == n if exact else (len(n) > 3 and n in x))]
                if hits:
                    if key == "option":
                        out.setdefault("option", [])
                        out["option"] += hits
                        used.update(hits)
                        continue
                    out[key] = hits[0]
                    used.add(hits[0])
                    break
    if "title" in out and "desc" in out and out["title"] == out["desc"]:
        del out["desc"]
    return out


def products(rows):
    hi, c = find_header(rows)
    header = rows[hi]
    get = lambda r, k: (str(r[c[k]]).strip() if k in c and not isinstance(c[k], list) and c[k] < len(r) else "")
    items, by_handle = [], {}
    for n, r in enumerate(rows[hi + 1:], start=hi + 2):
        if not any(str(x).strip() for x in r):
            continue
        opts = " ".join(str(r[i]) for i in c.get("option", []) if i < len(r) and str(r[i]).strip())
        handle = get(r, "handle")
        if handle and handle in by_handle:  # Shopify variant row: add SKU and options to its product
            p = by_handle[handle]
            sku = get(r, "sku")
            if sku and sku not in p["skus"]:
                p["skus"].append(sku)
            if opts:
                p["options"].append(opts)
            if not p["code"] and get(r, "code"):
                p["code"] = get(r, "code")
            continue
        p = {"row": n, "title": strip_html(get(r, "title")), "desc": strip_html(" ".join(x for x in (get(r, "desc"), get(r, "desc2")) if x)),
             "material": strip_html(get(r, "material")), "category": strip_html(get(r, "category")),
             "skus": [get(r, "sku")] if get(r, "sku") else [], "code": get(r, "code"), "origin": get(r, "origin"),
             "options": [opts] if opts else [], "handle": handle}
        if not (p["title"] or p["desc"]):
            continue
        items.append(p)
        if handle:
            by_handle[handle] = p
    return items, {k: (header[v] if not isinstance(v, list) else [header[i] for i in v]) for k, v in c.items()}


def norm_key(p):
    return re.sub(r"[^a-z0-9]+", " ", (p["title"] + " " + p["desc"][:200] + " " + p["material"]).lower()).strip()


FIELDS = ["row", "id", "title", "description", "material_stated", "chief_material", "knit_or_woven", "gender",
          "category", "origin", "existing_code", "existing_code_check", "flags", "questions", "usual_headings",
          "candidates", "code", "confidence", "gri", "reasoning", "rulings", "broker_questions"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("catalog")
    ap.add_argument("--hts")
    ap.add_argument("--out", default="worksheet.csv")
    ap.add_argument("--candidates", type=int, default=3)
    a = ap.parse_args()
    sched = find_schedule(a.hts)
    items, cols = products(read_table(a.catalog))
    print(f"Read {a.catalog}: {len(items)} product(s). Columns used: " + "; ".join(f"{k}={v}" for k, v in cols.items()))
    srch = Searcher(sched)
    seen, out, counts = {}, [], {}
    for p in items:
        text = " ".join(x for x in (p["title"], p["desc"], p["material"], " ".join(p["options"])) if x)
        key = norm_key(p)
        row = {"row": p["row"], "id": ", ".join(p["skus"][:5]) + (" ..." if len(p["skus"]) > 5 else ""),
               "title": p["title"], "description": p["desc"][:500], "material_stated": p["material"],
               "category": p["category"], "origin": p["origin"], "existing_code": p["code"]}
        if key in seen:
            row.update(flags="duplicate", questions="", candidates="", usual_headings="",
                       code="", reasoning=f"same product as row {seen[key]}")
            out.append(row)
            counts["duplicate"] = counts.get("duplicate", 0) + 1
            continue
        seen[key] = p["row"]
        flags, qs = flags_for(p["title"], " ".join(x for x in (p["desc"], p["material"], " ".join(p["options"]), p["category"]) if x))
        cm = chief_material(text)
        mats = materials(text)
        row["chief_material"] = (cm[1] + (f" {cm[2]:g}%" if cm and cm[2] else "")) if cm else \
            ("; ".join(m[1] for m in mats) + " (which predominates?)" if mats else "")
        row["knit_or_woven"] = construction(text) or ""
        row["gender"] = gender(text) or ""
        if p["code"]:
            c = digits(p["code"])
            if sched.is_reportable(c):
                ln = sched.get(c)
                row["existing_code_check"] = f"valid {fmt(c)} ({sched.rate(ln)[0] or '-'}): {sched.describe(c).split(' > ')[-1][:60]}"
            elif sched.get(c) is not None:
                row["existing_code_check"] = f"incomplete: {len(c)} digits, {len(sched.reportable_under(c))} 10-digit lines under it"
            else:
                row["existing_code_check"] = "not in this schedule (outdated or mistyped)"
        query = " ".join(x for x in (p["title"], p["category"], p["material"], p["desc"][:300]) if x)
        res = srch.search(query, top=max(a.candidates, 3))
        row["usual_headings"] = " ".join(h["heading"] for h in res["headings"] if h["usual_for"])
        row["candidates"] = "" if "vague" in flags else " | ".join(f"{c['code']} ({c['general'] or '-'}) {c['path'].split(' > ')[-1][:50]}"
                                       for c in res["codes"][:a.candidates])
        row["flags"] = " ".join(flags)
        row["questions"] = " ".join(qs)
        for f in flags:
            counts[f] = counts.get(f, 0) + 1
        out.append(row)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in out:
            w.writerow(r)
    uniq = sum(1 for r in out if r.get("flags") != "duplicate")
    print(f"Written {a.out}: {len(out)} row(s), {uniq} distinct product(s) to classify")
    if counts:
        print("Flags: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items(), key=lambda kv: -kv[1])))
    with_code = [r for r in out if r.get("existing_code")]
    if with_code:
        bad = [r for r in with_code if not str(r.get("existing_code_check", "")).startswith("valid")]
        print(f"Codes already in the catalog: {len(with_code)}, of which {len(bad)} aren't valid 10-digit lines in this schedule")
    print(f"Schedule: {sched.source['file']} (saved {sched.source['file_date']}). Fill in code, confidence, gri, reasoning, "
          f"rulings and broker_questions, then run check_codes.py on {a.out}.")


if __name__ == "__main__":
    main()
