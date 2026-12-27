"""Functions for dedupe_contacts.py (moved out to keep the script under the size limit; edit them here)."""
from contacts_core import (ADR_KEYS, decode_bytes, display_name, email_key, fold_text, is_generic_email, name_tokens,
                           names_compatible, phone_key, read_vcf, same_full_name, write_vcard)
import re

def url_key(u):
    return re.sub(r"^https?://(www\.)?|/+$", "", u.strip().lower())

def adr_key(a):
    return tuple(re.sub(r"[^a-z0-9]", "", fold_text(a.get(k, ""))) for k in ADR_KEYS)

def _merge_types(a, b):
    return ",".join(dict.fromkeys([x for x in (a + "," + b).split(",") if x]))

def merge(group, country):
    """Combine contacts into one. Returns (contact, flags)."""
    # keep the fullest form of the name: most parts, then longest (Katherine over Kate), then accented (José over Jose)
    best = max(group, key=lambda c: (len(name_tokens(c, False)), bool(c["given"] and c["family"]), len(display_name(c)),
                                     sum(ord(ch) > 127 for ch in display_name(c)), len(c["emails"]) + len(c["phones"])))
    m = {k: (list(v) if isinstance(v, list) else v) for k, v in best.items()}
    for k in ("emails", "phones", "urls", "adrs", "cats", "extra"):
        m[k] = []
    m["note"], flags, also = "", [], []
    best_t, best_c = name_tokens(best, False), name_tokens(best)
    for c in group:
        t = name_tokens(c, False)
        if not t or t == best_t:
            continue
        ct = name_tokens(c)
        short = len(ct) == len(best_c) and ct[1:] == best_c[1:] and len(ct[0]) >= 3 and best_c[0].startswith(ct[0])
        if (ct == best_c or short) and c["given"]:  # Sam for Samuel, Kate for Katherine, Dani for Daniela: a nickname
            if fold_text(c["given"]) not in fold_text(m["nickname"]):
                m["nickname"] = ", ".join(x for x in (m["nickname"], c["given"]) if x)
        elif not all(x in best_t or (len(x) == 1 and any(b.startswith(x) for b in best_t)) for x in t):
            also.append(display_name(c))  # 'C Durand' adds nothing to 'Chloé Durand'; 'Jo Bloggs-Smith' would
    if any(not names_compatible(group[0], c) for c in group[1:]):
        flags.append("names differ")
    for c in group:
        for k in ("nickname", "prefix", "suffix", "middle"):
            m[k] = m[k] or c[k]
        if c["nickname"] and fold_text(c["nickname"]) not in fold_text(m["nickname"]):
            m["nickname"] += ", " + c["nickname"]
        if not m["org"] and c["org"]:
            m["org"], m["dept"], m["title"] = c["org"], c["dept"], c["title"]
        elif c["org"] and fold_text(c["org"]) != fold_text(m["org"]):
            also.append(" at ".join(x for x in (c["title"], c["org"]) if x))
            flags.append("different companies")
        elif c["title"] and not m["title"]:
            m["title"] = c["title"]
        for f in ("bday", "anniv"):
            if c[f] and not m[f]:
                m[f] = c[f]
            elif c[f] and re.sub(r"\D", "", c[f])[-4:] != re.sub(r"\D", "", m[f])[-4:]:
                also.append(f"{'birthday' if f == 'bday' else 'anniversary'} also given as {c[f]}")
                flags.append(f"{'birthday' if f == 'bday' else 'anniversary'} differs")
        seen = {email_key(v): i for i, (_, v) in enumerate(m["emails"])}
        for t, v in c["emails"]:
            k = email_key(v) or v
            if k in seen:
                m["emails"][seen[k]][0] = _merge_types(m["emails"][seen[k]][0], t)
            else:
                seen[k] = len(m["emails"])
                m["emails"].append([t, v])
        seen = {phone_key(v, country) or v: i for i, (_, v) in enumerate(m["phones"])}
        for t, v in c["phones"]:
            k = phone_key(v, country) or re.sub(r"\D", "", v)
            if k in seen:
                item = m["phones"][seen[k]]
                item[0] = _merge_types(item[0], t)
                if v.strip().startswith("+") and not item[1].strip().startswith("+"):
                    item[1] = v  # keep the international form
            else:
                seen[k] = len(m["phones"])
                m["phones"].append([t, v])
        for t, v in c["urls"]:
            if url_key(v) not in {url_key(x) for _, x in m["urls"]}:
                m["urls"].append([t, v])
        for a in c["adrs"]:
            ka = adr_key(a)
            dup = False
            for b in m["adrs"]:
                kb = adr_key(b)
                if all(x == "" or x == y for x, y in zip(ka, kb)):
                    dup = True  # same address, or less complete than one already kept
                    b["type"] = _merge_types(b.get("type", ""), a.get("type", ""))
                    break
                if all(y == "" or x == y for x, y in zip(ka, kb)):
                    b.update(a, type=_merge_types(b.get("type", ""), a.get("type", "")))  # the new one is more complete
                    dup = True
                    break
            if not dup:
                m["adrs"].append(dict(a))
        if c["note"] and fold_text(c["note"]).strip() not in fold_text(m["note"]):
            m["note"] = (m["note"] + "\n\n" + c["note"]).strip()
        m["cats"] += [x for x in c["cats"] if x not in m["cats"]]
        m["extra"] += [x for x in c["extra"] if x not in m["extra"]]
        if c["photo"] and (not m["photo"] or len(c["photo"][2]) > len(m["photo"][2])):
            m["photo"] = c["photo"]
    also = list(dict.fromkeys(also))
    if also:
        m["note"] = (m["note"] + "\n\nAlso listed as: " + "; ".join(also)).strip()
    return m, list(dict.fromkeys(flags))
