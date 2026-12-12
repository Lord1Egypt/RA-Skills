# -*- coding: utf-8 -*-
"""
存储层 —— 基于标准库 sqlite3 的轻量「记忆底座」。

表结构：
  memories   长期记忆条目（来自每日日志 / 对话 / 文件沉淀）
  entities   知识图谱实体（人/项目/任务/事件/文档…）
  relations  实体间关系
  facts      关于实体的「事实」（带有效期，支持冲突消解）
  diary      日记（自由记录）

所有写入兼容「只追加 / 可修正」，不删原始数据，符合记忆安全约定。
"""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, date
from pathlib import Path

from . import config

_lock = threading.Lock()


def _connect() -> sqlite3.Connection:
    config.ensure_dirs()
    db = str(config.DB_PATH)
    conn = sqlite3.connect(db, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")          # 写前日志，降低写入阻塞
    conn.execute("PRAGMA synchronous=NORMAL")         # 性能优先，WAL 足够安全
    conn.execute("PRAGMA foreign_keys=ON")
    _init_schema(conn)
    return conn


def _init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS memories (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            day           TEXT NOT NULL,                -- 关联每日日志日期
            source        TEXT NOT NULL DEFAULT 'conversation',
            raw_text      TEXT NOT NULL,
            norm_hash     TEXT NOT NULL,                -- 去重指纹
            tokens_json   TEXT NOT NULL DEFAULT '[]',   -- 中文 char n-gram + 词 token
            created_at    TEXT NOT NULL,
            last_accessed TEXT NOT NULL,
            access_count  INTEGER NOT NULL DEFAULT 0,
            quality       REAL   NOT NULL DEFAULT 1.0,  -- 健康度质量分
            importance    REAL   NOT NULL DEFAULT 0.5,
            version       INTEGER NOT NULL DEFAULT 1,   -- 乐观锁版本号
            namespace     TEXT NOT NULL DEFAULT 'public', -- 命名空间隔离
            version_chain INTEGER NOT NULL DEFAULT 0    -- 快照链当前版本指针（v2.7）
        );
        CREATE INDEX IF NOT EXISTS idx_mem_day ON memories(day);
        CREATE INDEX IF NOT EXISTS idx_mem_hash ON memories(norm_hash);
        CREATE INDEX IF NOT EXISTS idx_mem_access ON memories(last_accessed);
        -- idx_mem_namespace / idx_mem_version_chain created below after migration check

        -- 归档表（forget 软删除后的恢复用）
        CREATE TABLE IF NOT EXISTS memories_archive (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            original_id   INTEGER NOT NULL,
            day           TEXT NOT NULL,
            source        TEXT NOT NULL,
            raw_text      TEXT NOT NULL,
            norm_hash     TEXT NOT NULL,
            tokens_json   TEXT NOT NULL,
            importance    REAL NOT NULL DEFAULT 0.5,
            namespace     TEXT NOT NULL DEFAULT 'public',
            archived_at   TEXT NOT NULL,
            reason        TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_arch_original ON memories_archive(original_id);
        CREATE INDEX IF NOT EXISTS idx_arch_day ON memories_archive(day);
        """
    )
    # Migration: 兼容旧库缺列（v2.6 的 version/namespace + v2.7 的 version_chain）
    try:
        cols = [row[1] for row in conn.execute("PRAGMA table_info(memories)")]
        if "version" not in cols:
            conn.execute("ALTER TABLE memories ADD COLUMN version INTEGER NOT NULL DEFAULT 1")
        if "namespace" not in cols:
            conn.execute("ALTER TABLE memories ADD COLUMN namespace TEXT NOT NULL DEFAULT 'public'")
        if "version_chain" not in cols:
            conn.execute("ALTER TABLE memories ADD COLUMN version_chain INTEGER NOT NULL DEFAULT 0")
    except Exception:
        pass
    conn.execute("CREATE INDEX IF NOT EXISTS idx_mem_namespace ON memories(namespace)")

    # ── v2.7 时间机器：快照链 + 冲突决策审计 ──────────────────────────
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS versions (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            memory_id     INTEGER NOT NULL,              -- 归属记忆（不可变历史）
            version       INTEGER NOT NULL,              -- 单调递增版本号
            op            TEXT    NOT NULL,              -- deposit/modify/conflict/forget/rollback
            ts            TEXT    NOT NULL,              -- ISO 时间戳
            actor         TEXT    NOT NULL DEFAULT 'self', -- 操作来源
            raw_text      TEXT    NOT NULL,
            norm_hash     TEXT,
            tokens_json   TEXT    NOT NULL DEFAULT '[]',
            day           TEXT,
            source        TEXT,
            namespace     TEXT    NOT NULL DEFAULT 'public',
            importance    REAL    NOT NULL DEFAULT 0.5,
            evidence_json TEXT,                          -- 决策证据原文（冲突消解用）
            UNIQUE(memory_id, version)
        );
        CREATE INDEX IF NOT EXISTS idx_ver_mem_ver ON versions(memory_id, version);
        CREATE INDEX IF NOT EXISTS idx_ver_ts     ON versions(ts);
        CREATE INDEX IF NOT EXISTS idx_ver_op     ON versions(op);

        CREATE TABLE IF NOT EXISTS conflict_decisions (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            conflict_id   TEXT NOT NULL,
            entity_name   TEXT,
            predicate     TEXT,
            old_value     TEXT,
            new_value     TEXT,
            final_value   TEXT,
            strategy      TEXT,
            actor         TEXT NOT NULL DEFAULT 'self',
            evidence_json TEXT,
            decided_at    TEXT NOT NULL,
            version_id    INTEGER                       -- 关联 versions.id
        );
        CREATE INDEX IF NOT EXISTS idx_dec_conflict ON conflict_decisions(conflict_id);
        CREATE INDEX IF NOT EXISTS idx_dec_time     ON conflict_decisions(decided_at);
        CREATE INDEX IF NOT EXISTS idx_dec_entity   ON conflict_decisions(entity_name);
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_mem_version_chain ON memories(version_chain)")
    conn.commit()

    # Continue creating remaining tables
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS entities (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            type       TEXT NOT NULL DEFAULT 'concept',
            name       TEXT NOT NULL,
            aliases_json TEXT NOT NULL DEFAULT '[]',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            importance REAL NOT NULL DEFAULT 0.5,
            UNIQUE(type, name)
        );
        CREATE INDEX IF NOT EXISTS idx_ent_name ON entities(name);

        CREATE TABLE IF NOT EXISTS relations (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            from_id    INTEGER NOT NULL,
            to_id      INTEGER NOT NULL,
            relation   TEXT NOT NULL,
            weight     REAL NOT NULL DEFAULT 1.0,
            confidence REAL NOT NULL DEFAULT 1.0,
            created_at TEXT NOT NULL,
            FOREIGN KEY(from_id) REFERENCES entities(id) ON DELETE CASCADE,
            FOREIGN KEY(to_id)   REFERENCES entities(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_rel_from ON relations(from_id);
        CREATE INDEX IF NOT EXISTS idx_rel_to   ON relations(to_id);

        CREATE TABLE IF NOT EXISTS facts (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id     INTEGER NOT NULL,
            predicate     TEXT NOT NULL,                -- 谓词，如「职位」「状态」
            value         TEXT NOT NULL,
            valid_from    TEXT NOT NULL,
            valid_to      TEXT,                         -- 被取代时填时间
            superseded    INTEGER NOT NULL DEFAULT 0,
            source_memory_id INTEGER,
            created_at    TEXT NOT NULL,
            FOREIGN KEY(entity_id) REFERENCES entities(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_fact_ent ON facts(entity_id, predicate);

        CREATE TABLE IF NOT EXISTS diary (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            day        TEXT NOT NULL,
            text       TEXT NOT NULL,
            mood       TEXT,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_diary_day ON diary(day);
        """
    )
    conn.commit()


def get_conn() -> sqlite3.Connection:
    # 简单连接池：每个线程复用同一条连接
    local = _conn_local()
    conn = getattr(local, "conn", None)
    if conn is None:
        conn = _connect()
        local.conn = conn
    return conn


def _conn_local():
    t = threading.current_thread()
    if not hasattr(t, "_zwjh_conn"):
        t._zwjh_conn = type("L", (), {})()
    return t._zwjh_conn


# ── 记忆 ──────────────────────────────────────────────────────────────────
# ── 快照链（v2.7 时间机器）──────────────────────────────────────────────
def _next_chain_version(conn: sqlite3.Connection, memory_id: int) -> int:
    """取某记忆下一个快照版本号（单调递增，不复用）。"""
    row = conn.execute(
        "SELECT COALESCE(MAX(version), 0) + 1 AS n FROM versions WHERE memory_id=?",
        (memory_id,),
    ).fetchone()
    return int(row["n"])


def _write_snapshot(conn: sqlite3.Connection, memory_id: int, op: str,
                    raw_text: str, *, norm_hash: str | None = None,
                    tokens_json: str = "[]", day: str | None = None,
                    source: str | None = None, namespace: str = "public",
                    importance: float = 0.5, actor: str = "self",
                    evidence: dict | None = None) -> int:
    """追加一条不可变快照，返回快照版本号。调用方需持有 _lock 并自行 commit。"""
    ver = _next_chain_version(conn, memory_id)
    now = datetime.now().isoformat(timespec="seconds")
    conn.execute(
        """INSERT INTO versions(memory_id, version, op, ts, actor, raw_text,
                                norm_hash, tokens_json, day, source, namespace,
                                importance, evidence_json)
           VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (memory_id, ver, op, now, actor, raw_text, norm_hash, tokens_json,
         day, source, namespace, importance,
         json.dumps(evidence, ensure_ascii=False) if evidence else None),
    )
    conn.execute("UPDATE memories SET version_chain=? WHERE id=?", (ver, memory_id))
    return ver


def add_memory(day: str, source: str, raw_text: str, norm_hash: str,
               tokens: list[str], importance: float = 0.5,
               namespace: str = "public") -> int:
    now = datetime.now().isoformat(timespec="seconds")
    with _lock:
        conn = get_conn()
        cur = conn.execute(
            """INSERT INTO memories(day, source, raw_text, norm_hash, tokens_json,
                                    created_at, last_accessed, access_count, importance,
                                    namespace)
               VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (day, source, raw_text, norm_hash, json.dumps(tokens, ensure_ascii=False),
             now, now, 0, importance, namespace),
        )
        mid = int(cur.lastrowid)
        # v2.7: 首次沉淀即为快照链 v1（不可变历史起点）
        _write_snapshot(conn, mid, "deposit", raw_text,
                        norm_hash=norm_hash,
                        tokens_json=json.dumps(tokens, ensure_ascii=False),
                        day=day, source=source, namespace=namespace,
                        importance=importance)
        conn.commit()
        return mid


def find_by_hash(norm_hash: str):
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM memories WHERE norm_hash=?", (norm_hash,)
    ).fetchone()
    return dict(row) if row else None


def get_memory_version(memory_id: int) -> int | None:
    """获取记忆当前版本号（乐观锁）。"""
    conn = get_conn()
    row = conn.execute(
        "SELECT version FROM memories WHERE id=?", (memory_id,)
    ).fetchone()
    return row["version"] if row else None


def update_memory_with_lock(memory_id: int, fields: dict) -> dict:
    """
    带乐观锁的记忆更新。

    Args:
        memory_id: 记忆 ID
        fields: 要更新的字段 dict，必须包含 'version' 键表示期望的当前版本

    Returns:
        {"ok": True} 或 {"ok": False, "error": "WRITE_CONFLICT", "current_version": int}
    """
    with _lock:
        conn = get_conn()
        row = conn.execute(
            "SELECT version FROM memories WHERE id=?", (memory_id,)
        ).fetchone()
        if not row:
            return {"ok": False, "error": "NOT_FOUND"}
        current_ver = row["version"]
        expected_ver = fields.get("version", current_ver)
        if current_ver != expected_ver:
            return {"ok": False, "error": "WRITE_CONFLICT",
                    "current_version": current_ver,
                    "expected_version": expected_ver}
        # 构建 SET 子句
        allowed = {"raw_text", "importance", "quality", "namespace", "source"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return {"ok": True, "version": current_ver}
        updates["version"] = current_ver + 1
        set_clause = ", ".join("%s=?" % k for k in updates)
        values = list(updates.values()) + [memory_id, current_ver]
        conn.execute(
            "UPDATE memories SET %s WHERE id=? AND version=?" % set_clause,
            values)
        # v2.7: 修改写快照（回滚才能回到修改前的状态）
        new_row = conn.execute(
            "SELECT * FROM memories WHERE id=?", (memory_id,)
        ).fetchone()
        _write_snapshot(conn, memory_id, "modify", new_row["raw_text"],
                        norm_hash=new_row["norm_hash"],
                        tokens_json=new_row["tokens_json"],
                        day=new_row["day"], source=new_row["source"],
                        namespace=new_row["namespace"],
                        importance=new_row["importance"],
                        actor=fields.get("actor", "self"))
        conn.commit()
        return {"ok": True, "version": current_ver + 1}


def get_daily_log(day: str):
    """返回某天是否已作为 daily_log 索引（用于幂等补录）。"""
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM memories WHERE source='daily_log' AND day=?", (day,)
    ).fetchone()
    return dict(row) if row else None


def update_access(memory_id: int) -> None:
    now = datetime.now().isoformat(timespec="seconds")
    with _lock:
        conn = get_conn()
        conn.execute(
            "UPDATE memories SET last_accessed=?, access_count=access_count+1 WHERE id=?",
            (now, memory_id),
        )
        conn.commit()


def list_memories(day_from: str | None = None, day_to: str | None = None,
                  limit: int = 200, offset: int = 0) -> list[dict]:
    conn = get_conn()
    sql = "SELECT * FROM memories WHERE 1=1"
    args: list = []
    if day_from:
        sql += " AND day>=?"
        args.append(day_from)
    if day_to:
        sql += " AND day<=?"
        args.append(day_to)
    sql += " ORDER BY day DESC, id DESC LIMIT ? OFFSET ?"
    args += [limit, offset]
    rows = conn.execute(sql, args).fetchall()
    return [dict(r) for r in rows]


def all_memory_tokens() -> list[tuple[int, list[str]]]:
    """返回全部记忆 (id, tokens)，用于离线重建 IDF / 语义检索。"""
    conn = get_conn()
    rows = conn.execute(
        "SELECT id, tokens_json FROM memories"
    ).fetchall()
    out = []
    for r in rows:
        try:
            toks = json.loads(r["tokens_json"])
        except Exception:
            toks = []
        out.append((r["id"], toks))
    return out


def count_memories() -> int:
    conn = get_conn()
    return conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0]


def has_digest_for_day(day: str) -> bool:
    """某天是否已有 digest（压缩）记忆，避免重复摘要。"""
    conn = get_conn()
    row = conn.execute(
        "SELECT id FROM memories WHERE source='digest' AND day=?", (day,)
    ).fetchone()
    return row is not None


def dump_memories(limit: int = 200000) -> list[dict]:
    """导出全部记忆（供快照/备份/恢复）。"""
    conn = get_conn()
    rows = conn.execute(
        "SELECT day, source, raw_text, norm_hash, tokens_json, importance "
        "FROM memories ORDER BY id LIMIT ?",
        (limit,),
    ).fetchall()
    return [dict(r) for r in rows]


# ── 实体 ──────────────────────────────────────────────────────────────────
def upsert_entity(type_: str, name: str, aliases: list[str] | None = None,
                  importance: float = 0.5):
    now = datetime.now().isoformat(timespec="seconds")
    with _lock:
        conn = get_conn()
        row = conn.execute(
            "SELECT * FROM entities WHERE type=? AND name=?", (type_, name)
        ).fetchone()
        if row:
            conn.execute(
                "UPDATE entities SET updated_at=?, importance=? WHERE id=?",
                (now, max(row["importance"], importance), row["id"]),
            )
            conn.commit()
            return int(row["id"])
        cur = conn.execute(
            "INSERT INTO entities(type, name, aliases_json, created_at, updated_at, importance) "
            "VALUES(?,?,?,?,?,?)",
            (type_, name, json.dumps(aliases or [], ensure_ascii=False), now, now, importance),
        )
        conn.commit()
        return int(cur.lastrowid)


def find_entity(type_: str | None, name: str):
    conn = get_conn()
    if type_:
        row = conn.execute(
            "SELECT * FROM entities WHERE type=? AND name=?", (type_, name)
        ).fetchone()
    else:
        row = conn.execute(
            "SELECT * FROM entities WHERE name=?", (name,)
        ).fetchone()
    return dict(row) if row else None


def search_entities_by_name(substr: str, limit: int = 20) -> list[dict]:
    conn = get_conn()
    like = f"%{substr}%"
    rows = conn.execute(
        "SELECT * FROM entities WHERE name LIKE ? ORDER BY importance DESC LIMIT ?",
        (like, limit),
    ).fetchall()
    return [dict(r) for r in rows]


def list_entities(limit: int = 500) -> list[dict]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM entities ORDER BY importance DESC, id LIMIT ?", (limit,)
    ).fetchall()
    return [dict(r) for r in rows]


def count_entities() -> int:
    conn = get_conn()
    return conn.execute("SELECT COUNT(*) FROM entities").fetchone()[0]


# ── 关系 ──────────────────────────────────────────────────────────────────
def add_relation(from_id: int, to_id: int, relation: str,
                 weight: float = 1.0, confidence: float = 1.0) -> int | None:
    now = datetime.now().isoformat(timespec="seconds")
    with _lock:
        conn = get_conn()
        # 避免完全重复的关系
        existing = conn.execute(
            "SELECT id FROM relations WHERE from_id=? AND to_id=? AND relation=?",
            (from_id, to_id, relation),
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE relations SET weight=weight+?, confidence=? WHERE id=?",
                (weight, max(confidence, 0.5), existing["id"]),
            )
            conn.commit()
            return int(existing["id"])
        cur = conn.execute(
            "INSERT INTO relations(from_id, to_id, relation, weight, confidence, created_at) "
            "VALUES(?,?,?,?,?,?)",
            (from_id, to_id, relation, weight, confidence, now),
        )
        conn.commit()
        return int(cur.lastrowid)


def relations_of(entity_id: int, direction: str = "both") -> list[dict]:
    conn = get_conn()
    out = []
    if direction in ("out", "both"):
        rows = conn.execute(
            "SELECT r.*, e.name AS to_name, e.type AS to_type FROM relations r "
            "JOIN entities e ON e.id=r.to_id WHERE r.from_id=?", (entity_id,)
        ).fetchall()
        out += [dict(r) for r in rows]
    if direction in ("in", "both"):
        rows = conn.execute(
            "SELECT r.*, e.name AS from_name, e.type AS from_type FROM relations r "
            "JOIN entities e ON e.id=r.from_id WHERE r.to_id=?", (entity_id,)
        ).fetchall()
        out += [dict(r) for r in rows]
    return out


def count_relations() -> int:
    conn = get_conn()
    return conn.execute("SELECT COUNT(*) FROM relations").fetchone()[0]


# ── 事实（冲突消解） ───────────────────────────────────────────────────────
def add_fact(entity_id: int, predicate: str, value: str,
             source_memory_id: int | None = None) -> dict:
    """写入事实；若同谓词存在未废止的旧值且不同，则把旧值标记为 superseded。"""
    now = datetime.now().isoformat(timespec="seconds")
    with _lock:
        conn = get_conn()
        old = conn.execute(
            "SELECT * FROM facts WHERE entity_id=? AND predicate=? AND superseded=0",
            (entity_id, predicate),
        ).fetchone()
        conflict = False
        if old and old["value"] != value:
            conn.execute(
                "UPDATE facts SET superseded=1, valid_to=? WHERE id=?",
                (now, old["id"]),
            )
            conflict = True
        cur = conn.execute(
            "INSERT INTO facts(entity_id, predicate, value, valid_from, source_memory_id, created_at) "
            "VALUES(?,?,?,?,?,?)",
            (entity_id, predicate, value, now, source_memory_id, now),
        )
        conn.commit()
        return {"fact_id": int(cur.lastrowid), "conflict": conflict,
                "old_value": old["value"] if old else None}


def current_facts(entity_id: int) -> list[dict]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM facts WHERE entity_id=? AND superseded=0 ORDER BY created_at DESC",
        (entity_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def all_facts_with_conflict() -> list[dict]:
    """返回所有被取代（存在冲突）的事实，供健康度审计。"""
    conn = get_conn()
    rows = conn.execute(
        "SELECT f.*, e.name AS entity_name FROM facts f "
        "JOIN entities e ON e.id=f.entity_id WHERE f.superseded=1"
    ).fetchall()
    return [dict(r) for r in rows]


# ── 日记 ──────────────────────────────────────────────────────────────────
def add_diary(day: str, text: str, mood: str | None = None) -> int:
    now = datetime.now().isoformat(timespec="seconds")
    with _lock:
        conn = get_conn()
        cur = conn.execute(
            "INSERT INTO diary(day, text, mood, created_at) VALUES(?,?,?,?)",
            (day, text, mood, now),
        )
        conn.commit()
        return int(cur.lastrowid)


def list_diary(day_from: str | None = None, day_to: str | None = None,
               limit: int = 100) -> list[dict]:
    conn = get_conn()
    sql = "SELECT * FROM diary WHERE 1=1"
    args: list = []
    if day_from:
        sql += " AND day>=?"
        args.append(day_from)
    if day_to:
        sql += " AND day<=?"
        args.append(day_to)
    sql += " ORDER BY day DESC, id DESC LIMIT ?"
    args.append(limit)
    rows = conn.execute(sql, args).fetchall()
    return [dict(r) for r in rows]


# ── 维护 ──────────────────────────────────────────────────────────────────
def vacuum() -> None:
    """压缩数据库（在健康度/快照流程中调用，释放空间）。"""
    with _lock:
        conn = get_conn()
        conn.execute("VACUUM")
        conn.commit()


def wipe_memories_only() -> int:
    """仅清空派生索引（记忆/图谱/事实），保留每日日志原文。用于重索引。"""
    with _lock:
        conn = get_conn()
        conn.execute("DELETE FROM memories")
        conn.execute("DELETE FROM relations")
        conn.execute("DELETE FROM facts")
        conn.execute("DELETE FROM entities")
        conn.commit()
        return 1


# ── 归档（forget 软删除）────────────────────────────────────────────────
def list_archive(limit: int = 200, offset: int = 0) -> list[dict]:
    """列出归档的记忆（forget 后可恢复）。"""
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM memories_archive ORDER BY archived_at DESC LIMIT ? OFFSET ?",
        (limit, offset)
    ).fetchall()
    return [dict(r) for r in rows]


def restore_from_archive(archive_id: int) -> dict:
    """从归档表恢复一条记忆。"""
    with _lock:
        conn = get_conn()
        row = conn.execute(
            "SELECT * FROM memories_archive WHERE id=?", (archive_id,)
        ).fetchone()
        if not row:
            return {"ok": False, "error": "NOT_FOUND"}
        d = dict(row)
        # 检查是否已恢复
        existing = conn.execute(
            "SELECT id FROM memories WHERE id=?", (d["original_id"],)
        ).fetchone()
        if existing:
            return {"ok": False, "error": "ALREADY_EXISTS"}
        cur = conn.execute(
            """INSERT INTO memories(id, day, source, raw_text, norm_hash, tokens_json,
                                    created_at, last_accessed, access_count, importance,
                                    version, namespace)
               VALUES(?,?,?,?,?,?,?,?,
                       COALESCE((SELECT access_count FROM memories WHERE id=?),0),
                       ?,1,?)""",
            (d["original_id"], d["day"], d["source"], d["raw_text"], d["norm_hash"],
             d["tokens_json"], d["day"] + "T00:00:00", d["day"] + "T00:00:00",
             d["original_id"], d["importance"], d["namespace"]),
        )
        conn.execute("DELETE FROM memories_archive WHERE id=?", (archive_id,))
        conn.commit()
        return {"ok": True, "restored_id": d["original_id"]}


def archive_count() -> int:
    """统计归档记忆数。"""
    conn = get_conn()
    return conn.execute("SELECT COUNT(*) FROM memories_archive").fetchone()[0]


# ── 时间机器 API（v2.7）─────────────────────────────────────────────────
def list_versions(memory_id: int) -> list[dict]:
    """列出某条记忆的完整快照链（按版本号升序）。"""
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM versions WHERE memory_id=? ORDER BY version ASC",
        (memory_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def get_snapshot(memory_id: int, version: int | None = None) -> dict | None:
    """取指定版本快照；version=None 时取最新版本。"""
    conn = get_conn()
    if version is None:
        row = conn.execute(
            "SELECT * FROM versions WHERE memory_id=? ORDER BY version DESC LIMIT 1",
            (memory_id,),
        ).fetchone()
    else:
        row = conn.execute(
            "SELECT * FROM versions WHERE memory_id=? AND version=?",
            (memory_id, version),
        ).fetchone()
    return dict(row) if row else None


def as_of_snapshot(memory_id: int, as_of: str) -> dict | None:
    """查询某时间点（ISO 时间戳/日期）之前该记忆的最新快照。"""
    conn = get_conn()
    # 支持 YYYY-MM-DD 自动补全当天末尾，便于「上周三它记住了什么」
    if len(as_of) == 10:
        as_of = as_of + "T23:59:59"
    row = conn.execute(
        "SELECT * FROM versions WHERE memory_id=? AND ts<=? ORDER BY version DESC LIMIT 1",
        (memory_id, as_of),
    ).fetchone()
    return dict(row) if row else None


def as_of_all(as_of: str, limit: int = 500) -> list[dict]:
    """查询某时间点全库记忆快照（每条记忆在该时刻的最新版本）。"""
    conn = get_conn()
    if len(as_of) == 10:
        as_of = as_of + "T23:59:59"
    rows = conn.execute(
        """SELECT v.* FROM versions v
           JOIN (SELECT memory_id, MAX(version) AS mv FROM versions
                 WHERE ts<=? GROUP BY memory_id) t
             ON v.memory_id=t.memory_id AND v.version=t.mv
           ORDER BY v.ts DESC LIMIT ?""",
        (as_of, limit),
    ).fetchall()
    return [dict(r) for r in rows]


def rollback(memory_id: int, target_version: int,
             actor: str = "self") -> dict:
    """
    回滚到指定版本：生成一条新版本快照（追加），不覆盖历史。
    旧版本快照永久只读可访问。
    """
    with _lock:
        conn = get_conn()
        snap = conn.execute(
            "SELECT * FROM versions WHERE memory_id=? AND version=?",
            (memory_id, target_version),
        ).fetchone()
        if not snap:
            return {"ok": False, "error": "VERSION_NOT_FOUND"}
        cur = conn.execute("SELECT * FROM memories WHERE id=?", (memory_id,)).fetchone()
        if not cur:
            return {"ok": False, "error": "MEMORY_NOT_FOUND"}
        now = datetime.now().isoformat(timespec="seconds")
        new_ver = _next_chain_version(conn, memory_id)
        # 主表恢复到旧值，但 version/version_chain 单调递增（不回退）
        conn.execute(
            """UPDATE memories SET raw_text=?, norm_hash=?, tokens_json=?,
                                   day=?, source=?, namespace=?, importance=?,
                                   version=version+1, version_chain=?
               WHERE id=?""",
            (snap["raw_text"], snap["norm_hash"], snap["tokens_json"],
             snap["day"], snap["source"], snap["namespace"], snap["importance"],
             new_ver, memory_id),
        )
        conn.execute(
            """INSERT INTO versions(memory_id, version, op, ts, actor, raw_text,
                                    norm_hash, tokens_json, day, source, namespace,
                                    importance, evidence_json)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (memory_id, new_ver, "rollback", now, actor, snap["raw_text"],
             snap["norm_hash"], snap["tokens_json"], snap["day"], snap["source"],
             snap["namespace"], snap["importance"],
             json.dumps({"rolled_back_from": target_version}, ensure_ascii=False)),
        )
        conn.commit()
        return {"ok": True, "memory_id": memory_id,
                "from_version": target_version, "new_version": new_ver,
                "raw_text": snap["raw_text"]}


def record_decision(conflict_id: str, entity_name: str, predicate: str,
                    old_value: str, new_value: str, final_value: str,
                    strategy: str, actor: str = "self",
                    evidence: dict | None = None, version_id: int | None = None) -> int:
    """记录一条冲突消解决策（谁/何时/基于什么证据覆盖旧值）。"""
    conn = get_conn()
    with _lock:
        cur = conn.execute(
            """INSERT INTO conflict_decisions(conflict_id, entity_name, predicate,
                                              old_value, new_value, final_value,
                                              strategy, actor, evidence_json,
                                              decided_at, version_id)
               VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
            (conflict_id, entity_name, predicate, old_value, new_value,
             final_value, strategy, actor,
             json.dumps(evidence, ensure_ascii=False) if evidence else None,
             datetime.now().isoformat(timespec="seconds"), version_id),
        )
        conn.commit()
        return int(cur.lastrowid)


def list_decisions(entity_name: str | None = None,
                   limit: int = 100) -> list[dict]:
    """列出冲突消解决策链，可按实体名过滤。"""
    conn = get_conn()
    if entity_name:
        rows = conn.execute(
            "SELECT * FROM conflict_decisions WHERE entity_name=? "
            "ORDER BY decided_at DESC LIMIT ?", (entity_name, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM conflict_decisions ORDER BY decided_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def scan_versions(from_ts: str, to_ts: str,
                  entity_name: str | None = None) -> list[dict]:
    """扫描时间区间内的全部快照（diff 报告的数据源）。"""
    conn = get_conn()
    sql = "SELECT * FROM versions WHERE ts>=? AND ts<=?"
    args: list = [from_ts, to_ts]
    if entity_name:
        # 实体过滤：证据 JSON 或原文中出现实体名
        sql += " AND (raw_text LIKE ? OR evidence_json LIKE ?)"
        args += ["%" + entity_name + "%", "%" + entity_name + "%"]
    sql += " ORDER BY ts ASC, version ASC"
    rows = conn.execute(sql, args).fetchall()
    return [dict(r) for r in rows]


def forget_with_snapshot(memory_id: int, reason: str = "CLI forget request",
                         actor: str = "self") -> dict:
    """遗忘前先写一条 forget 快照，再归档（保证遗忘也可追溯/可回滚）。"""
    with _lock:
        conn = get_conn()
        row = conn.execute(
            "SELECT * FROM memories WHERE id=?", (memory_id,)
        ).fetchone()
        if not row:
            return {"ok": False, "error": "NOT_FOUND"}
        d = dict(row)
        now = datetime.now().isoformat(timespec="seconds")
        existing = conn.execute(
            "SELECT id FROM memories_archive WHERE original_id=?", (memory_id,)
        ).fetchone()
        if not existing:
            conn.execute(
                """INSERT INTO memories_archive(original_id, day, source, raw_text,
                   norm_hash, tokens_json, importance, namespace, archived_at, reason)
                   VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (memory_id, d["day"], d["source"], d["raw_text"], d["norm_hash"],
                 d["tokens_json"], d["importance"], d.get("namespace", "public"),
                 now, reason),
            )
        _write_snapshot(conn, memory_id, "forget", d["raw_text"],
                        norm_hash=d["norm_hash"], tokens_json=d["tokens_json"],
                        day=d["day"], source=d["source"],
                        namespace=d.get("namespace", "public"),
                        importance=d["importance"], actor=actor,
                        evidence={"reason": reason})
        conn.execute("DELETE FROM memories WHERE id=?", (memory_id,))
        conn.commit()
        return {"ok": True, "forgotten_id": memory_id, "archived": True,
                "snapshot_version": d.get("version_chain", 0) + 1}


if __name__ == "__main__":
    print("DB:", config.DB_PATH)
    print("memories:", count_memories(), "entities:", count_entities(),
          "relations:", count_relations())
