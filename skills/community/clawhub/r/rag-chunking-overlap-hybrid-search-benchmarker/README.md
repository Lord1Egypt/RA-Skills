# RAG Chunking, Overlap & Hybrid-Search Benchmarker

A **zero-dependency, 100% offline** Python 3.10+ RAG evaluation suite that benchmarks chunking strategies across **Okapi BM25**, **TF-IDF Cosine**, and **Hybrid Reciprocal Rank Fusion (RRF)** using exact `decimal.Decimal` retrieval metrics.

## Key Features
- **3 Real Offline Retrieval Engines:** Compare BM25 lexical search, TF-IDF cosine similarity, and Hybrid RRF locally with zero paid APIs.
- **Exact IR Metrics:** Computes `Recall@K`, `MRR@K`, `nDCG@K`, `Phrase Hit Rate`, and overlap storage overhead (`%`).
- **6 RAG Architecture Rules (`RAG-001` to `RAG-006`):** Catches low recall, zero-overlap truncation, oversized/micro chunks, overlap bloat, weak ranking precision, and tiny eval suites.

## Quick Start
```bash
# 1. Verify all 5 built-in isolated self-tests pass
python3 app.py --self-test

# 2. Create a starter RAG benchmark JSON
python3 app.py --init-sample rag_eval.json

# 3. Run benchmark and export leaderboard reports
python3 app.py --input rag_eval.json --output-md rag_benchmark.md --output-json rag_benchmark.json
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
