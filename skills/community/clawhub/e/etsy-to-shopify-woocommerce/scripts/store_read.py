"""Read product CSVs from Etsy (EtsyListingsDownload.csv) and Shopify (product export, current or older headers)
into one product model. Standard library only.

Product: {"title", "handle", "html", "text", "vendor", "type", "tags", "price", "compare", "currency", "qty", "sku",
          "images", "options": [(name, [values])], "variants": [{"values", "sku", "price", "compare", "qty", "grams",
          "image", "made", "ship"}], "status", "source", "row", "digital"}
"made" marks a variant SKU built here from the listing SKU and option values (Etsy gives none per variant).
"""
import csv
import html
import io
import re
import unicodedata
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


FOLD = str.maketrans({"ß": "ss", "æ": "ae", "Æ": "ae", "œ": "oe", "Œ": "oe", "ø": "o", "Ø": "o", "ł": "l", "Ł": "l",
                      "đ": "d", "Đ": "d", "ð": "d", "þ": "th", "Þ": "th", "ı": "i"})


def ascii_fold(s):
    """crème brûlée -> creme brulee: accents dropped, a few letters spelt out; other non-ASCII letters are lost."""
    s = unicodedata.normalize("NFKD", (s or "").translate(FOLD))
    return "".join(c if ord(c) < 128 else " " for c in s if not unicodedata.combining(c))


def slug(s, default="product", size=80):
    """Shopify-style handle: plain ASCII a-z, 0-9 and hyphens."""
    s = re.sub(r"['\u2019`]", "", ascii_fold(s).lower())
    return re.sub(r"[^a-z0-9]+", "-", s)[:size].strip("-") or default


def unent(s):
    """Etsy's download can hold HTML-encoded text (Mother&#39;s Day, &quot;); decode it, twice if double-encoded."""
    s = html.unescape(s or "")
    return html.unescape(s) if re.search(r"&(#\d+|#x[0-9a-fA-F]+|[a-zA-Z]+);", s) else s


DIGITAL = re.compile(r"\b(digital downloads?|instant downloads?|printables?|pdfs?|svgs?)\b", re.I)


def digital_hint(p):
    """The first digital-product word in a listing's title, tags or description, or ''."""
    m = DIGITAL.search(" ".join([p["title"], " ".join(p["tags"]), p["text"]]))
    return m.group(1).lower() if m else ""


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
        return unent(r[i]).strip() if i is not None and i < len(r) else ""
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
             "status": "", "source": "etsy", "row": n, "variant_guess": bool(opts), "digital": ""}
        w = digital_hint(p)
        p["digital"] = f'mentions "{w}"' if w else ""
        for combo in cartesian(*[vals for _, vals in opts]) if opts else []:
            suffix = "-".join(slug(v, str(vals.index(v) + 1), 24) for v, (_, vals) in zip(combo, opts))
            p["variants"].append({"values": list(combo), "sku": f"{sku}-{suffix}" if sku else "", "price": price,
                                  "compare": None, "qty": p["qty"], "grams": None, "image": "", "made": bool(sku), "ship": None})
        out.append(p)
    return out


SHOP = {  # canonical -> current and older Shopify header names
    "handle": ["url handle", "handle"], "title": ["title"], "html": ["description", "body (html)"],
    "vendor": ["vendor"], "type": ["type"], "tags": ["tags"], "status": ["status"],
    "sku": ["sku", "variant sku"], "price": ["price", "variant price"], "compare": ["compare-at price", "variant compare at price"],
    "qty": ["inventory quantity", "variant inventory qty"], "grams": ["weight value (grams)", "variant grams"],
    "image": ["product image url", "image src"], "image_pos": ["image position"], "vimage": ["variant image url", "variant image"],
    "o1n": ["option1 name"], "o1v": ["option1 value"], "o2n": ["option2 name"], "o2v": ["option2 value"],
    "o3n": ["option3 name"], "o3v": ["option3 value"], "ship": ["requires shipping", "variant requires shipping"],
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
                 "variants": [], "status": g(r, "status"), "source": "shopify", "row": n, "variant_guess": False, "digital": ""}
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
                                  "qty": int(qty) if qty is not None else None, "grams": num(g(r, "grams")), "image": g(r, "vimage"),
                                  "made": False, "ship": g(r, "ship").lower() or None})
    out = []
    for h in order:
        p = prods[h]
        if p["variants"]:
            v0 = p["variants"][0]
            p["price"], p["compare"], p["qty"] = v0["price"], v0["compare"], v0["qty"]
            if all(v["ship"] in ("false", "no", "0") for v in p["variants"]):
                p["digital"] = "Requires shipping is FALSE in the export"
            if not p["options"]:  # a Shopify product has no SKU of its own, only its variants do
                p["sku"], p["variants"] = v0["sku"], []
        out.append(p)
    return out


def unique_made_skus(prods):
    """SKUs built from option values must not repeat each other or any SKU already in the files: add -2, -3..."""
    taken = {s for p in prods for s in [p["sku"]] + [v["sku"] for v in p["variants"] if not v.get("made")] if s}
    for p in prods:
        for v in p["variants"]:
            if v.get("made"):
                s, n = v["sku"], 1
                while s in taken:
                    n += 1
                    s = f"{v['sku']}-{n}"
                v["sku"] = s
                taken.add(s)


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
    unique_made_skus(prods)
    return prods, problems
