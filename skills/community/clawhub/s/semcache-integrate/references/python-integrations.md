# Python Integrations Reference (`semcache-sdk`)

## 1. Install

Always install **`semcache-sdk`** (never the unrelated PyPI package `semcache`):

```bash
uv add semcache-sdk
# or
pip install semcache-sdk
```

All wrappers in `semcache_sdk.integrations` are strictly typed and have zero mandatory extra dependencies.

## 2. Shared Client & Handle Setup

Reuse one `Client` or `AsyncClient` across requests (as a context manager or app-lifetime resource):

```python
import os
from semcache_sdk import Client, bundle_version

client = Client(
    api_key=os.environ["SEMCACHE_API_KEY"],
    # Optional: region="eu-central-1", or follow_region_redirects=True
)
cache = client.cache(
    os.environ["SEMCACHE_CACHE_ID"],
    default_expire_in_seconds=86_400,
    mode="active" if os.getenv("SEMCACHE_MODE") == "active" else "observe",
)
```

## 3. OpenAI Responses & Chat Completions

```python
from openai import OpenAI
from semcache_sdk import bundle_version
from semcache_sdk.integrations import cached_openai_response, cached_openai_chat

openai_client = OpenAI()
ver = bundle_version([("policy.txt", policy_text)])
bundle = cache.bundle("policy-44cfr", ver)

# OpenAI Responses API (recommended; async_cached_openai_response also available)
result = cached_openai_response(
    bundle,
    openai_client,
    question=user_question,
    model="gpt-5-mini",
    instructions=f"Answer using only this document:\n\n{policy_text}",
    input=user_question,
)
print(result.answer, result.hit, result.matched_by)

# OpenAI Chat Completions API (automatically skips storing tool_calls & non-stop finishes)
chat_result = cached_openai_chat(
    bundle,
    openai_client,
    question=user_question,
    model="gpt-4o",
    messages=[
        {"role": "system", "content": f"Document:\n{policy_text}"},
        {"role": "user", "content": user_question},
    ],
)
```

## 4. Anthropic Messages API

```python
from anthropic import Anthropic
from semcache_sdk.integrations import cached_anthropic_message

anthropic_client = Anthropic()

# Automatically skips storing tool_use blocks and non-end_turn stop reasons
msg = cached_anthropic_message(
    bundle,
    anthropic_client,
    question=user_question,
    model="claude-sonnet-4-6",
    max_tokens=1024,
    system=f"Answer concisely from this contract:\n\n{contract_text}",
    messages=[{"role": "user", "content": user_question}],
)
```

Async counterpart: `async_cached_anthropic_message(async_bundle, AsyncAnthropic(), ...)`.

## 5. LangGraph Nodes & Read-Only Agent Tools

Do not use LangGraph's exact-key `BaseCache` for semantic Q&A (exact state keys miss paraphrased questions). Wrap document-QA nodes or read-only tools explicitly with `semcache_node` / `semcache_tool`:

```python
from semcache_sdk.integrations import async_semcache_node, semcache_node, semcache_tool

def answer_contract_node(state: dict) -> dict:
    answer = run_rag_answer(state["doc_text"], state["question"])
    return {"answer": answer}

# Reads state["question"], state["bundle_id"], state["bundle_version"] automatically.
# Skips Semcache if bundle_id is missing or state["cacheable"] is False.
cached_node = semcache_node(cache, answer_contract_node)

# Or wrap a read-only (question: str) -> str tool for LangGraph / PydanticAI / OpenAI Agents SDK:
cached_policy_tool = semcache_tool(bundle, lookup_policy_answer)
```

## 6. LlamaIndex Query Engine

```python
from semcache_sdk.integrations import SemcacheQueryEngine

cached_engine = SemcacheQueryEngine(index.as_query_engine(), bundle)
resp = cached_engine.query("What is the deductible?")
print(resp.response, resp.cached.hit)

# When source documents change, switch versions cleanly without overwriting v1:
cached_engine_v2 = cached_engine.with_version(new_version)
```

Async counterpart: `AsyncSemcacheQueryEngine(engine, async_bundle)` with `await engine.aquery(...)`.
