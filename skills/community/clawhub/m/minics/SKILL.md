---
name: minics
description: "Use MiniCS (minichat-studio) — a local-first studio and RAG framework for building high quality LLM datasets with hybrid RAG + knowledge-graph grounding. Covers setup, document ingestion (`minics scan`), hierarchical/contextual/incremental indexing, retrieval, eval, OTel tracing, semantic cache, grounded chat, OpenAI-compatible grounding proxy, dataset authoring, curation and export. Use when the user mentions MiniCS, minics CLI, ChatML datasets, grounding documents, or wants to build/tune a dataset from local files."
---

# MiniCS

MiniCS Lite (**Mini ChatML Studio Lite**) is a local-first studio for building
high quality LLM datasets. It combines a ChatML-aware dataset library, a hybrid
RAG + knowledge-graph grounding engine, LLM authoring helpers and a markdown
editor in one desktop app. Everything lives in `~/.minics` (override with
`MINICS_HOME` or `--home`).

**OpenAI-protocol first.** Any OpenAI-compatible endpoint works: OpenAI,
vLLM, llama.cpp (`llama-server`), LM Studio, Ollama's OpenAI shim, gateways.

## Core concepts

| Concept | Meaning |
| --- | --- |
| **Dataset** | Top-level container for training examples. |
| **Entry** | One ChatML conversation (system/user/assistant messages) with draft → review → approved workflow and automatic versioning on every message edit. |
| **Document** | An imported source file (PDF, DOCX, TXT, Markdown, LaTeX) converted to clean markdown, chunked and indexed. |
| **Collection** | Curated set of approved entries destined for export. |
| **Grounding** | Hybrid retrieval = vector store (ChromaDB default; SQLite/Qdrant/pgvector) + Ladybug graph topology, fused with Reciprocal Rank Fusion (RRF), hierarchical precept units with section parents. |

## The standard workflow

```bash
minics init                      # create ~/.minics
minics setup                     # interactive LLM + embedding wizard (or use flags)
minics scan ./my-docs            # bulk-import every compatible document in a tree
minics                           # launch the desktop app
```

Then, in the app or CLI: author/evaluate entries → curate a collection →
export. Every long operation is streamed live.

## Sub-skills

Load the specific sub-skill for the task at hand:

| Sub-skill | Use it for |
| --- | --- |
| `minics-setup` | Wiring LLM/embedding endpoints, `minics setup`, `minics models`, troubleshooting connections. |
| `minics-documents` | Importing and bulk-scanning directories (`minics scan`), indexing, reindexing, document formats. |
| `minics-datasets` | Creating datasets and ChatML entries, entry lifecycle, validation. |
| `minics-authoring` | LLM-assisted authoring: enhance, suggest tags, evaluate quality, grounded generation. |
| `minics-retrieval` | Hybrid retrieval (vector + graph), `minics search`, tuning top-k/RRF. |
| `minics-chat` | Grounded chat conversations, RAG/graph/grounding toggles, citations. |
| `minics-export` | Collections and exporting to ChatML, JSONL, Alpaca, ShareGPT, Markdown. |
| `minics-python` | Using MiniCS as a Python library (`minics.services.context.AppContext`). |
| `minics-server` | Headless serving: `minics serve`, Docker/GHCR image, reverse proxies. |
| `minics-proxy` | OpenAI-compatible grounding proxy: `minics proxy` exposes `/v1/chat/completions` (`rag` contract, strict/hybrid grounding, cache, auth). |
| `minics-mcp` | MCP server (`minics mcp`: stdio/http/sse tools for retrieval, documents, datasets, proxy, eval, skills) + `--autoconfig` for agent clients. |

## Quick CLI reference

```
minics init                      create the store
minics setup [--base-url ...]    configure LLM + embedding endpoints
minics models                    list models from the endpoint
minics scan <dir> [flags]        bulk-import all compatible documents in a tree
minics documents [--import F]    import/list/index documents
minics reindex [--incremental]   rebuild vector index + graph (or delta only)
minics search "query"            hybrid retrieval from the terminal
minics datasets --create NAME    list/create datasets
minics entries [--dataset ID]    list entries
minics export <collection>       export a collection (-o file --format jsonl)
minics serve / minics app        browser server / desktop shell
minics proxy                     OpenAI-compatible grounding proxy (FastAPI)
minics mcp [--autoconfig]        MCP server (stdio/http/sse) or autoconfigure agent clients
minics skills install            install the MiniCS agent skillset (.agents/skills)
minics info                      show resolved paths and state
```

## Beyond the studio

- **Eval harness** (`minics.eval`): golden spans → span Recall@k/Precision@k,
  valid citations, honesty, latencies, JSON reports, baselines + regression gate.
- **Observability** (`minics.otel`): opt-in OTel spans (retrieval channels,
  fusion, rerank, generation) → OTLP/Phoenix; off by default, zero OTel import.
- **Semantic cache** (`minics.cache`): proxy response cache keyed by query +
  collection + top_k + grounding + index version (TTL/LRU).
- **Grounding proxy** (`minics.proxy`): OpenAI-compatible gateway with a `rag`
  contract, cloud LLM by env, strict/hybrid grounding and parsed sources.
- **Public API + semver**: `minics.rag`, `minics.eval`, `minics.proxy` (plus
  `minics.otel`, `minics.cache`); `docs/public-api.md`.
- **MCP server**: `minics mcp` exposes retrieval, documents, datasets, proxy
  completions, eval and skills as MCP tools (optional extra
  `minichat-studio[mcp]`); `minics mcp --autoconfig --apply` wires MiniCS into
  detected agent configs — `docs/mcp.md`.

## Where data lives

```
~/.minics/
├── config.json        LLM / embedding / retrieval / vector_store / cache / app settings
├── minics.sqlite3     datasets, entries, collections, documents, chunks, chats (WAL)
├── vectordb/          vector store (ChromaDB default, or SQLite/Qdrant/pgvector)
├── graphdb/           Ladybug graph database
├── documents/
│   ├── originals/     untouched uploads (provenance)
│   └── markdown/      cleaned markdown used for chunking + grounding
```

## Principles

- **Local-first**: no cloud, no accounts, no telemetry.
- **OpenAI-protocol only** for model traffic.
- **Lite by design**: the compact edition of ChatML Studio + Tyness.
- **Python 3.12+**, runs on Linux, macOS and Windows.
