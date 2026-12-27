#!/usr/bin/env python3
"""Words: tokens, everyday-to-tariff synonyms, a BM25 index, and the facts that decide most classifications
(materials and their shares, knitted or woven, gender, sets, parts, vague descriptions). Standard library only."""
import math, re
from collections import defaultdict

from product_words import HINTS, SYNONYMS

STOP = set("""a an and are as at be been by for from has have in into is it its of on or that the their this
those to was were which with will not no other than such per each any all also may can used use using
thereof whether n nesoi o i e s including include includes excluding except described provided similar
like type kind""".split())

IRREG = {"knitted": "knit", "knitting": "knit", "crocheted": "crochet", "women": "women", "children": "child",
         "boxes": "box", "glasses": "glass", "dresses": "dress", "trousers": "trouser", "shoes": "shoe",
         "leaves": "leaf", "knives": "knife", "shelves": "shelf", "wolves": "wolf", "cases": "case",
         "watches": "watch", "brushes": "brush", "batteries": "battery", "accessories": "accessory"}


def stem(w):
    if w in IRREG:
        return IRREG[w]
    for suf, rep in (("ies", "y"), ("ses", "s"), ("ches", "ch"), ("shes", "sh"), ("xes", "x"), ("s", "")):
        if len(w) > len(suf) + 2 and w.endswith(suf) and not w.endswith("ss") and not w.endswith("us"):
            return w[: -len(suf)] + rep
    return w


def tokens(text):
    t = str(text or "").lower().replace("t-shirt", "tshirt").replace("t shirt", "tshirt")
    t = re.sub(r"\(\d{3}\)", " ", t)          # textile category numbers in statistical lines
    t = re.sub(r"(\w)'s\b", r"\1", t)          # men's -> men
    out = []
    for w in re.findall(r"[a-z][a-z0-9]*", t):
        if len(w) > 1 and w not in STOP:
            out.append(stem(w))
    return out


def expand(query):
    toks = tokens(query)
    extra = []
    for w in re.findall(r"[a-z][a-z0-9\-]*", str(query).lower()):
        s = SYNONYMS.get(w) or SYNONYMS.get(stem(w))
        if s:
            extra += tokens(s)
    return toks, extra


class BM25:
    def __init__(self, docs, k1=1.2, b=0.6):
        self.k1, self.b = k1, b
        self.post = defaultdict(list)
        self.lens = []
        for i, toks in enumerate(docs):
            self.lens.append(len(toks))
            tf = defaultdict(int)
            for t in toks:
                tf[t] += 1
            for t, n in tf.items():
                self.post[t].append((i, n))
        n = len(docs)
        self.avg = sum(self.lens) / max(1, n)
        self.idf = {t: math.log(1 + (n - len(p) + 0.5) / (len(p) + 0.5)) for t, p in self.post.items()}

    def scores(self, qtoks, weights=None):
        sc = defaultdict(float)
        for t in set(qtoks):
            idf = self.idf.get(t)
            if not idf:
                continue
            w = (weights or {}).get(t, 1.0)
            for i, n in self.post[t]:
                denom = n + self.k1 * (1 - self.b + self.b * self.lens[i] / self.avg)
                sc[i] += w * idf * n * (self.k1 + 1) / denom
        return sc


# ---------- facts in a product description ----------
MATERIALS = [  # (group, label, pattern)
    ("cotton", "cotton", r"\bcotton\b"),
    ("wool", "wool or fine animal hair", r"\b(wool|woolen|woollen|merino|cashmere|alpaca|mohair|angora|camel hair)\b"),
    ("silk", "silk", r"\bsilk\b"),
    ("flax", "flax or linen", r"\b(linen|flax)\b"),
    ("mmf", "man-made fibers", r"\b(polyester|nylon|polyamide|acrylic|spandex|elastane|lycra|rayon|viscose|modal|lyocell|"
                               r"tencel|polypropylene fib\w*|microfib\w*|man-made fib\w*|synthetic fib\w*|artificial fib\w*)\b"),
    ("leather", "leather", r"\b(leather|cowhide|suede|nubuck)\b(?! ?(-|look|like|effect))"),
    ("composition_leather", "composition leather", r"\b(composition leather|bonded leather)\b"),
    ("rubber_plastics", "rubber or plastics", r"\b(plastics?|polyethylene|polypropylene(?! fib)|pvc|vinyl|polyurethane|pu leather|"
                                               r"faux leather|vegan leather|silicone|abs|acrylic sheet|polycarbonate|eva|"
                                               r"rubber|tpu|tpr|nylon resin|resin)\b"),
    ("paper", "paper or paperboard", r"\b(paper|paperboard|cardboard|carton board|greyboard|grayboard|chipboard|kraft board)\b"),
    ("wood", "wood or bamboo", r"\b(wood|wooden|bamboo|plywood|mdf|oak|pine|walnut|beech)\b"),
    ("glass", "glass", r"\bglass\b(?!es)"),
    ("ceramic", "ceramic", r"\b(ceramic|porcelain|bone china|fine china|stoneware|earthenware|terracotta)\b"),
    ("iron_steel", "iron or steel", r"\b(steel|stainless|iron|cast iron)\b"),
    ("aluminum", "aluminum", r"\b(aluminum|aluminium)\b"),
    ("copper", "copper or brass", r"\b(copper|brass|bronze)\b"),
    ("precious", "precious metal", r"\b(gold|silver|platinum|sterling)\b(?! ?(-|tone|colou?r|plated|finish))"),
    ("stone", "stone", r"\b(marble|granite|stone|quartz)\b"),
]
TEXTILE = {"cotton", "wool", "silk", "flax", "mmf"}

# the schedule's own wording for a material, in a code's path
PATH_MATERIAL = [
    ("cotton", r"\bof cotton\b|\bcotton\b"),
    ("wool", r"\bof wool\b|\bfine animal hair\b"),
    ("silk", r"\bof silk\b"),
    ("flax", r"\bof flax\b|\blinen\b"),
    ("mmf", r"\bman-made fib|\bsynthetic fib|\bartificial fib"),
    ("leather", r"\bof leather\b|\bcomposition leather\b|\bpatent leather\b|outer surface of leather|uppers of leather"),
    ("rubber_plastics", r"\bof plastics?\b|\bof rubber\b|rubber or plastics|outer surface of (?:sheeting of )?plastic|"
                        r"\bvulcanized rubber\b|\bplastics\b"),
    ("paper", r"\bof paper\b|\bpaperboard\b"),
    ("wood", r"\bof wood\b|\bof bamboo\b"),
    ("glass", r"\bof glass\b|\bglassware\b"),
    ("ceramic", r"\bporcelain\b|\bceramic\b|\bstoneware\b|\bearthenware\b"),
    ("iron_steel", r"\bof iron or steel\b|\bof steel\b|\bstainless steel\b|\bof iron\b"),
    ("aluminum", r"\bof aluminum\b"),
    ("copper", r"\bof copper\b|\bbrass\b"),
    ("precious", r"\bof precious metal\b|\bof gold\b|\bof silver\b|\bof platinum\b"),
    ("base_metal", r"\bof base metal\b"),
]

# a product material that a broader word in the schedule covers
COVERS = {"base_metal": {"iron_steel", "aluminum", "copper"}, "leather": {"composition_leather"},
          "rubber_plastics": set(), "mmf": set()}


def compatible(group, path_groups):
    return group in path_groups or any(group in COVERS.get(g, ()) for g in path_groups)


def materials(text):
    """[(group, label, share or None)] in order of share (stated %), then of mention."""
    t = str(text or "").lower()
    found = {}
    for grp, label, rx in MATERIALS:
        for m in re.finditer(rx, t):
            pct = None
            before = t[max(0, m.start() - 12):m.start()]
            after = t[m.end():m.end() + 8]
            mm = re.search(r"(\d{1,3}(?:\.\d+)?)\s*%\s*$", before) or re.match(r"\s*(\d{1,3}(?:\.\d+)?)\s*%", after)
            if mm:
                pct = float(mm.group(1))
            if grp not in found or (pct and (found[grp][1] or 0) < pct):
                found[grp] = (m.start() if grp not in found else found[grp][0], pct, label)
    out = [(g, v[2], v[1]) for g, v in found.items()]
    out.sort(key=lambda x: (-(x[2] or 0), found[x[0]][0]))
    return out


def chief_material(text):
    """The material that decides (stated majority share, or the only one named), or None if not clear."""
    mats = materials(text)
    if not mats:
        return None
    shares = [m for m in mats if m[2] is not None]
    if shares:
        return shares[0]
    groups = {m[0] for m in mats}
    if len(groups) == 1:
        return mats[0]
    tex = [m for m in mats if m[0] in TEXTILE]
    if len(tex) == 1 and len(groups) == 1:
        return tex[0]
    return None


def path_materials(path_text):
    t = path_text.lower()
    out = []
    for grp, rx in PATH_MATERIAL:
        if re.search(rx, t):
            out.append(grp)
    return out


def construction(text):
    t = str(text or "").lower()
    knit = re.search(r"\b(knit|knitted|crochet\w*|jersey|interlock|rib knit|french terry|fleece|pique knit)\b", t)
    woven = re.search(r"\b(woven|denim|poplin|twill|oxford cloth|chambray|canvas|flannel|satin weave|plain weave)\b", t)
    return "knit" if knit and not woven else "woven" if woven and not knit else ("both" if knit else None)


def gender(text):
    t = str(text or "").lower()
    if re.search(r"\b(unisex|gender[- ]neutral)\b", t):
        return "unisex"
    w = re.search(r"\b(women|womens|woman|ladies|lady|girls?|female)\b|\bwomen's\b|\bgirls'\b", t)
    m = re.search(r"\b(men|mens|man|boys?|male)\b(?!-made)|\bmen's\b|\bboys'\b", t)
    if w and not m:
        return "women"
    if m and not w:
        return "men"
    return None


SET_RX = r"\b(gift set|set of|kit|bundle|combo|assortment|assorted|includes?|consisting of|comes with|packaged together|starter pack)\b"
PARTS_RX = r"\b(part|parts|spare|replacement|component|accessory for|attachment|fits model|compatible with)\b"
VAGUE = r"^\s*(machine parts?|parts?|accessor(y|ies)|goods|merchandise|sample|samples|misc\w*|general cargo|various|items?|product|spare parts?|stuff|gift|gifts|tools?|equipment|hardware|electronics?|clothing|apparel|textiles?)\s*\.?\s*$"


def flags_for(title, desc):
    """Facts that change how a product must be classified, and the question to ask for each gap."""
    text = f"{title} {desc}".strip()
    low = text.lower()
    out, questions = [], []
    words = len(re.findall(r"[a-z]{3,}", low))
    if re.match(VAGUE, title.strip().lower()) and words < 8:
        out.append("vague")
        questions.append("What is it exactly: what does it do, what is it made of, and what machine or product is it for?")
    elif words < 4:
        out.append("thin")
        questions.append("Add what it is made of and what it is used for.")
    mats = materials(low)
    apparelish = re.search(r"\b(top|tops|blouse|shorts|leggings|jumpsuit|romper|cardigan|shirt|t-?shirt|tee|dress|skirt|trouser|pants|jeans|jacket|coat|sweater|hoodie|sock|"
                           r"underwear|bag|backpack|handbag|wallet|shoe|sneaker|boot|sandal|hat|cap|scarf|glove|towel|"
                           r"blanket|pillow|cushion|curtain|rug|apron|bedding|sheet|tote|pouch|case|mug|cup|bottle|"
                           r"box|container|tray|plate|bowl|vase|frame|chair|table|desk|shelf|stool|figurine|ornament)\b", low)
    electrical = re.search(r"\b(battery|batteries|lithium|rechargeable|bluetooth|wifi|wi-fi|wireless|usb|electric|electronic|"
                           r"led|plug|cordless|motor|sensor|smart|earbuds?|headphones?|speaker|charger)\b", low)
    if apparelish and not mats and not electrical:
        out.append("no-material")
        questions.append("What is it made of (and, for textiles, the fibre percentages and whether knitted or woven)?")
    if re.search(r"\b(see|in the) (photo|picture|image)\b|\bphoto only\b", low) and not mats:
        questions.append("The photo doesn't show the material: check the care label or the supplier's specification.")
    tex = [m for m in mats if m[0] in TEXTILE]
    if len(tex) > 1 and not any(m[2] for m in tex):
        out.append("blend-no-shares")
        questions.append("Fibre blend: what are the percentages by weight? The fibre that predominates by weight decides.")
    if re.search(r"\b(shirt|t-?shirt|tee|dress|skirt|blouse|trouser|pants|jeans|jacket|coat|sweater|sweatshirt|pullover|"
                 r"cardigan|hoodie|top|shorts|suit|vest|leggings|jumpsuit)\b", low):
        if construction(low) is None and not re.search(r"\bt-?shirt|\btee\b|hoodie|sweatshirt|sweater|jumper|cardigan", low):
            out.append("knit-or-woven?")
            questions.append("Is the fabric knitted (stretchy jersey or fleece) or woven (shirting, denim, twill)?")
        if gender(low) is None:
            out.append("gender?")
            questions.append("Is it cut for men/boys or women/girls? (Garments that can't be told apart go to women's.)")
    if re.search(SET_RX, low):
        out.append("set")
        questions.append("Is it put up for retail sale as a set? If so, which item gives it its essential character (GRI 3(b))?")
    if re.search(PARTS_RX, low):
        out.append("parts")
        questions.append("Which machine or product is it a part of, and is it suitable only or mainly for that machine?")
    if electrical:
        out.append("electrical")
    if re.search(r"\b(food|snack|edible|supplement|vitamin|cosmetic|skin ?care|medical|drug|pesticide|seed|plant|animal|"
                 r"fur|feather|ivory|wood\b|firearm|ammunition|knife|drone|lithium)\b", low):
        out.append("other-agency")
    return out, questions


def hint_headings(query):
    """[(heading, word)] from HINTS for the words in a query, in order of mention."""
    out, seen = [], set()
    low = str(query).lower().replace("t-shirt", "tshirt").replace("phone case", "phonecase").replace("power bank", "powerbank")
    low = low.replace("hair dryer", "hairdryer").replace("car seat", "carseat").replace("e-bike", "ebike")
    for w in re.findall(r"[a-z][a-z0-9]*", low):
        for key in (w, stem(w)):
            if key in HINTS:
                for h in HINTS[key].split():
                    if h not in seen:
                        seen.add(h)
                        out.append((h, key))
                break
    return out
