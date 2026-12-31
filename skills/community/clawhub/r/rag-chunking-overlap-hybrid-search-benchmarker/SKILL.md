---
name: rag-chunking-overlap-hybrid-search-benchmarker
description: Zero-dependency offline RAG chunking, overlap, BM25, TF-IDF cosine, and Reciprocal Rank Fusion (RRF) hybrid-search benchmarker. Evaluates chunking strategies with exact Recall@K, MRR@K, nDCG@K, and phrase-hit metrics, audits RAG configs against 6 retrieval rules (RAG-001 to RAG-006), and outputs Markdown leaderboards and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# RAG Chunking, Overlap & Hybrid-Search Benchmarker

## Purpose
An enterprise-grade, 100% offline, zero-dependency Python 3.10+ Retrieval-Augmented Generation (RAG) evaluation and chunking benchmarker. Runs real Okapi BM25, TF-IDF Cosine, and Reciprocal Rank Fusion (RRF) hybrid search across candidate chunk-size and overlap strategies, computing exact `decimal.Decimal` `Recall@K`, `MRR@K`, `nDCG@K`, and `Phrase Hit Rate` while auditing configurations against 6 deterministic RAG engineering rules (`RAG-001` to `RAG-006`).

## Capabilities
1. **3 Real Offline Retrieval Engines:** Benchmarks **Okapi BM25**, **TF-IDF Cosine Similarity**, and **Hybrid RRF (Reciprocal Rank Fusion)** locally with zero external APIs or vector DBs.
2. **Multi-Strategy Chunking Comparison:** Evaluates fixed-window and sentence-boundary-aware chunkers across arbitrary `chunk_size_words` and `overlap_words`, reporting chunk counts, overlap storage overhead (`%`), and top-K retrieval accuracy.
3. **Exact `Decimal` Information Retrieval Metrics:** Computes `Recall@K`, `MRR@K`, `nDCG@K`, and `Expected Phrase Hit Rate` and automatically crowns the winning chunking + retrieval configuration.
4. **6 Deterministic RAG Retrieval Rules (`RAG-001` to `RAG-006`):**
   - `RAG-001` (**CRITICAL**, `-25` pts): Best `Recall@K` falls below `70.00%`.
   - `RAG-002` (**HIGH**, `-15` pts): Zero-overlap chunking (`overlap_words == 0`) risks splitting key facts across boundaries.
   - `RAG-003` (**HIGH**, `-15` pts): Oversized (`> 800` words) or micro (`< 40` words) chunking degrades precision or context.
   - `RAG-004` (**MEDIUM**, `-10` pts): Excessive overlap bloat (`overlap / chunk_size > 40%`) inflates vector storage.
   - `RAG-005` (**MEDIUM**, `-10` pts): Weak ranking precision (`MRR@K < 60.00%`).
   - `RAG-006` (**LOW**, `-5` pts): Small evaluation suite (`< 5` golden queries).
5. **Executive Leaderboard Exports:** Outputs `rag_benchmark.md` and `rag_benchmark.json`.

## Usage

### Run Built-In Verification Suite (5 Isolated Tests)
```bash
python3 app.py --self-test
```

### Generate Sample RAG Benchmark JSON
```bash
python3 app.py --init-sample rag_eval.json
```

### Benchmark Chunking & Hybrid Search Strategies
```bash
python3 app.py --input rag_eval.json --output-md rag_benchmark.md --output-json rag_benchmark.json
```

## Security & Privacy Scope
- **100% Offline & Zero External Network Calls:** Uses only Python 3.10+ standard library modules (`argparse`, `collections`, `dataclasses`, `decimal`, `json`, `math`, `pathlib`, `re`, `sys`, `tempfile`).
- **Local Scoped File Access Only:** Reads only the user-specified `--input` JSON file and writes only to user-specified output paths.
- **No Credential or Secret Access:** Never inspects environment variables, API keys, or files outside the explicitly supplied paths.
