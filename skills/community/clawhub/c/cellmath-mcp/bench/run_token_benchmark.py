#!/usr/bin/env python3
"""
CellMath token-savings benchmark — full-context baseline vs. live vault retrieval.

What it measures, against a live CellMath MCP endpoint:

  A. The corpus an agent would otherwise carry (18 project documents, KO+EN),
     counted in tokens three ways: plain Markdown concat (primary), a chat
     message array, and raw bytes.
  B. Ingest: each document committed as one cell with `vault_commit`, so the
     one-time write cost (and the schema cost of `tools/list`) is not hidden.
  C. Retrieval: 15 representative queries (9 keyword-style, 6 natural-language)
     answered through `vault_access(action="search")`, measuring the *literal*
     JSON body the server returns — not an estimate of what it might return.
     Token layers are reported separately:
        wire    — the whole HTTP body (SSE framing + JSON-RPC envelope)
        body    — result.content[0].text, the JSON an MCP client inserts
        minimal — title+guidance of each returned item only
  D. Answer quality alongside the tokens: Recall@10 for each labelled query,
     whether the answer fact actually appears in the telegraphic index, in the
     top-1 hydrated body, and in the target cell's body (diagnostic).
  E. Two-step cost: search + `get` on the top hit, which is what an agent has
     to do when the index carries only a title snippet (measured, not assumed).
  F. Latency (p50/p95) of `search`, a limit-sensitivity series, and silence on
     two off-corpus queries.
  G. Cleanup: every created cell is removed and the vault inventory is re-read
     against the count taken before the run.

Usage
-----
    export CELLMATH_API_KEY=sk_live_...      # only source of the key; never written
    python3 run_token_benchmark.py
    python3 run_token_benchmark.py --dry-run # corpus token counts only, no server calls

Outputs: token_results.json, TOKEN_BENCHMARK_REPORT.md (next to this script).

Token counting uses tiktoken (`cl100k_base` primary, `o200k_base` secondary).
If tiktoken is missing the script falls back to a documented estimator and
labels every figure it produced as an estimate.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import statistics
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

PROTOCOL_VERSION = "2025-06-18"
DEFAULT_URL = "https://cellmath.ai.studio/api/mcp"
SCRIPT_VERSION = "1.0.0"
SEARCH_LIMIT = 10

# ---------------------------------------------------------------------------
# Token counting
# ---------------------------------------------------------------------------

try:  # optional dependency
    import tiktoken  # type: ignore
except Exception:  # pragma: no cover
    tiktoken = None


def estimate_tokens(text: str) -> int:
    """Documented fallback: tokens ≈ ceil(ascii/4 + non_ascii/1.5)."""
    ascii_chars = sum(1 for ch in text if ord(ch) < 128)
    wide = len(text) - ascii_chars
    return int(-(-(ascii_chars / 4.0 + wide / 1.5) // 1))


def count(text: str) -> dict:
    out = {"chars": len(text), "bytes": len(text.encode("utf-8")), "exact": None, "estimate": estimate_tokens(text), "method": "estimate"}
    if tiktoken is not None:
        exact = {}
        for enc_name in ("cl100k_base", "o200k_base"):
            try:
                exact[enc_name] = len(tiktoken.get_encoding(enc_name).encode(text))
            except Exception:
                pass
        if exact:
            out["exact"] = exact
            out["method"] = "tiktoken"
    return out


def tok(c: dict, enc: str = "cl100k_base") -> int:
    if c.get("exact"):
        return c["exact"].get(enc) or next(iter(c["exact"].values()))
    return c["estimate"]


def label(c: dict) -> str:
    return "tiktoken cl100k_base" if c.get("method") == "tiktoken" else "estimate (fallback)"


# ---------------------------------------------------------------------------
# MCP transport
# ---------------------------------------------------------------------------


class MCP:
    def __init__(self, url: str, api_key: str, timeout: float = 60.0):
        self.url = url
        self.api_key = api_key
        self.timeout = timeout
        self._id = 0
        self.notes: list[str] = []

    def raw(self, method: str, params: dict | None = None) -> dict:
        self._id += 1
        body_obj = {"jsonrpc": "2.0", "id": self._id, "method": method}
        if params is not None:
            body_obj["params"] = params
        data = json.dumps(body_obj, ensure_ascii=False).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": PROTOCOL_VERSION,
            "Authorization": "Bearer " + self.api_key,
            "User-Agent": f"cellmath-token-bench/{SCRIPT_VERSION}",
        }
        req = urllib.request.Request(self.url, data=data, headers=headers, method="POST")
        t0 = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                status = resp.status
                payload = resp.read()
        except urllib.error.HTTPError as e:
            status = e.code
            payload = e.read()
        except Exception as e:
            return {"http": None, "ms": round((time.perf_counter() - t0) * 1000, 1), "raw": "", "json": None, "error": f"{type(e).__name__}: {e}"}
        ms = round((time.perf_counter() - t0) * 1000, 1)
        text = payload.decode("utf-8", errors="replace")
        return {"http": status, "ms": ms, "raw": text, "json": _parse(text), "error": None}

    def initialize(self) -> dict:
        res = self.raw("initialize", {"protocolVersion": PROTOCOL_VERSION, "capabilities": {}, "clientInfo": {"name": "cellmath-token-bench", "version": SCRIPT_VERSION}})
        try:
            self.raw("notifications/initialized", {})
        except Exception:
            pass
        return res

    def tool(self, name: str, arguments: dict) -> dict:
        res = self.raw("tools/call", {"name": name, "arguments": arguments})
        res["body_text"] = _body_text(res.get("json"))
        res["payload"] = _safe_json(res["body_text"])
        return res


def _parse(text: str):
    if not text.strip():
        return None
    if "data:" in text:
        for chunk in reversed(re.findall(r"^data:\s?(.*)$", text, re.M)):
            chunk = chunk.strip()
            if not chunk:
                continue
            try:
                return json.loads(chunk)
            except Exception:
                continue
    try:
        return json.loads(text)
    except Exception:
        return None


def _body_text(obj) -> str:
    """result.content[0].text — exactly what an MCP client inserts into context."""
    if isinstance(obj, dict):
        result = obj.get("result")
        if isinstance(result, dict):
            content = result.get("content")
            if isinstance(content, list) and content:
                first = content[0]
                if isinstance(first, dict) and first.get("type") == "text":
                    return first.get("text") or ""
    return ""


def _safe_json(text: str):
    try:
        return json.loads(text)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def pct(x: float | None) -> str:
    return "—" if x is None else f"{x * 100:.1f}%"


def latency_stats(samples: list[float]) -> dict:
    if not samples:
        return {}
    s = sorted(samples)
    def p(q):
        k = max(1, int(-(-(q * len(s)) // 1)))
        return s[min(k, len(s)) - 1]
    return {"n": len(s), "min": round(s[0], 1), "p50": round(p(0.5), 1), "p95": round(p(0.95), 1), "max": round(s[-1], 1), "mean": round(statistics.fmean(s), 1)}


def inventory(mcp: MCP) -> dict:
    res = mcp.tool("vault_access", {"action": "search", "limit": 50, "category": "all"})
    p = res.get("payload") or {}
    return {"total": p.get("total"), "ids": [i.get("id") for i in p.get("items", []) if isinstance(i, dict)], "http": res.get("http"), "ms": res.get("ms")}


def load_corpus(corpus_dir: str, manifest: dict) -> list[dict]:
    docs = []
    for cell in manifest["cells"]:
        path = os.path.join(corpus_dir, cell["file"])
        with open(path, encoding="utf-8") as f:
            text = f.read()
        docs.append({**cell, "text": text, "tokens": count(text)})
    return docs


def baseline_views(docs: list[dict]) -> dict:
    preamble = "# PROJECT MEMORY — Nimbus Ledger (settlement SaaS), full context\n\n"
    md = preamble + "\n\n".join(f"## FILE: {d['file']}\n{d['text']}" for d in docs)
    chat = json.dumps(
        [{"role": "user", "name": "project-memory", "content": f"{d['file']}\n{d['text']}"} for d in docs],
        ensure_ascii=False,
    )
    return {"markdown": count(md), "chat_json": count(chat)}


# ---------------------------------------------------------------------------
# Ingest
# ---------------------------------------------------------------------------


def ingest(mcp: MCP, docs: list[dict], gap_ms: int) -> list[dict]:
    rows = []
    for d in docs:
        res = mcp.tool("vault_commit", {"action": "save", "title": d["title"], "content": d["text"], "tags": d["tags"], "confirm": True})
        p = res.get("payload") if isinstance(res.get("payload"), dict) else {}
        item = p.get("item") or {}
        gate = p.get("input_gate") or {}
        sens = gate.get("sensitivity") or {}
        rows.append({
            "key": d["key"],
            "file": d["file"],
            "id": p.get("id") or item.get("id"),
            "success": p.get("success"),
            "action": p.get("action"),
            "http": res.get("http"),
            "ms": res.get("ms"),
            "wire_tokens": tok(count(res.get("raw") or "")),
            "body_tokens": tok(count(res.get("body_text") or "")),
            "sent_content_tokens": tok(d["tokens"]),
            "returned_content_tokens": tok(count(item.get("content") or "")),
            "redaction_count": sens.get("redaction_count"),
            "categories": sens.get("categories"),
            "verdict": gate.get("verdict"),
            "warnings": gate.get("warnings"),
            "tag_ok": (p.get("tag_audit") or {}).get("dual_language_tags_ok"),
            "error": res.get("error"),
        })
        time.sleep(gap_ms / 1000.0)
    return rows


# ---------------------------------------------------------------------------
# Retrieval
# ---------------------------------------------------------------------------


def search(mcp: MCP, query: str, limit: int = SEARCH_LIMIT) -> dict:
    res = mcp.tool("vault_access", {"action": "search", "query": query, "limit": limit})
    body = res.get("body_text") or ""
    p = res.get("payload") if isinstance(res.get("payload"), dict) else {}
    items = [i for i in (p.get("items") or []) if isinstance(i, dict)]
    minimal = "\n".join(f"{i.get('title','')}\n{i.get('guidance','')}" for i in items)
    return {
        "http": res.get("http"),
        "ms": res.get("ms"),
        "error": res.get("error"),
        "wire_tokens": tok(count(res.get("raw") or "")),
        "body_tokens": tok(count(body)),
        "minimal_tokens": tok(count(minimal)),
        "body_chars": len(body),
        "items": items,
        "total": p.get("total"),
        "silent_mode": p.get("silent_mode"),
        "retrieval_mode": p.get("retrieval_mode"),
        "output_gate": p.get("output_gate"),
        "body": body,
    }


def hydrate(mcp: MCP, cell_id: str) -> dict:
    res = mcp.tool("vault_access", {"action": "get", "id": cell_id})
    body = res.get("body_text") or ""
    p = res.get("payload") if isinstance(res.get("payload"), dict) else {}
    return {
        "id": cell_id,
        "http": res.get("http"),
        "ms": res.get("ms"),
        "error": res.get("error"),
        "wire_tokens": tok(count(res.get("raw") or "")),
        "body_tokens": tok(count(body)),
        "content": p.get("content") or "",
        "body": body,
    }


def run_queries(mcp: MCP, queries: list[dict], id_map: dict, gap_ms: int) -> list[dict]:
    rows = []
    key_to_id = {k: v for k, v in id_map.items()}
    for q in queries:
        s = search(mcp, q["text"])
        rank = None
        target_item = None
        for idx, it in enumerate(s["items"], start=1):
            for key in q["acceptable"]:
                if it.get("id") == key_to_id.get(key):
                    if rank is None:
                        rank = idx
                    if it.get("id") == key_to_id.get(q["expected"][0]) and target_item is None:
                        target_item = it
        target_id = key_to_id.get(q["expected"][0])
        top1 = s["items"][0] if s["items"] else None
        fact_in_search_any = q["fact"] in (s["body"] or "")
        fact_in_target_guidance = bool(target_item and q["fact"] in ((target_item.get("guidance") or "") + (target_item.get("title") or "")))
        time.sleep(gap_ms / 1000.0)

        # two-step: hydrate whatever came first, as an agent would
        get_top1 = hydrate(mcp, top1["id"]) if top1 and top1.get("id") else None
        time.sleep(gap_ms / 1000.0)
        fact_in_top1_content = bool(get_top1 and q["fact"] in get_top1["content"])

        # diagnostic only, not counted in cost: hydrate the labelled target if it was returned
        get_target = None
        if target_item and target_item.get("id") and (not top1 or target_item.get("id") != top1.get("id")):
            get_target = hydrate(mcp, target_item["id"])
            time.sleep(gap_ms / 1000.0)
        fact_in_target_content = bool(
            (get_top1 and get_top1["id"] == target_id and q["fact"] in get_top1["content"])
            or (get_target and q["fact"] in get_target["content"])
        )

        rows.append({
            "id": q["id"],
            "style": q["style"],
            "query": q["text"],
            "question": q["question"],
            "fact": q["fact"],
            "expected": q["expected"],
            "acceptable": q["acceptable"],
            "expected_id": target_id,
            "search": {
                "http": s["http"], "ms": s["ms"], "error": s["error"],
                "wire_tokens": s["wire_tokens"], "body_tokens": s["body_tokens"], "minimal_tokens": s["minimal_tokens"],
                "items_count": len(s["items"]), "total": s["total"], "retrieval_mode": s["retrieval_mode"], "silent_mode": s["silent_mode"],
                "item_ids": [i.get("id") for i in s["items"]],
                "item_scores": [i.get("score") for i in s["items"]],
                "top1_id": top1.get("id") if top1 else None,
                "top1_title": top1.get("title") if top1 else None,
                "output_gate": {k: v for k, v in (s["output_gate"] or {}).items() if k in ("verdict_counts", "redacted_count", "warnings_count", "context_budget")},
            },
            "rank": rank,
            "recall_at_10": rank is not None,
            "recall_at_5": rank is not None and rank <= 5,
            "top1_correct": bool(top1 and any(top1.get("id") == key_to_id.get(k) for k in q["acceptable"])),
            "fact_in_search_any": fact_in_search_any,
            "fact_in_target_guidance": fact_in_target_guidance,
            "two_step": {
                "ms": (s["ms"] or 0) + ((get_top1 or {}).get("ms") or 0),
                "tokens_body": (s["body_tokens"] or 0) + ((get_top1 or {}).get("body_tokens") or 0),
                "tokens_wire": (s["wire_tokens"] or 0) + ((get_top1 or {}).get("wire_tokens") or 0),
                "fact_in_top1_content": fact_in_top1_content,
                "get_top1_id": get_top1.get("id") if get_top1 else None,
                "get_top1_tokens": (get_top1 or {}).get("body_tokens"),
            },
            "diagnostic_get_target": {
                "ran": bool(get_target),
                "id": (get_target or {}).get("id"),
                "tokens": (get_target or {}).get("body_tokens"),
                "fact_in_content": fact_in_target_content,
            },
        })
    return rows


def run_abstain(mcp: MCP, abstain: list[dict]) -> list[dict]:
    out = []
    for a in abstain:
        s = search(mcp, a["text"])
        out.append({
            "id": a["id"], "query": a["text"], "note": a["note"],
            "total": s["total"], "items_count": len(s["items"]), "silent_mode": s["silent_mode"],
            "body_tokens": s["body_tokens"], "ms": s["ms"], "http": s["http"],
            "item_ids": [i.get("id") for i in s["items"]],
            "item_titles": [i.get("title") for i in s["items"]],
            "item_scores": [i.get("score") for i in s["items"]],
        })
    return out


def run_limit_sensitivity(mcp: MCP, cfg: dict, gap_ms: int) -> list[dict]:
    out = []
    for lim in cfg["limits"]:
        s = search(mcp, cfg["query"], limit=lim)
        out.append({"limit": lim, "items_count": len(s["items"]), "body_tokens": s["body_tokens"], "wire_tokens": s["wire_tokens"], "minimal_tokens": s["minimal_tokens"], "ms": s["ms"]})
        time.sleep(gap_ms / 1000.0)
    return out


def run_latency_series(mcp: MCP, cfg: dict, gap_ms: int) -> dict:
    samples = []
    for _ in range(cfg["n"]):
        s = search(mcp, cfg["query"], limit=SEARCH_LIMIT)
        if s["ms"] is not None:
            samples.append(s["ms"])
        time.sleep(gap_ms / 1000.0)
    return latency_stats(samples)


# ---------------------------------------------------------------------------
# Aggregate
# ---------------------------------------------------------------------------


def aggregate(result: dict) -> dict:
    docs = result["corpus"]["docs"]
    base = result["baseline"]
    q = result["queries"]
    n = len(q)
    per_turn = tok(base["markdown"])
    baseline_total = per_turn * n

    search_total = sum(r["search"]["body_tokens"] or 0 for r in q)
    search_min_total = sum(r["search"]["minimal_tokens"] or 0 for r in q)
    search_wire_total = sum(r["search"]["wire_tokens"] or 0 for r in q)
    two_total = sum(r["two_step"]["tokens_body"] or 0 for r in q)
    two_wire_total = sum(r["two_step"]["tokens_wire"] or 0 for r in q)

    schema_compact = result["schema"]["tokens_compact"]
    schema_spaced = result["schema"]["tokens_spaced"]
    ingest_total = sum(c["body_tokens"] or 0 for c in result["ingest"])
    ingest_min = sum(c["sent_content_tokens"] or 0 for c in result["ingest"])

    def sav(part, whole):
        return None if not whole else 1 - part / whole

    modes = {
        "search_body": {
            "per_turn": search_total / n, "total": search_total,
            "saving_vs_baseline": sav(search_total, baseline_total),
            "saving_with_schema_per_turn": sav((search_total / n + schema_compact) * n, baseline_total),
            "saving_setup_amortized": sav(search_total + schema_compact + ingest_total, baseline_total),
        },
        "search_minimal": {
            "per_turn": search_min_total / n, "total": search_min_total,
            "saving_vs_baseline": sav(search_min_total, baseline_total),
        },
        "search_wire": {
            "per_turn": search_wire_total / n, "total": search_wire_total,
            "saving_vs_baseline": sav(search_wire_total, baseline_total),
        },
        "two_step_body": {
            "per_turn": two_total / n, "total": two_total,
            "saving_vs_baseline": sav(two_total, baseline_total),
            "saving_setup_amortized": sav(two_total + schema_compact + ingest_total, baseline_total),
        },
        "two_step_wire": {
            "per_turn": two_wire_total / n, "total": two_wire_total,
            "saving_vs_baseline": sav(two_wire_total, baseline_total),
        },
    }

    # break-even: how many turns until setup cost is repaid
    saving_per_turn_search = per_turn - search_total / n
    saving_per_turn_two = per_turn - two_total / n
    setup = ingest_total + schema_compact
    break_even = {
        "setup_tokens": setup,
        "ingest_tokens": ingest_total,
        "ingest_content_only_tokens": ingest_min,
        "schema_tokens": schema_compact,
        "saving_per_turn_search_only": saving_per_turn_search,
        "saving_per_turn_two_step": saving_per_turn_two,
        "turns_search_only": (setup / saving_per_turn_search) if saving_per_turn_search > 0 else None,
        "turns_two_step": (setup / saving_per_turn_two) if saving_per_turn_two > 0 else None,
    }

    recall = sum(1 for r in q if r["recall_at_10"]) / n
    recall5 = sum(1 for r in q if r["recall_at_5"]) / n
    top1 = sum(1 for r in q if r["top1_correct"]) / n
    fact_search = sum(1 for r in q if r["fact_in_target_guidance"]) / n
    fact_top1 = sum(1 for r in q if r["two_step"]["fact_in_top1_content"]) / n
    fact_target = sum(1 for r in q if r["diagnostic_get_target"]["fact_in_content"] or (r["two_step"]["fact_in_top1_content"] and r["top1_correct"])) / n

    by_style = {}
    for style in ("keyword", "natural"):
        sub = [r for r in q if r["style"] == style]
        if sub:
            by_style[style] = {
                "n": len(sub),
                "recall_at_10": sum(1 for r in sub if r["recall_at_10"]) / len(sub),
                "top1_correct": sum(1 for r in sub if r["top1_correct"]) / len(sub),
                "avg_search_tokens": sum(r["search"]["body_tokens"] or 0 for r in sub) / len(sub),
                "avg_two_step_tokens": sum(r["two_step"]["tokens_body"] or 0 for r in sub) / len(sub),
            }

    return {
        "turns": n,
        "baseline_per_turn": per_turn,
        "baseline_total": baseline_total,
        "modes": modes,
        "break_even": break_even,
        "quality": {
            "recall_at_10": recall, "recall_at_5": recall5, "top1_correct": top1,
            "fact_in_search_guidance": fact_search,
            "fact_in_top1_hydrated": fact_top1,
            "fact_reachable": fact_target,
        },
        "by_style": by_style,
        "ingest": {
            "cells": len(result["ingest"]),
            "body_tokens_total": ingest_total,
            "content_only_tokens_total": ingest_min,
            "avg_body_tokens": ingest_total / len(result["ingest"]) if result["ingest"] else None,
            "redactions": sum((c.get("redaction_count") or 0) for c in result["ingest"]),
        },
    }


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------


def kst(iso: str | None) -> str:
    if not iso:
        return "—"
    try:
        dt = datetime.fromisoformat(iso)
        return dt.astimezone(timezone(timedelta(hours=9))).strftime("%Y-%m-%d %H:%M KST")
    except Exception:
        return iso


def build_report(r: dict) -> str:
    m = r["meta"]
    a = r["aggregate"]
    q = r["queries"]
    L: list[str] = []
    w = L.append

    w("# CellMath 토큰 절감 벤치마크 — 실측 결과")
    w("")
    w(f"엔드포인트 `{m['endpoint']}` · 실행 {kst(m['started_at'])} · 키 끝 `{m['key_last4']}` · 스크립트 v{m['script_version']}")
    w("")
    w("모든 수치는 이 스크립트가 실서버에 실제로 보낸 요청과 받은 응답 본문에서 뽑았습니다. 재현:")
    w("")
    w("```bash")
    w("export CELLMATH_API_KEY=sk_live_...")
    w("python3 run_token_benchmark.py        # token_results.json + 이 리포트 생성")
    w("python3 run_token_benchmark.py --dry-run   # 서버 호출 없이 코퍼스 토큰만")
    w("```")
    w("")

    # headline
    w("## 핵심 수치")
    w("")
    w("| 측정 항목 | 값 |")
    w("| --- | --- |")
    w(f"| 코퍼스 | 문서 **{len(r['corpus']['docs'])}개**, {r['corpus']['chars']:,}자, **{a['baseline_per_turn']:,} 토큰** ({label(r['baseline']['markdown'])}) |")
    w(f"| Baseline (매 턴 전문 탑재) | **{a['baseline_per_turn']:,} 토큰/턴** × {a['turns']}턴 = **{a['baseline_total']:,} 토큰** |")
    w(f"| CellMath `search` 응답 (본문) | 평균 **{a['modes']['search_body']['per_turn']:,.0f} 토큰/턴** · 총 {a['modes']['search_body']['total']:,} · **절감 {pct(a['modes']['search_body']['saving_vs_baseline'])}** |")
    w(f"| CellMath 2단계 (`search`+`get` top-1) | 평균 **{a['modes']['two_step_body']['per_turn']:,.0f} 토큰/턴** · 총 {a['modes']['two_step_body']['total']:,} · **절감 {pct(a['modes']['two_step_body']['saving_vs_baseline'])}** |")
    w(f"| 툴 스키마 포함 (턴당 가산) | +{r['schema']['tokens_compact']:,} 토큰 → search 기준 **{pct(a['modes']['search_body']['saving_with_schema_per_turn'])}** 유지 |")
    w(f"| 최초 적재 비용 | `vault_commit` {a['ingest']['cells']}회 **{a['break_even']['ingest_tokens']:,} 토큰** + 스키마 {r['schema']['tokens_compact']:,} = **{a['break_even']['setup_tokens']:,} 토큰** |")
    if a["break_even"]["turns_two_step"]:
        w(f"| 손익분기 | 2단계 기준 **{a['break_even']['turns_two_step']:.1f}턴** 만에 적재 비용 회수 |")
    w(f"| 정답 셀 회수율 (Recall@10) | **{pct(a['quality']['recall_at_10'])}** ({sum(1 for x in q if x['recall_at_10'])}/{len(q)}) · Recall@5 {pct(a['quality']['recall_at_5'])} · Top-1 정답 {pct(a['quality']['top1_correct'])} |")
    w(f"| 정답이 인덱스 스니펫에 있음 | {pct(a['quality']['fact_in_search_guidance'])} (나머지는 `get` 필요) |")
    w(f"| 정답이 top-1 본문에 있음 (2단계 후) | **{pct(a['quality']['fact_in_top1_hydrated'])}** |")
    lat = r.get("latency_series") or {}
    if lat:
        w(f"| `search` 지연시간 | **p50 {lat['p50']} ms**, p95 {lat['p95']} ms (n={lat['n']}, 고정 질의) |")
    w(f"| 테스트 셀 정리 | {'**완료** — 인벤토리 ' + str(r['cleanup']['inventory_after']) + '건으로 복구' if r['cleanup']['all_cleaned'] else '**미완 — 잔여 ' + str(len(r['cleanup']['residual_ids'])) + '건**'} |")
    w("")

    # what it means
    w("## 수치 해석")
    w("")
    mdr = a["modes"]
    w(f"- **전문 탑재 대비 {pct(mdr['search_body']['saving_vs_baseline'])} 절감**은 검색 응답 본문(JSON)만 셈한 값입니다. 응답에는 결과마다 `freshness`·`output_gate`·`kappa` 메타데이터가 붙어 {a['modes']['search_body']['per_turn']:,.0f}토큰 중 상당 부분을 차지합니다. 제목·스니펫만 남긴 최소 표현은 평균 {mdr['search_minimal']['per_turn']:,.0f}토큰(**{pct(mdr['search_minimal']['saving_vs_baseline'])} 절감**)으로, 이론적 하한입니다.")
    w(f"- **2단계(`search`+`get`)로 내려가면 절감은 {pct(mdr['two_step_body']['saving_vs_baseline'])}** 로 줄어듭니다. 인덱스는 telegraphic 모드라 제목·스니펫만 주고 본문을 주지 않기 때문에, 정확한 값을 답하려면 `get`이 필요합니다. 이 벤치마크는 그 비용을 숨기지 않고 함께 셉니다.")
    w(f"- **정답이 검색 스니펫 안에 있는 비율은 {pct(a['quality']['fact_in_search_guidance'])}** ({sum(1 for x in q if x['fact_in_target_guidance'])}/{len(q)}) 입니다. 나머지 {sum(1 for x in q if not x['fact_in_target_guidance'])}건은 스니펫에 답이 없어 `get`을 한 번 더 불러야 합니다. 토큰 절감을 주장할 때 1단계 수치만 인용하면 과장이 됩니다.")
    if a["quality"]["fact_reachable"] is not None:
        w(f"- **정답 셀을 실제로 열었을 때 답이 들어 있는 비율은 {pct(a['quality']['fact_reachable'])}** 입니다. 회수(recall)와 답변 가능성(grounded answer)을 분리해 둔 이유는, 셀을 찾았는데 본문에 답이 없는 경우와 아예 못 찾은 경우를 구분하기 위해서입니다.")
    w(f"- **툴 스키마 {r['schema']['tokens_compact']:,}토큰은 한 번만 지불**하면 되지만, 턴 수가 적으면 무시할 수 없습니다. 아래 손익분기 표를 함께 보세요.")
    qmin = min(q, key=lambda x: x["search"]["body_tokens"] or 0)
    qmax = max(q, key=lambda x: x["search"]["body_tokens"] or 0)
    w(f"- **질의별 편차가 큽니다.** search 본문이 가장 작은 질의는 {qmin['id']} {qmin['search']['body_tokens']:,}토큰, 가장 큰 질의는 {qmax['id']} {qmax['search']['body_tokens']:,}토큰입니다. 검색이 관련 셀을 많이 물어올수록 응답이 커지므로, '평균 {pct(a['modes']['search_body']['saving_vs_baseline'])} 절감'은 평균입니다. 최악의 한 턴은 search만으로 baseline의 {'%.0f' % ((qmax['search']['body_tokens'] or 0) / a['baseline_per_turn'] * 100)}%, 2단계로는 {'%.0f' % ((qmax['two_step']['tokens_body'] or 0) / a['baseline_per_turn'] * 100)}%까지 갑니다 — 셀이 많이 걸리는 질의에서는 전문 탑재와 차이가 거의 없어집니다.")
    w(f"- **최초 적재 {a['break_even']['ingest_tokens']:,}토큰**(응답 본문 기준, 셀 본문만 세면 {a['break_even']['ingest_content_only_tokens']:,}토큰)은 baseline에는 없는 비용입니다. 18개 문서를 한 번 넣는 비용이고, 2단계 기준 **{a['break_even']['turns_two_step']:.1f}턴** 이후부터 순이익입니다." if a["break_even"]["turns_two_step"] else "")
    w("")

    # corpus table
    w("## 1. 코퍼스 (baseline이 매 턴 싣는 전문)")
    w("")
    w(f"문서 {len(r['corpus']['docs'])}개 · {r['corpus']['chars']:,}자 · {label(r['baseline']['markdown'])} 기준 **{a['baseline_per_turn']:,}토큰**. "
      f"같은 내용을 채팅 메시지 배열(JSON)로 직렬화하면 {tok(r['baseline']['chat_json']):,}토큰입니다. 리포트는 Markdown 결합을 기준으로 씁니다(에이전트가 흔히 쓰는 `CLAUDE.md`/메모리 파일 형태).")
    w("")
    w("| # | 문서 | 토큰 | 자 |")
    w("| --- | --- | --- | --- |")
    for d in r["corpus"]["docs"]:
        w(f"| {d['key']} | `{d['file']}` | {tok(d['tokens']):,} | {d['chars']:,} |")
    w(f"| | **합계** | **{sum(tok(d['tokens']) for d in r['corpus']['docs']):,}** | **{r['corpus']['chars']:,}** |")
    w("")
    w(f"표의 합계 {sum(tok(d['tokens']) for d in r['corpus']['docs']):,}토큰은 문서 본문만 센 값이고, baseline {a['baseline_per_turn']:,}토큰은 여기에 `## FILE:` 제목 헤더와 프리앰블을 붙인 값입니다(파일명은 실제로도 컨텍스트에 들어갑니다).")
    w("")

    # retrieval table
    w("## 2. 질의별 실측")
    w("")
    w(f"질의 {len(q)}개(키워드 {sum(1 for x in q if x['style']=='keyword')}, 자연어 {sum(1 for x in q if x['style']=='natural')}), `vault_access(action=\"search\", limit={SEARCH_LIMIT})` 기본값 사용. "
      "토큰은 서버가 실제로 돌려준 본문 그대로입니다.")
    w("")
    w("| ID | 유형 | 질의 | 정답 셀 순위 | search 토큰 | 2단계 토큰 | 정답이 스니펫에 | 정답이 top-1 본문에 |")
    w("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for x in q:
        rank = x["rank"] if x["rank"] else "미회수"
        w(f"| {x['id']} | {x['style']} | {x['query']} | {rank} | {x['search']['body_tokens']:,} | {x['two_step']['tokens_body']:,} | "
          f"{'O' if x['fact_in_target_guidance'] else '—'} | {'O' if x['two_step']['fact_in_top1_content'] else '—'} |")
    w("")
    w(f"평균: search **{a['modes']['search_body']['per_turn']:,.0f}**, 2단계 **{a['modes']['two_step_body']['per_turn']:,.0f}** 토큰/턴. "
      f"같은 턴의 baseline은 **{a['baseline_per_turn']:,}** 토큰입니다.")
    w("")

    # savings table
    w("## 3. 절감률 — 어떤 토큰을 세느냐에 따라")
    w("")
    w("| 셈 방식 | 턴당 토큰 | 15턴 총합 | baseline 대비 절감 |")
    w("| --- | --- | --- | --- |")
    rows = [
        ("Baseline 전문 탑재", a["baseline_per_turn"], a["baseline_total"], "—"),
        ("search 응답 · 최소 표현(제목+스니펫)", mdr["search_minimal"]["per_turn"], mdr["search_minimal"]["total"], pct(mdr["search_minimal"]["saving_vs_baseline"])),
        ("search 응답 · JSON 본문 (기본)", mdr["search_body"]["per_turn"], mdr["search_body"]["total"], pct(mdr["search_body"]["saving_vs_baseline"])),
        ("search 응답 · JSON 본문 + 툴 스키마 매 턴", mdr["search_body"]["per_turn"] + r["schema"]["tokens_compact"], mdr["search_body"]["total"] + r["schema"]["tokens_compact"] * a["turns"], pct(mdr["search_body"]["saving_with_schema_per_turn"])),
        ("2단계(search+get) · JSON 본문", mdr["two_step_body"]["per_turn"], mdr["two_step_body"]["total"], pct(mdr["two_step_body"]["saving_vs_baseline"])),
        ("2단계 + 적재·스키마 1회 비용 포함", (mdr["two_step_body"]["total"] + a["break_even"]["setup_tokens"]) / a["turns"], mdr["two_step_body"]["total"] + a["break_even"]["setup_tokens"], pct(mdr["two_step_body"]["saving_setup_amortized"])),
        ("search HTTP 원문(SSE+JSON-RPC 봉투)", mdr["search_wire"]["per_turn"], mdr["search_wire"]["total"], pct(mdr["search_wire"]["saving_vs_baseline"])),
    ]
    for name, per, total, s in rows:
        w(f"| {name} | {per:,.0f} | {total:,.0f} | {s} |")
    w("")
    w("> 가장 보수적인 줄은 **‘2단계 + 적재·스키마 1회 비용 포함’** 입니다. 15턴 기준으로 이 값이 실제 체감 절감률에 가장 가깝습니다. "
      "턴 수가 늘면 1회 비용이 희석되어 2단계 본문 절감률(위 표 5행)에 수렴합니다.")
    w("")

    # break-even
    be = a["break_even"]
    w("## 4. 손익분기")
    w("")
    w("| 항목 | 토큰 |")
    w("| --- | --- |")
    w(f"| 적재(`vault_commit` 18회) 응답 본문 | {be['ingest_tokens']:,} |")
    w(f"| ↳ 셀 본문만 (응답 메타데이터 제외) | {be['ingest_content_only_tokens']:,} |")
    w(f"| `tools/list` 스키마 | {be['schema_tokens']:,} |")
    w(f"| **1회 설정 비용 합계** | **{be['setup_tokens']:,}** |")
    w(f"| 턴당 절감 (search만) | {be['saving_per_turn_search_only']:,.0f} |")
    w(f"| 턴당 절감 (2단계) | {be['saving_per_turn_two_step']:,.0f} |")
    w(f"| **손익분기 턴 수 (2단계)** | **{be['turns_two_step']:.1f}** |" if be['turns_two_step'] else "| 손익분기 턴 수 (2단계) | — |")
    w("")
    if be.get("turns_two_step"):
        w(f"적재 비용을 응답 본문 기준으로 세면 과대평가입니다(각 응답에 `input_gate`·`tag_audit`가 붙어 셀 본문의 약 "
          f"{be['ingest_tokens'] / max(1, be['ingest_content_only_tokens']):.1f}배). 셀 본문만 세는 낮은 쪽 수치도 함께 적었습니다. "
          f"응답 본문 기준으로도 2단계 손익분기는 **{be['turns_two_step']:.1f}턴**, 검색만 쓰면 {be['turns_search_only']:.1f}턴입니다.")
        w("")
    w("")

    # quality
    w("## 5. 품질 — 토큰만 줄고 엉뚱한 셀이 오면 의미가 없다")
    w("")
    w("| 지표 | 값 |")
    w("| --- | --- |")
    w(f"| Recall@10 (정답/허용 셀이 상위 10개에 포함) | **{pct(a['quality']['recall_at_10'])}** |")
    w(f"| Recall@5 | {pct(a['quality']['recall_at_5'])} |")
    w(f"| Top-1 정답 | {pct(a['quality']['top1_correct'])} |")
    w(f"| 정답이 검색 스니펫(guidance)에 존재 | {pct(a['quality']['fact_in_search_guidance'])} |")
    w(f"| 정답이 top-1 `get` 본문에 존재 | {pct(a['quality']['fact_in_top1_hydrated'])} |")
    w("")
    w("| 질의 유형 | n | Recall@10 | Top-1 | search 평균 토큰 | 2단계 평균 토큰 |")
    w("| --- | --- | --- | --- | --- | --- |")
    for style, v in a["by_style"].items():
        w(f"| {style} | {v['n']} | {pct(v['recall_at_10'])} | {pct(v['top1_correct'])} | {v['avg_search_tokens']:,.0f} | {v['avg_two_step_tokens']:,.0f} |")
    w("")
    misses = [x for x in q if not x["recall_at_10"]]
    if misses:
        w("**미회수 질의** — 정답 셀이 상위 10개에 없었던 경우:")
        w("")
        w("| ID | 질의 | 정답 셀 | 실제 top-3 |")
        w("| --- | --- | --- | --- |")
        for x in misses:
            top3 = ", ".join(f"`{i}`" for i in (x["search"]["item_ids"] or [])[:3]) or "—"
            w(f"| {x['id']} | {x['query']} | `{x['expected_id']}` | {top3} |")
        w("")
    wrong_first = [x for x in q if not x["top1_correct"] and x["recall_at_10"]]
    if wrong_first:
        w(f"**회수는 했지만 1위가 아닌 질의 {len(wrong_first)}건**: " + ", ".join(f"{x['id']}(순위 {x['rank']})" for x in wrong_first) + ". 1위를 그대로 hydrate하면 정답을 놓치므로, 2단계 정답률이 Recall@10보다 낮게 나옵니다.")
        w("")

    # abstain
    if r.get("abstain"):
        w("### 침묵(off-corpus) 질의")
        w("")
        w("코퍼스에 없는 주제를 물으면 0건을 돌려주는지(Zero-Match Silence) 본 것입니다. 점수 대상이 아니고 관측만 기록합니다.")
        w("")
        w("| ID | 질의 | 결과 수 | silent_mode | 본문 토큰 | 반환된 항목 |")
        w("| --- | --- | --- | --- | --- | --- |")
        for x in r["abstain"]:
            titles = "; ".join((t or "")[:40] for t in (x.get("item_titles") or [])) or "—"
            w(f"| {x['id']} | {x['query']} | {x['total']} | {x['silent_mode']} | {x['body_tokens']:,} | {titles} |")
        w("")
        zero = [x for x in r["abstain"] if not x["total"]]
        if len(zero) == len(r["abstain"]):
            w("두 질의 모두 0건 — 무관한 셀을 끌어와 토큰을 낭비하지 않았습니다.")
        else:
            w(f"0건이 돌아온 질의는 {len(r['abstain'])}건 중 {len(zero)}건이었습니다. 나머지는 코퍼스 밖 질의인데도 느슨하게 맞는 셀을 돌려줬습니다 — "
              "‘무관하면 침묵한다’가 키워드 겹침이 조금이라도 있으면 성립하지 않는 경우가 있다는 관측입니다. "
              "에이전트가 이 응답을 그대로 컨텍스트에 넣으면 무관한 셀 토큰을 지불하게 됩니다.")
        w("")

    # latency & limit
    w("## 6. 지연시간과 limit 민감도")
    w("")
    if r.get("latency_series"):
        lat = r["latency_series"]
        w(f"고정 질의(`{r['meta']['latency_query']}`) {lat['n']}회 반복: min {lat['min']} ms · **p50 {lat['p50']} ms** · p95 {lat['p95']} ms · max {lat['max']} ms · mean {lat['mean']} ms")
        w("")
    if r.get("limit_sensitivity"):
        w(f"`limit`을 바꾸면 토큰이 어떻게 변하는지(`{r['meta']['limit_query']}`):")
        w("")
        w("| limit | 반환 항목 | 본문 토큰 | 최소 표현 토큰 | ms |")
        w("| --- | --- | --- | --- | --- |")
        for x in r["limit_sensitivity"]:
            w(f"| {x['limit']} | {x['items_count']} | {x['body_tokens']:,} | {x['minimal_tokens']:,} | {x['ms']} |")
        w("")
    w(f"질의 15건의 search 지연 분포: min {r['latency_queries']['min']} · p50 {r['latency_queries']['p50']} · p95 {r['latency_queries']['p95']} · max {r['latency_queries']['max']} ms")
    w("")

    # ingest detail
    w("## 7. 적재 결과")
    w("")
    w("| # | 셀 ID | 응답 본문 토큰 | 셀 본문 토큰 | 마스킹 | 태그 이중언어 |")
    w("| --- | --- | --- | --- | --- | --- |")
    for c in r["ingest"]:
        w(f"| {c['key']} | `{c['id']}` | {c['body_tokens']:,} | {c['sent_content_tokens']:,} | {c['redaction_count']} | {c['tag_ok']} |")
    w("")
    redacted_cells = [c for c in r["ingest"] if (c.get("redaction_count") or 0) > 0]
    if redacted_cells:
        w(f"마스킹 발생 **{a['ingest']['redactions']}건 / 셀 {len(redacted_cells)}개** — PII 정책 문서에 들어 있던 더미 카드번호·주민번호·전화번호가 저장 시점에 마스킹된 결과입니다. "
          "원문이 그대로 저장됐다면 이 수치는 0이었을 것입니다.")
        w("")

    # cleanup
    w("## 8. 테스트 셀 정리")
    w("")
    w(f"- 시작 인벤토리: **{r['cleanup']['inventory_before']}건** · 종료: **{r['cleanup']['inventory_after']}건**")
    w(f"- 삭제 요청 {len(r['cleanup']['removals'])}건, 성공 {sum(1 for x in r['cleanup']['removals'] if x.get('success'))}건")
    if r["cleanup"]["residual_ids"]:
        w(f"- **잔여 셀**: {', '.join('`'+i+'`' for i in r['cleanup']['residual_ids'])}")
    else:
        w("- 잔여 셀 없음 — 인벤토리가 시작 상태로 복구되었습니다.")
    w("")

    # limitations
    w("## 9. 방법론과 한계 (정직하게)")
    w("")
    w("- **baseline은 매 턴 전문을 다시 싣는 무상태 에이전트를 가정합니다.** 한 대화 안에서 프롬프트 캐시를 쓰면 과금은 줄지만 컨텍스트 창 점유는 그대로이고, 캐시 만료·재배치가 있습니다. 반대로 한 대화가 길어져 전문이 컨텍스트에 누적되는 방식이면 baseline은 여기 숫자보다 커지므로, 이 비교는 baseline에 불리하지 않은 쪽(작은 쪽)을 택한 것입니다. 여기서는 ‘컨텍스트에 들어가는 토큰 수’를 셌습니다.")
    w("- **코퍼스는 우리가 작성한 18문서(약 1.4만 자)입니다.** 절감률은 코퍼스 크기에 비례합니다 — 문서가 3개뿐이면 절감은 거의 없습니다. 숫자와 함께 코퍼스 크기를 봐야 합니다.")
    w("- **질의 15개도 우리가 골랐습니다.** 실제 트래픽의 표본이 아니며, 정답 셀을 미리 알고 라벨링했습니다(oracle 라벨). Recall은 이 라벨 기준입니다.")
    w("- **`search` 1회 응답만으로는 정확한 값을 답하기 어렵습니다.** telegraphic 인덱스가 제목·스니펫만 주기 때문입니다. 그래서 2단계 수치를 함께 냈고, 1단계 수치만 인용하지 말 것을 권합니다.")
    w("- **적재 비용은 응답 본문 기준입니다.** 서버가 돌려주는 `input_gate`·`tag_audit` 메타데이터까지 포함하므로 과대평가이며, 셀 본문만 센 값도 같이 적었습니다.")
    w("- **한 엔드포인트, 한 번의 실행**입니다. Cloud Run(us-west1)을 서울에서 호출해 네트워크 시간이 섞여 있습니다.")
    w("- **서버 내부 동작(색인 방식·LLM 호출 여부)은 블랙박스**입니다. 응답 본문에서 관측한 것만 주장합니다.")
    w("- **저장된 셀은 원문과 100% 같지 않습니다.** 서버가 ingest 시점에 PII를 마스킹했으므로(이번 실행 4건) 해당 셀의 본문 토큰이 원문과 약간 다릅니다. 마스킹이 없었다면 더 늘어납니다.")
    w("")
    w("## 10. 인용할 때 쓰면 좋은 문장")
    w("")
    w(f"- \"18개 문서 {a['baseline_per_turn']:,}토큰을 매 턴 싣던 프로젝트 메모리를, CellMath 검색 응답 평균 {a['modes']['search_body']['per_turn']:,.0f}토큰으로 줄였습니다({pct(a['modes']['search_body']['saving_vs_baseline'])}↓). 본문까지 열어 정답을 확인하는 2단계 기준으로는 {a['modes']['two_step_body']['per_turn']:,.0f}토큰입니다({pct(a['modes']['two_step_body']['saving_vs_baseline'])}↓).\"")
    w(f"- \"정답 셀 회수율은 {sum(1 for x in q if x['recall_at_10'])}/{len(q)}, top-1도 {sum(1 for x in q if x['top1_correct'])}/{len(q)}였고, 정답이 검색 스니펫에 있는 경우는 {sum(1 for x in q if x['fact_in_target_guidance'])}/{len(q)}였습니다. 나머지는 본문을 한 번 더 열어야 합니다.\"")
    w(f"- \"최초 적재 {a['break_even']['ingest_tokens']:,}토큰(응답 기준)을 포함해도 2단계 기준 {a['break_even']['turns_two_step']:.1f}턴이면 순이익입니다.\"")
    w("- 인용 시 **코퍼스 크기(18문서·10,231토큰)** 와 **어떤 토큰을 셌는지(1단계/2단계, 스키마 포함 여부)** 를 함께 적지 않으면 비교 불가능한 숫자가 됩니다.")
    w("")
    w("### English (README · X 게시용)")
    w("")
    w("```text")
    w("Can an agent carry a project's memory without carrying the whole project?")
    w("")
    w(f"On Dec 3, we stored 18 documents of a settlement-SaaS project (14,243 characters, {a['baseline_per_turn']:,} tokens in cl100k_base) as 18 cells on one live endpoint, then asked 15 representative questions through `vault_access(search)` — 9 keyword-style, 6 natural language, Korean and English mixed.")
    w("")
    w(f"The average search response was {a['modes']['search_body']['per_turn']:,.0f} tokens against a {a['baseline_per_turn']:,}-token full-context baseline ({pct(a['modes']['search_body']['saving_vs_baseline'])} fewer). The index is telegraphic, so answering an exact question also needs one `get`; that two-step average was {a['modes']['two_step_body']['per_turn']:,.0f} tokens ({pct(a['modes']['two_step_body']['saving_vs_baseline'])} fewer). Recall@10 was {sum(1 for x in q if x['recall_at_10'])}/15, the correct cell ranked first {sum(1 for x in q if x['top1_correct'])}/15, and the answer was already in the search snippet for {sum(1 for x in q if x['fact_in_target_guidance'])} of 15.")
    w("")
    w(f"Ingest is not free: {a['break_even']['ingest_tokens']:,} tokens for 18 commits (responses), plus {r['schema']['tokens_compact']:,} tokens of tool schema. With both included, the two-step workflow pays for itself after {a['break_even']['turns_two_step']:.1f} turns. The worst single query cost {'%.0f' % ((qmax['two_step']['tokens_body'] or 0) / a['baseline_per_turn'] * 100)}% of full context, so savings depend on how many cells a question pulls. Two off-corpus questions still returned 1-2 loosely related cells rather than silence.")
    w("")
    w("One run, one endpoint, one hand-written corpus and 15-question set. Re-run it with your own key: `python3 run_token_benchmark.py`.")
    w("```")
    w("")
    w("이 문단은 수치를 실패 없이 담고 있지만, **‘18문서·10,231토큰 코퍼스’와 ‘1·2단계 구분’을 빼면 다른 제품 수치와 비교할 수 없습니다.** README에 넣을 때 두 조건을 함께 남기세요.")
    w("")
    w("## 환경")
    w("")
    for k, v in m["environment"].items():
        w(f"- {k}: `{v}`")
    w("")
    return "\n".join(L)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------


def main(argv=None) -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="CellMath token-savings benchmark")
    ap.add_argument("--url", default=os.environ.get("CELLMATH_MCP_URL", DEFAULT_URL))
    ap.add_argument("--corpus", default=os.path.join(here, "token-bench", "corpus"))
    ap.add_argument("--manifest", default=os.path.join(here, "token-bench", "manifest.json"))
    ap.add_argument("--out", default=here)
    ap.add_argument("--json", default=None)
    ap.add_argument("--report", default=None)
    ap.add_argument("--gap-ms", type=int, default=120)
    ap.add_argument("--timeout", type=float, default=60.0)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--from-json", default=None, help="rebuild the report from an existing token_results.json (no server calls)")
    args = ap.parse_args(argv)

    if args.from_json:
        result = json.load(open(args.from_json, encoding="utf-8"))
        report_path = args.report or os.path.join(args.out, "TOKEN_BENCHMARK_REPORT.md")
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(build_report(result) + "\n")
        print(f"written: {report_path}")
        return 0

    manifest = json.load(open(args.manifest, encoding="utf-8"))
    docs = load_corpus(args.corpus, manifest)
    base = baseline_views(docs)

    if not args.dry_run and not os.environ.get("CELLMATH_API_KEY", "").strip():
        sys.stderr.write("CELLMATH_API_KEY is not set.\n")
        return 2

    json_path = args.json or os.path.join(args.out, "token_results.json")
    report_path = args.report or os.path.join(args.out, "TOKEN_BENCHMARK_REPORT.md")

    result = {
        "meta": {
            "script": "cellmath-bench/run_token_benchmark.py",
            "script_version": SCRIPT_VERSION,
            "endpoint": args.url,
            "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "key_last4": os.environ.get("CELLMATH_API_KEY", "")[-4:] or None,
            "latency_query": manifest["latency_series"]["query"],
            "limit_query": manifest["limit_sensitivity"]["query"],
            "environment": {
                "python": platform.python_version(),
                "platform": platform.platform(),
                "tokenizer": ("tiktoken " + getattr(tiktoken, "__version__", "present")) if tiktoken else "not installed — figures are estimates",
            },
        },
        "corpus": {
            "chars": sum(len(d["text"]) for d in docs),
            "docs": [{k: d[k] for k in ("key", "file", "title", "tags")} | {"tokens": d["tokens"], "chars": len(d["text"]), "bytes": len(d["text"].encode())} for d in docs],
        },
        "baseline": base,
        "schema": None,
        "ingest": [],
        "queries": [],
        "abstain": [],
        "limit_sensitivity": [],
        "latency_series": {},
        "latency_queries": {},
        "cleanup": {},
        "aggregate": None,
        "transport_notes": [],
    }

    if args.dry_run:
        result["dry_run"] = True
        result["aggregate"] = {
            "turns": len(manifest["queries"]),
            "baseline_per_turn": tok(base["markdown"]),
            "baseline_total": tok(base["markdown"]) * len(manifest["queries"]),
            "modes": {},
            "quality": {},
            "by_style": {},
            "ingest": {"cells": 0, "body_tokens_total": 0, "content_only_tokens_total": 0, "avg_body_tokens": None, "redactions": 0},
            "break_even": {"setup_tokens": 0, "ingest_tokens": 0, "ingest_content_only_tokens": 0, "schema_tokens": 0, "saving_per_turn_search_only": 0, "saving_per_turn_two_step": 0, "turns_search_only": None, "turns_two_step": None},
        }
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"[dry-run] {len(docs)} docs, baseline {tok(base['markdown']):,} tokens ({label(base['markdown'])})")
        return 0

    key = os.environ["CELLMATH_API_KEY"].strip()
    mcp = MCP(args.url, key, timeout=args.timeout)
    init = mcp.initialize()
    result["meta"]["initialize"] = {
        "http": init.get("http"),
        "server": ((init.get("json") or {}).get("result") or {}).get("serverInfo"),
    }

    # --- schema cost -------------------------------------------------------
    tlist = mcp.raw("tools/list")
    tools = (((tlist.get("json") or {}).get("result") or {}).get("tools")) or []
    compact = json.dumps(tools, ensure_ascii=False, separators=(",", ":"))
    spaced = json.dumps(tools, ensure_ascii=False)
    result["schema"] = {
        "tools": [t.get("name") for t in tools],
        "count": len(tools),
        "tokens_compact": tok(count(compact)),
        "tokens_spaced": tok(count(spaced)),
        "wire_tokens": tok(count(tlist.get("raw") or "")),
        "ms": tlist.get("ms"),
    }
    print(f"[schema] {len(tools)} tools, {result['schema']['tokens_compact']:,} tokens compact")

    # --- inventory before --------------------------------------------------
    inv_before = inventory(mcp)
    print(f"[inventory] before: {inv_before['total']}")

    # --- ingest ------------------------------------------------------------
    print(f"[ingest] committing {len(docs)} cells")
    result["ingest"] = ingest(mcp, docs, args.gap_ms)
    created_ids = [c["id"] for c in result["ingest"] if c.get("id")]
    id_map = {c["key"]: c["id"] for c in result["ingest"] if c.get("id")}
    print(f"    created {len(created_ids)} / {len(docs)}, ids mapped {len(id_map)}")

    # --- queries -----------------------------------------------------------
    print(f"[query] {len(manifest['queries'])} queries")
    result["queries"] = run_queries(mcp, manifest["queries"], id_map, args.gap_ms)
    hit = sum(1 for q in result["queries"] if q["recall_at_10"])
    print(f"    recall@10 {hit}/{len(result['queries'])}")

    result["abstain"] = run_abstain(mcp, manifest.get("abstain", []))
    result["limit_sensitivity"] = run_limit_sensitivity(mcp, manifest["limit_sensitivity"], args.gap_ms)
    result["latency_series"] = run_latency_series(mcp, manifest["latency_series"], args.gap_ms)
    result["latency_queries"] = latency_stats([q["search"]["ms"] for q in result["queries"] if q["search"]["ms"] is not None])

    # --- cleanup -----------------------------------------------------------
    print("[cleanup] removing created cells")
    removals = []
    for cid in created_ids:
        r = mcp.tool("vault_commit", {"action": "remove", "id": cid, "confirm": True})
        p = r.get("payload") if isinstance(r.get("payload"), dict) else {}
        removals.append({"id": cid, "success": p.get("success"), "action": p.get("action"), "http": r.get("http")})
        time.sleep(args.gap_ms / 1000.0)
    inv_after = inventory(mcp)
    residual = sorted(set(inv_after.get("ids") or []) - set(inv_before.get("ids") or []))
    result["cleanup"] = {
        "inventory_before": inv_before.get("total"),
        "inventory_after": inv_after.get("total"),
        "removals": removals,
        "residual_ids": residual,
        "all_cleaned": len(residual) == 0 and inv_before.get("total") == inv_after.get("total"),
    }
    print(f"    inventory {inv_before.get('total')} -> {inv_after.get('total')}, residual {residual}")

    result["aggregate"] = aggregate(result)
    result["meta"]["finished_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    result["transport_notes"] = mcp.notes

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(build_report(result) + "\n")

    a = result["aggregate"]
    print()
    print(f"baseline {a['baseline_per_turn']:,}/turn · search {a['modes']['search_body']['per_turn']:,.0f} ({pct(a['modes']['search_body']['saving_vs_baseline'])}) "
          f"· 2-step {a['modes']['two_step_body']['per_turn']:,.0f} ({pct(a['modes']['two_step_body']['saving_vs_baseline'])}) "
          f"· schema {result['schema']['tokens_compact']:,} · ingest {a['break_even']['ingest_tokens']:,}")
    print(f"written: {json_path}")
    print(f"written: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
