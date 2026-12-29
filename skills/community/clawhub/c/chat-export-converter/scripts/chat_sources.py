"""Readers for chat exports other than WhatsApp: Telegram Desktop (JSON), Slack workspace exports, Discord
(DiscordChatExporter JSON and Discord's own data package), Facebook Messenger and Instagram DMs (via meta_read).

Every reader returns chats: {"source", "title", "msgs", "media", "notes"}; msgs use the WhatsApp parser's shape
({"ts": naive local datetime, "sender": str|None for system lines, "text", "files", "omitted", "deleted", "edited"})
so the same HTML, PDF, CSV and Markdown writers serve every app. Standard library only.
"""
import csv
import io
import json
import re
from datetime import datetime, timezone

from meta_read import Export, threads

FILE_NOT_INCLUDED = "(File "  # "(File not included. ...)", "(File exceeds maximum size. ...)"
GONE = "Deleted account"


def _local(dt, tz):
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return (dt.astimezone(tz) if tz else dt.astimezone(timezone.utc)).replace(tzinfo=None)


def _epoch(x, tz):
    x = float(x)
    if x > 1e11:
        x /= 1000.0
    return _local(datetime.fromtimestamp(x, tz=timezone.utc), tz)


def _iso(s):
    """ISO date-times from any exporter: 'Z', a space for 'T', and 1-7 fraction digits (Python 3.9 wants 3 or 6)."""
    s = s.strip().replace("Z", "+00:00")
    s = re.sub(r"\.(\d+)", lambda m: "." + (m.group(1) + "000000")[:6], s, count=1)
    return datetime.fromisoformat(s)


def _msg(ts, sender, text, files=(), omitted=False, deleted=False, edited=False):
    return {"ts": ts, "sender": sender, "text": text or "", "files": list(files), "omitted": omitted,
            "deleted": deleted, "edited": edited}


def _media(ex, prefix=""):
    def get(name):
        n = ex.find((prefix + "/" + name) if prefix and not name.startswith(prefix) else name) or ex.find(name)
        return ex.read(n) if n else None
    return get


def _json(ex, name):
    try:
        return json.loads(ex.read(name).decode("utf-8-sig", "replace"))
    except ValueError:
        return None


# ---------- Telegram ----------

def _tg_text(m):
    ents = m.get("text_entities")
    if isinstance(ents, list) and ents:
        return "".join(e.get("text") or "" for e in ents if isinstance(e, dict))
    t = m.get("text", "")
    if isinstance(t, list):
        return "".join(x if isinstance(x, str) else (x or {}).get("text") or "" for x in t)
    return t or ""


def _tg_extra(m, call=False):
    """Polls, locations, contacts and call details, which Telegram keeps outside 'text'."""
    out = []
    p = m.get("poll")
    if isinstance(p, dict):
        out.append(f"[poll{' (closed)' if p.get('closed') else ''}] {p.get('question') or ''}")
        out += [f"- {a.get('text') or ''}: {a.get('voters') or 0} vote{'' if a.get('voters') == 1 else 's'}"
                for a in p.get("answers") or [] if isinstance(a, dict)]
    loc = m.get("location_information")
    if isinstance(loc, dict) or m.get("place_name"):
        where = ", ".join(x for x in (m.get("place_name"), m.get("address")) if x)
        ll = f"({loc.get('latitude')}, {loc.get('longitude')})" if isinstance(loc, dict) else ""
        out.append(" ".join(x for x in ("[location]", where, ll) if x))
    c = m.get("contact_information")
    if isinstance(c, dict):
        name = " ".join(x for x in (c.get("first_name"), c.get("last_name")) if x)
        out.append(" ".join(x for x in ("[contact]", name, c.get("phone_number")) if x))
    if call:  # elsewhere duration_seconds is a voice note's or video's length
        d = int(m.get("duration_seconds") or 0)
        out.append(", ".join(x for x in (f"{d // 60} min {d % 60} s" if d else "", m.get("discard_reason") or "") if x))
    return "\n".join(out)


ACTIONS = {"create_group": "created the group", "create_channel": "created the channel", "invite_members": "added",
           "remove_members": "removed", "join_group_by_link": "joined by link", "edit_group_title": "renamed the group to",
           "edit_group_photo": "changed the group photo", "pin_message": "pinned a message", "phone_call": "call",
           "migrate_to_supergroup": "upgraded the group"}


def _tg_chat(c, ex, folder):
    msgs, notes, missing = [], [], 0
    for m in c.get("messages") or []:
        try:
            ts = datetime.fromisoformat(m["date"])
        except (KeyError, ValueError, TypeError):
            continue
        if m.get("type") == "service":
            act = m.get("action") or ""
            what = ACTIONS.get(act, act.replace("_", " "))
            extra = ", ".join(x or GONE for x in m.get("members") or []) if act in ("invite_members", "remove_members") else \
                f"'{m['title']}'" if m.get("title") else ""
            call = _tg_extra(m, True) if act == "phone_call" else ""
            actor = m.get("actor") or (GONE if "actor" in m else "")
            msgs.append(_msg(ts, None, " ".join(x for x in (actor, what, extra, f"({call})" if call else "", _tg_text(m)) if x)))
            continue
        files, omitted = [], False
        for k in ("photo", "file", "thumbnail"):
            v = m.get(k)
            if not isinstance(v, str) or not v or (k == "thumbnail" and files):
                continue
            if v.startswith(FILE_NOT_INCLUDED):
                omitted, missing = True, missing + 1
            else:
                files.append(v)
        text = "\n".join(x for x in (_tg_extra(m), _tg_text(m)) if x)
        if m.get("forwarded_from"):
            text = f"[forwarded from {m['forwarded_from']}] " + text
        if m.get("sticker_emoji") and not text:
            text = m["sticker_emoji"]
        sender = m.get("from") or (GONE if "from" in m else m.get("actor") or "Unknown")
        msgs.append(_msg(ts, sender, text, files, omitted, edited=bool(m.get("edited"))))
    if missing:
        notes.append(f"{missing} attachment{'s' if missing != 1 else ''} not downloaded (Telegram's export size settings).")
    title = c.get("name") or ("Saved messages" if c.get("type") == "saved_messages" else "Telegram chat")
    return {"source": "Telegram", "title": f"Telegram: {title}", "msgs": msgs, "media": _media(ex, folder), "notes": notes}


def telegram(ex, tz=None):
    out = []
    for n in ex.names():
        if not n.lower().endswith("result.json"):
            continue
        d = _json(ex, n)
        if not isinstance(d, dict):
            continue
        folder = n.rsplit("/", 1)[0] if "/" in n else ""
        if isinstance(d.get("messages"), list):
            out.append(dict(_tg_chat(d, ex, folder), file=n))
        for key in ("chats", "left_chats"):
            for c in (d.get(key) or {}).get("list") or []:
                if isinstance(c, dict) and c.get("messages"):
                    out.append(dict(_tg_chat(c, ex, folder), file=n))
    return out


# ---------- Slack ----------

def _slack_text(t, users, chans):
    t = re.sub(r"<@([UW][A-Z0-9]+)(?:\|[^>]*)?>", lambda m: "@" + users.get(m.group(1), m.group(1)), t or "")
    t = re.sub(r"<#([CG][A-Z0-9]+)\|?([^>]*)>", lambda m: "#" + (m.group(2) or chans.get(m.group(1), m.group(1))), t)
    t = re.sub(r"<!(here|channel|everyone)[^>]*>", r"@\1", t)
    t = re.sub(r"<![^>|]*\|([^>]+)>", r"\1", t)  # <!subteam^ID|@team>, <!date^...|fallback>
    t = re.sub(r"<(?:mailto|tel):([^>|]+)\|([^>]+)>", lambda m: m.group(2) if m.group(2) == m.group(1) else f"{m.group(2)} ({m.group(1)})", t)
    t = re.sub(r"<(?:mailto|tel):([^>|]+)>", r"\1", t)
    t = re.sub(r"<(https?://[^|>]+)\|([^>]+)>", r"\2 (\1)", t)
    t = re.sub(r"<(https?://[^>]+)>", r"\1", t)
    return t.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")


def slack(ex, tz=None):
    names = ex.names()
    root = next((n.rsplit("/", 1)[0] if "/" in n else "" for n in names if n.endswith("users.json") or n.endswith("org_users.json")), None)
    if root is None:
        return []
    pre = root + "/" if root else ""
    users = {}
    for f in ("users.json", "org_users.json"):
        if pre + f in ex.files:
            for u in _json(ex, pre + f) or []:
                p = u.get("profile") or {}
                users[u["id"]] = p.get("display_name") or p.get("real_name") or u.get("real_name") or u.get("name") or u["id"]
    chans, titles = {}, {}
    for f, kind in (("channels.json", "#"), ("groups.json", "#"), ("dms.json", "dm"), ("mpims.json", "group dm")):
        for c in (_json(ex, pre + f) or []) if pre + f in ex.files else []:
            name = c.get("name") or c["id"]
            chans[c["id"]] = name
            if kind == "#":
                titles[name] = f"Slack: #{name}"
            else:
                who = ", ".join(users.get(m, m) for m in c.get("members") or [])
                titles[c.get("name") or c["id"]] = f"Slack {kind}: {who or name}"
                titles[c["id"]] = titles[c.get("name") or c["id"]]
    days = {}
    for n in names:
        m = re.fullmatch(re.escape(pre) + r"(.+)/(\d{4}-\d{2}-\d{2})\.json", n)
        if m:
            days.setdefault(m.group(1), []).append(n)
    out = []
    for folder, files in sorted(days.items()):
        msgs, linked = [], 0
        for n in sorted(files):
            for m in _json(ex, n) or []:
                if not isinstance(m, dict) or "ts" not in m:
                    continue
                ts = _epoch(m["ts"], tz)
                prof = m.get("user_profile") or {}
                sender = users.get(m.get("user")) or prof.get("display_name") or prof.get("real_name") or m.get("username") or m.get("bot_id") or "Unknown"
                text = _slack_text(m.get("text"), users, chans)
                st = m.get("subtype", "")
                if st in ("channel_join", "channel_leave", "channel_topic", "channel_purpose", "channel_name", "group_join", "channel_archive"):
                    msgs.append(_msg(ts, None, text))
                    continue
                if st in ("tombstone", "message_deleted"):
                    msgs.append(_msg(ts, None, "(deleted message)"))
                    continue
                if m.get("thread_ts") and m.get("thread_ts") != m.get("ts"):
                    text = "\u21b3 (thread reply) " + text
                fl = [f.get("url_private") or f.get("permalink") or f.get("name") or f.get("title") or "file"
                      for f in m.get("files") or [] if isinstance(f, dict)]
                linked += len(fl)
                rx = [f":{r.get('name')}: {r.get('count', len(r.get('users') or []))}" for r in m.get("reactions") or []]
                if rx:
                    text += "\n[" + "  ".join(rx) + "]"
                msgs.append(_msg(ts, sender, text, fl, edited=bool(m.get("edited"))))
        msgs.sort(key=lambda x: x["ts"])
        notes = [f"{linked} files are links back to Slack; exports don't contain the files themselves."] if linked else []
        out.append({"source": "Slack", "title": titles.get(folder, f"Slack: #{folder}"), "msgs": msgs,
                    "media": lambda n: None, "notes": notes})
    return out


# ---------- Discord ----------

def _dce(d, ex, n, tz):
    """DiscordChatExporter JSON: {guild, channel, messages[]}."""
    folder = n.rsplit("/", 1)[0] if "/" in n else ""
    msgs = []
    for m in d.get("messages") or []:
        try:
            ts = _local(_iso(m["timestamp"]), tz)
        except (KeyError, ValueError):
            continue
        a = m.get("author") or {}
        sender = a.get("nickname") or a.get("name") or "Unknown"
        if m.get("type") not in (None, "Default", "Reply"):
            msgs.append(_msg(ts, None, f"{sender}: {m.get('type')} {m.get('content', '')}".strip()))
            continue
        files = [x.get("url") or x.get("fileName") for x in m.get("attachments") or []]
        text = m.get("content") or ""
        for e in m.get("embeds") or []:
            if e.get("url") and e["url"] not in text:
                text += f"\n{e.get('title') or ''} {e['url']}".rstrip()
        rx = [f"{(r.get('emoji') or {}).get('name', '')} {r.get('count', '')}".strip() for r in m.get("reactions") or []]
        if rx:
            text += "\n[" + "  ".join(rx) + "]"
        if m.get("type") == "Reply":
            text = "\u21b3 (reply) " + text
        msgs.append(_msg(ts, sender, text, [f for f in files if f], edited=bool(m.get("timestampEdited"))))
    g, c = (d.get("guild") or {}).get("name", ""), (d.get("channel") or {}).get("name", "")
    title = f"Discord: {g} #{c}" if g and g != "Direct Messages" else f"Discord: {c or 'chat'}"
    return {"source": "Discord", "title": title, "msgs": msgs, "media": _media(ex, folder), "notes": [], "file": n}


def discord(ex, tz=None, me="Me"):
    out = []
    names = ex.names()
    idx = next((n for n in names if n.lower().endswith("messages/index.json")), None)
    index = _json(ex, idx) if idx else {}
    for n in names:
        low = n.lower()
        if low.endswith(".json") and not re.search(r"messages/c?\d+/", low):
            raw = ex.read(n)
            if b'"guild"' in raw[:4000] and b'"messages"' in raw:
                d = _json(ex, n)
                if isinstance(d, dict) and "channel" in d:
                    out.append(_dce(d, ex, n, tz))
            continue
        m = re.search(r"messages/c?(\d+)/messages\.(json|csv)$", low)
        if not m:
            continue
        cid = m.group(1)
        if low.endswith(".csv"):
            rows = list(csv.DictReader(io.StringIO(ex.read(n).decode("utf-8-sig", "replace"))))
        else:
            rows = _json(ex, n) or []
        msgs = []
        for r in rows:
            ts_raw = r.get("Timestamp") or r.get("timestamp") or ""
            try:
                ts = _local(_iso(ts_raw), tz)
            except ValueError:
                continue
            att = (r.get("Attachments") or "").split()
            msgs.append(_msg(ts, me, r.get("Contents") or r.get("contents") or "", att))
        msgs.sort(key=lambda x: x["ts"])
        name = (index or {}).get(cid) or f"channel {cid}"
        out.append({"source": "Discord", "title": f"Discord: {name}", "msgs": msgs, "media": lambda f: None, "file": n,
                    "notes": ["Discord's own data package holds only your messages, not the other people's."]})
    return out


# ---------- Messenger and Instagram DMs ----------

def messenger(ex, tz=None):
    out = []
    for t in threads(ex).values():
        msgs = []
        for m in t["messages"]:
            ts = _epoch(m["ts"], tz)
            text = m["text"]
            if m["link"] and m["link"] not in text:
                text = (text + "\n" + m["link"]).strip()
            if m["call"] is not None:
                text = (text + f" (call, {int(m['call'] or 0)} s)").strip()
            if m["reactions"]:
                text += "\n[" + "  ".join(m["reactions"]) + "]"
            msgs.append(_msg(ts, m["sender"], text, m["files"], deleted=m["unsent"]))
        src = "Instagram" if "instagram" in t["folder"].lower() or "your_instagram_activity" in t["folder"] else "Messenger"
        f = t["folder"] if t["folder"].lower().endswith(".json") else t["folder"] + "/message_1.json"
        out.append({"source": src, "title": f"{src}: {t['title']}", "msgs": msgs, "media": _media(ex), "notes": [], "file": f})
    return out


def read_all(paths, tz=None, me="Me", source="auto"):
    ex = Export(paths)
    found = []
    for name, fn in (("telegram", telegram), ("slack", slack), ("discord", discord), ("messenger", messenger)):
        if source not in ("auto", name):
            continue
        chats = fn(ex, tz, me) if name == "discord" else fn(ex, tz)
        found += [c for c in chats if c["msgs"]]
    return ex, found
