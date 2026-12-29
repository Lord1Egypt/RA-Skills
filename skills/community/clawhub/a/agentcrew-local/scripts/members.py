"""Project-local model identities, isolated long-term memory, and cross-member peer review.

A member is a scheduling slot with isolated role memory, not a billing account.
"""

import re
import time
import budget
import memory

POINT_MODELS = frozenset({"hy3", "hy4.1-flash", "glm-5.3-flash", "deepseek-v4.1-flash"})
MOCK_TOOLS = frozenset({"mock", "mock-peer"})
SUPPORTED_TOOLS = (
    "codex",
    "antigravity",
    "workbuddy",
    "codebuddy",
    "dsh",
    "doubao",
    "muse",
    "chatexcel",
    "mock",
    "dot",  # external collaboration seat, never a scheduler/CLI target
    "api-chat",  # explicitly registered, manual room only
)

MODEL_TITLES = {
    "gemini-4-neon-low": "Gemini Neon",
    "gemini-4-neon-medium": "Gemini Neon",
    "gemini-4-neon-high": "Gemini Neon Pro",
    "gemini-4-hydrogen-low": "Gemini Hydrogen",
    "gemini-4-hydrogen-medium": "Gemini Hydrogen",
    "gemini-4-carbon-low": "Gemini Carbon",
    "gemini-4-carbon-medium": "Gemini Carbon",
    "gemini-4-carbon-high": "Gemini Carbon Pro",
    "gemini-4-helium-medium": "Gemini Helium",
    "hy4.1-flash": "混元 4.1",
    "hy4flash-free": "混元 4 免费版",
    "hy3": "混元 HY3",
    "glm-5.3-flash": "GLM-5.3",
    "gpt-5.4": "GPT-5.4",
    "gpt-5.3-codex": "GPT-5.3 Codex",
    "doubao-web": "豆包",
    "doubao-work-cli": "豆包工作",
    "muse-web": "Muse",
    "chatexcel-web": "元空ChatExcel",
    "deepseek-official": "DeepSeek",
}


def friendly_model_name(tool, model):
    low = (model or "").strip().lower()
    if low in MODEL_TITLES:
        return MODEL_TITLES[low]
    if tool == "doubao":
        return "豆包"
    if tool == "muse":
        return "Muse"
    if tool == "chatexcel":
        return "元空ChatExcel"
    if not model:
        return tool
    return model


def make_mention_tag(label):
    s = re.sub(r"\s+", "-", (label or "").strip())
    s = re.sub(r"[@,，。:：;；()（）\[\]]", "", s)
    return s or "AI"


def auto_member_id(db, tool, model):
    base_tool = {"antigravity": "ag", "workbuddy": "wb", "codebuddy": "cb", "codex": "cx"}.get(
        tool, re.sub(r"[^a-z0-9]", "", (tool or "ai").lower())[:6] or "ai"
    )
    slug = re.sub(r"[^a-z0-9]+", "_", (model or "model").lower()).strip("_")
    slug = re.sub(r"^(gemini_4_|gpt_)", "", slug)[:16].strip("_") or "bot"
    cand = f"{base_tool}_{slug}"[:28]
    if not re.match(r"^[a-z]", cand):
        cand = "m_" + cand[:26]
    if not exists(db, cand):
        return cand
    for idx in range(2, 100):
        alt = f"{cand[:24]}_{idx}"
        if not exists(db, alt):
            return alt
    raise ValueError("Too many duplicate model members")


def migrate(db):
    with budget.atomic(db):
        db.execute(
            "CREATE TABLE IF NOT EXISTS members(name TEXT PRIMARY KEY, tool TEXT, model TEXT)"
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS member_profiles(
                name TEXT PRIMARY KEY,
                role TEXT DEFAULT '',
                title TEXT DEFAULT '',
                instructions TEXT DEFAULT '',
                skills TEXT DEFAULT '[]',
                updated INT DEFAULT 0
            )"""
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS assignments(job TEXT PRIMARY KEY, name TEXT)"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS peer_assignments(job TEXT PRIMARY KEY, name TEXT)"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS role_notes(seq INTEGER PRIMARY KEY, name TEXT, job TEXT, body TEXT)"
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS role_memories(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts INT NOT NULL,
                member TEXT NOT NULL,
                kind TEXT NOT NULL,
                topic TEXT DEFAULT '',
                content TEXT NOT NULL,
                source_job TEXT DEFAULT '',
                pinned INT DEFAULT 0,
                archived INT DEFAULT 0
            )"""
        )
        db.execute(
            "CREATE INDEX IF NOT EXISTS idx_role_memories_member ON role_memories(member, archived, pinned, ts DESC)"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS point_consent(job TEXT PRIMARY KEY, expires INTEGER, spent INTEGER DEFAULT 0)"
        )


def exists(db, name):
    return (
        db.execute("SELECT 1 FROM members WHERE name=?", (name,)).fetchone()
        is not None
    )


def get(db, job):
    row = db.execute(
        "SELECT m.* FROM members m JOIN assignments a USING(name) WHERE a.job=?", (job,)
    ).fetchone()
    return dict(row) if row else None


def get_peer(db, job):
    row = db.execute(
        "SELECT m.* FROM members m JOIN peer_assignments p USING(name) WHERE p.job=?",
        (job,),
    ).fetchone()
    return dict(row) if row else None


def register(db, name, tool, model, role="", title="", instructions="", skills=None, external_dot=False, external_api=False):
    if tool=="api-chat" and external_api is not True:
        raise ValueError("Register API members through dashboard settings")
    if name.casefold()=="dot" or tool=="dot" or model.casefold()=="personal-dot":
        if not (external_dot is True and name=="dot" and tool=="dot" and model=="personal-dot"):
            raise ValueError("Reserved personal Dot seat; join through the local Dot bridge")
    if not re.fullmatch(r"[a-z][a-z0-9_-]{0,31}", name) or not re.fullmatch(
        r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,100}", model
    ):
        raise ValueError("Invalid member or model")
    if tool not in SUPPORTED_TOOLS:
        raise ValueError("Unsupported member tool")
    if (title or "").strip().casefold()=="dot" and name!="dot":
        raise ValueError("The personal Dot display name is reserved")
    db.execute("INSERT INTO members VALUES(?,?,?)", (name, tool, model))
    if role or title or instructions or skills:
        set_profile(db, name, role=role, title=title, instructions=instructions, skills=skills)


def set_profile(db, name, role=None, title=None, instructions=None, skills=None):
    import json

    migrate(db)
    if not exists(db, name):
        raise ValueError("Unknown member")
    cur = get_profile(db, name)
    eff_role = cur["role"] if role is None else (role or "").strip()[:80]
    eff_title = cur["title"] if title is None else (title or "").strip()[:80]
    if eff_title.casefold()=="dot" and name!="dot":
        raise ValueError("The personal Dot display name is reserved")
    eff_inst = cur["instructions"] if instructions is None else (instructions or "").strip()[:1200]
    if skills is None:
        eff_skills = cur["skills"]
    else:
        eff_skills = []
        for s in skills:
            s = (s or "").strip()
            if s and s not in eff_skills:
                eff_skills.append(s[:80])
    db.execute(
        """INSERT INTO member_profiles(name,role,title,instructions,skills,updated)
           VALUES(?,?,?,?,?,?)
           ON CONFLICT(name) DO UPDATE SET
             role=excluded.role,
             title=excluded.title,
             instructions=excluded.instructions,
             skills=excluded.skills,
             updated=excluded.updated""",
        (name, eff_role, eff_title, eff_inst, json.dumps(eff_skills, ensure_ascii=False), int(time.time())),
    )
    return get_profile(db, name)


def get_profile(db, name):
    import json
    import sqlite3

    try:
        row = db.execute(
            "SELECT name,role,title,instructions,skills,updated FROM member_profiles WHERE name=?",
            (name,),
        ).fetchone()
    except sqlite3.OperationalError:
        row = None
    if not row:
        return dict(name=name, role="", title="", instructions="", skills=[], updated=0)
    try:
        sk = json.loads(row["skills"] or "[]")
        if not isinstance(sk, list):
            sk = []
    except ValueError:
        sk = []
    return dict(
        name=row["name"],
        role=row["role"] or "",
        title=row["title"] or "",
        instructions=row["instructions"] or "",
        skills=sk,
        updated=row["updated"] or 0,
    )


def update(db, name, tool=None, model=None, role=None, title=None, instructions=None, skills=None):
    migrate(db)
    row = db.execute("SELECT * FROM members WHERE name=?", (name,)).fetchone()
    if not row:
        raise ValueError("Unknown member")
    active = db.execute(
        """SELECT 1 FROM jobs j
           LEFT JOIN assignments a ON j.id=a.job
           LEFT JOIN peer_assignments p ON j.id=p.job
           WHERE (a.name=? OR p.name=?) AND j.state IN ('running','stopping')""",
        (name, name),
    ).fetchone()
    if active and (tool is not None or model is not None):
        raise ValueError("Cannot change tool or model while member has active tasks")
    new_tool = row["tool"] if tool is None else tool
    new_model = row["model"] if model is None else model
    if (name.casefold()=="dot" or row["tool"]=="dot" or new_tool=="dot" or new_model.casefold()=="personal-dot") and (
        row["tool"]!="dot" or new_tool!="dot" or new_model!="personal-dot" or name!="dot"
    ):
        raise ValueError("Cannot convert or impersonate the reserved Dot seat")
    if "api-chat" in (new_tool,row["tool"]) and (new_tool,new_model)!=(row["tool"],row["model"]):
        raise ValueError("API chat route must be edited in settings")
    if new_tool not in SUPPORTED_TOOLS:
        raise ValueError("Unsupported member tool")
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,100}", new_model):
        raise ValueError("Invalid model")
    db.execute("UPDATE members SET tool=?, model=? WHERE name=?", (new_tool, new_model, name))
    if any(x is not None for x in (role, title, instructions, skills)):
        set_profile(db, name, role=role, title=title, instructions=instructions, skills=skills)
    return detail(db, name)


def remove(db, name):
    migrate(db)
    if not exists(db, name):
        raise ValueError("Unknown member")
    active = db.execute(
        """SELECT 1 FROM jobs j
           LEFT JOIN assignments a ON j.id=a.job
           LEFT JOIN peer_assignments p ON j.id=p.job
           WHERE (a.name=? OR p.name=?) AND j.state IN ('queued','waiting','running','stopping','peer-queued')""",
        (name, name),
    ).fetchone()
    if active:
        raise ValueError("Cannot remove member with unfinished tasks")
    db.execute("DELETE FROM member_profiles WHERE name=?", (name,))
    db.execute("DELETE FROM members WHERE name=?", (name,))
    return dict(removed=name)


def detail(db, name):
    import sqlite3

    row = db.execute("SELECT * FROM members WHERE name=?", (name,)).fetchone()
    if not row:
        return None
    item = dict(row)
    prof = get_profile(db, name)
    try:
        mem_cnt = db.execute(
            "SELECT count(*) FROM role_memories WHERE member=? AND archived=0", (name,)
        ).fetchone()[0]
    except sqlite3.OperationalError:
        mem_cnt = 0
    display = prof["title"] or friendly_model_name(item["tool"], item["model"])
    item.update(
        role=prof["role"],
        title=prof["title"],
        display=display,
        mention=make_mention_tag(display),
        instructions=prof["instructions"],
        skills=prof["skills"],
        memory_count=mem_cnt,
    )
    return item


def list_all(db):
    return [detail(db, r["name"]) for r in db.execute("SELECT name FROM members ORDER BY rowid")]


def bind(db, a):
    row = db.execute("SELECT tool FROM members WHERE name=?", (a.member,)).fetchone()
    peer_member = getattr(a, "peer_member", None)
    if not row or (a.peer and not peer_member):
        raise ValueError("Choose a registered member without peer")
    if row[0]=="dot":
        raise ValueError("Personal Dot is a chat bridge, not a local dispatch executable")
    a.agent = row[0]
    db.execute("INSERT INTO assignments VALUES(?,?)", (a.id, a.member))
    if peer_member:
        bind_peer(db, a, peer_member)


def bind_peer(db, a, peer_member):
    prow = db.execute("SELECT tool FROM members WHERE name=?", (peer_member,)).fetchone()
    if not prow:
        raise ValueError("Unknown peer member")
    if prow[0]=="dot":
        raise ValueError("Personal Dot review must use its actual chat session, not CLI dispatch")
    if getattr(a, "member", None) and peer_member == a.member:
        raise ValueError("Peer member must be different from primary member")
    if (prow[0] in MOCK_TOOLS) != (a.agent in MOCK_TOOLS):
        raise ValueError("Peer member must match simulation/live type")
    a.peer = prow[0]
    db.execute("INSERT INTO peer_assignments VALUES(?,?)", (a.id, peer_member))


def notes(db, name):
    return [
        r[0]
        for r in db.execute(
            "SELECT body FROM role_notes WHERE name=? ORDER BY seq DESC LIMIT 4",
            (name,),
        )
    ]


def remember(db, key, text):
    member = get(db, key)
    if member:
        db.execute(
            "INSERT INTO role_notes(name,job,body) VALUES(?,?,?)",
            (member["name"], key, text[:300]),
        )
    return member


def add_memory(db, member_name, content, kind="fact", topic="", source_job="", pinned=False):
    migrate(db)
    if not exists(db, member_name):
        raise ValueError("Unknown member")
    if kind not in memory.KINDS:
        raise ValueError("Invalid memory kind")
    body = (content or "").strip()
    if not body or len(body) > 2000:
        raise ValueError("Invalid memory content: expected 1..2000 chars")
    tag = (topic or "").strip()[:120]
    src = (source_job or "").strip()[:40]
    pin = 1 if pinned else 0
    with budget.atomic(db):
        existing = db.execute(
            "SELECT id, pinned FROM role_memories WHERE member=? AND archived=0 AND kind=? AND content=?",
            (member_name, kind, body),
        ).fetchone()
        if existing:
            if pin and not existing["pinned"]:
                db.execute(
                    "UPDATE role_memories SET pinned=1, ts=? WHERE id=?",
                    (int(time.time()), existing["id"]),
                )
            return dict(
                db.execute(
                    "SELECT * FROM role_memories WHERE id=?", (existing["id"],)
                ).fetchone()
            )
        cur = db.execute(
            "INSERT INTO role_memories(ts,member,kind,topic,content,source_job,pinned,archived) VALUES(?,?,?,?,?,?,?,0)",
            (int(time.time()), member_name, kind, tag, body, src, pin),
        )
        return dict(
            db.execute(
                "SELECT * FROM role_memories WHERE id=?", (cur.lastrowid,)
            ).fetchone()
        )


def update_memory(db, member_name, mem_id, pinned=None, archived=None):
    migrate(db)
    if not exists(db, member_name):
        raise ValueError("Unknown member")
    with budget.atomic(db):
        row = db.execute(
            "SELECT * FROM role_memories WHERE id=? AND member=?",
            (mem_id, member_name),
        ).fetchone()
        if not row:
            raise ValueError("Unknown member memory ID")
        pin = row["pinned"] if pinned is None else (1 if pinned else 0)
        arc = row["archived"] if archived is None else (1 if archived else 0)
        db.execute(
            "UPDATE role_memories SET pinned=?, archived=? WHERE id=? AND member=?",
            (pin, arc, mem_id, member_name),
        )
        return dict(
            db.execute(
                "SELECT * FROM role_memories WHERE id=? AND member=?",
                (mem_id, member_name),
            ).fetchone()
        )


def search_memory(db, member_name, query="", kind=None, include_archived=False, limit=20):
    migrate(db)
    if not exists(db, member_name):
        raise ValueError("Unknown member")
    if kind is not None and kind not in memory.KINDS:
        raise ValueError("Invalid memory kind")
    if type(limit) is not int or not 1 <= limit <= 200:
        raise ValueError("Limit must be 1..200")
    clauses = ["member=?"]
    params = [member_name]
    if not include_archived:
        clauses.append("archived=0")
    if kind:
        clauses.append("kind=?")
        params.append(kind)
    where = "WHERE " + " AND ".join(clauses)
    rows = [
        dict(r)
        for r in db.execute(
            f"SELECT * FROM role_memories {where} ORDER BY pinned DESC, ts DESC, id DESC LIMIT 500",
            params,
        )
    ]
    q = (query or "").strip().lower()
    if not q:
        return rows[:limit]
    q_tokens = memory._tokens(q)
    scored = []
    for r in rows:
        hay = (r["topic"] + "\n" + r["content"]).lower()
        score = 0
        if q in hay:
            score += 6
        if q_tokens:
            score += len(q_tokens & memory._tokens(hay)) * 2
        if score > 0:
            scored.append((score + (3 if r["pinned"] else 0), r["ts"], r["id"], r))
    scored.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
    return [x[3] for x in scored[:limit]]


def remember_job(db, j, evidence, verified_text=""):
    member = remember(db, j["id"], verified_text)
    if not member:
        return None
    name = member["name"]
    goal_brief = re.sub(r"\s+", " ", memory._strip_tags(j["goal"])).strip()[:140]
    ev_brief = re.sub(r"\s+", " ", evidence or "").strip()[:160]
    res_brief = re.sub(r"\s+", " ", verified_text or "").strip()[:200]
    summary = f"已完成「{goal_brief}」，验收结论：{ev_brief}"
    if res_brief:
        summary += f"（交付结果：{res_brief}）"
    add_memory(
        db,
        name,
        summary[:1800],
        kind="artifact",
        topic=j["id"],
        source_job=j["id"],
    )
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
                f"执行「{goal_brief}」时曾打回重做 {j['retries']} 次；"
                f"当时问题：{'；'.join(reworks)[:360]}。后续验收通过标准：{ev_brief}"
            )
            add_memory(
                db,
                name,
                lesson[:1800],
                kind="pitfall",
                topic=j["id"],
                source_job=j["id"],
            )
    return member


def context_for(db, member_name, goal="", max_chars=1200):
    migrate(db)
    if max_chars <= 0 or not exists(db, member_name):
        return []
    pinned = [
        dict(r)
        for r in db.execute(
            "SELECT * FROM role_memories WHERE member=? AND archived=0 AND pinned=1 ORDER BY ts DESC, id DESC LIMIT 8",
            (member_name,),
        )
    ]
    matched = search_memory(db, member_name, goal, limit=6) if goal else []
    recent = search_memory(db, member_name, "", limit=4)
    seen = set()
    picked = []
    used = 0
    for item in pinned + matched + recent:
        sig = (item["kind"], item["content"])
        if sig in seen:
            continue
        seen.add(sig)
        prefix = f"[{member_name}/{item['kind']}" + (f":{item['topic']}" if item["topic"] else "") + "] "
        entry = prefix + item["content"]
        if used + len(entry) > max_chars:
            if not picked and max_chars > 40:
                picked.append(entry[: max_chars - 3] + "...")
            break
        picked.append(entry)
        used += len(entry) + 1
    # Include legacy role_notes entries not already represented
    for note in notes(db, member_name):
        if any(note in p for p in picked):
            continue
        if used + len(note) > max_chars:
            break
        picked.append(note)
        used += len(note) + 1
    return picked


def export_memory_markdown(db, member_name):
    rows = search_memory(db, member_name, include_archived=False, limit=200)
    labels = {
        "rule": "约束规范 (Rules)",
        "decision": "架构决策 (Decisions)",
        "pitfall": "避坑记录 (Pitfalls)",
        "fact": "经验事实 (Facts)",
        "artifact": "已验收成果 (Artifacts)",
    }
    lines = [f"# AgentCrew 成员独立记忆 · {member_name}", ""]
    if not rows:
        lines.append("暂无已沉淀记忆。")
        return "\n".join(lines) + "\n"
    for kind in memory.KINDS:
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


def configure(db, a, j, peer=False):
    member = get_peer(db, j.get("id")) if peer else get(db, j.get("id"))
    a.member = member
    if not member:
        return
    if a.session or a.model or a.global_memory:
        raise ValueError("Member owns model and local memory")
    expected_tool = j["peer"] if peer else j["agent"]
    if member["tool"] != expected_tool:
        raise ValueError("Member mismatch")
    if member["tool"] != "mock":
        a.model = member["model"]
    if member["tool"] == "workbuddy" and member["model"] != "hy4flash-free":
        if not consent(db, j["id"]) or a.model not in POINT_MODELS:
            raise ValueError(
                "Paused: one-task WorkBuddy points authorization for an allowed model required"
            )
        a.member_points = True
        a.confirm_included = True
    if member["tool"] == "workbuddy" and member["model"] == "hy4flash-free":
        a.confirm_included = True


def consent(db, key):
    return (
        db.execute(
            "SELECT 1 FROM point_consent WHERE job=? AND spent=0 AND expires>?",
            (key, time.time()),
        ).fetchone()
        is not None
    )


def allow(db, key, resume=False):
    m = get(db, key)
    if not m or m["tool"] != "workbuddy" or m["model"] not in POINT_MODELS:
        raise ValueError("Only a new allowlisted WorkBuddy task can receive one launch")
    if not resume:
        if not db.execute(
            "SELECT 1 FROM jobs WHERE id=? AND state='queued' AND turn=0", (key,)
        ).fetchone():
            raise ValueError("Only a new allowlisted WorkBuddy task can receive one launch")
        db.execute(
            "INSERT INTO point_consent(job,expires) VALUES(?,?)",
            (key, int(time.time()) + 600),
        )
        return
    # Resume authorization: only for an answered question turn (state='queued', turn>0)
    if not db.execute(
        "SELECT 1 FROM jobs WHERE id=? AND state='queued' AND turn>0", (key,)
    ).fetchone():
        raise ValueError("Resume authorization requires a queued task with an answered question")
    last_wait = db.execute(
        "SELECT max(seq) FROM events WHERE id=? AND kind='waiting'", (key,)
    ).fetchone()[0]
    answered = (
        db.execute(
            "SELECT 1 FROM events WHERE id=? AND kind='queued' AND ref=?",
            (key, last_wait),
        ).fetchone()
        if last_wait is not None
        else None
    )
    if not answered:
        raise ValueError("Resume authorization requires an answered waiting question")
    if consent(db, key):
        raise ValueError("Unused points authorization already active")
    db.execute(
        "INSERT OR REPLACE INTO point_consent(job,expires,spent) VALUES(?,?,0)",
        (key, int(time.time()) + 600),
    )


def reserve(db, key):
    if not consent(db, key):
        raise ValueError("No unused points authorization")
    db.execute("UPDATE point_consent SET spent=1 WHERE job=?", (key,))


def busy(db):
    rows = db.execute(
        """SELECT j.target, j.artifact, j.reviewed,
                  a.name AS m_name, m.model AS m_model,
                  p.name AS p_name, pm.model AS p_model
           FROM jobs j
           LEFT JOIN assignments a ON j.id=a.job
           LEFT JOIN members m ON a.name=m.name
           LEFT JOIN peer_assignments p ON j.id=p.job
           LEFT JOIN members pm ON p.name=pm.name
           WHERE j.state IN ('running','stopping')"""
    )
    out = []
    for r in rows:
        is_peer = bool(r["artifact"] and not r["reviewed"] and r["p_name"])
        out.append(
            (
                r["target"],
                r["p_name"] if is_peer else r["m_name"],
                r["p_model"] if is_peer else r["m_model"],
            )
        )
    return out


def conflicts(slots, target, member):
    def alias(tool):
        return "workbuddy" if tool == "codebuddy" else tool

    same = [s for s in slots if alias(s[0]) == alias(target)]
    if not same:
        return False
    if not member or target not in ("antigravity", "mock", "workbuddy") or len(same) >= 2:
        return True
    return any(
        not name or name == member["name"] or model == member["model"]
        for _, name, model in same
    )
