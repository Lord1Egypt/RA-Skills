---
name: minics-python
description: Use MiniCS as a Python library — the AppContext service API for datasets, entries, documents, indexing, retrieval, authoring, chat and export, without launching the UI. Use when automating MiniCS pipelines, scripting in Colab/notebooks, or embedding MiniCS in another tool.
---

# MiniCS as a Python library

MiniCS is a library first; the Flask API and desktop shell are thin layers on
top of a single application context.

```bash
pip install minichat-studio
```

## App context

```python
from minics.services.context import get_context

ctx = get_context()          # uses ~/.minics (or MINICS_HOME)
ctx.ensure_ready()           # create structure + run migrations on first use
# ... work ...
ctx.close()
```

Respect `MINICS_HOME` (or `get_context(home=...)`) to isolate stores — the
test suite runs against throwaway homes this way.

## End-to-end example

```python
from minics.services.context import get_context

ctx = get_context()
ctx.ensure_ready()

# dataset + entries
dataset = ctx.datasets.create("Support QA", description="Ticket answers")
entry = ctx.entries.create(dataset.id, user="What is RRF?", assistant="A fusion method.")

# documents -> index
doc = ctx.documents.import_file("handbook.pdf")
ctx.indexer.index_document(doc.id)
if ctx.graph.is_available():
    ctx.graph_indexer.index_document(doc.id)

# incremental indexing (only changed units) + contextual chunking (optional)
ctx.indexer.incremental_index()
ctx.indexer.contextualize_document(doc.id, llm=None)   # None → metadata fallback

# hybrid retrieval (hierarchical units + section parents + diagnostics)
result = ctx.retriever.retrieve("how does fusion work?", top_k=6, use_rag=True, use_graph=True)
print(result.context_text())
print(result.diagnostics["channels"])          # ranked ids per channel

# export
content = ctx.collections.export("my-collection", fmt="jsonl", only_approved=True)
ctx.close()
```

## Service map

| Service | Role |
| --- | --- |
| `ctx.config` / `ctx.config_manager` | Read/patch configuration. |
| `ctx.datasets` | Create/list datasets, `stats(id)`. |
| `ctx.entries` | Create/update entries, lifecycle, versions. |
| `ctx.documents` | `import_file`, `import_bytes`, `add_text`, markdown access. |
| `ctx.indexer` / `ctx.graph_indexer` | Vector and graph indexing, `reindex_all()`. |
| `ctx.retriever` | Hybrid retrieval, `retrieve(query, top_k, use_rag, use_graph)`. |
| `ctx.authoring` | Enhance / tags / evaluate / grounded generation (`enhance_entry_fields`, `suggest_tags`, `evaluate_entry`, `generate_entry`). |
| `ctx.collections` | Curate and `export(..., fmt=..., only_approved=...)`. |
| `ctx.chat` | Conversations against the configured model (`create`, `send`, `stream`). |
| `ctx.jobs` | Background job manager (same engine the UI streams over SSE). |
| `ctx.index_version()` | Monotonic index version (bumped on every index mutation; used by the cache). |

## More library surface

```python
# Evaluation harness (golden spans, metrics, baselines, regression gate)
from minics.eval import EvalSuite, GoldenQuery, GoldenSpan, check_regression

# Public retrieval contract + pluggable vector stores
from minics.rag import HybridRetriever, VectorStore, fuse_hit_lists, split_hierarchical
from minics.rag.contextual import contextualize_units

# Semantic cache (stdlib; key includes the index version)
from minics.cache import SemanticCache
cache = SemanticCache(ttl_seconds=300, index_version=ctx.index_version)

# Opt-in OpenTelemetry tracing (off by default, zero OTel import when off)
from minics.otel import attach_tracing
attach_tracing()       # reads OTEL_*/PHOENIX_* env vars

# Grounding proxy as an ASGI app
from minics.proxy import create_proxy_app
app = create_proxy_app(ctx)
```

Declared public API (semver, additions only): `minics.rag`, `minics.eval`,
`minics.proxy`, plus `minics.otel`, `minics.cache`, `minics.deprecation`.
See `docs/public-api.md`.

## Notes

- Everything is local-first: SQLite (WAL, single writer thread), a pluggable
  vector store (ChromaDB default; SQLite/Qdrant/pgvector via
  `vector_store.backend`) and Ladybug — safe to script, but don't share one
  store across processes for writes.
- Point at any OpenAI-compatible endpoints in config before calling
  LLM-dependent helpers (`authoring`, contextual chunking, cloud proxy).
