#!/usr/bin/env python3
"""Move a reading library between Goodreads, StoryGraph and other trackers, keep it as a spreadsheet or Obsidian notes,
and get reading stats.

    python books_convert.py goodreads_library_export.csv --out books/            # Goodreads -> StoryGraph-ready file
    python books_convert.py storygraph_export.csv --out books/ --notes            # StoryGraph -> Goodreads format + notes
    python books_convert.py goodreads.csv storygraph.csv --out books/             # merge both, one record per book

Writes goodreads-import.csv (the Goodreads export layout, which Goodreads, StoryGraph and most trackers import),
library.csv, library.xlsx (Books, By year, Authors), report.md with reading stats, and with --notes one Markdown note
per book with YAML properties for Obsidian (re-running into the same --out replaces them). Options: --rating
round|floor|half (default round; Goodreads only takes whole stars, so use half only for a tracker that reads half
stars from a Goodreads-layout file), --status read,to-read,... (keep only these), --today YYYY-MM-DD (date added for books without one).
Standard library only; nothing is uploaded.
"""
import argparse
import csv
import math
import os
import re
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from books_read import merge, read_file  # noqa: E402
from xlsx_out import write_xlsx  # noqa: E402

GR_HEAD = ["Book Id", "Title", "Author", "Author l-f", "Additional Authors", "ISBN", "ISBN13", "My Rating", "Average Rating",
           "Publisher", "Binding", "Number of Pages", "Year Published", "Original Publication Year", "Date Read", "Date Added",
           "Bookshelves", "Bookshelves with positions", "Exclusive Shelf", "My Review", "Spoiler", "Private Notes",
           "Read Count", "Owned Copies"]


def lf(name):
    parts = name.split()
    return f"{parts[-1]}, {' '.join(parts[:-1])}" if len(parts) > 1 else name


def whole(r, how):
    if not r:
        return 0
    if how == "floor":
        return int(math.floor(r))
    if how == "half":
        return math.floor(r * 2 + 0.5) / 2
    return int(math.floor(r + 0.5))


def d(x):
    return x.strftime("%Y/%m/%d") if x else ""


def note_name(b):
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f#^\[\]]', "", b["title"]).strip()
    return (s[:90] or "book").rstrip(". ")


def yaml_str(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def write_note(folder, b, used):
    props = [f"title: {yaml_str(b['title'])}", "author:"] + [f"  - {yaml_str(a)}" for a in b["authors"]]
    for k, v in (("isbn13", b["isbn13"]), ("status", b["status"]), ("rating", tidy(b["rating"])), ("date_read", b["date_read"]),
                 ("date_added", b["date_added"]), ("pages", b["pages"]), ("year", b["year"] or b["orig_year"])):
        if v not in (None, ""):
            props.append(f"{k}: {v.isoformat() if isinstance(v, date) else (yaml_str(v) if isinstance(v, str) else v)}")
        if k == "date_read" and len(b["dates_read"]) > 1:
            props += ["dates_read:"] + [f"  - {x.isoformat()}" for x in b["dates_read"]]
    if b["shelves"]:
        tags = [re.sub(r"[^\w/-]+", "-", s).strip("-") for s in b["shelves"]]
        props += ["tags:"] + [f"  - {t}" for t in tags if t]
    body = [f"# {b['title']}", "", f"by {', '.join(b['authors'])}" if b["authors"] else ""]
    if b["review"]:
        body += ["", "## Review", "", re.sub(r"<br\s*/?>", "\n", b["review"])]
    if b["notes"]:
        body += ["", "## Notes", "", b["notes"]]
    name, n = note_name(b), 2  # two books with one title in this run get "(2)"; a note from an earlier run is replaced
    while name.lower() in used:
        name, n = f"{note_name(b)} ({n})", n + 1
    used.add(name.lower())
    with open(os.path.join(folder, name + ".md"), "w", encoding="utf-8") as f:
        f.write("---\n" + "\n".join(props) + "\n---\n\n" + "\n".join(body).strip() + "\n")


def stats(books):
    """Per year: a book counts once in every year it was finished (re-reads in another year count again)."""
    done = [b for b in books if b["status"] == "read"]
    years = {}
    for b in done:
        ys = sorted({x.year for x in b["dates_read"]}) or ([b["date_read"].year] if b["date_read"] else ["no date"])
        for y in ys:
            e = years.setdefault(y, {"books": 0, "pages": 0, "rated": []})
            e["books"] += 1
            e["pages"] += b["pages"] or 0
            if b["rating"]:
                e["rated"].append(b["rating"])
    authors = {}
    for b in done:
        for a in b["authors"][:1]:
            authors[a] = authors.get(a, 0) + 1
    return years, authors


def tidy(r):
    return int(r) if r is not None and r == int(r) else r


def n_(k, one, many):
    return f"{k} {one if k == 1 else many}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", default="books")
    ap.add_argument("--notes", action="store_true")
    ap.add_argument("--rating", default="round", choices=["round", "floor", "half"],
                    help="part stars in goodreads-import.csv: round (default) or floor to whole stars, or half (3.5); "
                         "Goodreads only has whole stars and can't import 3.5")
    ap.add_argument("--status", default="")
    ap.add_argument("--today", default="")
    a = ap.parse_args(argv)
    lists, kinds = [], []
    for p in a.inputs:
        if not os.path.isfile(p):
            sys.exit(f"Not found: {p}")
        kind, books = read_file(p)
        if not kind:
            print(f"{p}: not a book list (needs Title and Author columns)")
            continue
        kinds.append(f"{os.path.basename(p)}: {kind}, {len(books)} books")
        lists.append(books)
    if not lists or not any(lists):
        print("No books found.")
        return 1
    books, conflicts = merge(lists)
    merged = books
    if a.status:
        want = {s.strip() for s in a.status.split(",")}
        books = [b for b in books if b["status"] in want]
    today = date.fromisoformat(a.today) if a.today else date.today()
    os.makedirs(a.out, exist_ok=True)
    filled, rounded = 0, 0
    with open(os.path.join(a.out, "goodreads-import.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(GR_HEAD)
        for n, b in enumerate(books, start=1):
            added = b["date_added"] or b["date_read"]
            if not added:
                added, filled = today, filled + 1
            r = tidy(whole(b["rating"], a.rating))
            if b["rating"] and r != b["rating"]:
                rounded += 1
            main_author = b["authors"][0] if b["authors"] else "Unknown"
            shelves = [b["status"]] + b["shelves"] if b["status"] not in ("read", "to-read", "currently-reading") else b["shelves"]
            w.writerow([n, b["title"], main_author, lf(main_author), ", ".join(b["authors"][1:]), b["isbn10"], b["isbn13"],
                        r, b["avg_rating"] or "", b["publisher"], b["binding"], b["pages"] or "", b["year"] or "",
                        b["orig_year"] or "", d(b["date_read"]), d(added), ", ".join(shelves),
                        ", ".join(f"{s} (#{i})" for i, s in enumerate(shelves, 1)), b["status"], b["review"], "", b["notes"],
                        b["read_count"], 1 if b["owned"] else 0])
    head = ["title", "authors", "isbn13", "status", "rating", "date_read", "date_added", "dates_read", "read_count", "pages",
            "year", "shelves", "owned", "review"]
    rows = [[b["title"], "; ".join(b["authors"]), b["isbn13"], b["status"], tidy(b["rating"]), b["date_read"], b["date_added"],
             "; ".join(x.isoformat() for x in b["dates_read"]), b["read_count"], b["pages"], b["year"] or b["orig_year"],
             ", ".join(b["shelves"]), "yes" if b["owned"] else "", b["review"]] for b in books]
    cell_max = 32767  # Excel's limit per cell; library.csv keeps every review whole
    long_reviews = [r[0] for r in rows if len(r[-1]) > cell_max]
    xrows = [r[:-1] + [r[-1][:cell_max]] for r in rows]
    with open(os.path.join(a.out, "library.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows([[x.isoformat() if isinstance(x, date) else ("" if x is None else x) for x in r] for r in rows])
    years, authors = stats(books)
    yrows = [[y, e["books"], e["pages"], round(sum(e["rated"]) / len(e["rated"]), 2) if e["rated"] else None]
             for y, e in sorted(years.items(), key=lambda kv: str(kv[0]))]
    arows = [[k, v] for k, v in sorted(authors.items(), key=lambda kv: (-kv[1], kv[0]))]
    write_xlsx(os.path.join(a.out, "library.xlsx"), [
        ("Books", head, xrows, {"date": [5, 6]}), ("By year", ["year", "books read", "pages", "average rating"], yrows, {}),
        ("Authors", ["author", "books read"], arows, {})])
    if a.notes:
        folder = os.path.join(a.out, "notes")
        os.makedirs(folder, exist_ok=True)
        used = set()
        for b in books:
            write_note(folder, b, used)
    counts = {}
    for b in books:
        counts[b["status"]] = counts.get(b["status"], 0) + 1
    L = ["# Library report", "", *[f"- {k}" for k in kinds], "",
         f"Books: {len(books)} (" + ", ".join(f"{k}: {v}" for k, v in sorted(counts.items(), key=lambda kv: -kv[1])) + ")", ""]
    if yrows:
        L += ["| Year | Books read | Pages | Average rating |", "|---|---|---|---|"]
        L += [f"| {y} | {n} | {p:,} | {r if r is not None else ''} |" for y, n, p, r in yrows] + [""]
    if arows:
        L += ["Most-read authors: " + ", ".join(f"{k} ({v})" for k, v in arows[:5]), ""]
    longest = max((b for b in books if b["status"] == "read" and b["pages"]), key=lambda b: b["pages"], default=None)
    if longest:
        L += [f"Longest book read: {longest['title']} ({longest['pages']} pages)", ""]
    notes = []
    if len(lists) > 1:
        notes.append(n_(sum(len(x) for x in lists) - len(merged), "book was", "books were") + " in more than one file and merged"
                     + (f"; {len(conflicts)} differing ratings, statuses or dates kept the first file's value (listed below)."
                        if conflicts else "."))
    rereads = sum(1 for b in books if b["status"] == "read" and len({x.year for x in b["dates_read"]}) > 1)
    if rereads:
        notes.append(n_(rereads, "book was", "books were") + " read in more than one year; the table counts a book in each year it was read.")
    no_pages = sum(1 for b in books if b["status"] == "read" and not b["pages"])
    if no_pages:
        sg = " (StoryGraph's export has no page counts)" if any(": storygraph," in k for k in kinds) else ""
        notes.append(n_(no_pages, "read book has", "read books have") + f" no page count{sg}, so pages per year leave "
                     + ("it" if no_pages == 1 else "them") + " out.")
    if long_reviews:
        notes.append(n_(len(long_reviews), "review", "reviews") + f" longer than an Excel cell holds ({cell_max:,} characters): "
                     "cut to fit in library.xlsx; library.csv and the notes keep the whole text. " + "; ".join(long_reviews[:10]) + ".")
    if rounded:
        notes.append(n_(rounded, "rating", "ratings") + f" with part stars became {'whole' if a.rating != 'half' else 'half'} stars in "
                     f"goodreads-import.csv ({a.rating}); library.csv keeps them exact.")
    if filled:
        notes.append(n_(filled, "book has", "books have") + f" no date added; {today.isoformat()} was used (StoryGraph's import needs one).")
    no_isbn = sum(1 for b in books if not b["isbn13"])
    if no_isbn:
        notes.append(n_(no_isbn, "book has", "books have") + " no ISBN; trackers match those by title and author, and may pick another edition.")
    dnf = counts.get("did-not-finish", 0)
    if dnf:
        notes.append(n_(dnf, "did-not-finish book keeps", "did-not-finish books keep") + " that shelf; StoryGraph reads it as DNF, Goodreads as a custom shelf.")
    if notes:
        L += ["## Notes", ""] + [f"- {n}" for n in notes]
    if conflicts:
        L += ["", "## Differences between files (first file's value kept)", "", "| Book | Field | Kept | Other file |", "|---|---|---|---|"]
        L += [f"| {t.replace('|', '/')} | {f} | {tidy(k) if f == 'rating' else k} | {tidy(o) if f == 'rating' else o} |"
              for t, f, k, o in conflicts[:20]]
        if len(conflicts) > 20:
            L.append(f"| ... and {len(conflicts) - 20} more | | | |")
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
