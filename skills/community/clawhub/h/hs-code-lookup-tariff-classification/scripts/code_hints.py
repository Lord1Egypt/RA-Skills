"""Functions for check_codes.py (moved out to keep the script under the size limit; edit them here)."""
from textmatch import compatible, path_materials
import re

def sub_materials(path):
    """Materials the code's own subheadings name (a heading that lists many materials doesn't count)."""
    head = path_materials(path[0]) if path else []
    sub = path_materials(" ".join(path[1:]))
    return set(sub) | (set(head) if len(head) <= 2 else set())

GENDER_WORDS = r"\b(men's or boys'|women's or girls'|men's|women's|boys'|girls'|for men|for women)"

def _norm(p, swap_gender=False):
    out = []
    for x in p:
        x = re.sub(r"\(\d{3}\)", "", x.lower()).strip(" :")
        if swap_gender:
            x = re.sub(GENDER_WORDS, "G", x)
        out.append(x)
    return out

def suggest_material(s, ln, c, group):
    best, best_score = None, -1
    orig = _norm(ln.path)
    for k in s.reportable_under(c[:4]):
        cand = s.reportable[k]
        if not compatible(group, sub_materials(cand.path)):
            continue
        cp = _norm(cand.path)
        score = sum(1 for a, b in zip(reversed(orig), reversed(cp)) if a == b)
        if score > best_score:
            best, best_score = k, score
    return best

def suggest_gender(s, ln, c, want):
    orig = _norm(ln.path, True)
    for pre in (c[:8], c[:6], c[:4]):
        for k in s.reportable_under(pre):
            cand = s.reportable[k]
            if k == c or _norm(cand.path, True) != orig:
                continue
            txt = " ".join(cand.path[1:]).lower()
            if (want == "women" and re.search(r"women|girls", txt)) or (want == "men" and re.search(r"\bmen's|boys'", txt)
                                                                         and not re.search(r"women", txt)):
                return k
    return None

COUNTRY = {"china": ("CN", "CHINA", "PRC"), "russia": ("RU", "RUSSIA")}

def not_for(x, origin):
    """' [China only]' when a footnoted provision is limited to another country of origin than the row's."""
    o = (origin or "").strip().upper()
    if not o:
        return ""
    for name, codes in COUNTRY.items():
        if re.search(r"product of " + name, x["description"], re.I) and o not in codes:
            return f" [{name.title()} only; origin {o}]"
    return ""
