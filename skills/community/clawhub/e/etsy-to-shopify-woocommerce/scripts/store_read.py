"""Read product CSVs from Etsy (EtsyListingsDownload.csv) and Shopify (product export, current or older headers)
into one product model. Standard library only.

Product: {"title", "handle", "html", "text", "vendor", "type", "tags", "price", "compare", "currency", "qty", "sku",
          "images", "options": [(name, [values])], "variants": [{"values", "sku", "price", "compare", "qty", "grams",
          "image"}], "status", "source", "row"}
"""
import csv
import html
import io
import re
from itertools import product as cartesian


def norm(h):
    return re.sub(r"\s+", " ", (h or "").replace("\ufeff", "").strip().lower())


def num(v):
    s = re.sub(r"[^\d.,-]", "", v or "")
    if not s:
        return None
    if "," in s and "." not in s and len(s.rsplit(",", 1)[1]) == 2:
        s = s.replace(",", ".")
    s = s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        return None


def slug(s):
    s = re.sub(r"[^\w\s-]", "", (s or "").lower(), flags=re.UNICODE)
    return re.sub(r"[\s_-]+", "-", s).strip("-")[:80] or "product"


def text_to_html(t):
    """Etsy descriptions are plain text: paragraphs on blank lines, line breaks kept."""
    paras = [p.strip() for p in re.split(r"\n\s*\n", (t or "").replace("\r\n", "\n")) if p.strip()]
    return "".join("<p>" + html.escape(p).replace("\n", "<br>") + "</p>" for p in paras)


def split_list(v):
    return [x.strip() for x in re.split(r"[,|]", v or "") if x.strip()]


def read_csv(path):
    with open(path, encoding="utf-8-sig", errors="replace", newline="") as f:
        text = f.read()
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        return [], []
    return [norm(h) for h in rows[0]], rows[1:]


def detect(header):
    h = set(header)
    if {"title", "price", "currency_code"} <= h or {"title", "image1"} <= h:
        return "etsy"
    if ("handle" in h or "url handle" in h) and "title" in h:
        return "shopify"
    return None


def etsy(header, rows):
    ix = {h: i for i, h in enumerate(header)}

    def g(r, k):
        i = ix.get(k)
        return r[i].strip() if i is not None and i < len(r) else ""
    out = []
    for n, r in enumerate(rows, start=2):
        if not any(x.strip() for x in r):
            continue
        title = g(r, "title")
        opts = []
        for k in (1, 2):
            name = g(r, f"variation {k} name") or g(r, f"variation {k} type")
            vals = [v.strip() for v in g(r, f"variation {k} values").split(",") if v.strip()]
            if name and vals:
                opts.append((name, vals))
        desc = g(r, "description")
        mats = split_list(g(r, "materials"))
        if mats:
            desc = (desc + "\n\nMaterials: " + ", ".join(mats)).strip()
        price, qty, sku = num(g(r, "price")), num(g(r, "quantity")), g(r, "sku")
        p = {"title": title, "handle": slug(title), "html": text_to_html(desc), "text": desc, "vendor": "", "type": "",
             "tags": split_list(g(r, "tags")), "materials": mats, "price": price, "compare": None,
             "currency": g(r, "currency_code"), "qty": int(qty) if qty is not None else None, "sku": sku,
             "images": [g(r, f"image{i}") for i in range(1, 11) if g(r, f"image{i}")], "options": opts, "variants": [],
             "status": "", "source": "etsy", "row": n, "variant_guess": bool(opts)}
        for combo in cartesian(*[vals for _, vals in opts]) if opts else []:
            suffix = "-".join(slug(v)[:12] for v in combo)
            p["variants"].append({"values": list(combo), "sku": f"{sku}-{suffix}" if sku else "", "price": price,
                                  "compare": None, "qty": p["qty"], "grams": None, "image": ""})
        out.append(p)
    return out


SHOP = {  # canonical -> current and older Shopify header names
    "handle": ["url handle", "handle"], "title": ["title"], "html": ["description", "body (html)"],
    "vendor": ["vendor"], "type": ["type"], "tags": ["tags"], "status": ["status"],
    "sku": ["sku", "variant sku"], "price": ["price", "variant price"], "compare": ["compare-at price", "variant compare at price"],
    "qty": ["inventory quantity", "variant inventory qty"], "grams": ["weight value (grams)", "variant grams"],
    "image": ["product image url", "image src"], "image_pos": ["image position"], "vimage": ["variant image url", "variant image"],
    "o1n": ["option1 name"], "o1v": ["option1 value"], "o2n": ["option2 name"], "o2v": ["option2 value"],
    "o3n": ["option3 name"], "o3v": ["option3 value"],
}


def shopify(header, rows):
    ix = {}
    for k, names in SHOP.items():
        for nm in names:
            if nm in header:
                ix[k] = header.index(nm)
                break

    def g(r, k):
        i = ix.get(k)
        return r[i].strip() if i is not None and i < len(r) else ""
    prods, order = {}, []
    for n, r in enumerate(rows, start=2):
        h = g(r, "handle")
        if not h:
            continue
        p = prods.get(h)
        if p is None:
            p = {"title": g(r, "title"), "handle": h, "html": g(r, "html"), "text": re.sub(r"<[^>]+>", " ", g(r, "html")),
                 "vendor": g(r, "vendor"), "type": g(r, "type"), "tags": split_list(g(r, "tags")), "materials": [],
                 "price": None, "compare": None, "currency": "", "qty": None, "sku": "", "images": [], "options": [],
                 "variants": [], "status": g(r, "status"), "source": "shopify", "row": n, "variant_guess": False}
            for k in ("o1n", "o2n", "o3n"):
                if g(r, k) and not (k == "o1n" and g(r, k).lower() == "title" and g(r, "o1v").lower() == "default title"):
                    p["options"].append((g(r, k), []))
            prods[h] = p
            order.append(h)
        img = g(r, "image")
        if img and img not in p["images"]:
            p["images"].append(img)
        if g(r, "price") or g(r, "sku") or g(r, "o1v"):
            vals = [g(r, k) for k in ("o1v", "o2v", "o3v")][:len(p["options"])]
            for i, v in enumerate(vals):
                if v and v not in p["options"][i][1]:
                    p["options"][i][1].append(v)
            qty = num(g(r, "qty"))
            p["variants"].append({"values": vals, "sku": g(r, "sku"), "price": num(g(r, "price")), "compare": num(g(r, "compare")),
                                  "qty": int(qty) if qty is not None else None, "grams": num(g(r, "grams")), "image": g(r, "vimage")})
    out = []
    for h in order:
        p = prods[h]
        if p["variants"]:
            v0 = p["variants"][0]
            p["price"], p["compare"], p["sku"], p["qty"] = v0["price"], v0["compare"], v0["sku"], v0["qty"]
            if not p["options"]:
                p["variants"] = []
        out.append(p)
    return out


def read(paths):
    prods, problems = [], []
    for path in paths:
        header, rows = read_csv(path)
        kind = detect(header)
        if kind == "etsy":
            prods += etsy(header, rows)
        elif kind == "shopify":
            prods += shopify(header, rows)
        else:
            problems.append(f"{path}: not an Etsy listings or Shopify products CSV (columns: {', '.join(header[:8])})")
    return prods, problems
