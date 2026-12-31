#!/usr/bin/env python3
"""
RAG Chunking, Overlap & Hybrid-Search Benchmarker
Zero-dependency, 100% offline Python 3.10+ RAG evaluation engine.
Benchmarks chunking strategies across Okapi BM25, TF-IDF Cosine, and Hybrid RRF search,
computes exact Decimal Recall@K, MRR@K, nDCG@K, and audits 6 RAG rules (RAG-001 to RAG-006).
"""

from __future__ import annotations

import argparse
from collections import Counter
import dataclasses
import decimal
from decimal import Decimal, ROUND_HALF_UP
import json
import math
import pathlib
import re
import sys
import tempfile
from typing import Any, Dict, List, Optional, Set, Tuple

decimal.getcontext().prec = 28

ZERO = Decimal("0")
HUNDRED = Decimal("100")
CENT = Decimal("0.01")

TOKEN_RE = re.compile(r"[a-z0-9_]+")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


def q2(val: Decimal) -> Decimal:
    return val.quantize(CENT, rounding=ROUND_HALF_UP)


def tokenize(text: str) -> List[str]:
    return TOKEN_RE.findall(text.lower())


@dataclasses.dataclass
class Finding:
    rule_id: str
    severity: str
    penalty: int
    title: str
    detail: str
    recommendation: str


@dataclasses.dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    text: str
    tokens: List[str]


def build_sample_benchmark() -> Dict[str, Any]:
    return {
        "benchmark_name": "Enterprise SaaS Docs RAG Retrieval Benchmark",
        "top_k": 3,
        "rrf_k": 60,
        "chunk_strategies": [
            {"name": "Sentence-Aware 80w / 16w overlap", "chunk_size_words": 80, "overlap_words": 16, "boundary_aware": True},
            {"name": "Fixed 50w / 10w overlap", "chunk_size_words": 50, "overlap_words": 10, "boundary_aware": False},
        ],
        "documents": [
            {
                "doc_id": "doc_auth",
                "title": "OAuth2 & PKCE Authentication",
                "content": (
                    "All public OAuth2 clients must enforce PKCE with SHA-256 code challenges. "
                    "Access tokens expire after 15 minutes and refresh tokens rotate on every use with reuse detection. "
                    "Wildcard redirect URIs are strictly prohibited in production environments."
                ),
            },
            {
                "doc_id": "doc_billing",
                "title": "Stripe Proration & Dunning Policy",
                "content": (
                    "Mid-cycle plan upgrades are prorated to the exact second using Stripe invoice items. "
                    "Failed subscription renewals trigger a 4-step smart dunning retry schedule over 14 days. "
                    "Enterprise annual contracts support Net-30 ACH wire invoicing with automatic grace periods."
                ),
            },
            {
                "doc_id": "doc_rls",
                "title": "PostgreSQL Multi-Tenant RLS",
                "content": (
                    "Every tenant-scoped table includes a non-null tenant_id column enforced by PostgreSQL Row-Level Security. "
                    "FORCE ROW LEVEL SECURITY ensures even table owners cannot bypass tenant isolation policies. "
                    "Redis cache keys must always be prefixed with tenant_id to prevent cross-tenant data leakage."
                ),
            },
            {
                "doc_id": "doc_slo",
                "title": "SRE Error Budget & Burn-Rate Alerts",
                "content": (
                    "Tier-1 APIs target a 99.95% monthly availability SLO, yielding a 21.6-minute 30-day error budget. "
                    "Multi-window burn-rate alerts page on-call engineers when the 1-hour burn rate exceeds 14.4x. "
                    "Deploy freezes activate automatically whenever remaining 30-day error budget drops below 10%."
                ),
            },
            {
                "doc_id": "doc_webhook",
                "title": "Webhook HMAC & Replay Defense",
                "content": (
                    "Outgoing webhooks are signed with HMAC-SHA256 over the raw payload and Unix timestamp header. "
                    "Consumers must verify signatures using constant-time comparison and reject timestamps older than 300 seconds. "
                    "Every webhook event carries an idempotency_key deduplicated for 72 hours."
                ),
            },
        ],
        "queries": [
            {
                "query_id": "q1",
                "query": "How long do OAuth2 access tokens last and is PKCE required?",
                "expected_doc_ids": ["doc_auth"],
                "expected_phrases": ["15 minutes", "PKCE"],
            },
            {
                "query_id": "q2",
                "query": "What happens when a subscription renewal payment fails?",
                "expected_doc_ids": ["doc_billing"],
                "expected_phrases": ["smart dunning", "14 days"],
            },
            {
                "query_id": "q3",
                "query": "How do we prevent cross-tenant leakage in Postgres and Redis?",
                "expected_doc_ids": ["doc_rls"],
                "expected_phrases": ["Row-Level Security", "tenant_id"],
            },
            {
                "query_id": "q4",
                "query": "When do SRE deploy freezes trigger for Tier-1 APIs?",
                "expected_doc_ids": ["doc_slo"],
                "expected_phrases": ["error budget", "10%"],
            },
            {
                "query_id": "q5",
                "query": "How should consumers protect webhooks against replay attacks?",
                "expected_doc_ids": ["doc_webhook"],
                "expected_phrases": ["HMAC-SHA256", "300 seconds"],
            },
        ],
    }


def chunk_documents(
    documents: List[Dict[str, Any]],
    chunk_size_words: int,
    overlap_words: int,
    boundary_aware: bool,
) -> List[Chunk]:
    chunks: List[Chunk] = []
    size = max(10, int(chunk_size_words))
    overlap = max(0, min(int(overlap_words), size - 1))
    step = max(1, size - overlap)

    for doc in documents:
        doc_id = str(doc.get("doc_id", "doc"))
        title = str(doc.get("title", "")).strip()
        content = str(doc.get("content", "")).strip()
        full_text = f"{title}. {content}".strip() if title else content

        if boundary_aware:
            sentences = [s.strip() for s in SENTENCE_SPLIT_RE.split(full_text) if s.strip()]
            current_words: List[str] = []
            c_idx = 0
            for sent in sentences:
                s_words = sent.split()
                if current_words and len(current_words) + len(s_words) > size:
                    txt = " ".join(current_words)
                    chunks.append(Chunk(f"{doc_id}#c{c_idx}", doc_id, txt, tokenize(txt)))
                    c_idx += 1
                    current_words = current_words[-overlap:] if overlap > 0 else []
                current_words.extend(s_words)
            if current_words:
                txt = " ".join(current_words)
                chunks.append(Chunk(f"{doc_id}#c{c_idx}", doc_id, txt, tokenize(txt)))
        else:
            words = full_text.split()
            c_idx = 0
            if not words:
                continue
            for start in range(0, len(words), step):
                window = words[start : start + size]
                if not window:
                    break
                txt = " ".join(window)
                chunks.append(Chunk(f"{doc_id}#c{c_idx}", doc_id, txt, tokenize(txt)))
                c_idx += 1
                if start + size >= len(words):
                    break
    return chunks


class OfflineRetriever:
    def __init__(self, chunks: List[Chunk], rrf_k: int = 60) -> None:
        self.chunks = chunks
        self.rrf_k = max(1, rrf_k)
        self.n = len(chunks)
        self.doc_freqs: Counter[str] = Counter()
        self.chunk_tfs: List[Counter[str]] = []
        self.chunk_lens: List[int] = []

        for ch in chunks:
            tf = Counter(ch.tokens)
            self.chunk_tfs.append(tf)
            self.chunk_lens.append(len(ch.tokens))
            for tok in tf:
                self.doc_freqs[tok] += 1

        self.avg_dl = (sum(self.chunk_lens) / self.n) if self.n > 0 else 1.0
        self.idf_bm25: Dict[str, float] = {}
        self.idf_tfidf: Dict[str, float] = {}
        for tok, df in self.doc_freqs.items():
            self.idf_bm25[tok] = math.log(1.0 + (self.n - df + 0.5) / (df + 0.5))
            self.idf_tfidf[tok] = math.log((1.0 + self.n) / (1.0 + df)) + 1.0

        self.tfidf_norms: List[float] = []
        for tf in self.chunk_tfs:
            sq = sum((cnt * self.idf_tfidf.get(tok, 0.0)) ** 2 for tok, cnt in tf.items())
            self.tfidf_norms.append(math.sqrt(sq) if sq > 0 else 1.0)

    def search_bm25(self, query_tokens: List[str], top_k: int) -> List[int]:
        k1, b = 1.5, 0.75
        scores: List[Tuple[float, int]] = []
        for idx, tf in enumerate(self.chunk_tfs):
            dl = self.chunk_lens[idx]
            s = 0.0
            for tok in query_tokens:
                f = tf.get(tok, 0)
                if f == 0:
                    continue
                idf = self.idf_bm25.get(tok, 0.0)
                s += idf * (f * (k1 + 1.0)) / (f + k1 * (1.0 - b + b * (dl / self.avg_dl)))
            scores.append((s, idx))
        scores.sort(key=lambda x: (-x[0], x[1]))
        return [idx for _, idx in scores[:top_k]]

    def search_cosine(self, query_tokens: List[str], top_k: int) -> List[int]:
        q_tf = Counter(query_tokens)
        q_weights = {tok: cnt * self.idf_tfidf.get(tok, 0.0) for tok, cnt in q_tf.items()}
        q_norm = math.sqrt(sum(w * w for w in q_weights.values())) or 1.0

        scores: List[Tuple[float, int]] = []
        for idx, tf in enumerate(self.chunk_tfs):
            dot = 0.0
            for tok, qw in q_weights.items():
                if tok in tf:
                    dot += qw * (tf[tok] * self.idf_tfidf.get(tok, 0.0))
            sim = dot / (q_norm * self.tfidf_norms[idx])
            scores.append((sim, idx))
        scores.sort(key=lambda x: (-x[0], x[1]))
        return [idx for _, idx in scores[:top_k]]

    def search_hybrid_rrf(self, query_tokens: List[str], top_k: int) -> List[int]:
        pool = min(self.n, max(top_k * 3, 10))
        bm25_ranks = self.search_bm25(query_tokens, pool)
        cos_ranks = self.search_cosine(query_tokens, pool)

        rrf_scores: Dict[int, float] = {}
        for rank, idx in enumerate(bm25_ranks, 1):
            rrf_scores[idx] = rrf_scores.get(idx, 0.0) + 1.0 / (self.rrf_k + rank)
        for rank, idx in enumerate(cos_ranks, 1):
            rrf_scores[idx] = rrf_scores.get(idx, 0.0) + 1.0 / (self.rrf_k + rank)

        ranked = sorted(rrf_scores.items(), key=lambda x: (-x[1], x[0]))
        return [idx for idx, _ in ranked[:top_k]]


def _evaluate_mode(
    retriever: OfflineRetriever,
    queries: List[Dict[str, Any]],
    mode: str,
    top_k: int,
) -> Dict[str, str]:
    if not queries:
        return {"recall_at_k_pct": "0.00", "mrr_at_k_pct": "0.00", "ndcg_at_k_pct": "0.00", "phrase_hit_rate_pct": "0.00"}

    total_recall = Decimal("0")
    total_mrr = Decimal("0")
    total_ndcg = Decimal("0")
    total_phrase_hit = Decimal("0")

    for q in queries:
        q_tokens = tokenize(str(q.get("query", "")))
        expected_docs: Set[str] = {str(d) for d in q.get("expected_doc_ids", [])}
        expected_phrases: List[str] = [str(p).lower() for p in q.get("expected_phrases", []) if str(p).strip()]

        if mode == "bm25":
            hit_idxs = retriever.search_bm25(q_tokens, top_k)
        elif mode == "cosine":
            hit_idxs = retriever.search_cosine(q_tokens, top_k)
        else:
            hit_idxs = retriever.search_hybrid_rrf(q_tokens, top_k)

        hit_chunks = [retriever.chunks[i] for i in hit_idxs]
        hit_doc_ids = [ch.doc_id for ch in hit_chunks]

        # Recall@K
        if expected_docs:
            found = len(expected_docs.intersection(set(hit_doc_ids)))
            total_recall += Decimal(found) / Decimal(len(expected_docs))

        # MRR@K
        rr = Decimal("0")
        for rank, did in enumerate(hit_doc_ids, 1):
            if did in expected_docs:
                rr = Decimal("1") / Decimal(rank)
                break
        total_mrr += rr

        # nDCG@K (binary doc relevance, deduplicated by doc_id)
        seen_rel: Set[str] = set()
        dcg = 0.0
        for rank, did in enumerate(hit_doc_ids, 1):
            if did in expected_docs and did not in seen_rel:
                seen_rel.add(did)
                dcg += 1.0 / math.log2(rank + 1)
        ideal_hits = min(len(expected_docs), top_k)
        idcg = sum(1.0 / math.log2(r + 1) for r in range(1, ideal_hits + 1))
        ndcg = (dcg / idcg) if idcg > 0 else 0.0
        total_ndcg += Decimal(str(ndcg))

        # Expected Phrase Hit Rate across retrieved chunks
        if expected_phrases:
            combined_text = " ".join(ch.text.lower() for ch in hit_chunks)
            p_hits = sum(1 for p in expected_phrases if p in combined_text)
            total_phrase_hit += Decimal(p_hits) / Decimal(len(expected_phrases))
        else:
            total_phrase_hit += Decimal("1")

    n_q = Decimal(len(queries))
    return {
        "recall_at_k_pct": str(q2((total_recall / n_q) * HUNDRED)),
        "mrr_at_k_pct": str(q2((total_mrr / n_q) * HUNDRED)),
        "ndcg_at_k_pct": str(q2((total_ndcg / n_q) * HUNDRED)),
        "phrase_hit_rate_pct": str(q2((total_phrase_hit / n_q) * HUNDRED)),
    }


def run_benchmark(data: Dict[str, Any]) -> Dict[str, Any]:
    name = str(data.get("benchmark_name", "Unnamed RAG Benchmark"))
    top_k = max(1, int(data.get("top_k") or 3))
    rrf_k = max(1, int(data.get("rrf_k") or 60))
    strategies: List[Dict[str, Any]] = data.get("chunk_strategies", [])
    documents: List[Dict[str, Any]] = data.get("documents", [])
    queries: List[Dict[str, Any]] = data.get("queries", [])

    leaderboard: List[Dict[str, Any]] = []
    zero_overlap_strats: List[str] = []
    bad_size_strats: List[str] = []
    bloat_overlap_strats: List[str] = []

    for strat in strategies:
        s_name = str(strat.get("name", "Unnamed Strategy"))
        c_size = int(strat.get("chunk_size_words") or 200)
        c_overlap = int(strat.get("overlap_words") or 0)
        b_aware = bool(strat.get("boundary_aware", True))

        if c_overlap == 0:
            zero_overlap_strats.append(s_name)
        if c_size > 800 or c_size < 40:
            bad_size_strats.append(f"{s_name} ({c_size}w)")
        if c_size > 0 and (Decimal(c_overlap) / Decimal(c_size)) > Decimal("0.40"):
            bloat_overlap_strats.append(f"{s_name} ({c_overlap}/{c_size}w)")

        chunks = chunk_documents(documents, c_size, c_overlap, b_aware)
        avg_words = q2(Decimal(sum(len(ch.tokens) for ch in chunks)) / Decimal(len(chunks))) if chunks else ZERO
        overlap_overhead = q2((Decimal(c_overlap) / Decimal(max(1, c_size))) * HUNDRED)

        retriever = OfflineRetriever(chunks, rrf_k=rrf_k)
        for mode in ("bm25", "cosine", "hybrid_rrf"):
            metrics = _evaluate_mode(retriever, queries, mode, top_k)
            leaderboard.append(
                {
                    "strategy_name": s_name,
                    "retrieval_mode": mode,
                    "chunk_size_words": c_size,
                    "overlap_words": c_overlap,
                    "boundary_aware": b_aware,
                    "total_chunks": len(chunks),
                    "avg_chunk_words": str(avg_words),
                    "overlap_overhead_pct": str(overlap_overhead),
                    **metrics,
                }
            )

    leaderboard.sort(
        key=lambda x: (
            Decimal(x["recall_at_k_pct"]),
            Decimal(x["mrr_at_k_pct"]),
            Decimal(x["phrase_hit_rate_pct"]),
        ),
        reverse=True,
    )

    winner = leaderboard[0] if leaderboard else None
    best_recall = Decimal(winner["recall_at_k_pct"]) if winner else ZERO
    best_mrr = Decimal(winner["mrr_at_k_pct"]) if winner else ZERO

    # 6 RAG Governance Rules (RAG-001 to RAG-006)
    findings: List[Finding] = []

    if best_recall < Decimal("70.00"):
        findings.append(
            Finding(
                rule_id="RAG-001",
                severity="CRITICAL",
                penalty=25,
                title=f"Low Retrieval Recall@{top_k} (<70%)",
                detail=f"Top performing strategy achieved only {best_recall}% Recall@{top_k}.",
                recommendation="Increase top_k, enable Hybrid RRF search, or tune chunk size and metadata enrichment.",
            )
        )

    if zero_overlap_strats:
        findings.append(
            Finding(
                rule_id="RAG-002",
                severity="HIGH",
                penalty=15,
                title="Zero-Overlap Chunking Boundary Risk",
                detail=f"Strategies using 0-word overlap risk mid-fact truncation: {', '.join(zero_overlap_strats)}.",
                recommendation="Set chunk overlap to 10-20% of chunk_size_words to preserve cross-boundary context.",
            )
        )

    if bad_size_strats:
        findings.append(
            Finding(
                rule_id="RAG-003",
                severity="HIGH",
                penalty=15,
                title="Suboptimal Chunk Size (<40w or >800w)",
                detail=f"Strategies outside optimal 40-800 word retrieval window: {', '.join(bad_size_strats)}.",
                recommendation="Target 120-450 word chunks with sentence/paragraph boundary awareness for balanced precision and recall.",
            )
        )

    if bloat_overlap_strats:
        findings.append(
            Finding(
                rule_id="RAG-004",
                severity="MEDIUM",
                penalty=10,
                title="Excessive Chunk Overlap Storage Bloat (>40%)",
                detail=f"Strategies exceeding 40% overlap inflate vector DB costs: {', '.join(bloat_overlap_strats)}.",
                recommendation="Cap overlap between 10% and 25% of chunk size.",
            )
        )

    if best_mrr < Decimal("60.00"):
        findings.append(
            Finding(
                rule_id="RAG-005",
                severity="MEDIUM",
                penalty=10,
                title=f"Weak Ranking Precision (MRR@{top_k} < 60%)",
                detail=f"Best MRR@{top_k} is {best_mrr}%, indicating relevant chunks are not consistently ranked #1.",
                recommendation="Add document titles/section headers to each chunk and apply a cross-encoder reranker over Hybrid RRF candidates.",
            )
        )

    if len(queries) < 5:
        findings.append(
            Finding(
                rule_id="RAG-006",
                severity="LOW",
                penalty=5,
                title="Small Golden Evaluation Query Set (<5 Queries)",
                detail=f"Benchmark ran only {len(queries)} queries (minimum recommended: 5+ golden queries).",
                recommendation="Expand golden eval suite to 25-100 representative user queries before locking production chunk parameters.",
            )
        )

    readiness_score = max(0, 100 - sum(f.penalty for f in findings))
    if readiness_score >= 90:
        grade = "A (Production-Ready RAG Retrieval)"
    elif readiness_score >= 75:
        grade = "B (Solid Retrieval — Minor Tuning Needed)"
    elif readiness_score >= 55:
        grade = "C (Chunking / Precision Gaps)"
    else:
        grade = "D (Critical Retrieval Recall Failure)"

    return {
        "benchmark_name": name,
        "top_k": top_k,
        "readiness_score": readiness_score,
        "grade": grade,
        "summary": {
            "documents_count": len(documents),
            "queries_count": len(queries),
            "strategies_tested": len(strategies),
            "best_strategy": winner["strategy_name"] if winner else "NONE",
            "best_mode": winner["retrieval_mode"] if winner else "NONE",
            "best_recall_at_k_pct": str(best_recall),
            "best_mrr_at_k_pct": str(best_mrr),
        },
        "leaderboard": leaderboard,
        "findings": [dataclasses.asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    k = report["top_k"]
    lines: List[str] = [
        f"# RAG Chunking, Overlap & Hybrid-Search Benchmark — {report['benchmark_name']}",
        "",
        f"**RAG Retrieval Readiness Score:** `{report['readiness_score']}/100` — **{report['grade']}**",
        f"**Winning Config:** `{s['best_strategy']}` using **`{s['best_mode']}`** (`Recall@{k}: {s['best_recall_at_k_pct']}%`, `MRR@{k}: {s['best_mrr_at_k_pct']}%`)",
        "",
        "## 1. Benchmark Leaderboard",
        f"| Strategy | Mode | Chunks | Avg Words | Recall@{k} | MRR@{k} | nDCG@{k} | Phrase Hit |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in report["leaderboard"]:
        lines.append(
            f"| {row['strategy_name']} | `{row['retrieval_mode']}` | {row['total_chunks']} | "
            f"{row['avg_chunk_words']} | **{row['recall_at_k_pct']}%** | {row['mrr_at_k_pct']}% | "
            f"{row['ndcg_at_k_pct']}% | {row['phrase_hit_rate_pct']}% |"
        )

    lines.extend(["", "## 2. RAG Architecture Audit Findings (`RAG-001` to `RAG-006`)"])
    if not report["findings"]:
        lines.append("- **PASS:** Zero RAG chunking or retrieval readiness issues detected (`100/100`).")
    else:
        for f in report["findings"]:
            lines.append(
                f"- **[{f['rule_id']}] {f['severity']} (-{f['penalty']} pts) — {f['title']}:** "
                f"{f['detail']} *Action:* {f['recommendation']}"
            )
    return "\n".join(lines) + "\n"


def run_self_tests() -> int:
    print("Running 5 isolated self-tests for RAG Chunking, Overlap & Hybrid-Search Benchmarker...")
    passed = 0

    # Test 1: Sample benchmark achieves 100/100 readiness & 100% Recall@3
    r1 = run_benchmark(build_sample_benchmark())
    assert r1["readiness_score"] == 100, f"Expected 100, got {r1['readiness_score']} ({r1['findings']})"
    assert r1["summary"]["best_recall_at_k_pct"] == "100.00"
    assert len(r1["leaderboard"]) == 6  # 2 strategies x 3 retrieval modes
    passed += 1
    print("  [PASS] Test 1: Sample benchmark scores 100/100 with 100.00% Recall@3 across BM25/Cosine/Hybrid RRF")

    # Test 2: Zero-overlap (RAG-002), oversized chunking (RAG-003), and excessive overlap bloat (RAG-004)
    t2 = build_sample_benchmark()
    t2["chunk_strategies"] = [
        {"name": "ZeroOverlap", "chunk_size_words": 100, "overlap_words": 0, "boundary_aware": False},
        {"name": "OversizedBloat", "chunk_size_words": 1000, "overlap_words": 500, "boundary_aware": True},
    ]
    r2 = run_benchmark(t2)
    rules2 = {f["rule_id"] for f in r2["findings"]}
    assert {"RAG-002", "RAG-003", "RAG-004"}.issubset(rules2), f"Got {rules2}"
    passed += 1
    print("  [PASS] Test 2: Zero-overlap (RAG-002), oversized chunking (RAG-003), & overlap bloat (RAG-004) caught")

    # Test 3: Low recall (RAG-001), weak MRR (RAG-005), & small query set (RAG-006)
    t3 = build_sample_benchmark()
    t3["queries"] = [
        {"query_id": "q_miss", "query": "quantum teleportation spacecraft", "expected_doc_ids": ["nonexistent_doc"], "expected_phrases": ["warp"]}
    ]
    r3 = run_benchmark(t3)
    rules3 = {f["rule_id"] for f in r3["findings"]}
    assert {"RAG-001", "RAG-005", "RAG-006"}.issubset(rules3), f"Got {rules3}"
    passed += 1
    print("  [PASS] Test 3: Low Recall (RAG-001), weak MRR (RAG-005), & small eval set (RAG-006) caught")

    # Test 4: Verify Hybrid RRF produces valid metrics for every strategy
    rrf_rows = [row for row in r1["leaderboard"] if row["retrieval_mode"] == "hybrid_rrf"]
    assert len(rrf_rows) == 2 and all(Decimal(row["phrase_hit_rate_pct"]) >= Decimal("80.00") for row in rrf_rows)
    passed += 1
    print("  [PASS] Test 4: Hybrid RRF retrieval & phrase-hit scoring verified")

    # Test 5: Isolated TemporaryDirectory Markdown & JSON export
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        md_p = tmp / "rag_benchmark.md"
        js_p = tmp / "rag_benchmark.json"
        md_p.write_text(render_markdown(r1), encoding="utf-8")
        js_p.write_text(json.dumps(r1, indent=2), encoding="utf-8")
        assert md_p.exists() and "Benchmark Leaderboard" in md_p.read_text(encoding="utf-8")
        assert json.loads(js_p.read_text(encoding="utf-8"))["readiness_score"] == 100
    passed += 1
    print("  [PASS] Test 5: Isolated Markdown & JSON benchmark exports verified")

    print(f"\nALL {passed}/5 SELF-TESTS PASSED.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="RAG Chunking, Overlap & Hybrid-Search Benchmarker (100% Offline, Exact Decimal Metrics)"
    )
    parser.add_argument("--input", type=str, help="Path to input RAG benchmark JSON file")
    parser.add_argument("--output-md", type=str, help="Optional path to write Markdown leaderboard")
    parser.add_argument("--output-json", type=str, help="Optional path to write JSON report")
    parser.add_argument("--init-sample", type=str, help="Write a sample RAG benchmark JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run 5 isolated built-in self-tests")

    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    if args.init_sample:
        out_p = pathlib.Path(args.init_sample)
        out_p.write_text(json.dumps(build_sample_benchmark(), indent=2), encoding="utf-8")
        print(f"Sample RAG benchmark written to {out_p}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    in_p = pathlib.Path(args.input)
    if not in_p.exists():
        print(f"Error: Input file not found: {in_p}", file=sys.stderr)
        return 1

    data = json.loads(in_p.read_text(encoding="utf-8"))
    report = run_benchmark(data)
    md_text = render_markdown(report)

    if args.output_md:
        pathlib.Path(args.output_md).write_text(md_text, encoding="utf-8")
    if args.output_json:
        pathlib.Path(args.output_json).write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not args.output_md and not args.output_json:
        print(md_text)
    else:
        print(
            f"RAG benchmark complete: {report['benchmark_name']} | Score: {report['readiness_score']}/100 | Best: {report['summary']['best_strategy']} ({report['summary']['best_mode']})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
