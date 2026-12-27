---
name: minics-proxy
description: "Run the MiniCS OpenAI-compatible grounding proxy — `minics proxy` exposes /v1/chat/completions with a `rag` grounding contract (strict/hybrid, numbered full-text context, parsed sources), cloud LLM via env, optional Bearer auth, SSE streaming, semantic cache and OTel tracing. Use when other services need grounded LLM answers through an OpenAI client, or when exposing the knowledge base as an API."
---

# MiniCS proxy

The proxy is a second server (FastAPI + uvicorn, separate from the Flask UI
server) that speaks the **OpenAI protocol** on top of the MiniCS index and acts
as a **grounding gateway**: clients talk standard OpenAI, the proxy retrieves
locally and calls the configured **cloud LLM** (the proxy is the only custodian
of the cloud key).

## Launch

```bash
minics proxy                          # http://127.0.0.1:8766/v1
minics proxy --host 0.0.0.0 --port 9000
```

Uses the same `~/.minics/config.json` as everything else (override with
`MINICS_HOME` or `--home PATH`), so embedding endpoint, retrieval defaults,
reranker, vector store and cache are shared with the studio.

## Endpoints

| Route | Purpose |
| --- | --- |
| `POST /v1/chat/completions` | OpenAI chat completions with grounding (legacy `minics` block and `rag` contract). |
| `GET /v1/models` | The configured chat model (clients can discover it). |
| `GET /health` | Status, version, readiness, rerank, cloud LLM summary, auth flag and cache stats. |

## Grounding contract (`rag` block)

```json
{
  "model": "minics",
  "messages": [{"role": "user", "content": "¿Cuál es el plazo de prescripción?"}],
  "rag": {"collection": "minics", "top_k": 12, "rerank": false,
          "max_context": 24000, "grounding": "strict"}
}
```

- **`strict`** (default): answer only from the retrieved context; cite `[n]`;
  no support → `no hay información en el sistema` + retrieved candidates.
- **`hybrid`**: context + parametric knowledge; uncited context is returned with
  `grounded: false`.
- Context goes to the LLM as numbered blocks with the **full unit text**
  (precept/parent section) + metadata (document, unit, route, vigencia, score,
  channels). The answer's `[n]` citations are parsed into `grounding.sources[]`
  (`id`, `title`, `unit`, `score`, `snippet`, `channels`, `grounded`); no
  citations → `applied: false` (+ `reason`, `candidates`).
- **Streaming** (`"stream": true`): the first SSE chunk carries `grounding`
  (`role: assistant`, empty delta) before the text; cached replies replay the
  same first chunk.

Response = OpenAI object + `grounding` extension:

```json
{
  "grounding": {
    "applied": true, "mode": "strict", "context_tokens": 292,
    "sources": [{"id": "doc-1-chunk-0", "title": "Ley 58/2003", "unit": "art. 68",
                 "score": 0.0312, "snippet": "…", "channels": ["vector", "graph"],
                 "grounded": true}]
  },
  "minics": {"version": "0.9.0", "model": "cloud-model", "grounded": true,
             "retrieval": {"…": "…"}, "trace_id": "…"}
}
```

## Cloud LLM + auth (env)

| Variable | Meaning |
| --- | --- |
| `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL` | Cloud LLM (OpenAI-compatible). Without `LLM_BASE_URL` the studio's configured LLM is used. |
| `LLM_ACCOUNT_ID` / `LLM_EXTRA_HEADERS` | Extra headers (e.g. `X-Account-Id`; JSON object). |
| `PROXY_API_KEY` (or `MINICS_PROXY_API_KEY`) | When set, clients must send `Authorization: Bearer <key>`; `/health` stays open. |

Errors: cloud LLM unreachable → **502** (never an invented answer); retrieval
failure → the LLM is called without context and `grounding.applied=false`,
`reason="retrieval_failed"`.

## Legacy `minics` options block

Still supported for backward compatibility (0.5/0.6 clients):
`{"minics": {"use_rag": true, "use_graph": true, "use_grounding": true,
"top_k": 5, "document_ids": [2], "max_context_chars": 8000}}` injects a
`References:` block and returns the `minics` metadata block (documents,
citations, diagnostics). `"use_grounding": false` answers ungrounded.

## Semantic cache (optional, off by default)

```bash
export MINICS_CACHE_ENABLED=1 MINICS_CACHE_TTL=300 MINICS_CACHE_MAX_ENTRIES=256
```

Key = hash(query + collection + top_k + grounding + **index version**); any
index change invalidates old entries. Hits return the cached response with the
original grounding marked `cached: true` (streaming replays the grounding in
the first chunk). See `docs/proxy.md` §9.

## Tracing

When `OTEL_EXPORTER_OTLP_ENDPOINT` is configured the proxy attaches OTel
automatically: `minics.proxy.chat_completion` → `minics.proxy.retrieval`
(→ retrieval channel/fusion/rerank spans) + `minics.proxy.generation`, and
`minics.trace_id` links responses to the trace (`docs/observability.md`).

## Usage from any OpenAI client

```python
from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8766/v1", api_key="proxy-key-123")
reply = client.chat.completions.create(
    model="minics",                       # alias; the configured cloud model answers
    messages=[{"role": "user", "content": "How does Tyness score replies?"}],
    extra_body={"rag": {"top_k": 8, "grounding": "strict"}},
)
print(reply.choices[0].message.content)
print(reply.model_extra["grounding"]["sources"])
print(reply.model_extra["minics"]["retrieval"]["documents"])
```

Streaming works with the standard SDK (`stream=True`); grounding rides on the
first chunk and `[DONE]` terminates the stream.

## Notes

- Retrieval failures never break the chat: the request degrades to an
  ungrounded call and the metadata reports it.
- Without `PROXY_API_KEY` the proxy has no authentication — bind to
  `127.0.0.1` unless the network is trusted, or set the Bearer key when
  exposing it.
- The UI server (`minics serve`) and the proxy are independent processes; run
  both at once if you need the studio and the API. Full contract:
  `docs/proxy.md` §8–§9.
