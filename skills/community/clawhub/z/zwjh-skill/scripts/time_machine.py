# -*- coding: utf-8 -*-
"""
记忆时间机器（v2.7）—— 查询「上周三它记住了什么」并支持一键回滚。

核心约定：
  - 快照不可变：每次 deposit / 修改 / 冲突消解 / 遗忘都追加一条 versions 记录
  - 回滚是追加新版本（op=rollback），不是覆盖历史
  - 1 万条规模下查询走 (memory_id, version) 与 ts 索引，避免全表扫描

纯标准库实现，零密钥、零外部依赖。
"""

from __future__ import annotations

from . import store, embeddings


def query_as_of(keyword: str, as_of: str, top_k: int = 8) -> list[dict]:
    """
    查询某时间点的记忆快照，按关键词相关度排序。

    as_of 支持 ISO 时间戳或 YYYY-MM-DD（自动补全当天末尾）。
    已遗忘（op=forget）的快照视为该时刻不存在，不返回。
    """
    snaps = store.as_of_all(as_of, limit=10000)
    live = [s for s in snaps if s["op"] != "forget"]
    if not live:
        return []

    if not keyword or not keyword.strip():
        out = sorted(live, key=lambda s: (s["ts"] or ""), reverse=True)[:top_k]
        return [_pack(s, 1.0) for s in out]

    qtoks = set(embeddings.tokenize(keyword))
    scored = []
    for s in live:
        toks = set()
        try:
            import json
            toks = set(json.loads(s.get("tokens_json") or "[]"))
        except Exception:
            pass
        score = embeddings.jaccard(qtoks, toks) if toks else 0.0
        if score <= 0:
            # 回退：原文子串命中
            score = 0.3 if keyword.strip() in (s.get("raw_text") or "") else 0.0
        if score > 0:
            scored.append((score, s))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [_pack(s, score) for score, s in scored[:top_k]]


def _pack(snap: dict, score: float) -> dict:
    return {
        "memory_id": snap["memory_id"],
        "version": snap["version"],
        "as_of_version": snap["version"],
        "op": snap["op"],
        "ts": snap["ts"],
        "actor": snap.get("actor"),
        "day": snap.get("day"),
        "source": snap.get("source"),
        "namespace": snap.get("namespace"),
        "raw_text": snap.get("raw_text"),
        "score": round(score, 4),
        "snippet": (snap.get("raw_text") or "")[:120],
    }


def as_of_all(as_of: str, limit: int = 500) -> list[dict]:
    """查询某时间点全库记忆的最新快照（转发 store）。"""
    return store.as_of_all(as_of, limit=limit)


def history(memory_id: int) -> list[dict]:
    """列出某条记忆的完整版本链（不可变历史）。"""
    return store.list_versions(memory_id)


def rollback(memory_id: int, target_version: int, actor: str = "self") -> dict:
    """回滚到指定版本：生成新版本，旧版本仍可访问。"""
    return store.rollback(memory_id, target_version, actor=actor)


def audit_trail(memory_id: int) -> dict:
    """某条记忆的完整审计链：快照 + 关联冲突决策。"""
    versions = store.list_versions(memory_id)
    decisions = [
        d for d in store.list_decisions(limit=1000)
        if any(v.get("evidence_json") and
               d.get("conflict_id") in v["evidence_json"] for v in versions)
    ]
    return {"memory_id": memory_id, "versions": versions,
            "decisions": decisions,
            "count": len(versions), "decision_count": len(decisions)}


def stats() -> dict:
    """版本链统计（用于 health / status）。"""
    conn = store.get_conn()
    row = conn.execute(
        "SELECT COUNT(*) AS n, COUNT(DISTINCT memory_id) AS m FROM versions"
    ).fetchone()
    decisions = conn.execute("SELECT COUNT(*) FROM conflict_decisions").fetchone()[0]
    return {"snapshots": row["n"], "versioned_memories": row["m"],
            "conflict_decisions": decisions}


if __name__ == "__main__":
    print(stats())
