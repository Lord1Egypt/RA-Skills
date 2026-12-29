#!/usr/bin/env python3
"""Export Kindle highlights and notes to Markdown (one file per book, Obsidian-ready), a Readwise/Notion CSV,
and JSON, with duplicates from edited highlights removed and notes attached to their highlight.

    python kindle_export.py "My Clippings.txt" --out highlights/
    python kindle_export.py clippings.txt notebook.html --out out/ --book "deep work" --since 2025-01-01
    python kindle_export.py "My Clippings.txt" --list            # books and counts only

Writes into --out: books/<Title - Author>.md, all-highlights.md, highlights.csv (Readwise columns, imports into
Notion as a database), highlights.json, export-report.md. Standard library only; nothing is uploaded.
"""
import argparse
import csv
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clippings import read_any  # noqa: E402

LIMIT_MSG = re.compile(r"clipping limit|limite de copie|Clip-Limit|límite de recortes|limite di ritaglio", re.I)


def norm(t):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", t)).strip().lower()


def bare(t):
    """Words only, for spotting an extended or trimmed highlight ('storm.' vs 'storm, and ...')."""
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", norm(t))).strip()


def first_page(e):
    return (e.get("page") or "").split("-")[0].strip().lower()


def overlaps(a, b):
    if a["loc_start"] is None or b["loc_start"] is None:  # PDFs and sideloaded documents: same page instead
        return a["loc_start"] is None and b["loc_start"] is None and first_page(a) != "" and first_page(a) == first_page(b)
    return a["loc_start"] <= b["loc_end"] and b["loc_start"] <= a["loc_end"]


def author_key(a):
    """Same author however it's written: 'Dupont, Amélie' and 'Amélie Dupont' give the same key."""
    return " ".join(sorted(bare(nice_author(a)).split()))


def newer(h, old):
    """True when h is the newer version: later date; undated or same date -> the one read later wins."""
    if h["added"] and old["added"] and h["added"] != old["added"]:
        return h["added"] > old["added"]
    return True


def merge_missing(keep, other):
    """Fill fields one copy lacks (date from clippings, colour from the app) from the other copy."""
    return dict(keep, **{k: other[k] for k in ("added", "added_raw", "color", "page") if not keep.get(k) and other.get(k)})


def note_target(n, kept):
    if n["loc_start"] is not None:
        hits = [k for k in kept if k["loc_start"] is not None and k["loc_start"] <= n["loc_start"] <= k["loc_end"] + 1]
    else:  # a note in a PDF or sideloaded document has only a page: the highlight on that page made last before it
        hits = [k for k in kept if k["loc_start"] is None and first_page(k) and first_page(k) == first_page(n)]
        before = [k for k in hits if k["added"] and n["added"] and k["added"] <= n["added"]]
        hits = sorted(before, key=lambda k: k["added"]) or hits
    return hits[-1] if hits else None


def clean(items):
    """Dedupe per book, keep the newest version of an edited highlight, attach notes. Returns (books, stats)."""
    stats = {"read": len(items), "exact_dupes": 0, "edited_dupes": 0, "bookmarks": 0, "notes_attached": 0,
             "notes_alone": 0, "limit_hits": []}
    books = {}
    for it in items:
        key = (norm(it["book"]), author_key(it["author"]))
        books.setdefault(key, {"book": it["book"], "author": it["author"], "items": []})["items"].append(it)
    out = []
    for b in books.values():
        hl, notes = [], []
        for it in b["items"]:
            if it["kind"] == "bookmark":
                stats["bookmarks"] += 1
                continue
            if it["kind"] == "highlight" and LIMIT_MSG.search(it["text"]) and len(it["text"]) < 160:
                stats["limit_hits"].append(b["book"])
                continue
            (notes if it["kind"] == "note" else hl).append(it)
        kept = []
        for h in hl:  # in file order = time order
            t = norm(h["text"])
            if not t:
                continue
            dup = None
            for i, k in enumerate(kept):
                kt = norm(k["text"])
                if kt == t:
                    dup = ("exact", i)
                    break
                bt, bk = bare(t), bare(kt)
                if overlaps(h, k) and bt and bk and (bk in bt or bt in bk):
                    dup = ("edited", i)
                    break
            if not dup:
                kept.append(dict(h, note=""))
            elif dup[0] == "exact":
                stats["exact_dupes"] += 1
                kept[dup[1]] = merge_missing(kept[dup[1]], h)
            else:
                stats["edited_dupes"] += 1
                old = kept[dup[1]]
                if newer(h, old):  # the newest version wins, whether it was extended or trimmed
                    kept[dup[1]] = dict(h, note=old.get("note", ""))
        alone, seen = [], set()
        for n in notes:
            target = note_target(n, kept)
            nk = (id(target), n["loc_start"] if target is None else 0, first_page(n) if target is None else "", norm(n["text"]))
            if nk in seen:  # the same note from clippings and from the app
                stats["exact_dupes"] += 1
                continue
            seen.add(nk)
            if target is not None:
                target["note"] = (target["note"] + "\n" if target["note"] else "") + n["text"].strip()
                stats["notes_attached"] += 1
            elif n["text"].strip():
                alone.append(dict(n, note=""))
                stats["notes_alone"] += 1
        entries = sorted(kept + alone, key=lambda e: (e["loc_start"] if e["loc_start"] is not None else 10 ** 9,
                                                      int(first_page(e)) if first_page(e).isdigit() else 10 ** 9, e["added"]))
        if entries:
            out.append({"book": b["book"], "author": b["author"], "entries": entries,
                        "last": max((e["added"] for e in entries), default="")})
    out.sort(key=lambda b: b["last"], reverse=True)
    return out, stats


def safe_name(s, n=80):
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", s).strip().rstrip(".")
    return (s[:n].rstrip() or "Untitled")


def nice_author(a):
    """'Doe, Jane' -> 'Jane Doe'; 'Doe, Jane;Roe, Sam' -> 'Jane Doe, Sam Roe'."""
    parts = [p.strip() for p in re.split(r";", a) if p.strip()]
    out = []
    for p in parts:
        m = re.fullmatch(r"([^,]+),\s*([^,]+)", p)
        out.append(f"{m.group(2)} {m.group(1)}" if m else p)
    return ", ".join(out)


def where(e):
    bits = []
    if e["page"]:
        bits.append(f"page {e['page']}")
    if e["loc_start"] is not None:
        bits.append(f"location {e['loc_start']}" + (f"-{e['loc_end']}" if e["loc_end"] and e["loc_end"] != e["loc_start"] else ""))
    return ", ".join(bits)


def book_md(b, frontmatter=True):
    author = nice_author(b["author"])
    hl = sum(1 for e in b["entries"] if e["kind"] == "highlight")
    lines = []
    if frontmatter:
        lines += ["---", f"title: {json.dumps(b['book'], ensure_ascii=False)}", f"author: {json.dumps(author, ensure_ascii=False)}",
                  "type: book-highlights", f"highlights: {hl}",
                  f"last_highlighted: {b['last'][:10] or 'unknown'}", "tags: [kindle, highlights]", "---", ""]
    lines += [f"# {b['book']}", ""]
    if author:
        lines += [f"*{author}*", ""]
    for e in b["entries"]:
        loc = where(e)
        if e["kind"] == "note":
            lines += [f"**Note** ({loc})" if loc else "**Note**", "", e["text"].strip(), ""]
            continue
        quote = "\n".join("> " + l if l.strip() else ">" for l in e["text"].strip().split("\n"))
        lines += [quote, ""]
        meta = ", ".join(x for x in (loc, e["added"][:10]) if x)
        if meta:
            lines += [f"— {meta}", ""]
        if e.get("note"):
            lines += ["**Note:** " + e["note"].replace("\n", " / "), ""]
    return "\n".join(lines).rstrip() + "\n"


def write_all(books, out, stats, problems, notices=()):
    os.makedirs(os.path.join(out, "books"), exist_ok=True)
    used = set()
    files = []
    for b in books:
        base = safe_name(b["book"] + (" - " + nice_author(b["author"]) if b["author"] else ""))
        name, k = base, 2
        while name.lower() in used:
            name, k = f"{base} ({k})", k + 1
        used.add(name.lower())
        p = os.path.join(out, "books", name + ".md")
        open(p, "w", encoding="utf-8", newline="\n").write(book_md(b))
        files.append(p)
    allmd = ["# Kindle highlights", ""]
    for b in books:
        allmd.append(book_md(b, frontmatter=False).replace("# ", "## ", 1))
    open(os.path.join(out, "all-highlights.md"), "w", encoding="utf-8", newline="\n").write("\n".join(allmd))
    with open(os.path.join(out, "highlights.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Highlight", "Title", "Author", "URL", "Note", "Location", "Date", "Page", "Type", "Color"])
        for b in books:
            for e in b["entries"]:
                w.writerow([e["text"].strip(), b["book"], nice_author(b["author"]), "", e.get("note", ""),
                            e["loc_start"] if e["loc_start"] is not None else "", e["added"].replace("T", " "),
                            e["page"], e["kind"], e.get("color", "")])
    json.dump([{"title": b["book"], "author": nice_author(b["author"]), "entries": [
        {k: e.get(k) for k in ("kind", "text", "note", "page", "loc_start", "loc_end", "added", "color")} for e in b["entries"]]}
        for b in books], open(os.path.join(out, "highlights.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    n = sum(len(b["entries"]) for b in books)
    rep = ["# Kindle export report", "",
           f"{n} highlights and notes from {len(books)} books, read from {stats['read']} entries.", "",
           "| Book | Author | Highlights | Notes | Last highlighted |", "|---|---|---|---|---|"]
    for b in books:
        hl = sum(1 for e in b["entries"] if e["kind"] == "highlight")
        nt = sum(1 for e in b["entries"] if e["kind"] == "note") + sum(1 for e in b["entries"] if e.get("note"))
        rep.append(f"| {b['book'].replace('|', '/')} | {nice_author(b['author'])} | {hl} | {nt} | {b['last'][:10] or '?'} |")
    rep += ["", "## What was cleaned", "",
            f"- Exact duplicates removed: {stats['exact_dupes']}",
            f"- Older versions of edited or extended highlights removed: {stats['edited_dupes']}",
            f"- Notes attached to their highlight: {stats['notes_attached']}; notes on their own: {stats['notes_alone']}",
            f"- Bookmarks left out: {stats['bookmarks']}"]
    if stats["limit_hits"]:
        rep += ["", "## Clipping limit reached", "",
                "The publisher limits how much can be clipped from these books; the Kindle saved a placeholder instead "
                "of the text. The highlights still show in the Kindle app's notebook, which can be exported as HTML:", ""]
        rep += [f"- {t}" for t in sorted(set(stats["limit_hits"]))]
    if notices:
        rep += ["", "## Dates", ""] + [f"- {p}" for p in notices]
    if problems:
        rep += ["", "## Problems reading the input", ""] + [f"- {p}" for p in problems[:50]]
    open(os.path.join(out, "export-report.md"), "w", encoding="utf-8", newline="\n").write("\n".join(rep) + "\n")
    return files


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="My Clippings.txt and/or Kindle notebook HTML exports")
    ap.add_argument("--out", default="kindle-highlights")
    ap.add_argument("--book", action="append", default=[], help="only books whose title or author contains this (repeatable)")
    ap.add_argument("--since", help="only highlights added on or after YYYY-MM-DD")
    ap.add_argument("--list", action="store_true", help="list books and counts, write nothing")
    a = ap.parse_args(argv)
    items, problems = [], []
    for p in a.inputs:
        if not os.path.exists(p):
            sys.exit(f"not found: {p}")
        i, pr = read_any(p)
        items += i
        problems += pr
    if a.book:
        keys = [k.lower() for k in a.book]
        items = [i for i in items if any(k in (i["book"] + " " + i["author"]).lower() for k in keys)]
    notices = []
    unread = sum(1 for i in items if i["added_raw"] and not i["added"])
    if unread:
        notices.append(f"dates this tool couldn't read: {unread} clipping(s), kept without a date")
    if a.since:
        app = sum(1 for i in items if not i["added"] and i["source"] == "Kindle notebook export")
        other = sum(1 for i in items if not i["added"]) - app
        why = [f"{app} from Kindle app notebook HTML, which has no dates" if app else "",
               f"{other} from clippings without a readable date" if other else ""]
        items = [i for i in items if i["added"] and i["added"][:10] >= a.since]
        if app or other:
            notices.append(f"{app + other} undated entries were left out by --since: " + "; ".join(w for w in why if w))
    books, stats = clean(items)
    if a.list:
        for b in books:
            print(f"{len(b['entries']):5}  {b['book']}  ({nice_author(b['author'])})  last {b['last'][:10] or '?'}")
        return 0
    if not books:
        print("No highlights found" + (" for that filter" if a.book or a.since else "") + ".")
        for p in problems[:10]:
            print(" -", p)
        return 1
    write_all(books, a.out, stats, problems, notices)
    n = sum(len(b["entries"]) for b in books)
    print(f"{n} highlights and notes from {len(books)} books -> {a.out}/ "
          f"(removed {stats['exact_dupes'] + stats['edited_dupes']} duplicates, {stats['bookmarks']} bookmark(s))")
    if stats["limit_hits"]:
        print(f"Clipping limit reached in {len(set(stats['limit_hits']))} book(s); see export-report.md")
    for p in notices:
        print(p[0].upper() + p[1:] + ".")
    if problems:
        skipped = sum(1 for p in problems if "skipped" in p)
        if skipped:
            print(f"{skipped} {'entry' if skipped == 1 else 'entries'} couldn't be read; see export-report.md")
        if len(problems) > skipped:
            print(f"{len(problems) - skipped} other problem(s) reading the input; see export-report.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
