---
name: minics-setup
description: Configure MiniCS LLM and embedding endpoints — interactive wizard or flags, model listing, connection testing and embedding-dimension detection. Use when setting up MiniCS, changing endpoints/API keys, or troubleshooting a failed connection.
---

# MiniCS setup

MiniCS talks to models exclusively over the **OpenAI protocol**
(`/v1/chat/completions` + `/v1/embeddings`). The chat LLM and the embedding
model may live on **different servers** — that split-endpoint setup is first
class.

## Interactive wizard

```bash
minics setup
```

Prompts for: LLM base URL, API key, chat model, embedding base URL/key/model
(blank = inherit the LLM values). It lists available models from the endpoint,
detects the embedding dimension automatically, runs a connection test, and
marks setup complete on success.

## Non-interactive (flags)

```bash
minics setup \
  --base-url http://localhost:8000/v1 \
  --api-key sk-... \
  --model qwen3-8b \
  --embedding-base-url http://localhost:11434/v1 \
  --embedding-api-key ollama \
  --embedding-model bge-m3 \
  --test
```

Useful flags: `--embedding-dimension N` (skip auto-detection), `--temperature`,
`--max-tokens`, `--test`.

## Optional reranker (off by default)

Retrieval quality can be improved with a cross-encoder reranker speaking the
Cohere-compatible `POST /rerank` protocol (Cohere, Jina, TEI, vLLM). It is
disabled unless `--rerank-model` is given:

```bash
minics setup \
  --rerank-base-url http://localhost:7002 \
  --rerank-model bge-reranker-v2-m3 \
  --rerank-pool 24 --test
minics setup --no-rerank      # turn it back off
```

`--rerank-base-url` / `--rerank-api-key` fall back to the embedding endpoint
when blank. Reranking only reorders retrieval results — it is never required
for MiniCS to work. Test it with `test_connection` (shows a `rerank` report
when enabled) or watch `retrieval.rerank_failed` warnings for degradation.

## Model discovery

```bash
minics models                          # uses configured endpoints
minics models --base-url http://... --api-key ...
```

Prints JSON: `{"chat": [...], "embedding": [...]}`.

## Configuration file

Everything is stored in `~/.minics/config.json` (secrets masked in CLI output).
Patch it directly:

```bash
minics config --set '{"llm": {"temperature": 0.2}}'
minics config                          # show current config
```

Beyond `llm` / `embedding` / `retrieval` / `app`, the config carries:

- `vector_store`: `backend` (`chroma` default, `sqlite`, `qdrant`,
  `pgvector`), `collection`, `qdrant_url` / `qdrant_api_key`,
  `pgvector_dsn` / `pgvector_table` (see `docs/migration-stores.md`).
- `cache`: semantic proxy cache (`enabled=false`, `ttl_seconds=300`,
  `max_entries=256`); env overrides `MINICS_CACHE_ENABLED`,
  `MINICS_CACHE_TTL`, `MINICS_CACHE_MAX_ENTRIES`.

Relevant env vars: `MINICS_HOME`, `LLM_BASE_URL` / `LLM_API_KEY` /
`LLM_MODEL` (+ `LLM_ACCOUNT_ID`, `LLM_EXTRA_HEADERS`) for the proxy cloud LLM
and contextual chunking, `PROXY_API_KEY` for proxy auth, and the `OTEL_*` /
`PHOENIX_*` tracing variables (`docs/observability.md`).

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| Connection test fails | Hit `{base_url}/models` with curl; the base URL must include `/v1` for most servers. |
| Embedding dimension errors | Vector collections are created with the detected dimension (Chroma default; SQLite/Qdrant/pgvector too) — if you change embedding models, re-create the store or set `--embedding-dimension` explicitly and `minics reindex`. |
| Model list is empty | Some gateways don't implement `/v1/models`; type the model name manually in the wizard. |
| Wrong home used | `MINICS_HOME` env var or `--home PATH` overrides `~/.minics`. |

Verify state at any time:

```bash
minics info      # resolved paths + initialised flag
minics version
```
