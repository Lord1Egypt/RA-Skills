#!/usr/bin/env python3
"""Convert Etsy listings (EtsyListingsDownload.csv) or a Shopify product export into import-ready Shopify and
WooCommerce product CSVs, with variants, images, tags and SKUs, plus a check report.

    python store_convert.py EtsyListingsDownload.csv --out store/
    python store_convert.py EtsyListingsDownload.csv --out store/ --to shopify --vendor "Fern & Fox" --status active
    python store_convert.py products_export.csv --out woo/ --to woocommerce          # Shopify -> WooCommerce

Options: --to shopify,woocommerce (default both), --vendor NAME, --type TEXT, --status draft|active (default draft:
nothing goes on sale before you check it), --currency USD (your new store's currency; a mismatch is reported),
--materials-as-tags, --stock each|zero (variant stock when Etsy gives none per variant; default each),
--digital TITLE-or-SKU / --physical TITLE-or-SKU (repeatable: overrule the digital-download guess for a listing).
Standard library only; nothing is uploaded.
"""
import argparse
import csv
import os
from collections import Counter
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from store_read import read  # noqa: E402

SHOP_HEAD = ["Title", "URL handle", "Description", "Vendor", "Product category", "Type", "Tags", "Published on online store",
             "Status", "SKU", "Barcodes", "Option1 name", "Option1 value", "Option2 name", "Option2 value", "Option3 name",
             "Option3 value", "Price", "Compare-at price", "Cost per item", "Charge tax", "Inventory tracker",
             "Inventory quantity", "Continue selling when out of stock", "Weight value (grams)", "Weight unit for display",
             "Requires shipping", "Fulfillment service", "Product image URL", "Image position", "Image alt text",
             "Variant image URL", "Gift card", "SEO title", "SEO description"]
WOO_BASE = ["Type", "SKU", "Name", "Published", "Is featured?", "Visibility in catalog", "Short description", "Description",
            "Tax status", "In stock?", "Stock", "Backorders allowed?", "Regular price", "Sale price", "Categories", "Tags",
            "Images", "Parent", "Position"]


def money(x):
    return "" if x is None else f"{x:.2f}"


def unique_handles(prods):
    seen = set()
    for p in prods:
        h, n = p["handle"], 1
        while p["handle"] in seen:
            n += 1
            p["handle"] = f"{h}-{n}"
        seen.add(p["handle"])


def parent_skus(prods):
    """WooCommerce links variations to their parent by the parent's SKU, which must not repeat a variation's. Use the
    product's own SKU when it has one (Etsy's listing SKU), else its URL handle (Shopify products have no own SKU)."""
    taken = {s for p in prods for s in [p["sku"]] + [v["sku"] for v in p["variants"]] if s}
    for p in prods:
        if not p["variants"]:
            continue
        own = p["sku"]
        if own and own not in {v["sku"] for v in p["variants"]}:
            p["woo_parent"] = own
            continue
        s, n = p["handle"], 1
        while s in taken:
            n += 1
            s = f"{p['handle']}-parent" + (f"-{n - 1}" if n > 2 else "")
        p["woo_parent"] = s
        taken.add(s)


def match(p, keys):
    return p["title"].lower() in keys or any(s.lower() in keys for s in [p["sku"]] + [v["sku"] for v in p["variants"]] if s)


def shopify_rows(p, a):
    status = a.status if p["source"] == "etsy" or not p["status"] else p["status"]
    ship, track = ("FALSE", "") if p["digital"] else ("TRUE", "shopify")  # digital: no shipping, stock not tracked
    base = dict.fromkeys(SHOP_HEAD, "")
    base.update({"Title": p["title"], "URL handle": p["handle"], "Description": p["html"], "Vendor": a.vendor or p["vendor"],
                 "Type": a.type or p["type"], "Tags": ", ".join(p["tags"]), "Published on online store": "TRUE" if status == "active" else "FALSE",
                 "Status": status, "Charge tax": "TRUE", "Inventory tracker": track, "Continue selling when out of stock": "deny",
                 "Requires shipping": ship, "Fulfillment service": "manual", "Gift card": "FALSE", "Weight unit for display": "g"})
    variants = p["variants"] or [{"values": [], "sku": p["sku"], "price": p["price"], "compare": p["compare"], "qty": p["qty"],
                                  "grams": None, "image": ""}]
    rows = []
    for i, v in enumerate(variants):
        r = dict(base) if i == 0 else dict.fromkeys(SHOP_HEAD, "")
        if i:
            r.update({"URL handle": p["handle"], "Charge tax": "TRUE", "Inventory tracker": track, "Requires shipping": ship,
                      "Continue selling when out of stock": "deny", "Fulfillment service": "manual", "Weight unit for display": "g"})
        for k, (name, _) in enumerate(p["options"][:3]):
            if i == 0:
                r[f"Option{k + 1} name"] = name
            r[f"Option{k + 1} value"] = v["values"][k] if k < len(v["values"]) else ""
        qty = None if p["digital"] else v["qty"] if not (p["variant_guess"] and a.stock == "zero") else 0
        r.update({"SKU": v["sku"], "Price": money(v["price"]), "Compare-at price": money(v["compare"]),
                  "Inventory quantity": "" if qty is None else str(qty),
                  "Weight value (grams)": "" if v["grams"] is None else f"{v['grams']:g}", "Variant image URL": v["image"]})
        if i < len(p["images"]):
            r.update({"Product image URL": p["images"][i], "Image position": str(i + 1), "Image alt text": p["title"][:120]})
        rows.append(r)
    for i in range(len(variants), len(p["images"])):
        r = dict.fromkeys(SHOP_HEAD, "")
        r.update({"URL handle": p["handle"], "Product image URL": p["images"][i], "Image position": str(i + 1),
                  "Image alt text": p["title"][:120]})
        rows.append(r)
    return [[r[h] for h in SHOP_HEAD] for r in rows]


def woo_rows(p, a, nattr):
    head = WOO_BASE + [f"Attribute {k} {x}" for k in range(1, nattr + 1) for x in ("name", "value(s)", "visible", "global")]
    status = a.status if p["source"] == "etsy" or not p["status"] else p["status"]
    pub = "1" if status == "active" else "-1"
    var = bool(p["variants"])
    psku = p.get("woo_parent", "") if var else p["sku"]  # simple products without a SKU keep it blank
    flags = ", virtual, downloadable" if p["digital"] else ""  # WooCommerce reads these from the Type column
    r = dict.fromkeys(head, "")
    r.update({"Type": "variable" if var else "simple" + flags, "SKU": psku, "Name": p["title"], "Published": pub, "Is featured?": "0",
              "Visibility in catalog": "visible", "Description": p["html"], "Tax status": "taxable", "Backorders allowed?": "0",
              "Categories": a.type or p["type"], "Tags": ", ".join(p["tags"]), "Images": ", ".join(p["images"])})
    if not var:
        qty = None if p["digital"] else p["qty"]
        r.update({"Regular price": money(p["price"]), "Sale price": "", "In stock?": "1" if p["digital"] or (qty or 0) > 0 else "0",
                  "Stock": "" if qty is None else str(qty)})
        if p["compare"] and p["price"] and p["compare"] > p["price"]:
            r.update({"Regular price": money(p["compare"]), "Sale price": money(p["price"])})
    for k, (name, vals) in enumerate(p["options"][:nattr], start=1):
        r.update({f"Attribute {k} name": name, f"Attribute {k} value(s)": ", ".join(vals), f"Attribute {k} visible": "1",
                  f"Attribute {k} global": "0"})
    rows = [r]
    for n, v in enumerate(p["variants"], start=1):
        q = dict.fromkeys(head, "")
        qty = None if p["digital"] else v["qty"] if not (p["variant_guess"] and a.stock == "zero") else 0
        q.update({"Type": "variation" + flags, "SKU": v["sku"], "Name": f"{p['title']} - {', '.join(v['values'])}", "Published": "1",
                  "Tax status": "taxable", "In stock?": "1" if p["digital"] or (qty or 0) > 0 else "0", "Stock": "" if qty is None else str(qty),
                  "Regular price": money(v["price"]), "Parent": psku, "Position": str(n), "Images": v["image"]})
        for k, (name, _) in enumerate(p["options"][:nattr], start=1):
            q.update({f"Attribute {k} name": name, f"Attribute {k} value(s)": v["values"][k - 1] if k <= len(v["values"]) else "",
                      f"Attribute {k} visible": "1", f"Attribute {k} global": "0"})
        rows.append(q)
    return head, [[x[h] for h in head] for x in rows]


def checks(prods, a):
    out, skus = [], Counter()
    names = {}
    for p in prods:
        where = f"'{p['title'][:60]}' (row {p['row']})"
        if not p["title"]:
            out.append(f"Row {p['row']}: no title; Shopify won't import it.")
        if len(p["title"]) > 255:
            out.append(f"{where}: title over 255 characters; Shopify will reject it.")
        if p["price"] is None and not any(v["price"] is not None for v in p["variants"]):
            out.append(f"{where}: no price.")
        if not p["images"]:
            out.append(f"{where}: no images.")
        if len(p["options"]) > 3:
            out.append(f"{where}: {len(p['options'])} options; Shopify allows 3, the rest were left out.")
        if a.currency and p["currency"] and p["currency"].upper() != a.currency.upper():
            out.append(f"{where}: priced in {p['currency']}, store currency is {a.currency}; prices were not converted.")
        for s in [p["sku"]] + [v["sku"] for v in p["variants"]]:
            if s:
                skus[s] += 1
                names.setdefault(s, []).append(f"'{p['title'][:40]}' row {p['row']}")
    for s, n in skus.items():
        if n > 1:
            who = ", ".join(sorted(set(names[s]), key=names[s].index))
            out.append(f"SKU {s} is used by more than one product or variant ({n} times: {who}); both stores need unique SKUs.")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", default="store-import")
    ap.add_argument("--to", default="shopify,woocommerce")
    ap.add_argument("--vendor", default="")
    ap.add_argument("--type", default="")
    ap.add_argument("--status", default="draft", choices=["draft", "active"])
    ap.add_argument("--currency", default="")
    ap.add_argument("--materials-as-tags", action="store_true")
    ap.add_argument("--stock", default="each", choices=["each", "zero"])
    ap.add_argument("--digital", action="append", default=[], metavar="TITLE_OR_SKU")
    ap.add_argument("--physical", action="append", default=[], metavar="TITLE_OR_SKU")
    a = ap.parse_args(argv)
    for p in a.inputs:
        if not os.path.isfile(p):
            sys.exit(f"Not found: {p}")
    prods, problems = read(a.inputs)
    for p in problems:
        print(p)
    prods = [p for p in prods if p["title"] or p["images"] or p["price"] is not None or p["sku"] or p["text"].strip()]
    if not prods:
        print("No products found.")
        return 1
    if a.materials_as_tags:
        for p in prods:
            p["tags"] += [m for m in p["materials"] if m not in p["tags"]]
    for flag, keys in (("--digital", a.digital), ("--physical", a.physical)):
        keys = {k.strip().lower() for k in keys}
        for p in prods:
            if match(p, keys):
                p["digital"] = "--digital" if flag == "--digital" else ""
        for k in keys:
            if not any(match(p, {k}) for p in prods):
                problems.append(f"{flag} {k}: no listing has that title or SKU.")
    unique_handles(prods)
    parent_skus(prods)
    os.makedirs(a.out, exist_ok=True)
    targets = {t.strip() for t in a.to.split(",")}
    written = []
    if "shopify" in targets:
        path = os.path.join(a.out, "shopify-products.csv")
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(SHOP_HEAD)
            for p in prods:
                w.writerows(shopify_rows(p, a))
        written.append(path)
    if "woocommerce" in targets:
        nattr = max([len(p["options"]) for p in prods] + [0])
        path = os.path.join(a.out, "woocommerce-products.csv")
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            head = None
            for p in prods:
                h, rows = woo_rows(p, a, nattr)
                if head is None:
                    w.writerow(h)
                    head = h
                w.writerows(rows)
        written.append(path)
    issues = problems + checks(prods, a)
    guessed = [p for p in prods if p["variant_guess"]]
    nvar = sum(len(p["variants"]) for p in prods)
    L = ["# Store import report", "", f"Products: {len(prods)}; variants: {nvar}; images: {sum(len(p['images']) for p in prods)}",
         f"Written: {', '.join(os.path.basename(x) for x in written)}",
         f"Status on import: {a.status}" + (" (nothing goes on sale until you publish it)" if a.status == "draft" else ""), ""]
    if guessed:
        L += ["## Check these variants after import", "",
              "Etsy's listing download has no price, stock or SKU per variant, so every variant got the listing's price"
              + (" and stock" if a.stock == "each" else " and zero stock") + ", and a SKU made from the listing's. "
              "Fix any that differ:", ""]
        L += [f"- {p['title'][:70]}: {', '.join(n + ' (' + ', '.join(v) + ')' for n, v in p['options'])}" for p in guessed[:50]]
        L.append("")
    L += ["## Problems", ""] + ([f"- {i}" for i in issues] or ["None found."]) + [""]
    digital = [p for p in prods if p["digital"]]
    if digital:
        L += ["## Digital downloads", "",
              "These were set up as digital: no shipping and no stock tracking (Shopify: Requires shipping FALSE; WooCommerce:"
              " virtual and downloadable). The files themselves aren't in any CSV: attach them to each product in the new"
              " store (Shopify needs a digital-downloads app for that). Use --physical TITLE to undo a wrong guess.", ""]
        L += [f"- {p['title'][:70]} ({p['digital']})" for p in digital] + [""]
    L += ["## Not in the files", "",
          "- Weights, shipping profiles, reviews, sales history and personalisation settings aren't in a listings CSV; set"
          " them in the new store.",
          "- Images are linked to their current web addresses; the store copies them on import, so import before closing"
          " the old shop."]
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
