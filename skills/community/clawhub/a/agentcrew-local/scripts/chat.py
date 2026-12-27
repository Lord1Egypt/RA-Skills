"""Cross-conversation chat bus and CLI session continuity. Standard library only."""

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


def _valid_name(val, label, allow_empty=False):
    s = (val or "").strip()
    if not s and allow_empty:
        return ""
    if not re.fullmatch(r"[A-Za-z0-9_.:@-]{1,48}", s):
        raise ValueError(f"Invalid {label}")
    return s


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
    text = (body or "").strip()
    if not text or len(text) > 2000:
        raise ValueError("Chat message must be 1..2000 chars")
    ch = _valid_name(channel or "general", "channel")
    who = _valid_name(sender or "supervisor", "sender")
    dest = _valid_name(recipient, "recipient", allow_empty=True)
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
        cur = db.execute(
            """INSERT INTO chat_messages(ts,channel,sender,recipient,task_id,reply_to,body)
               VALUES(?,?,?,?,?,?,?)""",
            (int(time.time()), ch, who, dest, tid, reply_to, text),
        )
        row = db.execute(
            "SELECT * FROM chat_messages WHERE seq=?", (cur.lastrowid,)
        ).fetchone()
        return dict(row)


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
    if recipient:
        clauses.append("(recipient = ? OR recipient = '' OR recipient = 'all')")
        params.append(_valid_name(recipient, "recipient"))
    if task_id:
        clauses.append("task_id = ?")
        params.append(_valid_name(task_id, "task_id"))
    where = " AND ".join(clauses)
    rows = [
        dict(r)
        for r in db.execute(
            f"SELECT * FROM chat_messages WHERE {where} ORDER BY seq DESC LIMIT ?",
            (*params, limit),
        )
    ]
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
    for default_ch in ("general", "handoff"):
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
                WHERE {' OR '.join(clauses)}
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
