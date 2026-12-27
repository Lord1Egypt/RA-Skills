#!/usr/bin/env python3
"""Search and read the US Harmonized Tariff Schedule (from USITC's export; see hts_data.py).

    python hts_search.py "men's cotton knit t-shirt"          # likely headings and 10-digit codes, with duty rates
    python hts_search.py "insulated water bottle" --chapter 73,96 --top 15
    python hts_search.py show 6109 [--full]                     # the whole heading as the schedule lays it out
    python hts_search.py code 6109.10.00.12                     # one code: full path, rates, units, Chapter 99 notes
    options: --hts FILE (default hts.json or hts.csv in this folder), --json

Search finds candidates to read, not answers: classification follows the General Rules of Interpretation (GRI 1:
the terms of the headings and the Section and Chapter Notes first). Read the headings it lists with `show` before
choosing. Chapters 98 and 99 (special provisions, additional duties) are left out of search unless asked for.
Standard library only.
"""
import argparse, json, os, sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hts_data import digits, find_schedule, fmt
from textmatch import BM25, expand, hint_headings, tokens


def short_path(s, ln, head=70):
    p = [x.rstrip(":") for x in ln.path]
    if p and len(p[0]) > head:
        p[0] = p[0][:head].rsplit(" ", 1)[0] + "..."
    return " > ".join(p)


class Searcher:
    def __init__(self, sched, chapters=None, special=False):
        self.s = sched
        self.codes = [c for c, ln in sched.reportable.items()
                      if (special or c[:2] not in ("98", "99")) and (not chapters or c[:2] in chapters)]
        docs = []
        for c in self.codes:
            ln = sched.reportable[c]
            own = tokens(ln.desc)
            docs.append(tokens(" ".join(ln.path)) + own)  # the line's own words count twice
        self.bm = BM25(docs)

    def search(self, query, top=10):
        q, extra = expand(query)
        weights = {t: 1.0 for t in q}
        for t in extra:
            weights.setdefault(t, 0.6)
        sc = self.bm.scores(list(weights), weights)
        ranked = sorted(sc.items(), key=lambda kv: -kv[1])
        hints = hint_headings(query)
        hinted = {h for h, _ in hints}
        heads = defaultdict(float)
        for i, v in ranked[:300]:
            h = self.codes[i][:4]
            heads[h] = max(heads[h], v)
        order = [h for h, _ in hints if h in self.s.headings]
        order += [h for h, _ in sorted(heads.items(), key=lambda kv: -kv[1]) if h not in hinted]
        hl = [(h, heads.get(h, 0.0)) for h in order[:max(6, len(hints))]]
        # codes: best text matches inside the usual headings first, then the rest of the schedule
        inside = [(i, v) for i, v in ranked if self.codes[i][:4] in hinted][:top]
        rest = [(i, v) for i, v in ranked if self.codes[i][:4] not in hinted]
        pick = (inside[:max(top - max(1, top // 4), 1)] + rest)[:top] if inside else ranked[:top]
        codes = []
        for i, v in pick:
            c = self.codes[i]
            ln = self.s.reportable[c]
            rate, _ = self.s.rate(ln)
            codes.append({"code": fmt(c), "hs6": fmt(c[:6]), "score": round(v, 2), "general": rate,
                          "usual_heading": c[:4] in hinted,
                          "path": short_path(self.s, ln), "chapter99": [x["code"] for x in self.s.chapter99(ln)]})
        why = {h: w for h, w in hints}
        return {"query": query, "headings": [{"heading": h, "score": round(v, 2), "usual_for": why.get(h, ""),
                                              "description": (self.s.headings[h].desc if h in self.s.headings else "")}
                                             for h, v in hl], "codes": codes}


def show(s, code, depth=9, full=False):
    """Every row of the schedule under a code, including the uncoded sub-headings that carry the distinctions."""
    c = digits(code)
    start = next((i for i, r in enumerate(s.rows) if r[0] and r[0].startswith(c)), None)
    if start is None:
        return None
    base = s.rows[start][1]
    out = []
    for code_, ind, desc, gen in s.rows[start:]:
        if code_ and not code_.startswith(c):
            break
        if not code_ and ind <= base and out:
            break
        if ind - base > depth:
            continue
        rep = "*" if code_ and s.is_reportable(code_.ljust(10, "0")) and s.get(code_.ljust(10, "0")) is s.get(code_) else " "
        label = fmt(code_) if code_ else ""
        text = desc if full or len(desc) <= 110 else desc[:107] + "..."
        out.append(f"{rep} {label:<14} {'  ' * max(0, ind - base)}{text}" + (f"   [{gen}]" if gen else ""))
    return out


def detail(s, code):
    ln = s.get(code)
    if ln is None:
        c = digits(code)
        under = s.reportable_under(c)
        return {"code": fmt(c), "found": False, "reportable_under": [fmt(x) for x in under[:40]],
                "note": "not a line in this schedule" + (f"; {len(under)} reportable code(s) start with it" if under else "")}
    rate, from_code = s.rate(ln)
    c = digits(code)
    rep = s.is_reportable(c)
    return {"code": fmt(c), "found": True, "reportable": rep,
            "reportable_under": [] if rep else [fmt(x) for x in s.reportable_under(c)[:40]],
            "path": " > ".join(p.rstrip(":") for p in ln.path), "general": rate, "rate_from": fmt(from_code or ""),
            "special": s.special(ln), "column2": ln.other,
            "units": ln.units, "chapter99": s.chapter99(ln), "schedule": s.source}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("words", nargs="+")
    ap.add_argument("--hts")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--chapter", help="limit to chapters, e.g. 61,62")
    ap.add_argument("--special", action="store_true", help="include chapters 98 and 99")
    ap.add_argument("--depth", type=int, default=9)
    ap.add_argument("--full", action="store_true", help="show: print every description in full (heading terms decide GRI 1)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    s = find_schedule(a.hts)
    cmd = a.words[0].lower()
    if cmd == "show" and len(a.words) > 1:
        out = show(s, a.words[1], a.depth, a.full)
        if out is None:
            sys.exit(f"{a.words[1]}: not in this schedule")
        print(f"{s.source['file']} (saved {s.source['file_date']}); * = a code you can enter, [rate] = general duty\n")
        print("\n".join(out))
        return
    if cmd == "code" and len(a.words) > 1:
        d = detail(s, a.words[1])
        if a.json:
            print(json.dumps(d, indent=1))
            return
        if not d["found"]:
            print(f"{d['code']}: {d['note']}")
            for x in d["reportable_under"]:
                print("  ", x, s.describe(x)[-90:])
            return
        print(f"{d['code']}  {'(a reportable 10-digit code)' if d['reportable'] else '(not reportable on its own: choose a line under it)'}")
        print(f"  {d['path']}")
        print(f"  General duty: {d['general'] or '-'} (from {d['rate_from']}); special: {d['special'] or '-'}; units: {', '.join(d['units']) or '-'}")
        for x in d["reportable_under"]:
            print("   ->", x, s.describe(x).split(" > ")[-1][:80])
        for x in d["chapter99"]:
            print(f"  Footnote: see {x['code']}: {x['description'][:160]} [{x['rate'][:60]}]")
        print(f"  Schedule: {s.source['file']} (saved {s.source['file_date']})")
        return
    chapters = {c.strip().zfill(2) for c in a.chapter.split(",")} if a.chapter else None
    res = Searcher(s, chapters, a.special).search(" ".join(a.words), a.top)
    if a.json:
        print(json.dumps(res, indent=1))
        return
    print(f"Search: {res['query']}   ({s.source['file']}, saved {s.source['file_date']})\n\nHeadings to read (hts_search.py show NNNN):")
    for h in res["headings"]:
        tag = f"  (usual for '{h['usual_for']}')" if h["usual_for"] else ""
        print(f"  {h['heading']}  {h['description'][:100]}{tag}")
    print("\nClosest codes:")
    for c in res["codes"]:
        print(f"  {c['code']:<14} {c['general'] or '-':<10} {c['path'][-150:]}")
    print("\nCandidates only: settle the heading by GRI 1 (heading terms and Section/Chapter Notes) before the subheading.")


if __name__ == "__main__":
    main()
