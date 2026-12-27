#!/usr/bin/env python3
"""Find and merge duplicate contacts across vCard (.vcf) and CSV exports, without losing any detail.

    python dedupe_contacts.py google.csv iphone.vcf outlook.csv --country GB --out merged.vcf
                              [--csv google] [--csv outlook] [--decisions decisions.json] [--review review.md]

Reads vCard 2.1/3.0/4.0 (iPhone, iCloud, Android, Google, Outlook, Samsung) and CSV (Google Contacts, Outlook,
or any spreadsheet with name/email/phone columns). --country is where numbers without a +code are from.
Merges automatically only when it is safe: the same email or phone number AND names that fit (same name,
nickname, initial, or a near-identical spelling). Everything else that might be a duplicate goes to the review
list: a shared phone with a different name (a family landline), a shared office mailbox (info@), the same name
with nothing else in common. The person decides those in decisions.json and the script is run again with
--decisions. Every email, phone, address, website and note from the inputs is checked to be in the output.
Standard library only.
"""
import argparse, json, os, re, sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from contacts_core import (ADR_KEYS, decode_bytes, display_name, email_key, fold_text, is_generic_email, name_tokens,
                           names_compatible, phone_key, read_vcf, same_full_name, write_vcard)
from contacts_csv import read_csv, write_google, write_outlook


def load(paths):
    contacts, files = [], []
    for p in paths:
        raw = open(p, "rb").read()
        src = os.path.basename(p)
        if p.lower().endswith((".vcf", ".vcard")) or raw.lstrip()[:11].upper().startswith(b"BEGIN:VCARD"):
            cs, kind = read_vcf(decode_bytes(raw), src), "vCard"
        else:
            kind, cs = read_csv(raw, src)
            kind = {"google": "Google CSV", "outlook": "Outlook CSV", "generic": "CSV"}[kind]
        files.append((src, kind, len(cs)))
        contacts += cs
    return contacts, files


def where(cid):
    src, n = cid.rsplit("#", 1)
    return f"{src} {'row' if src.lower().endswith(('.csv', '.tsv', '.txt')) else 'card'} {n}"


from contacts_merge import url_key, adr_key, merge  # noqa: E402,F401




class Keys:
    def __init__(self, c, country):
        self.emails = {k for k in (email_key(v) for _, v in c["emails"]) if k}
        self.phones = {k for k in (phone_key(v, country) for _, v in c["phones"]) if k}


def find_pairs(contacts, keys):
    """-> {(i, j): (decision, reason)} with decision 'merge' or 'review'."""
    idx = defaultdict(set)
    for i, c in enumerate(contacts):
        for e in keys[i].emails:
            idx["e:" + e].add(i)
        for p in keys[i].phones:
            idx["p:" + p].add(i)
        t = name_tokens(c)
        if len(t) >= 2:
            idx["n:" + " ".join(sorted(t))].add(i)
            idx["s:" + t[-1]].add(i)  # surname block, for near-identical spellings
    cand = set()
    for k, ids in idx.items():
        ids = sorted(ids)
        if k.startswith("s:") and len(ids) > 60:
            continue
        cand |= {(a, b) for x, a in enumerate(ids) for b in ids[x + 1:]}
    out = {}
    for i, j in sorted(cand):
        a, b, ka, kb = contacts[i], contacts[j], keys[i], keys[j]
        se, sp = ka.emails & kb.emails, ka.phones & kb.phones
        personal = {e for e in se if not is_generic_email(e)}
        fits = names_compatible(a, b)
        na, nb = display_name(a) or a["org"], display_name(b) or b["org"]
        company_and_person = bool(name_tokens(a)) != bool(name_tokens(b)) and bool(a["org"] or b["org"])
        if (personal or sp) and company_and_person:
            what = f"email {sorted(personal)[0]}" if personal else f"phone {sorted(sp)[0]}"
            out[(i, j)] = ("review", f"a company card and a person share {what} ({na} / {nb})")
        elif (personal or sp) and fits:
            out[(i, j)] = ("merge", f"same email {sorted(personal)[0]}" if personal else f"same phone {sorted(sp)[0]}")
        elif personal or sp:
            what = f"email {sorted(personal)[0]}: a shared account?" if personal else f"phone {sorted(sp)[0]}: a shared home or work line?"
            out[(i, j)] = ("review", f"different names ({na} / {nb}) share {what}")
        elif se:
            out[(i, j)] = ("review", f"share only the general mailbox {sorted(se)[0]}")
        elif same_full_name(a, b):
            same_org = a["org"] and fold_text(a["org"]) == fold_text(b["org"])
            bare = not (ka.emails or ka.phones) or not (kb.emails or kb.phones)
            if same_org or bare:
                out[(i, j)] = ("merge", "same name" + (f" and company ({a['org']})" if same_org else ", one has no other details"))
            else:
                out[(i, j)] = ("review", "same name but no email, phone or company in common: maybe two people")
        elif fits and len(name_tokens(a)) >= 2 and len(name_tokens(b)) >= 2:
            out[(i, j)] = ("review", f"similar names ({na} / {nb}) with nothing else in common")
    return out


class UF:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        self.p[self.find(a)] = self.find(b)






def plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def summary_of(group, m):
    parts = [f"{len(m[k])} {n}{'s' if len(m[k]) != 1 else ''}" for k, n in (("emails", "email"), ("phones", "phone"), ("adrs", "address"))
             if m[k]]
    return ", ".join(p.replace("addresss", "addresses") for p in parts) or "name only"


def lost_check(contacts, merged, country):
    """Every email, phone, website, address and note from the inputs must be in the output."""
    def bag(cs):
        b = defaultdict(set)
        for c in cs:
            b["emails"] |= {email_key(v) or v for _, v in c["emails"]}
            b["phones"] |= {phone_key(v, country) or re.sub(r"\D", "", v) for _, v in c["phones"]}
            b["websites"] |= {url_key(v) for _, v in c["urls"]}
            b["categories"] |= set(c["cats"])
        return b
    i, o = bag(contacts), bag(merged)
    missing = {k: sorted(i[k] - o[k]) for k in i if i[k] - o[k]}
    out_adrs = [adr_key(a) for c in merged for a in c["adrs"]]
    for c in contacts:
        for a in c["adrs"]:
            ka = adr_key(a)
            if not any(all(x == "" or x == y for x, y in zip(ka, kb)) for kb in out_adrs):
                missing.setdefault("addresses", []).append(", ".join(x for x in ka if x))
    notes = " ".join(fold_text(c["note"]) for c in merged)
    for c in contacts:
        if c["note"] and fold_text(c["note"]).strip() not in notes:
            missing.setdefault("notes", []).append(c["note"][:40])
    counts = {k: len(v) for k, v in i.items()}
    counts["addresses"] = len({adr_key(a) for c in contacts for a in c["adrs"]})
    counts["notes"] = sum(1 for c in contacts if c["note"])
    return missing, counts


def plan(contacts, country, decisions=None):
    """Group the contacts. Returns (groups, rows for the report, review pairs, merged contacts)."""
    keys = [Keys(c, country) for c in contacts]
    pairs = find_pairs(contacts, keys)
    ids = {c["id"]: i for i, c in enumerate(contacts)}
    forced, apart = [], set()
    d = decisions or {}
    for p in d.get("pairs", []):
        dec = str(p.get("decision", "")).lower().replace(" ", "_")
        if p.get("a") in ids and p.get("b") in ids:
            pr = tuple(sorted((ids[p["a"]], ids[p["b"]])))
            if dec == "merge":
                forced.append(pr)
            elif dec in ("keep_apart", "keep", "apart", "no"):
                apart.add(pr)
    for grp in d.get("merge", []):
        forced += [tuple(sorted((ids[grp[0]], ids[x]))) for x in grp[1:] if x in ids and grp[0] in ids]
    for pr in d.get("keep_apart", []):
        if len(pr) == 2 and all(x in ids for x in pr):
            apart.add(tuple(sorted((ids[pr[0]], ids[pr[1]]))))
    uf = UF(len(contacts))
    why = defaultdict(list)
    for (i, j), (dec, reason) in pairs.items():
        if dec == "merge" and (i, j) not in apart:
            uf.union(i, j)
            why[(i, j)].append(reason)
    for i, j in forced:
        uf.union(i, j)
        why[(i, j)].append("you chose to merge")
    for i, j in apart:
        if uf.find(i) == uf.find(j):
            raise ValueError(f"{where(contacts[i]['id'])} and {where(contacts[j]['id'])} are marked keep apart but are linked "
                             "through another contact in the same group: mark that link keep_apart too (see the review table)")
    groups = defaultdict(list)
    for i in range(len(contacts)):
        groups[uf.find(i)].append(i)
    merged, rows, out_groups = [], [], []
    for root in sorted(groups, key=lambda r: min(groups[r])):
        g = groups[root]
        out_groups.append(g)
        m, flags = merge([contacts[i] for i in g], country)
        merged.append(m)
        if len(g) > 1:
            reasons = sorted({r for (i, j), rs in why.items() if i in g for r in rs})
            rows.append((display_name(m) or m["org"], [contacts[i]["id"] for i in g], summary_of(g, m), reasons, flags))
    review = [(i, j, r) for (i, j), (dec, r) in pairs.items() if dec == "review" and (i, j) not in apart
              and (i, j) not in forced and uf.find(i) != uf.find(j)]
    return out_groups, rows, review, merged


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--country", default="US", help="two-letter country for numbers written without +code (GB, US, AU...)")
    ap.add_argument("--out", default="merged-contacts.vcf")
    ap.add_argument("--csv", choices=["google", "outlook"], action="append", default=[])
    ap.add_argument("--decisions", help="decisions.json from an earlier run, with each pair marked merge or keep_apart")
    ap.add_argument("--review", help="review report (default: next to --out)")
    a = ap.parse_args()
    contacts, files = load(a.files)
    if not contacts:
        sys.exit("ERROR   no contacts found in the input files")
    for src, kind, n in files:
        print(f"Read {src}: {kind}, {n} contact(s)")
    decisions = json.load(open(a.decisions, encoding="utf-8")) if a.decisions else None
    try:
        groups, rows, review, merged = plan(contacts, a.country, decisions)
    except ValueError as x:
        sys.exit(f"ERROR   {x}")
    notes = []
    missing, counts = lost_check(contacts, merged, a.country)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        f.write("".join(write_vcard(m) for m in merged))
    print(f"Written {a.out}: {len(merged)} contact(s) from {len(contacts)} ({plural(len(contacts) - len(merged), 'duplicate')} merged into {plural(len(rows), 'contact')})")
    base = os.path.splitext(a.out)[0]
    for fl in a.csv:
        text, overflow = (write_google if fl == "google" else write_outlook)(merged)
        p = f"{base}-{fl}.csv"
        open(p, "w", encoding="utf-8-sig" if fl == "outlook" else "utf-8", newline="").write(text)
        print(f"Written {p}" + (f": {len(overflow)} contact(s) had more details than Outlook's columns hold; the extras are in their Notes" if overflow else ""))
        notes += [f"Outlook CSV: extras for {n} put in Notes ({'; '.join(x)})" for n, x in overflow]
    dec_path = os.path.join(os.path.dirname(os.path.abspath(a.out)), "decisions.json")
    if review and not a.decisions:
        json.dump({"how_to": "Set each decision to merge or keep_apart, then run again with --decisions decisions.json",
                   "pairs": [{"a": contacts[i]["id"], "b": contacts[j]["id"],
                              "names": f"{display_name(contacts[i]) or contacts[i]['org']} / {display_name(contacts[j]) or contacts[j]['org']}",
                              "reason": r, "decision": "undecided"} for i, j, r in review]},
                  open(dec_path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(f"Written {dec_path}: {len(review)} pair(s) for the person to decide")
    rv = a.review or base + "-review.md"
    L = ["# Duplicate contacts: what changed", "", "Read: " + "; ".join(f"{s} ({k}, {n})" for s, k, n in files) + ".",
         f"{len(contacts)} contacts in, {len(merged)} out: {plural(len(contacts) - len(merged), 'duplicate')} merged into {plural(len(rows), 'contact')}. "
         f"Phone numbers without a country code were read as {a.country.upper()}.", ""]
    L += ["## Merged", "", "| # | Result | Merged from | Now has | Why | Check |", "|---|---|---|---|---|---|"]
    cell = lambda s: str(s).replace("|", "/").replace("\n", " ")
    for n, (name, srcs, has, reasons, flags) in enumerate(rows, 1):
        L.append(f"| {n} | {cell(name)} | {'; '.join(where(x) for x in srcs)} | {has} | {cell('; '.join(reasons))} | {cell(', '.join(flags))} |")
    if review:
        L += ["", f"## To decide ({len(review)})", "", "Not merged. Mark each one merge or keep_apart in decisions.json, then run again with --decisions.", "",
              "| # | Contact A | Contact B | Why it was flagged |", "|---|---|---|---|"]
        for n, (i, j, r) in enumerate(review, 1):
            A, B = contacts[i], contacts[j]
            L.append(f"| {n} | {cell(display_name(A) or A['org'])} ({where(A['id'])}) | {cell(display_name(B) or B['org'])} ({where(B['id'])}) | {cell(r)} |")
    L += ["", "## Nothing lost", ""]
    L.append("All " + ", ".join(f"{v} {k}" for k, v in counts.items() if v) + " from the inputs are in the output." if not missing
             else "**MISSING from the output:** " + "; ".join(f"{k}: {', '.join(v[:5])}" for k, v in missing.items()))
    L += [f"- {x}" for x in notes]
    open(rv, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(f"Written {rv}: show this to the person before they import")
    if missing:
        sys.exit("ERROR   some details from the inputs are not in the output: " + json.dumps(missing)[:400])
    print("Nothing lost: every email, phone, website, address and note from the inputs is in the output")


if __name__ == "__main__":
    main()
