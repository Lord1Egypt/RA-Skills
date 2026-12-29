#!/usr/bin/env python3
"""Instagram and Facebook "Download your information" exports -> who doesn't follow you back, fans, mutuals, changes
since an earlier export, and readable copies of posts, comments, likes and messages (HTML, CSV, JSON).

    python meta_export.py instagram-export.zip --out ig/
    python meta_export.py new.zip --compare old.zip --out ig/          # new and lost followers since the old export
    python meta_export.py facebook-part1.zip facebook-part2.zip --out fb/ --only people,posts,messages --me "Sam"

Options: --only people,posts,comments,likes,messages (default all), --no-media (don't copy photos),
--tz Europe/London (dates in a time zone; default UTC). Standard library only; nothing is uploaded.
"""
import argparse
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meta_read import Export, comments, likes, people, platform, posts, threads, when  # noqa: E402
import meta_html  # noqa: E402
from meta_html import DATE_COL  # noqa: E402

PROFILE = {"instagram": "https://www.instagram.com/{}/", "facebook": ""}


def zone(name):
    if not name:
        return None
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except Exception:
        sys.exit(f"Unknown time zone {name!r} (on Windows: pip install tzdata)")


def fmt(dt, tz, with_time=True):
    if not dt:
        return ""
    if tz:
        dt = dt.astimezone(tz)
    return dt.strftime("%Y-%m-%d %H:%M" if with_time else "%Y-%m-%d")


def slug(s):
    s = re.sub(r"[^\w\- ]+", "", s, flags=re.UNICODE).strip().replace(" ", "-")
    return (s or "chat")[:60]


def write_csv(path, header, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def person_rows(d, site, tz):
    rows = []
    for k in sorted(d):
        p = d[k]
        url = p["url"] or (PROFILE[site].format(p["username"]) if p["username"] and PROFILE[site] else "")
        rows.append([p["username"] or p["name"], p["name"] if p["username"] else "", url, fmt(p["when"], tz, False)])
    return rows


def head(name):
    return ["username_or_name", "name", "profile_url", DATE_COL.get(name, "date")]


def compare_lists(new, old):
    """Changes between two exports for each list both have."""
    out = {}
    for name in sorted(set(new) & set(old)):
        a, b = new[name], old[name]
        out[name] = {"added": {k: a[k] for k in a if k not in b}, "gone": {k: b[k] for k in b if k not in a}}
    return out


def analyse(lists, site):
    """Derived lists. Instagram: not following back, fans, mutuals. Facebook: same for its follow lists."""
    if site == "instagram" or "followers" in lists:
        fol, ing = lists.get("followers", {}), lists.get("following", {})
    else:
        fol, ing = lists.get("fb_followers", {}), lists.get("fb_following", {})
    if not fol and not ing:
        return {}
    return {"not_following_back": {k: ing[k] for k in ing if k not in fol},
            "fans": {k: fol[k] for k in fol if k not in ing},
            "mutuals": {k: ing[k] for k in ing if k in fol}}


NAMES = {"not_following_back": "not-following-back", "fans": "fans-you-dont-follow-back", "mutuals": "mutuals"}
CHANGE = {"followers": ("new-followers", "lost-followers"), "following": ("started-following", "stopped-following"),
          "friends": ("new-friends", "lost-friends"), "fb_followers": ("new-followers", "lost-followers"),
          "fb_following": ("started-following", "stopped-following")}


def copy_media(ex, uris, out):
    """Copy the referenced photos and videos into out/media/, keeping the export's folders. Returns {uri: rel}."""
    done = {}
    for u in uris:
        if u in done or not u or re.match(r"https?:", u):
            continue
        n = ex.find(u)
        if not n:
            continue
        rel = "media/" + n.replace("\\", "/").lstrip("/")
        dst = os.path.join(out, *rel.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "wb") as f:
            f.write(ex.read(n))
        done[u] = rel
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="export zip(s), folder(s) or single JSON/HTML files")
    ap.add_argument("--compare", action="append", default=[], help="an earlier export (repeat for parts)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="people,posts,comments,likes,messages")
    ap.add_argument("--no-media", action="store_true")
    ap.add_argument("--me", default="", help="your name as it appears in messages (shown on the right)")
    ap.add_argument("--tz", default="")
    a = ap.parse_args(argv)
    tz = zone(a.tz)
    try:
        ex = Export(a.inputs)
        old = Export(a.compare) if a.compare else None
    except FileNotFoundError as e:
        sys.exit(f"Not found: {e}")
    only = {x.strip() for x in a.only.split(",") if x.strip()}
    site = platform(ex)
    os.makedirs(a.out, exist_ok=True)
    rep = {"site": site, "files": len(ex.files), "sources": [os.path.basename(s.rstrip("/\\")) for s in a.inputs], "lists": {},
           "compare_sources": [os.path.basename(s.rstrip("/\\")) for s in a.compare], "compare_files": len(old.files) if old else 0,
           "derived": {}, "changes": {}, "notes": [], "outputs": []}
    page = {"site": site, "lists": {}, "derived": {}, "changes": {}, "posts": [], "threads": [], "tz": tz}

    if "people" in only:
        lists = people(ex)
        for name, d in lists.items():
            write_csv(os.path.join(a.out, "people", name.replace("_", "-") + ".csv"),
                      head(name), person_rows(d, site, tz))
            rep["lists"][name] = len(d)
        for name, d in analyse(lists, site).items():
            write_csv(os.path.join(a.out, NAMES[name] + ".csv"), head(name),
                      person_rows(d, site, tz))
            rep["derived"][name] = len(d)
        if old is not None:
            ch = compare_lists(lists, people(old))
            for name, c in ch.items():
                if name not in CHANGE:
                    continue
                add, gone = CHANGE[name]
                write_csv(os.path.join(a.out, "changes", add + ".csv"), head(name),
                          person_rows(c["added"], site, tz))
                write_csv(os.path.join(a.out, "changes", gone + ".csv"), head(name),
                          person_rows(c["gone"], site, tz))
                rep["changes"][name] = {"added": len(c["added"]), "gone": len(c["gone"])}
            page["changes"] = ch
            if not ch:
                rep["notes"].append("The earlier export has none of the same lists, so nothing could be compared.")
        page["lists"], page["derived"] = lists, analyse(lists, site)
        if not lists:
            rep["notes"].append("No follower, following or friends files were found. For Instagram, request "
                                "'Followers and following' in JSON format; see references/requesting.md.")
        if any(f.lower().endswith(".html") for f in ex.files) and "followers" in lists:
            rep["notes"].append("Some lists came from HTML files, which carry no follow dates. JSON exports give dates.")

    media_uris = []
    if "posts" in only:
        ps = posts(ex)
        write_csv(os.path.join(a.out, "posts.csv"), ["date", "kind", "text", "media", "link", "place"],
                  [[fmt(p["when"], tz), p["kind"], p["text"], " | ".join(p["media"]), p["link"], p["place"]] for p in ps])
        rep["posts"] = len(ps)
        page["posts"] = ps
        media_uris += [u for p in ps for u in p["media"]]
    if "comments" in only:
        cs = comments(ex)
        write_csv(os.path.join(a.out, "comments.csv"), ["date", "on_account", "about", "comment"],
                  [[fmt(c["when"], tz), c["on"], c["title"], c["text"]] for c in cs])
        rep["comments"] = len(cs)
    if "likes" in only:
        ls = likes(ex)
        write_csv(os.path.join(a.out, "likes.csv"), ["date", "account_or_title", "reaction", "url", "file"],
                  [[fmt(x["when"], tz), x["owner"], x["reaction"], x["url"], x["kind"]] for x in ls])
        rep["likes"] = len(ls)
    if "messages" in only:
        ts = sorted(threads(ex).values(), key=lambda t: -(t["messages"][-1]["ts"] if t["messages"] else 0))
        used = set()
        for t in ts:
            s = slug(t["title"])
            while s in used:
                s += "-2"
            used.add(s)
            t["slug"] = s
            write_csv(os.path.join(a.out, "messages", s + ".csv"), ["date", "sender", "text", "attachments", "link", "reactions"],
                      [[fmt(when(m["ts"]), tz), m["sender"], "(unsent)" if m["unsent"] else m["text"], " | ".join(m["files"]),
                        m["link"], "; ".join(m["reactions"])] for m in t["messages"]])
            media_uris += [u for m in t["messages"] for u in m["files"]]
        rep["threads"] = len(ts)
        rep["messages"] = sum(len(t["messages"]) for t in ts)
        page["threads"] = ts

    media = {} if a.no_media else copy_media(ex, media_uris, a.out)
    rep["media_copied"] = len(media)
    missing = len({u for u in media_uris if u and not re.match(r"https?:", u)}) - len(media)
    if missing > 0 and not a.no_media:
        what = "photo or video named in the export isn't" if missing == 1 else "photos or videos named in the export aren't"
        rep["notes"].append(f"{missing} {what} in it (downloads without media leave them out, or a part zip is missing).")
    meta_html.write_all(a.out, page, media, a.me)
    with open(os.path.join(a.out, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(rep, f, indent=2, ensure_ascii=False)
    meta_html.write_report(a.out, rep)
    print(open(os.path.join(a.out, "report.md"), encoding="utf-8").read())


if __name__ == "__main__":
    main()
