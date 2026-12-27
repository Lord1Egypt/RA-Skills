#!/usr/bin/env python3
"""Read CBP rulings saved from CROSS (rulings.cbp.gov) and say what each one decided, so a ruling is only cited
for a code it actually supports.

    python rulings.py rulings/                         # every saved ruling: number, date, status, codes, goods
    python rulings.py rulings/ --code 6109.10.00.12    # how each one compares with a code (10/8/6/4 digits)
    python rulings.py rulings/ --vote                  # where the rulings in force agree: 4, 6, 8, 10 digits
    python rulings.py search "cotton knit cardigan" --source rulings.jsonl [--top 10] [--save rulings/item1]
                                                        # search a local file of rulings (one CROSS answer per line)

A ruling file is the per-ruling answer of CROSS saved as JSON (one file per ruling, any name), or the ruling's text
saved as .txt. CBP rulings are US government works. A ruling binds only for the goods it describes, and it can
be revoked or modified later: the status shown comes from the file, so fetch it fresh. Standard library only.
"""
import argparse, glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hts_data import digits, fmt

CODE = re.compile(r"\b\d{4}\.\d{2}(?:\.\d{2,4})?(?:\.\d{2})?\b")
NUM = re.compile(r"\b([NH]\d{6}|[A-Z]\d{5}|\d{6})\b")


def related(v):
    if not v or v in ("None", "[]", "null"):
        return []
    if isinstance(v, list):
        out = []
        for x in v:
            out.append(str(x.get("rulingNumber") or x.get("number") or "") if isinstance(x, dict) else str(x))
        return [x for x in out if x]
    return NUM.findall(str(v))


def codes_in(rec, text):
    found = []
    for key in ("tariffs", "tariffNumbers", "tariffNumber", "hts"):
        v = rec.get(key)
        if v:
            for x in (v if isinstance(v, list) else [v]):
                x = x.get("tariffNumber", "") if isinstance(x, dict) else str(x)
                d = digits(x)
                if len(d) >= 6 and d not in found:
                    found.append(d)
    if not found:
        head = re.search(r"TARIFF NO\.?:?\s*([^\r\n]+)", text, re.I)
        src = head.group(1) if head else ""
        if not src:
            m = re.search(r"applicable (?:sub)?heading[^.]{0,400}", text, re.I | re.S)
            src = m.group(0) if m else ""
        for c in CODE.findall(src):
            d = digits(c)
            if d[:2] != "99" and d not in found:
                found.append(d)
    return found


def goods(text):
    t = re.sub(r"\s+", " ", text)
    d = re.search(r"Dear [^:]{1,80}:", t)
    body = t[d.end():] if d else t
    stop = re.search(r"(The applicable (?:sub)?heading|The applicable classification|is classifiable|are classifiable|"
                     r"In your (?:letter|request) you (?:suggest|propose))", body, re.I)
    body = body[:stop.start()] if stop else body[:900]
    body = re.sub(r"This is in response to your (?:letter|electronic|e-?mail)[^.]*\.\s*", "", body, flags=re.I)
    return body.strip()[:600]


def answer(text):
    m = re.search(r"(The applicable (?:sub)?heading[^.]*(?:\.\d+)*[^.]*\.)", re.sub(r"\s+", " ", text), re.I)
    return m.group(1)[:400] if m else ""


def load_ruling(path):
    raw = open(path, "rb").read().decode("utf-8-sig", "replace")
    rec = {}
    if raw.lstrip()[:1] in "{[":
        try:
            rec = json.loads(raw)
            if isinstance(rec, list):
                rec = rec[0] if rec else {}
            if isinstance(rec.get("r"), dict):  # {"q": number, "r": answer}
                rec = rec["r"]
        except json.JSONDecodeError:
            rec = {}
    text = rec.get("text") or ("" if rec else raw)
    number = (rec.get("rulingNumber") or "").strip().upper()
    if not number:
        m = re.search(r"\b(?:NY|HQ)\s*([NH]?\d{5,6})\b", text) or NUM.search(os.path.basename(path).upper())
        number = m.group(1).upper() if m else os.path.splitext(os.path.basename(path))[0].upper()
    date = str(rec.get("rulingDate") or "")[:10]
    if not date:
        m = re.search(r"\b([A-Z][a-z]+ \d{1,2}, \d{4})\b", text)
        date = m.group(1) if m else ""
    status = []
    if related(rec.get("revokedBy")):
        status.append("REVOKED by " + ", ".join(related(rec.get("revokedBy"))))
    if str(rec.get("operationallyRevoked")).lower() == "true" or rec.get("isRevoked") is True:
        status.append("revoked")
    if related(rec.get("modifiedBy")):
        status.append("modified by " + ", ".join(related(rec.get("modifiedBy"))))
    subject = re.sub(r"\s+", " ", str(rec.get("subject") or "")).strip()
    if not subject:
        m = re.search(r"RE:\s*([^\n]+)", text)
        subject = m.group(1).strip() if m else ""
    return {"number": number, "date": date, "status": "; ".join(status) or "in force (as of this file)",
            "codes": codes_in(rec, text), "subject": subject[:200], "goods": goods(text), "answer": answer(text),
            "file": os.path.basename(path), "fetched_fields": bool(rec)}


def load_dir(path):
    files = sorted(glob.glob(os.path.join(path, "*"))) if os.path.isdir(path) else [path]
    out = {}
    for f in files:
        if os.path.isfile(f) and f.lower().endswith((".json", ".txt")):
            r = load_ruling(f)
            out[r["number"]] = r
    return out


def agree(code, ruling_codes):
    """Longest prefix (10, 8, 6, 4 or 0 digits) shared between a code and any code the ruling names."""
    c, best = digits(code), 0
    for rc in ruling_codes:
        for n in (10, 8, 6, 4):
            if len(c) >= n and len(rc) >= n and c[:n] == rc[:n]:
                best = max(best, n)
                break
    return best


def search(words, source, top=10, save=None, before=None):
    from textmatch import BM25, tokens
    recs = []
    for line in open(source, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        r = r.get("r") if isinstance(r.get("r"), dict) else r
        if before and str(r.get("rulingDate", ""))[:10] >= before:
            continue
        recs.append(r)
    bm = BM25([tokens(r.get("subject", "")) * 2 + tokens(goods(r.get("text", ""))) for r in recs])
    ranked = sorted(bm.scores(tokens(words)).items(), key=lambda kv: -kv[1])[:top]
    if save:
        os.makedirs(save, exist_ok=True)
    for i, sc in ranked:
        r = recs[i]
        num = (r.get("rulingNumber") or "").upper()
        codes = codes_in(r, r.get("text") or "")
        st = "revoked" if related(r.get("revokedBy")) else "modified" if related(r.get("modifiedBy")) else ""
        print(f"{num:<8} {str(r.get('rulingDate', ''))[:10]:<10} {', '.join(fmt(c) for c in codes) or '-':<16} "
              f"{(st + ' ') if st else ''}{re.sub(chr(10), ' ', str(r.get('subject', '')))[:80]}")
        if save:
            json.dump(r, open(os.path.join(save, num + ".json"), "w", encoding="utf-8"))
    if save:
        print(f"Saved {len(ranked)} to {save}: delete the ones whose goods don't match before --vote.")


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "search":
        sp = argparse.ArgumentParser(description="search a local file of CBP rulings")
        sp.add_argument("cmd")
        sp.add_argument("words", nargs="+")
        sp.add_argument("--source", required=True)
        sp.add_argument("--top", type=int, default=10)
        sp.add_argument("--save")
        sp.add_argument("--before", help="only rulings before this date (YYYY-MM-DD)")
        a = sp.parse_args()
        search(" ".join(a.words), a.source, a.top, a.save, a.before)
        return
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path")
    ap.add_argument("--code")
    ap.add_argument("--vote", action="store_true")
    a = ap.parse_args()
    rs = load_dir(a.path)
    if not rs:
        sys.exit(f"{a.path}: no ruling files (.json or .txt)")
    if a.vote:
        live = [r for r in rs.values() if r["status"].startswith("in force") and r["codes"]]
        print(f"{len(live)} ruling(s) in force with a code ({len(rs) - len(live)} left out: revoked, modified or no code)")
        for n in (4, 6, 8, 10):
            votes = {}
            for r in live:
                for c in {x[:n] for x in r["codes"] if len(x) >= n}:
                    votes.setdefault(c, []).append(r["number"])
            if votes:
                ranked = sorted(votes.items(), key=lambda kv: -len(kv[1]))
                top = ranked[0]
                share = len(top[1]) / max(1, len(live))
                print(f"  {n:>2} digits: {fmt(top[0]):<14} {len(top[1])} of {len(live)} ({share:.0%})"
                      + ("" if len(ranked) == 1 else "; also " + ", ".join(f"{fmt(c)} ({len(v)})" for c, v in ranked[1:4])))
        print("Follow the precedent only where the goods match on the facts that decide the heading. Keep one folder per "
              "product and only matching-goods rulings in it: an analogous ruling saved for context changes the vote.")
        return
    for r in sorted(rs.values(), key=lambda r: r["date"], reverse=True):
        line = f"{r['number']:<8} {r['date']:<10} {', '.join(fmt(c) for c in r['codes']) or 'no code found':<28} {r['subject'][:70]}"
        if a.code:
            n = agree(a.code, r["codes"])
            line += f"\n         vs {fmt(a.code)}: " + (f"same to {n} digits" if n else "different heading")
        print(line)
        if not r["status"].startswith("in force"):
            print(f"         STATUS: {r['status']}: don't rely on it; read the ruling that replaced it")
        if r["goods"]:
            print(f"         goods: {r['goods'][:300]}")


if __name__ == "__main__":
    main()
