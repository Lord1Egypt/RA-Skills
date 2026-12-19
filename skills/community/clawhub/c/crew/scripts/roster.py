"""The roster: every group crew has opened on this machine and every member it has had.

It lives outside the projects, in ~/.config/crew/: roster.json (the record), roster/
(handover cards and exported conversations) and trash/ (what was deleted from the
roster, kept for a while). A project's .crew.json stays the source for the members it
has now; the roster mirrors it on every change, and keeps what the project no longer
holds, so a member taken down, or a folder moved or deleted, can still be looked up.

Deleting from the roster never touches a project. An entry the roster alone holds is
taken out; one that a project still lists is hidden, until it is seen running again or
its conversation changes. What the entry left behind moves to trash/.
"""
import contextlib
import copy
import fcntl
import json
import os
import re
import shutil
import time
import uuid

FILE, KEEP, TRASH = "roster.json", "roster", "trash"
STATE = ".crew.json"
TRASH_DAYS = 30


class Error(Exception):
    pass


def home():
    return os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "crew")


def load():
    """The roster; Error when the file is there but unreadable (never overwrite that)."""
    p = os.path.join(home(), FILE)
    if not os.path.exists(p):
        return {"version": 1, "groups": {}}
    try:
        with open(p, encoding="utf-8") as f:
            book = json.load(f)
        book["groups"].items()
    except (OSError, ValueError, KeyError, AttributeError) as e:
        raise Error("通讯录 %s 读不了：%s" % (p, e))
    return book


@contextlib.contextmanager
def edit():
    """The roster, written back on exit unless nothing changed."""
    os.makedirs(home(), exist_ok=True)
    with open(os.path.join(home(), "roster.lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        book = load()
        before = json.dumps(book, sort_keys=True)
        yield book
        if json.dumps(book, sort_keys=True) != before:
            p = os.path.join(home(), FILE)
            with open(p + ".tmp", "w", encoding="utf-8") as f:
                json.dump(book, f, ensure_ascii=False, indent=1)
                f.write("\n")
            os.replace(p + ".tmp", p)


def _same(a, b):
    return os.path.realpath(a) == os.path.realpath(b)


def _file_id(d):
    try:
        with open(os.path.join(d, STATE)) as f:
            return json.load(f).get("id")
    except (OSError, ValueError, AttributeError):
        return None


def _main_sid(members):
    return next((m.get("session_id") for m in members or [] if m.get("name") == "main"), None)


def group_id(d, state):
    """The id of the group at folder d. Its own, unless another folder still holds a
    group with that id (this one is a copy). Without one: the id on record for this
    folder, or for the same main conversation when that group's folder has gone (it
    was moved here); else a new one."""
    groups = load()["groups"]
    gid = state.get("id")
    if gid:
        g = groups.get(gid)
        if not g or _same(g["dir"], d) or _file_id(g["dir"]) != gid:
            return gid
    else:
        for g in groups.values():
            if _same(g["dir"], d):
                return g["id"]
        sid = _main_sid(state.get("members"))
        for g in groups.values():
            if sid and _main_sid(g.get("members")) == sid and g.get("name") == state.get("group") \
                    and not os.path.exists(os.path.join(g["dir"], STATE)):
                return g["id"]
    return uuid.uuid4().hex[:12]


def sync(d, state):
    """Mirror the group's current state into the roster."""
    gid = state.get("id") or group_id(d, state)
    with edit() as book:
        g = book["groups"].setdefault(gid, {"id": gid})
        new = {"name": state.get("group"), "dir": os.path.abspath(d),
               "members": copy.deepcopy(state.get("members") or []),
               "retired": copy.deepcopy(state.get("retired") or [])}
        if any(g.get(k) != v for k, v in new.items()):
            g.update(new, seen=time.strftime("%Y-%m-%d %H:%M"))
            g.pop("source", None)
        now = {m["name"]: m.get("session_id") or "" for k in ("members", "retired")
               for m in new[k]}
        hidden = {n: sid for n, sid in (g.get("hidden") or {}).items() if now.get(n) == sid}
        if hidden != (g.get("hidden") or {}):
            g["hidden"] = hidden  # a name taken by a new conversation is a new entry
    return gid


def add_history(d, name, members, gid=None):
    """Record members known only from old conversations (the group file no longer lists
    them, or is gone with its folder). They are kept apart from what sync mirrors, so a
    later change to the group does not drop them. Returns the group's id."""
    with edit() as book:
        g = book["groups"].get(gid) if gid else next(
            (x for x in book["groups"].values() if _same(x["dir"], d)), None)
        if not g:
            gid = gid or uuid.uuid4().hex[:12]
            g = book["groups"][gid] = {"id": gid, "name": name, "dir": os.path.abspath(d),
                                       "members": [], "retired": [],
                                       "source": "history", "seen": time.strftime("%Y-%m-%d %H:%M")}
        known = {m["name"] for m in g.get("members", []) + g.get("retired", [])}
        old = {m["name"]: m for m in g.get("history", [])}
        for m in members:
            if m["name"] not in known:
                old[m["name"]] = dict(old.get(m["name"], {}), **dict(m, why="history"))
        g["history"] = list(old.values())
        return g["id"]


def keep(gid, name):
    """Folder holding what a member leaves behind (card, archived conversation)."""
    p = kept(gid, name)
    os.makedirs(p, exist_ok=True)
    return p


def kept(gid, name):
    """The folder holding what one member left behind. Refuses an id or a name that is
    not a plain word, so nothing outside the store is ever moved or removed."""
    for part in (gid, name):
        if not re.fullmatch(r"[\w-]+", part or ""):
            raise Error("通讯录里的组或成员名称不对：%r。" % (part,))
    return os.path.join(home(), KEEP, gid, name)


def archive_path(gid, name, sid):
    """Where the export of conversation sid of this member is kept."""
    return os.path.join(kept(gid, name), "conversation-%s.md" % re.sub(r"[^\w-]", "", sid)[:8])


def everyone(book=None):
    """(group, member) for every member on record: present, gone, known from history;
    not those deleted from the roster."""
    for g in (book or load())["groups"].values():
        hidden = g.get("hidden") or {}
        for k in ("members", "retired", "history"):
            for m in g.get(k) or []:
                if k == "history" or hidden.get(m["name"]) != (m.get("session_id") or ""):
                    yield g, m


def drop_kept(gid, name):
    shutil.rmtree(kept(gid, name), ignore_errors=True)


def find(key):
    """Groups matching an id, a name or a folder."""
    groups = load()["groups"].values()
    hits = [g for g in groups if key in (g["id"], g.get("name"))]
    return hits or [g for g in groups if _same(g["dir"], os.path.expanduser(key))]


def delete(gid, name=None, up=lambda g, m: False):
    """Take a member, or with no name every member of a group, out of the roster, except
    those `up` says are running. An entry only the roster holds is removed; one its
    project still lists is hidden (see the module note). What each left behind moves to
    the trash with a record to restore from. {"id", "deleted": [names], "running": [names]},
    id None when nothing was deleted."""
    tid = "%s-%s" % (time.strftime("%Y%m%d-%H%M%S"), uuid.uuid4().hex[:6])
    with edit() as book:
        g = book["groups"].get(gid)
        if not g:
            raise Error("通讯录里没有这个组。")
        hidden = g.get("hidden") or {}
        there = [(k, m) for k in ("members", "retired", "history") for m in g.get(k) or []
                 if hidden.get(m["name"]) != (m.get("session_id") or "") or k == "history"]
        if name is not None:
            there = [(k, m) for k, m in there if m["name"] == name]
            if not there:
                raise Error("%s 里没有 %s。" % (g.get("name"), name))
        running = [m["name"] for k, m in there if k == "members" and up(g, m)]
        gone = [(k, m) for k, m in there if m["name"] not in running]
        if not gone:
            return {"id": None, "deleted": [], "running": running}
        entries = []
        for k, m in gone:
            if k == "history":
                g["history"].remove(m)
                entries.append({"kind": "history", "name": m["name"], "record": m})
            else:
                g.setdefault("hidden", {})[m["name"]] = m.get("session_id") or ""
                entries.append({"kind": "hidden", "name": m["name"], "sid": m.get("session_id") or ""})
        dropped = g.get("source") == "history" and not any(g.get(k) for k in ("members", "retired", "history"))
        if dropped:
            del book["groups"][gid]
        box = os.path.join(home(), TRASH, tid)
        os.makedirs(os.path.join(box, "files"))
        for e in entries:
            src = kept(gid, e["name"])
            if os.path.isdir(src) and not os.path.exists(os.path.join(box, "files", e["name"])):
                shutil.move(src, os.path.join(box, "files", e["name"]))
        try:
            os.rmdir(os.path.join(home(), KEEP, gid))  # only if nothing is left in it
        except OSError:
            pass
        with open(os.path.join(box, "record.json"), "w", encoding="utf-8") as f:
            json.dump({"id": tid, "at": time.strftime("%Y-%m-%d %H:%M"), "gid": gid, "whole": name is None,
                       "group": {k: g.get(k) for k in ("id", "name", "dir", "source", "seen")},
                       "group_dropped": dropped, "entries": entries}, f, ensure_ascii=False, indent=1)
    return {"id": tid, "deleted": [e["name"] for e in entries], "running": running}


def _trashed(tid):
    if not re.fullmatch(r"[\w-]+", tid or ""):
        raise Error("没有这条删除记录。")
    box = os.path.join(home(), TRASH, tid)
    try:
        with open(os.path.join(box, "record.json"), encoding="utf-8") as f:
            return box, json.load(f)
    except (OSError, ValueError):
        raise Error("没有这条删除记录（回收站只保留 %d 天）。" % TRASH_DAYS)


def restore(tid):
    """Undo one delete. {"group", "restored": [names]}."""
    box, rec = _trashed(tid)
    gid = rec["gid"]
    with edit() as book:
        g = book["groups"].get(gid)
        if not g:
            g = book["groups"][gid] = dict(rec["group"], members=[], retired=[], history=[])
        for e in rec["entries"]:
            if e["kind"] == "history":
                if not any(m["name"] == e["name"] for k in ("members", "retired", "history") for m in g.get(k) or []):
                    g.setdefault("history", []).append(e["record"])
            elif (g.get("hidden") or {}).get(e["name"]) == e["sid"]:
                del g["hidden"][e["name"]]
            dst = kept(gid, e["name"])
            src = os.path.join(box, "files", e["name"])
            if os.path.isdir(src) and not os.path.exists(dst):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.move(src, dst)
    shutil.rmtree(box, ignore_errors=True)
    return {"group": rec["group"].get("name"), "restored": [e["name"] for e in rec["entries"]]}


def trash():
    """What was deleted and can still be restored, newest first; older than TRASH_DAYS
    is cleared here."""
    root, out = os.path.join(home(), TRASH), []
    try:
        names = sorted(os.listdir(root), reverse=True)
    except OSError:
        return out
    for tid in names:
        box = os.path.join(root, tid)
        try:
            if time.time() - os.path.getmtime(os.path.join(box, "record.json")) > TRASH_DAYS * 86400:
                shutil.rmtree(box, ignore_errors=True)
                continue
            rec = _trashed(tid)[1]
        except (OSError, Error):
            continue
        names_ = [e["name"] for e in rec["entries"]]
        out.append({"id": tid, "at": rec["at"], "group": rec["group"].get("name"), "names": names_,
                    "what": "%s 整组（%d 个）" % (rec["group"].get("name"), len(names_)) if rec.get("whole")
                    else "%s / %s" % (rec["group"].get("name"), names_[0])})
    return out


def scan(roots, depth=4):
    """Folders under `roots` that hold a group file."""
    skip = {"node_modules", ".git", "Library", ".Trash", ".venv", "venv", "__pycache__"}
    found = []
    for root in roots:
        root = os.path.abspath(os.path.expanduser(root))
        for cur, dirs, names in os.walk(root):
            if STATE in names:
                found.append(cur)
            deep = cur[len(root):].count(os.sep) >= depth
            dirs[:] = [] if deep else [x for x in dirs if x not in skip and not x.startswith(".")]
    return found


# ---------- what to show ----------

WHY = {"retired": "已退役", "removed": "已移除", "history": "历史补登"}


def view(book, live, running, has_log):
    """Groups and members as shown by `roster`: live(session) says whether a tmux
    session is open, running(member) whether a main outside tmux is still up,
    has_log(member) whether its CLI still holds the conversation. Entries deleted from
    the roster are left out unless they are running; so is a group with nothing to show."""
    out = []
    for g in sorted(book["groups"].values(), key=lambda g: (g.get("seen") or "", g.get("name") or ""),
                    reverse=True):
        there, hidden = os.path.isdir(g["dir"]), g.get("hidden") or {}

        def gone(m):
            return hidden.get(m["name"]) == (m.get("session_id") or "")
        rows = []
        for m in g.get("members") or []:
            up = there and (live(m["session"]) or (m["name"] == "main" and running(m)))
            if up or not gone(m):
                rows.append(_row(m, "在线" if up else "离线", has_log, up, g["id"]))
        for m in g.get("retired") or []:
            if not gone(m):
                rows.append(_row(m, WHY.get(m.get("why"), "已退役"), has_log, False, g["id"]))
        for m in g.get("history") or []:
            rows.append(_row(m, WHY.get(m.get("why"), "已退役"), has_log, False, g["id"]))
        if rows:
            out.append({"id": g["id"], "name": g.get("name"), "dir": g["dir"], "seen": g.get("seen"),
                        "folder": "在" if there else "不在了",
                        "group_file": os.path.exists(os.path.join(g["dir"], STATE)),
                        "from_history": g.get("source") == "history", "members": rows})
    return out


def _row(m, state, has_log, up, gid):
    card = m.get("card") if isinstance(m.get("card"), str) else None
    sid, gone = m.get("session_id"), state not in ("在线", "离线")
    archive = m.get("archive")
    if not (archive and os.path.exists(archive)):
        archive = archive_path(gid, m["name"], sid) if sid else None
    archive = archive if archive and os.path.exists(archive) else None
    if archive and gone:
        record = "已归档"
    elif (sid and has_log(m)) or (up and not sid):
        # running without an id: its CLI is writing the log; the id is noted on save
        record = "在 CLI 里，已备份" if archive else "在 CLI 里"
    else:
        record = "已归档" if archive else "没有了" if sid else "未记录"
    return {"name": m["name"], "role": m.get("role") or "", "agent": m["agent"],
            "model": m.get("model"), "effort": m.get("effort"), "state": state,
            "session_id": m.get("session_id"), "record": record, "url": None,
            "card": card if card and os.path.exists(card) else None,
            "archive": archive, "left": m.get("left") or ("?" if gone else ""),
            "review_of": (m.get("review") or {}).get("of")}


def text(groups):
    """Markdown, one table per group."""
    out = []
    for g in groups:
        note = "" if g["folder"] == "在" else "（目录不在了）"
        out += ["", "**%s**（%s）%s" % (g["name"], g["dir"], note), "",
                "| 成员 | 职责 | CLI · 模型 | 状态 | 对话记录 | 交接卡 |", "|---|---|---|---|---|---|"]
        for r in g["members"]:
            who = r["name"] + ("（审阅 %s）" % r["review_of"] if r["review_of"] else "")
            out.append("| %s |" % " | ".join(_cell(x) for x in (
                who, r["role"], "%s · %s" % (r["agent"], r["model"] or "—"),
                r["state"] + ("（%s）" % r["left"][:10] if len(r["left"] or "") > 1 else ""), r["record"],
                "有" if r["card"] else "")))
    return "\n".join(out).strip() + "\n"


def _cell(s):
    return " ".join(str(s or "").split()).replace("|", "\\|") or "—"
