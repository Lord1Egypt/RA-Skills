#!/usr/bin/env python3
"""Merge and clean browser bookmarks: combine exports from Chrome, Edge, Firefox, Safari and others, remove
duplicate links and empty folders, merge same-named folders, and write one file every browser can import.

    python bookmarks.py chrome.html firefox.html --out merged.html
    python bookmarks.py "Bookmarks" Bookmarks.plist --out merged.html --sort title
    python bookmarks.py bookmarks.html --out clean.html --separate   # each source in its own folder

Also writes merged.csv and merged-report.md next to --out. Never changes the input files.
Options: --strict (only exact URLs count as duplicates), --keep-tracking (don't strip utm_ and similar),
--keep-empty, --sort none|title|added.
"""
import argparse
import encodings.idna
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bookmark_io import ROOT_ALIASES, folder, iter_links, read_any, write_csv, write_netscape  # noqa: E402

TRACKING = re.compile(r"^(utm_\w+|fbclid|gclid|gbraid|wbraid|dclid|msclkid|mc_cid|mc_eid|mkt_tok|igshid|yclid|ttclid|twclid|"
                      r"li_fat_id|_ga|_gl|_hsenc|_hsmi|ref_src|si)$", re.I)
ROOT_ORDER = ["Bookmarks bar", "Other bookmarks", "Mobile bookmarks"]


URL_RE = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.-]*):(?://([^/?#]*))?([^?#]*)(?:\?([^#]*))?(?:#(.*))?$")


def split_url(url):
    """(scheme, netloc, path, query, fragment) without a URL library; None if it isn't a URL."""
    m = URL_RE.match(url.strip())
    if not m:
        return None
    return tuple(x or "" for x in m.groups()) + (m.group(2) is not None,)


def query_pairs(q):
    return [(p.split("=", 1) + [""])[:2] for p in q.split("&") if p]


def is_web(url):
    return bool(re.match(r"^\s*https?://", url, re.I))


def clean_url(url, keep_tracking=False):
    """Remove tracking parameters (utm_*, fbclid, gclid...) from http(s) URLs. Bookmarklets (javascript:), data:,
    file: and other addresses are returned untouched."""
    if keep_tracking or "?" not in url or not is_web(url):
        return url
    p = split_url(url)
    if not p:
        return url
    scheme, netloc, path, query, frag, has_net = p
    q = [part for part in query.split("&") if part and not TRACKING.match(part.split("=", 1)[0])]
    return f"{scheme}:{'//' + netloc if has_net else ''}{path}" + (f"?{'&'.join(q)}" if q else "") + (f"#{frag}" if frag else "")


def url_key(url, strict=False):
    """Two URLs with the same key are the same page: http/https, www., default ports, a trailing slash, letter
    case in the host and query parameter order don't matter. Fragments do (#/app routes)."""
    if strict:
        return url.strip()
    p = split_url(url)
    if not p or p[0].lower() not in ("http", "https"):
        return url.strip()  # bookmarklets and other non-web links: only identical ones are the same
    scheme, netloc, path, query, frag, _ = p
    host = ascii_host(netloc.rsplit("@", 1)[-1])
    if host.startswith("www."):
        host = host[4:]
    if re.search(r":(80|443)$", host):
        host = host.rsplit(":", 1)[0]
    path = path or "/"
    if path != "/" and path.endswith("/"):
        path = path[:-1]
    q = "&".join(sorted(f"{k}={v}" for k, v in query_pairs(query) if not TRACKING.match(k)))
    return f"{host}{path}" + (f"?{q}" if q else "") + (f"#{frag}" if frag else "")


def ascii_host(host):
    """'bücher.example' and 'xn--bcher-kva.example' are the same host: compare the punycode form."""
    host = host.lower()
    name, port = (host.rsplit(":", 1) + [""])[:2] if re.search(r":\d*$", host) else (host, "")
    try:
        name = ".".join(encodings.idna.ToASCII(x).decode("ascii") if x else x for x in name.split(".")).lower()
    except (UnicodeError, ValueError):
        pass
    return name + (":" + port if port else "")


def normalise_roots(tree):
    out = []
    for n in tree:
        if n["type"] == "folder":
            alias = ROOT_ALIASES.get(n["title"].strip().lower())
            if alias or n.get("toolbar"):
                n = dict(n, title=alias or "Bookmarks bar")
        out.append(n)
    return out


def merge_folders(nodes, merges, path=()):
    """Same-named folders at the same level become one (keeps the first's position)."""
    out, seen = [], {}
    for n in nodes:
        if n["type"] == "folder":
            key = n["title"].strip().lower()
            if key in seen:
                seen[key]["children"].extend(n["children"])
                if n.get("note") and not seen[key].get("note"):
                    seen[key]["note"] = n["note"]
                merges.append(" / ".join(path + (n["title"],)))
                continue
            n = dict(n, children=list(n["children"]))
            seen[key] = n
        out.append(n)
    for n in out:
        if n["type"] == "folder":
            n["children"] = merge_folders(n["children"], merges, path + (n["title"],))
    return out


def rank_links(tree, file_no, bar=False, seq=None):
    """Tag each link with its rank among duplicates: earlier file first; within a file the Bookmarks bar first."""
    seq = seq if seq is not None else [0]
    for n in tree:
        if n["type"] == "folder":
            rank_links(n["children"], file_no, bar or n["title"] == "Bookmarks bar", seq)
        else:
            seq[0] += 1
            n["_rank"] = (file_no, 0 if bar else 1, seq[0])


def pick_winners(tree, strict, keep_tracking):
    """url key -> (rank, folder path, https URL if any copy has one) for the copy that stays."""
    best = {}
    for path, n in iter_links(tree):
        url = clean_url(n["url"].strip(), keep_tracking)
        if url.startswith("place:"):
            continue
        k = url_key(url, strict)
        b = best.get(k)
        https = url if url.lower().startswith("https://") else None
        if b is None or n.get("_rank", ()) < b[0]:
            best[k] = (n.get("_rank", ()), " / ".join(path) or "(top level)", https or (b[2] if b else None))
        elif https and not b[2]:
            best[k] = (b[0], b[1], https)
    return best


def dedupe(nodes, best, removed, flagged, strict, keep_tracking, path=()):
    out = []
    for n in nodes:
        if n["type"] == "folder":
            out.append(dict(n, children=dedupe(n["children"], best, removed, flagged, strict, keep_tracking, path + (n["title"],))))
            continue
        n = dict(n)
        rank = n.pop("_rank", ())
        url = n["url"].strip()
        where = " / ".join(path) or "(top level)"
        if url.startswith("place:"):  # Firefox smart folders ("Most visited"): not real bookmarks
            flagged.append(("left out", n["title"], url, where, "Firefox smart folder, not a saved page"))
            continue
        if not re.match(r"^[a-z][a-z0-9+.-]*:", url, re.I) or " " in url.split("?")[0] and is_web(url):
            flagged.append(("kept", n["title"], url, where, "doesn't look like a web address"))
        elif url.lower().startswith(("file:", "chrome:", "edge:", "about:")):
            flagged.append(("kept", n["title"], url, where, "only works on the computer it was saved on"))
        new_url = clean_url(url, keep_tracking)
        k = url_key(new_url, strict)
        win = best.get(k)
        if win and win[0] != rank:
            removed.append((n["title"], url, where, win[1]))
            continue
        if win and win[2] and new_url.lower().startswith("http://"):  # another copy has the https address
            new_url = win[2]
        best[k] = (object(), where, None)  # an identical second copy in the same spot is still a duplicate
        out.append(dict(n, url=new_url))
    return out


def drop_empty(nodes, dropped, path=()):
    out = []
    for n in nodes:
        if n["type"] == "folder":
            kids = drop_empty(n["children"], dropped, path + (n["title"],))
            if not kids:
                dropped.append(" / ".join(path + (n["title"],)))
                continue
            n = dict(n, children=kids)
        out.append(n)
    return out


def sort_tree(nodes, how):
    if how == "none":
        return nodes
    for n in nodes:
        if n["type"] == "folder":
            n["children"] = sort_tree(n["children"], how)
    key = (lambda n: n["title"].lower()) if how == "title" else (lambda n: -(n.get("added") or 0))
    folders = sorted([n for n in nodes if n["type"] == "folder"], key=key)
    links = sorted([n for n in nodes if n["type"] == "link"], key=key)
    return folders + links


def count(tree):
    return sum(1 for _ in iter_links(tree))


def root_first(tree):
    rank = {t: i for i, t in enumerate(ROOT_ORDER)}
    return sorted(tree, key=lambda n: rank.get(n["title"], len(ROOT_ORDER)) if n["type"] == "folder" else len(ROOT_ORDER) + 1)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", default="bookmarks-merged.html")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--keep-tracking", action="store_true")
    ap.add_argument("--keep-empty", action="store_true")
    ap.add_argument("--separate", action="store_true", help="put each input under its own folder instead of merging")
    ap.add_argument("--sort", choices=["none", "title", "added"], default="none")
    a = ap.parse_args(argv)
    sources, tree = [], []
    for p in a.inputs:
        try:
            t, kind = read_any(p)
        except (OSError, ValueError) as e:
            sys.exit(f"{p}: {e}")
        n = count(t)
        sources.append((os.path.basename(p), kind, n))
        t = normalise_roots(t)
        rank_links(t, len(sources))
        tree += [folder(f"From {os.path.basename(p)}", t)] if a.separate else t
    total_in = count(tree)
    merges, removed, flagged, dropped = [], [], [], []
    tree = root_first(merge_folders(tree, merges))
    tree = dedupe(tree, pick_winners(tree, a.strict, a.keep_tracking), removed, flagged, a.strict, a.keep_tracking)
    if not a.keep_empty:
        tree = drop_empty(tree, dropped)
    tree = sort_tree(tree, a.sort)
    base = os.path.splitext(a.out)[0]
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    open(a.out, "w", encoding="utf-8", newline="\n").write(write_netscape(tree))
    open(base + ".csv", "w", encoding="utf-8-sig", newline="").write(write_csv(tree))
    total_out = count(tree)
    rep = ["# Bookmarks report", "",
           f"{total_in} bookmarks read, {total_out} kept, {len(removed)} duplicates removed, {len(dropped)} empty folders removed.", "",
           "| File | Type | Bookmarks |", "|---|---|---|"] + [f"| {s} | {k} | {n} |" for s, k, n in sources]
    if merges:
        rep += ["", "## Folders merged (same name, same place)", ""] + [f"- {m}" for m in merges[:200]]
    if removed:
        rep += ["", "## Duplicates removed", "", "| Title | URL | Was in | Kept in |", "|---|---|---|---|"]
        rep += [f"| {t.replace('|', '/')[:70]} | {u[:90]} | {w} | {k} |" for t, u, w, k in removed[:500]]
        if len(removed) > 500:
            rep.append(f"| ... and {len(removed) - 500} more | | | |")
    if dropped:
        rep += ["", "## Empty folders removed", ""] + [f"- {d}" for d in dropped[:200]]
    if flagged:
        rep += ["", "## Worth a look", "", "| | Title | URL | Folder | Why |", "|---|---|---|---|---|"]
        rep += [f"| {s} | {t[:60]} | {u[:80]} | {w} | {why} |" for s, t, u, w, why in flagged[:300]]
    rep += ["", "## Importing", "",
            f"Import `{os.path.basename(a.out)}` into the browser (see references/import-guide.md). To avoid doubling up, "
            "delete the old bookmarks first or import into a new profile. Links aren't checked online, so dead pages stay."]
    open(base + "-report.md", "w", encoding="utf-8", newline="\n").write("\n".join(rep) + "\n")
    print(f"{total_in} bookmarks in, {total_out} out: {len(removed)} duplicates and {len(dropped)} empty folders removed, "
          f"{len(merges)} folders merged -> {a.out} (+ .csv, -report.md)")
    if flagged:
        print(f"{len(flagged)} bookmarks worth a look; see the report")
    return 0


if __name__ == "__main__":
    sys.exit(main())
