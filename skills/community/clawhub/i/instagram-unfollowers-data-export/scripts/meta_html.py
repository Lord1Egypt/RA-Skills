"""HTML pages and the Markdown report for meta_export.py. Pages are plain files that open offline in any browser."""
import html
import os
from datetime import datetime, timezone

CSS = """body{font:15px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#fafafa;color:#1f2933}
main{max-width:980px;margin:auto;padding:20px}h1{font-size:24px}h2{margin-top:32px;border-bottom:1px solid #ddd;padding-bottom:4px}
.cards{display:flex;flex-wrap:wrap;gap:10px}.card{background:#fff;border:1px solid #e3e3e3;border-radius:10px;padding:10px 14px;min-width:140px}
.card b{display:block;font-size:22px}table{border-collapse:collapse;width:100%;background:#fff}td,th{border-bottom:1px solid #eee;padding:5px 8px;text-align:left}
details{margin:8px 0}summary{cursor:pointer;font-weight:600}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:12px}
.post{background:#fff;border:1px solid #e3e3e3;border-radius:10px;overflow:hidden}.post img,.post video{width:100%;display:block}
.post p{margin:6px 10px;white-space:pre-wrap}.muted{color:#6b7280;font-size:13px}.msg{max-width:72%;margin:6px 0;padding:7px 11px;border-radius:12px;
background:#fff;border:1px solid #e5e7eb;white-space:pre-wrap}.me{margin-left:auto;background:#e0f2fe;border-color:#bae6fd}.row{display:flex}
.day{text-align:center;color:#6b7280;margin:16px 0 6px;font-size:13px}.msg img,.msg video{max-width:260px;display:block;margin-top:4px;border-radius:8px}"""

E = html.escape
TITLES = {"not_following_back": "Not following you back", "fans": "Follow you, you don't follow back", "mutuals": "Mutuals",
          "followers": "Followers", "following": "Following", "close_friends": "Close friends", "blocked": "Blocked",
          "requests_sent": "Follow requests you sent (pending)", "requests_received": "Follow requests you received",
          "recently_unfollowed": "Accounts you recently unfollowed", "restricted": "Restricted", "hide_story_from": "Story hidden from",
          "friends": "Friends", "removed_friends": "Friends you removed", "friend_requests_sent": "Friend requests sent",
          "friend_requests_received": "Friend requests received", "fb_following": "Following", "fb_followers": "Followers"}
DATE_COL = {  # what the date beside each person means, by list (CSV column name)
    "followers": "followed_you_on", "fans": "followed_you_on", "fb_followers": "followed_you_on",
    "following": "you_followed_on", "not_following_back": "you_followed_on", "mutuals": "you_followed_on",
    "fb_following": "you_followed_on", "friends": "friends_since", "requests_sent": "requested_on",
    "requests_received": "requested_on", "recently_unfollowed": "unfollowed_on", "removed_friends": "removed_on",
    "blocked": "blocked_on", "close_friends": "added_on"}
IMG = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic")
VID = (".mp4", ".mov", ".webm")


def _d(dt, tz, t=True):
    if not dt:
        return ""
    if tz:
        dt = dt.astimezone(tz)
    return dt.strftime("%d %b %Y %H:%M" if t else "%d %b %Y")


def _page(title, body, depth=0):
    return (f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>{E(title)}</title><style>{CSS}</style></head><body><main>{body}</main></body></html>")


def _people_table(d, site, tz=None, lst=""):
    rows = []
    for k in sorted(d):
        p = d[k]
        url = p["url"] or (f"https://www.instagram.com/{p['username']}/" if site == "instagram" and p["username"] else "")
        who = E(p["username"] or p["name"])
        cell = f"<a href='{E(url)}'>{who}</a>" if url else who
        since = _d(p["when"], tz, False)
        rows.append(f"<tr><td>{cell}</td><td>{E(p['name']) if p['username'] else ''}</td><td>{since}</td></tr>")
    if not rows:
        return "<p class='muted'>None.</p>"
    col = DATE_COL.get(lst, "date").replace("_", " ").capitalize()
    return f"<table><tr><th>Account</th><th>Name</th><th>{col}</th></tr>" + "".join(rows) + "</table>"


def _media_tag(uri, media, prefix=""):
    rel = media.get(uri)
    if not rel:
        return f"<p class='muted'>[{E(uri.rsplit('/', 1)[-1])} not in the export]</p>" if uri else ""
    src = E(prefix + rel)
    low = rel.lower()
    if low.endswith(IMG):
        return f"<a href='{src}'><img loading='lazy' src='{src}' alt=''></a>"
    if low.endswith(VID):
        return f"<video controls preload='none' src='{src}'></video>"
    if low.endswith((".m4a", ".mp3", ".aac", ".ogg", ".opus", ".wav")):
        return f"<audio controls src='{src}'></audio>"
    return f"<a href='{src}'>{E(rel.rsplit('/', 1)[-1])}</a>"


def write_all(out, page, media, me):
    site, tz = page["site"], page["tz"]
    b = [f"<h1>{'Instagram' if site == 'instagram' else 'Facebook'} export</h1>"]
    cards = []
    for k, d in page["derived"].items():
        cards.append(f"<div class='card'><b>{len(d)}</b>{E(TITLES[k])}</div>")
    for k in ("followers", "following", "friends"):
        if k in page["lists"]:
            cards.append(f"<div class='card'><b>{len(page['lists'][k])}</b>{E(TITLES[k])}</div>")
    if page["posts"]:
        cards.append(f"<div class='card'><b>{len(page['posts'])}</b>Posts</div>")
    if page["threads"]:
        cards.append(f"<div class='card'><b>{len(page['threads'])}</b>Conversations</div>")
    b.append("<div class='cards'>" + "".join(cards) + "</div>")
    for k, d in page["derived"].items():
        b.append(f"<h2>{E(TITLES[k])} ({len(d)})</h2>" + _people_table(d, site, tz, k))
    if page["changes"]:
        b.append("<h2>Changes since the earlier export</h2>")
        for k, c in page["changes"].items():
            t = TITLES.get(k, k)
            b.append(f"<details open><summary>{E(t)}: {len(c['added'])} new, {len(c['gone'])} gone</summary>"
                     f"<h3>New</h3>{_people_table(c['added'], site, tz, k)}<h3>Gone</h3>{_people_table(c['gone'], site, tz, k)}</details>")
    if page["lists"]:
        b.append("<h2>All lists</h2>")
        for k, d in sorted(page["lists"].items()):
            b.append(f"<details><summary>{E(TITLES.get(k, k))} ({len(d)})</summary>{_people_table(d, site, tz, k)}</details>")
    if page["posts"]:
        b.append(f"<h2>Posts ({len(page['posts'])})</h2><div class='grid'>")
        for p in reversed(page["posts"]):
            tags = "".join(_media_tag(u, media) for u in p["media"][:4])
            extra = f" (+{len(p['media']) - 4} more)" if len(p["media"]) > 4 else ""
            link = f"<p><a href='{E(p['link'])}'>{E(p['link'])}</a></p>" if p["link"] else ""
            b.append(f"<div class='post'>{tags}<p class='muted'>{_d(p['when'], tz)} · {E(p['kind'])}{extra}"
                     f"{' · ' + E(p['place']) if p['place'] else ''}</p><p>{E(p['text'])}</p>{link}</div>")
        b.append("</div>")
    if page["threads"]:
        b.append(f"<h2>Messages ({len(page['threads'])} conversations)</h2><table><tr><th>Conversation</th><th>Messages</th><th>Last</th></tr>")
        for t in page["threads"]:
            last = t["messages"][-1]["ts"] if t["messages"] else 0
            ld = datetime.fromtimestamp(last, tz=timezone.utc) if last else None
            b.append(f"<tr><td><a href='messages/{E(t['slug'])}.html'>{E(t['title'])}</a></td><td>{len(t['messages'])}</td><td>{_d(ld, tz, False)}</td></tr>")
            _thread(out, t, media, me, tz)
        b.append("</table>")
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(_page("Export", "".join(b)))


def _thread(out, t, media, me, tz):
    os.makedirs(os.path.join(out, "messages"), exist_ok=True)
    b = [f"<p><a href='../index.html'>&larr; All</a></p><h1>{E(t['title'])}</h1>",
         f"<p class='muted'>{E(', '.join(t['participants']))} · {len(t['messages'])} messages</p>"]
    day = None
    mine = (me or "").strip().lower()
    for m in t["messages"]:
        dt = datetime.fromtimestamp(m["ts"], tz=timezone.utc)
        if tz:
            dt = dt.astimezone(tz)
        if dt.date() != day:
            day = dt.date()
            b.append(f"<div class='day'>{dt.strftime('%A %d %B %Y')}</div>")
        cls = "msg me" if mine and m["sender"].strip().lower() == mine else "msg"
        body = "<i>(unsent)</i>" if m["unsent"] else E(m["text"])
        if m["call"] is not None:
            body += f" <span class='muted'>(call, {int(m['call'] or 0)} s)</span>"
        files = "".join(_media_tag(u, media, "../") for u in m["files"])
        link = f"<br><a href='{E(m['link'])}'>{E(m['link'])}</a>" if m["link"] else ""
        rx = f"<br><span class='muted'>{E(' · '.join(m['reactions']))}</span>" if m["reactions"] else ""
        b.append(f"<div class='row'><div class='{cls}'><span class='muted'>{E(m['sender'])} · {dt.strftime('%H:%M')}</span><br>"
                 f"{body}{files}{link}{rx}</div></div>")
    with open(os.path.join(out, "messages", t["slug"] + ".html"), "w", encoding="utf-8") as f:
        f.write(_page(t["title"], "".join(b)))


def write_report(out, rep):
    cmp = rep.get("compare_sources")
    L = [f"# {rep['site'].title()} export report", "", f"Read {rep['files']} files from: {', '.join(rep['sources'])}"
         + (f"; compared with the earlier export ({rep['compare_files']} files): {', '.join(cmp)}." if cmp else "."), ""]
    if rep["derived"]:
        L += ["## Follow check", ""]
        for k, n in rep["derived"].items():
            L.append(f"- {TITLES[k]}: {n}")
        L.append("")
    if rep["lists"]:
        L += ["## Lists found", ""] + [f"- {TITLES.get(k, k)}: {n}" for k, n in sorted(rep["lists"].items())] + [""]
    if rep["changes"]:
        L += ["## Changes since the earlier export", ""]
        for k, c in rep["changes"].items():
            L.append(f"- {TITLES.get(k, k)}: {c['added']} new, {c['gone']} gone")
        L.append("")
    other = [(k, rep[k]) for k in ("posts", "comments", "likes", "threads", "messages", "media_copied") if k in rep]
    if other:
        L += ["## Content", ""] + [f"- {k.replace('_', ' ')}: {v}" for k, v in other] + [""]
    L += ["## Read before acting on the lists", "",
          "- The lists are as of the day the export was made, not today.",
          "- An account that changed its username shows under the old name in one list and the new one in the other, "
          "so it can look like it doesn't follow back. Deactivated or deleted accounts can also be missing from one list. "
          "Open the profile before unfollowing anyone.",
          "- A 'lost follower' between two exports may have unfollowed, blocked you, or deactivated their account; "
          "the export can't tell these apart.", ""]
    if rep["notes"]:
        L += ["## Notes", ""] + [f"- {n}" for n in rep["notes"]] + [""]
    with open(os.path.join(out, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))
