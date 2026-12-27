"""Read Instagram and Facebook "Download your information" exports (JSON or HTML), zipped, unzipped or in parts.

Meta writes text as UTF-8 bytes escaped one by one ("Ren\\u00c3\\u00a9" for "René"); fix() repairs that. Layouts
change every year or so, so files are found by name anywhere in the export, not by fixed paths.
Standard library only.
"""
import html.parser
import json
import os
import re
import zipfile
from datetime import datetime, timezone


class Export:
    """One or more export parts (zips, folders or single files) seen as one set of files."""

    def __init__(self, paths):
        self.files = {}  # posix name inside the export -> (kind, container, member)
        self.sources = []
        for p in paths:
            self._add(p)

    def _add(self, p):
        self.sources.append(p)
        if os.path.isdir(p):
            for root, _, fs in os.walk(p):
                for f in fs:
                    full = os.path.join(root, f)
                    rel = os.path.relpath(full, p).replace(os.sep, "/")
                    self.files.setdefault(rel, ("fs", full, None))
        elif zipfile.is_zipfile(p):
            z = zipfile.ZipFile(p)
            for n in z.namelist():
                if n.endswith("/"):
                    continue
                if n.lower().endswith(".zip") and "/" not in n.strip("/"):
                    continue  # nested part zips are rare; ignored
                self.files.setdefault(n, ("zip", z, n))
        elif os.path.isfile(p):
            self.files.setdefault(os.path.basename(p), ("fs", p, None))
        else:
            raise FileNotFoundError(p)

    def names(self):
        return sorted(self.files)

    def read(self, name):
        kind, c, m = self.files[name]
        if kind == "zip":
            return c.read(m)
        with open(c, "rb") as f:
            return f.read()

    def find(self, uri):
        """Media paths in the JSON are relative to the export root; parts may add a top folder."""
        if not uri:
            return None
        uri = uri.lstrip("/")
        if uri in self.files:
            return uri
        tail = "/" + uri
        for n in self.files:
            if n.endswith(tail):
                return n
        return None

    def json(self, name):
        return fix(json.loads(self.read(name).decode("utf-8", "replace")))

    def text(self, name):
        return self.read(name).decode("utf-8", "replace")


def fix(v):
    """Undo Meta's escaped-bytes text, recursively."""
    if isinstance(v, str):
        if any(128 <= ord(c) < 256 for c in v):
            try:
                return v.encode("latin-1").decode("utf-8")
            except (UnicodeEncodeError, UnicodeDecodeError):
                return v
        return v
    if isinstance(v, list):
        return [fix(x) for x in v]
    if isinstance(v, dict):
        return {k: fix(x) for k, x in v.items()}
    return v


def when(ts):
    """Seconds or milliseconds since 1970 -> aware UTC datetime (None if missing)."""
    if ts in (None, "", 0):
        return None
    try:
        ts = float(ts)
    except (TypeError, ValueError):
        return None
    if ts > 1e11:
        ts /= 1000.0
    return datetime.fromtimestamp(ts, tz=timezone.utc)


def base(name):
    return name.rsplit("/", 1)[-1].lower()


# ---------- people lists (followers, following, friends) ----------

LISTS = [  # (list name, filename pattern)
    ("followers", r"followers(_\d+)?\.(json|html)$"),
    ("following", r"following\.(json|html)$"),
    ("close_friends", r"close_friends\.(json|html)$"),
    ("blocked", r"blocked_(profiles|accounts)\.(json|html)$"),
    ("requests_sent", r"pending_follow_requests\.(json|html)$"),
    ("requests_received", r"follow_requests_you'?ve_received\.(json|html)$"),
    ("recently_unfollowed", r"recently_unfollowed_(profiles|accounts)\.(json|html)$"),
    ("restricted", r"restricted_(profiles|accounts)\.(json|html)$"),
    ("hide_story_from", r"hide_story_from\.(json|html)$"),
    ("friends", r"(your_)?friends\.(json|html)$"),
    ("removed_friends", r"removed_friends\.(json|html)$"),
    ("friend_requests_sent", r"sent_friend_requests\.(json|html)$"),
    ("friend_requests_received", r"received_friend_requests\.(json|html)$"),
    ("fb_following", r"who_you(_ve)?_follow(ed)?\.(json|html)$"),
    ("fb_followers", r"(people_who_followed_you|your_followers)\.(json|html)$"),
]
USER = re.compile(r"(?:instagram\.com|facebook\.com)/(?:_u/)?([A-Za-z0-9._]+)")


def platform(ex):
    names = " ".join(ex.names()).lower()
    if "followers_and_following" in names or "instagram" in names or "your_instagram_activity" in names:
        return "instagram"
    if "friends" in names or "your_facebook_activity" in names or "facebook" in names:
        return "facebook"
    return "instagram"


def _entries(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, list) and (k.startswith("relationships_") or k.endswith(("_v2", "_v3")) or k in ("friends", "following", "followers")):
                return v
        for v in data.values():
            if isinstance(v, list):
                return v
    return []


def _person(e):
    """One entry -> dict(username, name, url, ts)."""
    sl = (e.get("string_list_data") or [{}])[0] if isinstance(e, dict) else {}
    href = sl.get("href") or ""
    user = sl.get("value") or ""
    title = e.get("title") or ""
    name = e.get("name") or ""
    m = USER.search(href)
    if not user:
        user = title if title and " " not in title else (m.group(1) if m else "")
    ts = sl.get("timestamp") or e.get("timestamp")
    if user and "instagram.com" in href:
        href = f"https://www.instagram.com/{user}/"
    key = (user or name).strip().lower()
    return {"key": key, "username": user, "name": name, "url": href, "when": when(ts)}


class _Links(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.out = []
        self._href = None
        self._text = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href = dict(attrs).get("href", "")
            self._text = []

    def handle_data(self, d):
        if self._href is not None:
            self._text.append(d)

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            m = USER.search(self._href)
            if m:
                text = "".join(self._text).strip()
                user = text if text and " " not in text else m.group(1)
                url = f"https://www.instagram.com/{user}/" if "instagram.com" in self._href else self._href
                self.out.append({"key": user.lower(), "username": user, "name": "", "url": url, "when": None})
            self._href = None


def people(ex):
    """{list name: {key: person}} for every list file found; split files (followers_1, _2) are merged."""
    out = {}
    for n in ex.names():
        b = base(n)
        for lname, pat in LISTS:
            if re.fullmatch(pat, b):
                if b.endswith(".html"):
                    if any(x.startswith(n.rsplit(".", 1)[0]) and x.endswith(".json") for x in ex.files):
                        break  # same list as JSON is better
                    p = _Links()
                    p.feed(ex.text(n))
                    rows = p.out
                else:
                    try:
                        rows = [_person(e) for e in _entries(ex.json(n)) if isinstance(e, dict)]
                    except ValueError:
                        break
                d = out.setdefault(lname, {})
                for r in rows:
                    if r["key"]:
                        d.setdefault(r["key"], r)
                break
    return out


# ---------- posts, comments, likes ----------

def _media(items):
    out = []
    for m in items or []:
        if isinstance(m, dict):
            if "media" in m and isinstance(m["media"], dict):
                m = m["media"]
            if m.get("uri"):
                out.append(m)
    return out


KINDS = {"reels.json": "reel", "stories.json": "story", "archived_posts.json": "archived", "profile_photos.json": "profile photo"}


def posts(ex):
    """Instagram posts, reels, stories and Facebook posts -> list of dicts, oldest first."""
    out = []
    for n in ex.names():
        b = base(n)
        if not b.endswith(".json"):
            continue
        kind = None
        if re.fullmatch(r"posts_\d+\.json", b):
            kind = "post"
        elif b in KINDS:
            kind = KINDS[b]
        elif re.fullmatch(r"your_posts.*\.json", b):
            kind = "post"
        if not kind:
            continue
        try:
            items = _entries(ex.json(n))
        except ValueError:
            continue
        for it in items:
            if not isinstance(it, dict):
                continue
            media = _media(it.get("media"))
            if not media and "uri" in it:
                media = [it]
            text, link, place = it.get("title") or "", "", ""
            for d in it.get("data") or []:
                if isinstance(d, dict) and d.get("post"):
                    text = d["post"]
            for a in it.get("attachments") or []:
                for d in a.get("data") or []:
                    media += _media([d]) if isinstance(d, dict) and "media" in d else []
                    if isinstance(d, dict) and d.get("external_context"):
                        link = d["external_context"].get("url", "")
                    if isinstance(d, dict) and d.get("place"):
                        place = d["place"].get("name", "")
            if not text and media:
                text = media[0].get("title") or media[0].get("description") or ""
            ts = it.get("creation_timestamp") or it.get("timestamp") or (media[0].get("creation_timestamp") if media else None)
            out.append({"kind": kind, "when": when(ts), "text": text, "media": [m["uri"] for m in media],
                        "link": link, "place": place, "file": n})
    out.sort(key=lambda p: p["when"] or datetime.min.replace(tzinfo=timezone.utc))
    return out


def comments(ex):
    out = []
    for n in ex.names():
        b = base(n)
        if not (re.fullmatch(r"(post_)?comments(_\d+)?\.json", b) or b == "reels_comments.json"):
            continue
        try:
            items = _entries(ex.json(n))
        except ValueError:
            continue
        for it in items:
            if not isinstance(it, dict):
                continue
            sm = it.get("string_map_data") or {}
            if sm:
                out.append({"when": when((sm.get("Time") or {}).get("timestamp")), "text": (sm.get("Comment") or {}).get("value", ""),
                            "on": (sm.get("Media Owner") or {}).get("value", ""), "title": ""})
                continue
            for d in it.get("data") or []:
                c = d.get("comment") if isinstance(d, dict) else None
                if c:
                    out.append({"when": when(c.get("timestamp") or it.get("timestamp")), "text": c.get("comment", ""),
                                "on": "", "title": it.get("title", "")})
    out.sort(key=lambda c: c["when"] or datetime.min.replace(tzinfo=timezone.utc))
    return out


def likes(ex):
    out = []
    for n in ex.names():
        b = base(n)
        if not re.fullmatch(r"(liked_posts|liked_comments|likes_and_reactions(_\d+)?)\.json", b):
            continue
        try:
            items = _entries(ex.json(n))
        except ValueError:
            continue
        for it in items:
            if not isinstance(it, dict):
                continue
            sl = (it.get("string_list_data") or [{}])[0]
            react = ""
            for d in it.get("data") or []:
                if isinstance(d, dict) and d.get("reaction"):
                    react = d["reaction"].get("reaction", "")
            out.append({"when": when(sl.get("timestamp") or it.get("timestamp")), "owner": it.get("title", ""),
                        "url": sl.get("href", ""), "reaction": react or sl.get("value", ""), "kind": b.split(".")[0]})
    out.sort(key=lambda c: c["when"] or datetime.min.replace(tzinfo=timezone.utc))
    return out


# ---------- message threads (Instagram DMs, Messenger) ----------

def threads(ex):
    """{thread folder: {'title', 'participants', 'messages' (oldest first), 'folder'}} from message_N.json files,
    plus Messenger's end-to-end encrypted "secure storage" download (camelCase JSON, one file per chat)."""
    out = {}
    for n in ex.names():
        b = base(n)
        if not b.endswith(".json"):
            continue
        if re.fullmatch(r"message_\d+\.json", b):
            folder = n.rsplit("/", 1)[0]
        else:
            folder = n  # Messenger's secure-storage download: one JSON per chat, any folder name
        raw = ex.read(n)
        if b'"participants"' not in raw or b'"messages"' not in raw:
            continue
        try:
            d = fix(json.loads(raw.decode("utf-8", "replace")))
        except ValueError:
            continue
        if not isinstance(d, dict) or not isinstance(d.get("messages"), list) or not d.get("participants"):
            continue
        t = out.setdefault(folder, {"folder": folder, "title": "", "participants": [], "messages": []})
        t["title"] = d.get("title") or d.get("threadName") or t["title"]
        for p in d.get("participants") or []:
            name = p.get("name") if isinstance(p, dict) else p
            if name and name not in t["participants"]:
                t["participants"].append(name)
        for m in d["messages"]:
            if isinstance(m, dict):
                t["messages"].append(_message(m, folder))
    for t in out.values():
        t["messages"].sort(key=lambda m: m["ts"])
        if not t["title"]:
            t["title"] = ", ".join(t["participants"]) or t["folder"].rsplit("/", 1)[-1]
    return out


def _message(m, folder):
    files = []
    for k in ("photos", "videos", "audio_files", "files", "gifs", "media"):
        for x in m.get(k) or []:
            if isinstance(x, dict) and x.get("uri"):
                files.append(x["uri"])
    if isinstance(m.get("sticker"), dict) and m["sticker"].get("uri"):
        files.append(m["sticker"]["uri"])
    share = m.get("share") or {}
    reacts = [f"{r.get('reaction', '')} {r.get('actor', '')}".strip() for r in m.get("reactions") or [] if isinstance(r, dict)]
    ts = m.get("timestamp_ms") or m.get("timestamp")
    sender = m.get("sender_name") or m.get("senderName") or ""
    text = m.get("content") if "content" in m else m.get("text", "")
    unsent = bool(m.get("is_unsent") or m.get("isUnsent"))
    return {"ts": float(ts or 0) / (1000.0 if float(ts or 0) > 1e11 else 1.0), "sender": sender, "text": text or "",
            "files": files, "link": share.get("link", "") if isinstance(share, dict) else "", "reactions": reacts,
            "unsent": unsent, "call": m.get("call_duration")}
