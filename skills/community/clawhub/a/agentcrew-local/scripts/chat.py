"""Cross-conversation chat bus, AI chatroom mentions (@all / @member), and CLI session continuity.

Standard library only.
"""

import json
import re
import time


def _atomic(db):
    from budget import atomic

    return atomic(db)


def migrate(db):
    with _atomic(db):
        db.execute(
            """CREATE TABLE IF NOT EXISTS chat_messages(
                seq INTEGER PRIMARY KEY AUTOINCREMENT,
                ts INT NOT NULL,
                channel TEXT NOT NULL DEFAULT 'general',
                sender TEXT NOT NULL,
                recipient TEXT DEFAULT '',
                task_id TEXT DEFAULT '',
                reply_to INT,
                body TEXT NOT NULL
            )"""
        )
        db.execute(
            "CREATE INDEX IF NOT EXISTS idx_chat_channel ON chat_messages(channel, seq)"
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS agent_sessions(
                session_key TEXT PRIMARY KEY,
                agent TEXT NOT NULL,
                remote_id TEXT DEFAULT '',
                updated_ts INT NOT NULL,
                summary TEXT DEFAULT ''
            )"""
        )


def _valid_name(val, label, allow_empty=False, allow_csv=False):
    s = (val or "").strip()
    if not s and allow_empty:
        return ""
    if allow_csv:
        parts = [p.strip() for p in s.split(",") if p.strip()]
        if not parts or len(s) > 240:
            raise ValueError(f"Invalid {label}")
        for p in parts:
            if not re.fullmatch(r"[A-Za-z0-9_.:@-]{1,48}", p):
                raise ValueError(f"Invalid {label}")
        return ",".join(dict.fromkeys(parts))
    if not re.fullmatch(r"[A-Za-z0-9_.:@-]{1,48}", s):
        raise ValueError(f"Invalid {label}")
    return s


def excluded(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='room_exclusions'").fetchone():
        return set()
    return {row[0] for row in db.execute("SELECT name FROM room_exclusions")}


def membership(db, name, restore=False):
    if not db.execute("SELECT 1 FROM members WHERE name=?", (name,)).fetchone():
        raise ValueError("没有找到这位成员")
    with _atomic(db):
        db.execute("CREATE TABLE IF NOT EXISTS room_exclusions(name TEXT PRIMARY KEY REFERENCES members(name) ON DELETE CASCADE)")
        from room_context import changed
        if (name in excluded(db)) == restore:
            changed(db,name)
        if restore:
            db.execute("DELETE FROM room_exclusions WHERE name=?", (name,))
        else:
            db.execute("INSERT OR IGNORE INTO room_exclusions VALUES(?)", (name,))
    return {"restored" if restore else "removed": name, "excluded": sorted(excluded(db))}


def _load_members(db):
    if not db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='members'"
    ).fetchone():
        return []
    import members as _m

    hidden = excluded(db)
    return [m for m in _m.list_all(db) if m["name"] not in hidden]


def parse_mentions(body, members_list):
    """Parse @all / @所有人 / @<display> / @<member> / @<tool> mentions from chat text."""
    text = (body or "").replace("＠", "@")
    if re.search(r"(?:^|[\s,，。:：;；(（])@(?:all|所有人|全体成员)(?=$|[\s,，。:：;；)）!！?？])", text, re.I) or "@所有人" in text or "@全体成员" in text:
        return {
            "all": True,
            "targets": [m["name"] for m in members_list],
            "recipient": "all",
        }
    tag_pairs = []
    for m in members_list:
        for key in (m.get("mention"), m.get("display"), m.get("title"), m.get("name")):
            k = (key or "").strip()
            if k:
                tag_pairs.append((k, m["name"]))
    tag_pairs.sort(key=lambda x: len(x[0]), reverse=True)
    found_pos = {}
    lower_text = text.lower()
    for tag, mname in tag_pairs:
        needle = "@" + tag.lower()
        idx = lower_text.find(needle)
        if idx != -1:
            after = lower_text[idx + len(needle) : idx + len(needle) + 1]
            # Avoid partial ASCII prefix collision (e.g. @qa matching @qa_free)
            if tag.isascii() and after and re.match(r"[a-z0-9_-]", after):
                continue
            if mname not in found_pos or idx < found_pos[mname]:
                found_pos[mname] = idx
    targets = [m for m, _ in sorted(found_pos.items(), key=lambda kv: kv[1])]
    # 2. Match @tool fallback
    by_tool = {}
    for m in members_list:
        tool = m["tool"].lower()
        for alias in (("workbuddy","codebuddy") if tool in ("workbuddy","codebuddy") else (tool,)):
            by_tool.setdefault(alias, []).append(m["name"])
    for tok in re.findall(r"@([A-Za-z0-9_.-]{1,48})", text):
        low = tok.lower()
        if low in by_tool:
            for name in by_tool[low]:
                if name not in targets:
                    targets.append(name)
    return {
        "all": False,
        "targets": targets,
        "recipient": ",".join(targets) if targets else "",
    }


def _recipient_matches(recipient_field, member_name):
    rec = (recipient_field or "").strip()
    if not rec:
        return False
    if rec == "all":
        return True
    return member_name in [p.strip() for p in rec.split(",") if p.strip()]


def post(
    db,
    body,
    sender="supervisor",
    channel="general",
    recipient="",
    task_id="",
    reply_to=None,
):
    migrate(db)
    ch = _valid_name(channel or "general", "channel")
    if ch.lower()=="room" and ch!="room": raise ValueError("Use canonical room channel")
    text = (body or "") if ch=="room" else (body or "").strip()
    cap = 65536 if ch=="room" and sender not in ("supervisor","system") else 2000
    if not isinstance(text,str) or not text.strip() or len(text)>cap:
        raise ValueError(f"Chat message must be 1..{cap} chars")
    if ch=="room" and task_id: raise ValueError("群聊不能关联项目任务")
    who = _valid_name(sender or "supervisor", "sender")
    if who.casefold()=="dot":
        raise ValueError("Dot messages require the dedicated local bridge; sender impersonation rejected")
    members_list = _load_members(db)
    resolved = parse_mentions(text, members_list)
    raw_rec = (recipient or "").strip()
    if raw_rec in ("@all", "@所有人", "所有人", "全体成员"):
        raw_rec = "all"
    elif raw_rec.startswith("@"):
        raw_rec = raw_rec[1:]
    if not raw_rec and resolved["recipient"]:
        raw_rec = resolved["recipient"]
    dest = _valid_name(raw_rec, "recipient", allow_empty=True, allow_csv=True)
    tid = _valid_name(task_id, "task_id", allow_empty=True)
    with _atomic(db):
        if reply_to is not None:
            parent = db.execute(
                "SELECT seq, channel FROM chat_messages WHERE seq=?", (reply_to,)
            ).fetchone()
            if not parent:
                raise ValueError("Reply target message not found")
            if not channel:
                ch = parent["channel"]
            if (ch=="room") != (parent["channel"]=="room"):
                raise ValueError("群聊与项目不得跨频道引用")
        cur = db.execute(
            """INSERT INTO chat_messages(ts,channel,sender,recipient,task_id,reply_to,body)
               VALUES(?,?,?,?,?,?,?)""",
            (int(time.time()), ch, who, dest, tid, reply_to, text),
        )
        row = dict(
            db.execute(
                "SELECT * FROM chat_messages WHERE seq=?", (cur.lastrowid,)
            ).fetchone()
        )
        # New room mentions only; do not route other channels or historical messages to Dot.
        if ch=="room" and who=="supervisor" and dest and "dot" not in excluded(db):
            import dotbridge
            row["dot_pending"] = dotbridge.queue_request(db,row)
    if dest == "all":
        row["resolved_targets"] = [m["name"] for m in members_list]
    elif dest:
        row["resolved_targets"] = [p.strip() for p in dest.split(",") if p.strip()]
    else:
        row["resolved_targets"] = []
    return row


def read(db, channel=None, recipient=None, task_id=None, since=0, limit=50):
    migrate(db)
    if type(limit) is not int or not 1 <= limit <= 200:
        raise ValueError("Limit must be 1..200")
    if type(since) is not int or since < 0:
        raise ValueError("Invalid sequence cursor")
    clauses = ["seq > ?"]
    params = [since]
    if channel:
        clauses.append("channel = ?")
        params.append(_valid_name(channel, "channel"))
    if task_id:
        clauses.append("task_id = ?")
        params.append(_valid_name(task_id, "task_id"))
    where = " AND ".join(clauses)
    rows = [
        dict(r)
        for r in db.execute(
            f"SELECT * FROM chat_messages WHERE {where} ORDER BY seq DESC LIMIT ?",
            (*params, 200 if recipient else limit),
        )
    ]
    if recipient:
        rec = _valid_name(recipient, "recipient")
        rows = [
            r
            for r in rows
            if not r["recipient"] or _recipient_matches(r["recipient"], rec)
        ][:limit]
    rows.reverse()
    return rows


def channels(db):
    migrate(db)
    rows = [
        dict(r)
        for r in db.execute(
            """SELECT channel, count(*) AS count, max(ts) AS last_ts, max(seq) AS last_seq
               FROM chat_messages GROUP BY channel ORDER BY last_seq DESC"""
        )
    ]
    known = {r["channel"] for r in rows}
    for default_ch in ("room", "general", "handoff"):
        if default_ch not in known:
            rows.append(
                {"channel": default_ch, "count": 0, "last_ts": 0, "last_seq": 0}
            )
    return rows


def context_for_job(db, agent, task_id, session_key="", max_chars=900):
    migrate(db)
    if max_chars <= 0:
        return []
    clauses = [
        "(task_id = ? AND task_id != '')",
        "recipient = ?",
        "recipient = 'all'",
        "channel = 'handoff'",
    ]
    params = [task_id, agent]
    if session_key:
        clauses.append("channel = ?")
        params.append(session_key)
    rows = [
        dict(r)
        for r in db.execute(
            f"""SELECT * FROM chat_messages
                WHERE channel != 'room' AND ({' OR '.join(clauses)})
                ORDER BY seq DESC LIMIT 8""",
            params,
        )
    ]
    rows.reverse()
    lines = []
    used = 0
    for r in rows:
        to_tag = f"->{r['recipient']}" if r["recipient"] else ""
        entry = f"[#{r['channel']} {r['sender']}{to_tag}] {r['body']}"
        if used + len(entry) > max_chars:
            break
        lines.append(entry)
        used += len(entry) + 1
    return lines


def context_for_member(db, member_name, tool="", task_id="", max_chars=900):
    """Deliver ONLY chatroom messages addressing @all, this specific member, or this task_id."""
    migrate(db)
    if max_chars <= 0:
        return []
    rows = [
        dict(r)
        for r in db.execute(
            "SELECT * FROM chat_messages WHERE channel!='room' ORDER BY seq DESC LIMIT 80"
        )
    ]
    matched = []
    for r in rows:
        if r["channel"]=="room": continue
        if task_id and r["task_id"] == task_id:
            matched.append(r)
        elif _recipient_matches(r["recipient"], member_name):
            matched.append(r)
        elif tool and _recipient_matches(r["recipient"], tool):
            matched.append(r)
        if len(matched) >= 8:
            break
    matched.reverse()
    lines = []
    used = 0
    for r in matched:
        to_tag = f"->{r['recipient']}" if r["recipient"] else ""
        entry = f"[#{r['channel']} {r['sender']}{to_tag}] {r['body']}"
        if used + len(entry) > max_chars:
            break
        lines.append(entry)
        used += len(entry) + 1
    return lines


def dispatch_mentions(db, seq, prefix="chat"):
    """Queue safe (non-executing) tasks for each member targeted by chat message `seq`."""
    migrate(db)
    msg = db.execute("SELECT * FROM chat_messages WHERE seq=?", (seq,)).fetchone()
    if not msg:
        raise ValueError("Chat message not found")
    if msg["channel"]=="room": raise ValueError("群聊不派工，请使用任务页面")
    members_list = _load_members(db)
    by_name = {m["name"]: m for m in members_list}
    rec = (msg["recipient"] or "").strip()
    if rec == "all":
        targets = [m["name"] for m in members_list]
    elif rec:
        targets = [p.strip() for p in rec.split(",") if p.strip() in by_name]
    else:
        targets = []
    if not targets:
        raise ValueError("No registered member targeted by this message; use @all or @member")
    clean_prefix = re.sub(r"[^a-z0-9-]", "", (prefix or "chat").lower())[:12] or "chat"
    queued = []
    external_pending = []
    with _atomic(db):
        for name in targets:
            m = by_name[name]
            if m["tool"]=="api-chat":
                external_pending.append(name)  # explicit room-only; never create a job
                continue
            if m["tool"]=="dot":
                # Already queued on new room post. Historical broadcasts are not replayed.
                if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='dot_requests'").fetchone() and db.execute(
                    "SELECT 1 FROM dot_requests WHERE message_seq=? AND reply_seq IS NULL",(seq,)
                ).fetchone():
                    external_pending.append(name)
                continue
            slug = re.sub(r"[^a-z0-9-]", "-", name.lower()).strip("-")[:18] or "m"
            tid = f"{clean_prefix}-{seq}-{slug}"[:40]
            if db.execute("SELECT 1 FROM jobs WHERE id=?", (tid,)).fetchone():
                queued.append({"id": tid, "member": name, "tool": m["tool"], "model": m["model"], "existing": True})
                continue
            goal = f"[聊天室 #{msg['channel']} #{seq}] {msg['body']}"[:4000]
            db.execute(
                "INSERT INTO jobs(id,agent,goal,rule,deps,state,peer) VALUES(?,?,?,?,?,?,?)",
                (tid, m["tool"], goal, json.dumps(["", False]), "[]", "queued", None),
            )
            db.execute("INSERT INTO assignments VALUES(?,?)", (tid, name))
            db.execute(
                "INSERT INTO events(ts,id,kind,body,ref) VALUES(?,?,?,?,?)",
                (int(time.time()), tid, "queued", m["tool"], None),
            )
            queued.append({"id": tid, "member": name, "tool": m["tool"], "model": m["model"], "existing": False})
    return {"seq": seq, "channel": msg["channel"], "recipient": rec, "queued": queued,
            "external_pending": external_pending}


def get_session(db, session_key, agent=None):
    migrate(db)
    key = _valid_name(session_key, "session")
    row = db.execute(
        "SELECT * FROM agent_sessions WHERE session_key=?", (key,)
    ).fetchone()
    if not row:
        return None
    if agent and row["agent"] != agent:
        return None
    return dict(row)


def save_session(db, session_key, agent, remote_id="", summary=""):
    migrate(db)
    key = _valid_name(session_key, "session")
    ag = _valid_name(agent, "agent")
    rid = (remote_id or "").strip()[:128]
    if rid and not re.fullmatch(r"[A-Za-z0-9_.:/-]{1,128}", rid):
        rid = ""
    summ = (summary or "").strip()[:1000]
    with _atomic(db):
        db.execute(
            """INSERT INTO agent_sessions(session_key,agent,remote_id,updated_ts,summary)
               VALUES(?,?,?,?,?)
               ON CONFLICT(session_key) DO UPDATE SET
                 agent=excluded.agent,
                 remote_id=CASE WHEN excluded.remote_id!='' THEN excluded.remote_id ELSE agent_sessions.remote_id END,
                 updated_ts=excluded.updated_ts,
                 summary=CASE WHEN excluded.summary!='' THEN excluded.summary ELSE agent_sessions.summary END""",
            (key, ag, rid, int(time.time()), summ),
        )
        return dict(
            db.execute(
                "SELECT * FROM agent_sessions WHERE session_key=?", (key,)
            ).fetchone()
        )
