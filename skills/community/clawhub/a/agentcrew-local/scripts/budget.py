"""Per-ledger launch reservations. No estimates of provider billing."""

from contextlib import contextmanager
from datetime import date


@contextmanager
def atomic(db):
    own = not db.in_transaction
    if own:
        db.execute("BEGIN IMMEDIATE")
    try:
        yield
        if own:
            db.commit()
    except BaseException:
        if own:
            db.rollback()
        raise


def migrate(db):
    with atomic(db):
        db.execute(
            "CREATE TABLE IF NOT EXISTS limits(id INTEGER PRIMARY KEY, daily INT, per_task INT)"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS launches(day TEXT, task TEXT, n INT, PRIMARY KEY(day,task))"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS task_caps(task TEXT PRIMARY KEY, cap INT)"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS preferences(agent TEXT PRIMARY KEY, config TEXT)"
        )
        if db.execute("INSERT OR IGNORE INTO limits VALUES(1,-1,-1)").rowcount:
            if db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='events'"
            ).fetchone():
                db.execute("""INSERT INTO launches
                    SELECT date(ts,'unixepoch','localtime'),id,count(*) FROM events
                    WHERE kind='running' AND body IN ('codex','antigravity','dsh','codebuddy','workbuddy','doubao','muse')
                    GROUP BY 1,2""")


def validate(v):
    if type(v) is not int or not -1 <= v <= 2**63 - 1:
        raise ValueError("Use a nonnegative limit or -1 for unlimited")


def configure(db, total=None, daily=None, per_task=None, task=None, cap=None):
    with atomic(db):
        for v in (total, daily, per_task, cap):
            if v is not None:
                validate(v)
        if (task is None) != (cap is None):
            raise ValueError("Use --task ID together with --cap")
        if total is not None:
            db.execute("UPDATE policy SET allowed=?", (total,))
        db.execute(
            "UPDATE limits SET daily=coalesce(?,daily),per_task=coalesce(?,per_task)",
            (daily, per_task),
        )
        if task:
            db.execute("INSERT OR REPLACE INTO task_caps VALUES (?,?)", (task, cap))


def snapshot(db, task=None, day=None):
    day = day or date.today().isoformat()
    mode, total, used = db.execute("SELECT * FROM policy").fetchone()
    data = dict(mode=mode, allowed=total, used=used, day=day)
    if not db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='limits'"
    ).fetchone():
        return data
    daily, per = db.execute("SELECT daily,per_task FROM limits").fetchone()
    today = db.execute(
        "SELECT coalesce(sum(n),0) FROM launches WHERE day=?", (day,)
    ).fetchone()[0]
    data.update(daily=daily, today=today, per_task=per)
    if task:
        n = db.execute(
            "SELECT coalesce(sum(n),0) FROM launches WHERE task=?", (task,)
        ).fetchone()[0]
        row = db.execute("SELECT cap FROM task_caps WHERE task=?", (task,)).fetchone()
        data.update(task=task, task_used=n, task_limit=row[0] if row else per)
    return data


def blocked(db, task, day=None):
    p = snapshot(db, task, day)
    for name, count in [
        ("allowed", "used"),
        ("daily", "today"),
        ("task_limit", "task_used"),
    ]:
        if p[name] != -1 and p[count] >= p[name]:
            return "Launch cap reached: " + name


def reserve(db, task, day=None):
    day = day or date.today().isoformat()
    with atomic(db):
        reason = blocked(db, task, day)
        if reason:
            raise ValueError(reason)
        db.execute("UPDATE policy SET used=used+1")
        db.execute(
            "INSERT INTO launches VALUES(?,?,1) ON CONFLICT(day,task) DO UPDATE SET n=n+1",
            (day, task),
        )
