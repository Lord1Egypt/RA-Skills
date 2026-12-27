---
name: minics-retrieval
description: "Hybrid retrieval in MiniCS — vector search (ChromaDB/SQLite/Qdrant/pgvector) plus Ladybug knowledge-graph topology fused with Reciprocal Rank Fusion (RRF), hierarchical precept units with parent retrieval, contextual and incremental indexing, `minics search`, tuning, eval and OTel tracing. Use when querying the knowledge base or tuning retrieval quality."
---

# MiniCS retrieval

MiniCS retrieves with a **hybrid** engine: dense vector search **plus**
Ladybug graph topology, fused with **Reciprocal Rank Fusion (RRF)**. Each side
degrades gracefully — if the graph is unavailable, pure vector search is used,
and vice versa.

The vector side is pluggable (`vector_store.backend`: `chroma` default,
`sqlite`, `qdrant`, `pgvector`); the same corpus + embedding model yields the
same top-k on every backend. See `docs/migration-stores.md`.

## From the terminal

```bash
minics search "how does RRF fusion work?"
minics search "sorting algorithms" --top-k 10
minics search "graph entities" --no-graph    # vector only
minics search "raw similarity" --no-rag      # skip RAG pipeline
```

Output is JSON with the fused chunks, scores and the context text ready for
prompt injection (`result.context_text()`).

## Units, hierarchy and small-to-big

Chunking is hierarchical by default (`embedding.hierarchical_chunking=true`):
document → section (headings) → precept/chunk. Legal precepts are first-class
units (`chunk.unit == "art. 68"`, exact offsets). Retrieval returns the small
unit and expands it to its section parent with its route
(`parent_text`, `parent_heading`, `route`; disable with
`retrieval.parent_retrieval=false`).

## How fusion works

1. The query is embedded and matched against the configured vector store.
2. The graph walk expands entity neighbours up to the configured hop count.
3. Both ranked lists are fused with RRF using the configured `rrf_k` and
   channel weights (`vector_weight`, `graph_weight`).
4. Optionally, a cross-encoder **reranker** reorders the fused pool
   (`use_rerank=True/False` overrides it per request).
5. The top `top_k` chunks are returned, each traceable to its document.

Per-channel ranked id lists are exposed in `result.diagnostics["channels"]`
(plus `vector_hits`, `graph_hits`, `rerank`, `rerank_reason`).

## Tuning

All knobs live in the Retrieval panel (UI) or config:

```bash
minics config --set '{"retrieval": {"top_k": 8, "rrf_k": 60}}'
```

| Knob | Effect |
| --- | --- |
| `top_k` | Chunks returned / injected into grounded prompts. |
| `rrf_k` | RRF smoothing constant — lower ranks the top hits harder. |
| `vector_weight` / `graph_weight` | Trust per channel in the fusion. |
| `parent_retrieval` | Expand a hit to its section parent with the route. |
| `graph_hops` | How far the entity walk expands (higher = broader, noisier). |

## Reranking (optional, disabled by default)

`retrieval.rerank` wires a Cohere-compatible `POST /rerank` endpoint
(Cohere, Jina, TEI, vLLM) into the pipeline. When enabled and a model is set,
the fused candidate pool (`rerank.pool`, default 24) is re-scored against the
query and the best `top_k` survive; every chunk then carries `rerank_score`
and a `rerank` rank/source. Enable it via `minics setup --rerank-model ...`
or config:

```bash
minics config --set '{"retrieval": {"rerank": {
  "enabled": true, "model": "bge-reranker-v2-m3",
  "base_url": "http://localhost:7002", "endpoint": "/rerank", "pool": 24}}}'
```

`base_url`/`api_key` fall back to the embedding endpoint. Any endpoint error
degrades gracefully to the fused order (warning event
`retrieval.rerank_failed`, `diagnostics.rerank: false`,
`diagnostics.rerank_reason`).

## Incremental + contextual indexing

```bash
minics reindex --incremental    # only changed documents/units are re-embedded
```

```python
ctx.indexer.incremental_index()                          # delta vs full rebuild
ctx.indexer.contextualize_document(document.id, llm=llm)  # identity phrase per unit
```

Contextual chunking prepends an identity phrase (`Ley 58/2003 — Título II —
art. 68`) before embedding, batched and incremental into the same collection;
`llm` can be any callable/OpenAI client, or use the env-configured cloud LLM
(`minics.rag.contextual.create_env_contextualizer()`).

## Measure retrieval quality (`minics.eval`)

```python
from minics.eval import EvalSuite, GoldenQuery, GoldenSpan, check_regression

golden = [GoldenQuery(id="q1", query="prescripción de la deuda",
                      spans=[GoldenSpan(unit="art. 68", doc_id=1)])]
report = EvalSuite(golden, ctx.retriever, k=5).run()
print(report.metrics)          # recall_at_k, precision_at_k, honesty_rate, latencies…
gate = check_regression(report, "baseline.json")
```

## Trace a query (OTel, off by default)

```bash
export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:6006   # Phoenix OTLP/HTTP
export OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf
export PHOENIX_OTEL_AUTH="Bearer <token>"                  # if Phoenix requires auth
```

```python
from minics.otel import attach_tracing
attach_tracing()   # emits retrieval → channel.vector/graph → fusion → rerank spans
```

See `docs/observability.md` for the span/attribute tables.

## Requirements

- Vector search needs documents indexed (`minics scan ./docs` or
  `minics reindex`) and a working embeddings endpoint.
- Graph retrieval needs the entity graph built with the indexer — entity
  extraction is offline/statistical, no chat LLM required (LLM enrichment via
  `ctx.authoring.enrich_graph` is optional).

If results look stale, rebuild: `minics reindex` (full) or
`minics reindex --incremental` (delta); the semantic cache key includes the
index version, so proxy caches invalidate automatically.
