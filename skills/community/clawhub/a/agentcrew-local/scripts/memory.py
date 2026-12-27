"""Local memory precipitation and zero-token retrieval. Standard library only."""

from pathlib import Path
import re
import sqlite3
import time

KINDS = ("rule", "decision", "pitfall", "artifact", "fact")


def _atomic(db):
    from budget import atomic

    return atomic(db)


def migrate(db):
    with _atomic(db):
        db.execute(
            """CREATE TABLE IF NOT EXISTS memories(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts INT NOT NULL,
                kind TEXT NOT NULL,
                topic TEXT DEFAULT '',
                content TEXT NOT NULL,
                source_job TEXT DEFAULT '',
                pinned INT DEFAULT 0,
                archived INT DEFAULT 0
            )"""
        )
        db.execute(
            "CREATE INDEX IF NOT EXISTS idx_memories_active ON memories(archived, pinned, ts DESC)"
        )


def global_connect(base=None):
    root = Path(base) if base else (Path.home() / ".agentcrew")
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    db = sqlite3.connect(root / "memory.sqlite", timeout=10, isolation_level=None)
    db.row_factory = sqlite3.Row
    migrate(db)
    return db


def _clean(text, limit, label):
    val = (text or "").strip()
    if not val or len(val) > limit:
        raise ValueError(f"Invalid {label}: expected 1..{limit} chars")
    return val


def add(db, content, kind="fact", topic="", source_job="", pinned=False):
    migrate(db)
    if kind not in KINDS:
        raise ValueError("Invalid memory kind")
    body = _clean(content, 2000, "memory content")
    tag = (topic or "").strip()[:120]
    src = (source_job or "").strip()[:40]
    pin = 1 if pinned else 0
    with _atomic(db):
        existing = db.execute(
            "SELECT id, pinned FROM memories WHERE archived=0 AND kind=? AND content=?",
            (kind, body),
        ).fetchone()
        if existing:
            if pin and not existing["pinned"]:
                db.execute(
                    "UPDATE memories SET pinned=1, ts=? WHERE id=?",
                    (int(time.time()), existing["id"]),
                )
            row = db.execute(
                "SELECT * FROM memories WHERE id=?", (existing["id"],)
            ).fetchone()
            return dict(row)
        cur = db.execute(
            "INSERT INTO memories(ts,kind,topic,content,source_job,pinned,archived) VALUES(?,?,?,?,?,?,0)",
            (int(time.time()), kind, tag, body, src, pin),
        )
        row = db.execute(
            "SELECT * FROM memories WHERE id=?", (cur.lastrowid,)
        ).fetchone()
        return dict(row)


def update(db, mem_id, pinned=None, archived=None):
    migrate(db)
    with _atomic(db):
        row = db.execute("SELECT * FROM memories WHERE id=?", (mem_id,)).fetchone()
        if not row:
            raise ValueError("Unknown memory ID")
        pin = row["pinned"] if pinned is None else (1 if pinned else 0)
        arc = row["archived"] if archived is None else (1 if archived else 0)
        db.execute(
            "UPDATE memories SET pinned=?, archived=? WHERE id=?",
            (pin, arc, mem_id),
        )
        return dict(
            db.execute("SELECT * FROM memories WHERE id=?", (mem_id,)).fetchone()
        )


def _tokens(text):
    words = re.findall(r"[a-z0-9_.-]{2,}|[\u4e00-\u9fff]{2,}", (text or "").lower())
    out = set(words)
    for chunk in re.findall(r"[\u4e00-\u9fff]{3,}", text or ""):
        for i in range(len(chunk) - 1):
            out.add(chunk[i : i + 2])
    return out


def search(db, query="", kind=None, include_archived=False, limit=20):
    migrate(db)
    if kind is not None and kind not in KINDS:
        raise ValueError("Invalid memory kind")
    if type(limit) is not int or not 1 <= limit <= 200:
        raise ValueError("Limit must be 1..200")
    clauses = []
    params = []
    if not include_archived:
        clauses.append("archived=0")
    if kind:
        clauses.append("kind=?")
        params.append(kind)
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    rows = [
        dict(r)
        for r in db.execute(
            f"SELECT * FROM memories {where} ORDER BY pinned DESC, ts DESC, id DESC LIMIT 500",
            params,
        )
    ]
    q = (query or "").strip().lower()
    if not q:
        return rows[:limit]
    q_tokens = _tokens(q)
    scored = []
    for r in rows:
        hay = (r["topic"] + "\n" + r["content"]).lower()
        score = 0
        if q in hay:
            score += 6
        if q_tokens:
            overlap = len(q_tokens & _tokens(hay))
            score += overlap * 2
        if score > 0:
            scored.append((score + (3 if r["pinned"] else 0), r["ts"], r["id"], r))
    scored.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
    return [x[3] for x in scored[:limit]]


def _strip_tags(text):
    return re.sub(r"\[(ask|bad|slow|repeat|empty)\]\s*", "", text or "").strip()


def precipitate_job(db, j, evidence, result_text=""):
    migrate(db)
    goal_brief = re.sub(r"\s+", " ", _strip_tags(j["goal"])).strip()[:140]
    ev_brief = re.sub(r"\s+", " ", evidence or "").strip()[:160]
    res_brief = re.sub(r"\s+", " ", result_text or "").strip()[:200]
    summary = f"已完成「{goal_brief}」，验收结论：{ev_brief}"
    if res_brief:
        summary += f"（交付结果：{res_brief}）"
    created = [
        add(
            db,
            summary[:1800],
            kind="artifact",
            topic=j["id"],
            source_job=j["id"],
        )
    ]
    if j.get("retries", 0) > 0:
        reworks = [
            r[0].replace("Rework: ", "", 1).strip()
            for r in db.execute(
                "SELECT body FROM events WHERE id=? AND kind='queued' AND body LIKE 'Rework:%' ORDER BY seq DESC LIMIT 2",
                (j["id"],),
            )
        ]
        if reworks:
            lesson = (
                f"执行「{goal_brief}」时曾打回重做 {j['retries']} 次；当时问题：{'；'.join(reworks)[:360]}。后续验收通过标准：{ev_brief}"
            )
            created.append(
                add(
                    db,
                    lesson[:1800],
                    kind="pitfall",
                    topic=j["id"],
                    source_job=j["id"],
                )
            )
    return created


def context_for(db, goal, max_chars=1200, global_db=None):
    migrate(db)
    if max_chars <= 0:
        return []
    candidates = []
    seen = set()
    dbs = [("project", db)] + ([("global", global_db)] if global_db else [])
    for scope, conn in dbs:
        if conn is not db:
            migrate(conn)
        pinned = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM memories WHERE archived=0 AND pinned=1 ORDER BY ts DESC, id DESC LIMIT 10"
            )
        ]
        matched = search(conn, goal, limit=8) if goal else []
        for item in pinned + matched:
            sig = (item["kind"], item["content"])
            if sig not in seen:
                seen.add(sig)
                candidates.append((scope, item))
    picked = []
    used = 0
    for scope, item in candidates:
        prefix = f"[{scope}/{item['kind']}" + (f":{item['topic']}" if item["topic"] else "") + "] "
        entry = prefix + item["content"]
        if used + len(entry) > max_chars:
            if not picked and max_chars > 40:
                picked.append(entry[: max_chars - 3] + "...")
            break
        picked.append(entry)
        used += len(entry) + 1
    return picked


def export_markdown(db, title="AgentCrew 本地记忆沉淀"):
    migrate(db)
    rows = search(db, include_archived=False, limit=200)
    labels = {
        "rule": "约束规范 (Rules)",
        "decision": "架构决策 (Decisions)",
        "pitfall": "避坑记录 (Pitfalls)",
        "fact": "项目事实 (Facts)",
        "artifact": "已验收成果 (Artifacts)",
    }
    lines = [f"# {title}", ""]
    if not rows:
        lines.append("暂无已沉淀记忆。")
        return "\n".join(lines) + "\n"
    for kind in KINDS:
        group = [r for r in rows if r["kind"] == kind]
        if not group:
            continue
        lines.append(f"## {labels[kind]}")
        for r in group:
            pin = "📌 " if r["pinned"] else ""
            topic = f"**[{r['topic']}]** " if r["topic"] else ""
            lines.append(f"- {pin}{topic}{r['content']} *(ID:{r['id']})*")
        lines.append("")
    return "\n".join(lines)
