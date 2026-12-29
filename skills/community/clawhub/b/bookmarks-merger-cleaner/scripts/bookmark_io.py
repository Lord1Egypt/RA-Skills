"""Read and write browser bookmarks. A bookmark tree is a list of nodes:
  folder: {"type": "folder", "title", "added", "children": [...], "note" (optional description)}
  link:   {"type": "link", "title", "url", "added", "note", "icon"}
'added' is a Unix timestamp (int) or None. Standard library only.

Reads: Netscape bookmark HTML (Chrome, Edge, Brave, Opera, Firefox, Safari exports), Chrome/Edge 'Bookmarks' JSON,
Firefox .json backups, Safari Bookmarks.plist, CSV (url,title,folder). Writes Netscape HTML and CSV."""
import calendar
import csv
import html
import io
import json
import plistlib
import re
import time
from html.parser import HTMLParser

ROOT_ALIASES = {  # every browser's name for the toolbar / other folders -> one name
    "bookmarks bar": "Bookmarks bar", "bookmarks toolbar": "Bookmarks bar", "favorites bar": "Bookmarks bar",
    "favourites bar": "Bookmarks bar", "favorites": "Bookmarks bar", "bookmark bar": "Bookmarks bar",
    "lesezeichenleiste": "Bookmarks bar", "barre de favoris": "Bookmarks bar", "barre personnelle": "Bookmarks bar",
    "barra de marcadores": "Bookmarks bar", "barra dei preferiti": "Bookmarks bar",
    "other bookmarks": "Other bookmarks", "other favorites": "Other bookmarks", "bookmarks menu": "Other bookmarks",
    "weitere lesezeichen": "Other bookmarks", "autres favoris": "Other bookmarks", "otros marcadores": "Other bookmarks",
    "mobile bookmarks": "Mobile bookmarks", "mobile favorites": "Mobile bookmarks",
}


def folder(title, children=None, added=None):
    return {"type": "folder", "title": title, "added": added, "children": children or []}


def link(title, url, added=None, note="", icon=""):
    return {"type": "link", "title": title or url, "url": url, "added": added, "note": note, "icon": icon}


def _int(v):
    try:
        return int(str(v).strip()) if str(v).strip() else None
    except ValueError:
        return None


class _Netscape(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = folder("root")
        self.stack = [self.root]
        self.pending = None  # folder created by <H3>, pushed at its <DL>
        self.cur = None      # 'h3' | 'a' | 'dd'
        self.attrs = {}
        self.text = []
        self.last = None  # the folder or link a <DD> describes

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "h3":
            self._end_text()
            self.cur, self.attrs, self.text = "h3", a, []
        elif tag == "a":
            self._end_text()
            self.cur, self.attrs, self.text = "a", a, []
        elif tag == "dl":
            self._end_text()
            self.last = None
            if self.pending is not None:
                self.stack.append(self.pending)
                self.pending = None
        elif tag == "dd":
            self._end_text()
            self.cur, self.text = "dd", []
        elif tag == "dt":
            self._end_text()

    def handle_endtag(self, tag):
        if tag in ("h3", "a"):
            self._end_text()
        elif tag == "dl":
            self._end_text()
            self.last = None
            if len(self.stack) > 1:
                self.stack.pop()

    def handle_data(self, data):
        if self.cur:
            self.text.append(data)

    def _end_text(self):
        if not self.cur:
            return
        t = re.sub(r"\s+", " ", "".join(self.text)).strip()
        kind, self.cur, self.text = self.cur, None, []
        if kind == "h3":
            f = folder(t, added=_int(self.attrs.get("add_date")))
            if self.attrs.get("personal_toolbar_folder") == "true":
                f["toolbar"] = True
            self.stack[-1]["children"].append(f)
            self.pending = self.last = f
        elif kind == "a":
            l = link(t, self.attrs.get("href", ""), _int(self.attrs.get("add_date")), icon=self.attrs.get("icon", ""))
            self.stack[-1]["children"].append(l)
            self.last = l
        elif kind == "dd" and self.last is not None and t:  # after <H3> it describes the folder, after <A> the link
            self.last["note"] = t


def read_netscape(text):
    p = _Netscape()
    p.feed(text)
    p._end_text()
    return p.root["children"]


def _chrome_node(n):
    added = _int(n.get("date_added"))
    if added:  # WebKit time: microseconds since 1601-01-01
        added = added // 1_000_000 - 11_644_473_600
    if n.get("type") == "url":
        return link(n.get("name", ""), n.get("url", ""), added)
    return folder(n.get("name", ""), [_chrome_node(c) for c in n.get("children", [])], added)


def read_chrome(data):
    roots = data.get("roots", {})
    out = []
    for key in ("bookmark_bar", "other", "synced"):
        if key in roots and roots[key].get("children"):
            out.append(_chrome_node(roots[key]))
    return out


def _ff_node(n):
    added = _int(n.get("dateAdded"))
    added = added // 1_000_000 if added else None
    if n.get("type") == "text/x-moz-place" and n.get("uri"):
        return link(n.get("title", ""), n["uri"], added)
    if n.get("type") == "text/x-moz-place-container":
        title = {"toolbarFolder": "Bookmarks Toolbar", "bookmarksMenuFolder": "Bookmarks Menu",
                 "unfiledBookmarksFolder": "Other Bookmarks", "mobileFolder": "Mobile Bookmarks"}.get(n.get("root", ""), n.get("title", ""))
        return folder(title or n.get("title", ""), [c for c in (_ff_node(x) for x in n.get("children", [])) if c], added)
    return None  # separators


def read_firefox(data):
    return [c for c in (_ff_node(x) for x in data.get("children", [])) if c and (c["type"] == "link" or c["children"])]


def _safari_node(n):
    t = n.get("WebBookmarkType")
    if t == "WebBookmarkTypeLeaf":  # only Reading List items carry a date (ReadingList/DateAdded)
        added = (n.get("ReadingList") or {}).get("DateAdded")
        added = calendar.timegm(added.utctimetuple()) if hasattr(added, "utctimetuple") else None
        return link(n.get("URIDictionary", {}).get("title", ""), n.get("URLString", ""), added)
    if t == "WebBookmarkTypeList":
        title = {"BookmarksBar": "Favorites", "BookmarksMenu": "Bookmarks Menu",
                 "com.apple.ReadingList": "Reading List"}.get(n.get("Title", ""), n.get("Title", ""))
        return folder(title, [c for c in (_safari_node(x) for x in n.get("Children", [])) if c])
    return None


def read_safari(raw):
    return [c for c in (_safari_node(x) for x in plistlib.loads(raw).get("Children", [])) if c]


def read_csv(text):
    rows = list(csv.DictReader(io.StringIO(text)))
    root = folder("root")
    for r in rows:
        r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
        url = r.get("url") or r.get("href") or r.get("link") or ""
        if not url:
            continue
        node = root
        for part in [p for p in re.split(r"\s*[/>]\s*", r.get("folder", "") or r.get("path", "")) if p]:
            nxt = next((c for c in node["children"] if c["type"] == "folder" and c["title"] == part), None)
            if not nxt:
                nxt = folder(part)
                node["children"].append(nxt)
            node = nxt
        node["children"].append(link(r.get("title") or r.get("name") or url, url, None, r.get("note", "") or r.get("description", "")))
    return root["children"]


def read_any(path):
    raw = open(path, "rb").read()
    if raw[:8] == b"bplist00" or raw.lstrip().startswith(b"<?xml") and b"WebBookmarkType" in raw:
        return read_safari(raw), "Safari"
    if raw[:8] == b"mozLz40\0":
        raise ValueError("this is a compressed Firefox backup (.jsonlz4); in Firefox use Bookmarks > Manage bookmarks > "
                         "Import and Backup > Export Bookmarks to HTML, or Backup (makes .json)")
    text = raw.decode("utf-8-sig", errors="replace")
    s = text.lstrip()
    if s.startswith("{"):
        data = json.loads(s)
        if "roots" in data:
            return read_chrome(data), "Chrome/Edge JSON"
        if data.get("type", "").startswith("text/x-moz-place"):
            return read_firefox(data), "Firefox JSON"
        raise ValueError("JSON file isn't a Chrome or Firefox bookmarks file")
    if "<DL" in text.upper()[:5000] or "NETSCAPE-Bookmark" in text[:300]:
        return read_netscape(text), "HTML export"
    if "," in s.split("\n", 1)[0] and "url" in s.split("\n", 1)[0].lower():
        return read_csv(text), "CSV"
    raise ValueError("not a bookmarks file this skill reads (HTML export, Chrome JSON, Firefox JSON, Safari plist or CSV)")


def write_netscape(tree, title="Bookmarks"):
    now = int(time.time())
    out = ["<!DOCTYPE NETSCAPE-Bookmark-file-1>", "<!-- This is an automatically generated file.",
           "     It will be read and overwritten.", "     DO NOT EDIT! -->",
           '<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">',
           f"<TITLE>{html.escape(title)}</TITLE>", f"<H1>{html.escape(title)}</H1>", "<DL><p>"]

    def walk(nodes, depth):
        pad = "    " * depth
        for n in nodes:
            added = f' ADD_DATE="{n["added"]}"' if n.get("added") else ""  # unknown dates stay unknown
            if n["type"] == "folder":
                extra = ' PERSONAL_TOOLBAR_FOLDER="true"' if n.get("title") == "Bookmarks bar" and depth == 1 else ""
                out.append(f'{pad}<DT><H3{added} LAST_MODIFIED="{now}"{extra}>{html.escape(n["title"], quote=False)}</H3>')
                if n.get("note"):
                    out.append(f"{pad}<DD>{html.escape(n['note'], quote=False)}")
                out.append(f"{pad}<DL><p>")
                walk(n["children"], depth + 1)
                out.append(f"{pad}</DL><p>")
            else:
                icon = f' ICON="{html.escape(n["icon"])}"' if n.get("icon", "").startswith("data:") and len(n["icon"]) < 4000 else ""
                out.append(f'{pad}<DT><A HREF="{html.escape(n["url"])}"{added}{icon}>{html.escape(n["title"], quote=False)}</A>')
                if n.get("note"):
                    out.append(f"{pad}<DD>{html.escape(n['note'], quote=False)}")
    walk(tree, 1)
    out.append("</DL><p>")
    return "\n".join(out) + "\n"


def iter_links(tree, path=()):
    for n in tree:
        if n["type"] == "folder":
            yield from iter_links(n["children"], path + (n["title"],))
        else:
            yield path, n


def write_csv(tree):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["title", "url", "folder", "added", "note"])
    for path, n in iter_links(tree):
        added = time.strftime("%Y-%m-%d", time.gmtime(n["added"])) if n.get("added") else ""
        w.writerow([n["title"], n["url"], " / ".join(path), added, n.get("note", "")])
    return buf.getvalue()
