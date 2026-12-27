---
name: memic-sdk
version: 1.1.0
description: Shared memory and company brain for all your AI agents. One memory every agent — OpenClaw, Claude Code, or your own — reads from, built from your documents (PDF, Word, slides, spreadsheets) and databases (PostgreSQL/MySQL), with sources, page numbers and per-team isolation. Use it for agent memory, team or company knowledge bases, RAG, and cutting token costs by retrieving only what's relevant.
homepage: https://docs.memic.ai
metadata:
  openclaw:
    emoji: "🧠"
    primaryEnv: MEMIC_API_KEY
    requires:
      env:
        - MEMIC_API_KEY
      bins:
        - pip
---

# Memic — Shared Memory & Company Brain for AI Agents

## What is Memic?

Memic is **shared memory for your agents**: one brain that holds your team's or company's knowledge — documents and databases — and that **every agent you run** can ask "what do we know about X?", getting back the exact passages or rows plus where they came from. Run five agents or fifty: they all remember the same facts, from the same source.

Instead of stuffing whole files into an agent's context window (slow, expensive, hits token limits), the agent asks Memic and gets back only the relevant pieces. Memic handles ingestion, parsing, chunking, embedding, vector storage and query routing as a managed service.

**What it does today**:
- **One memory across all your agents** — every agent using the same API key (environment) shares the same knowledge; add a document once and every agent can recall it.
- **Document knowledge base** — Upload PDFs, Word, PowerPoint, Excel, TXT, Markdown and more. Search returns ranked passages with file name, page number and score.
- **Database answers** — Connect PostgreSQL or MySQL; ask in plain English, get the matching rows back.
- **One search, auto-routed** — Memic decides per question whether to search documents, a database, or both.
- **Separate memories per team, customer or environment** — every API key is bound to one organization, project and environment, so knowledge never leaks across them. No IDs in your calls.
- **Filters** — by file, reference ID, page range, category or document type.
- **Managed prompts** — keep system prompts in Memic and fetch the live version at runtime.

**Coming soon**:
- **Agents writing to shared memory** — `remember()` / `recall()` so facts one agent learns are available to every agent: scoped to one agent, one user, or the whole team, and searchable alongside your documents. One agent learns, every agent knows.
- **MCP server** — use Memic as a tool from any MCP client (OpenClaw, Claude Code, and others) without the SDK.

**When to use this skill**: Giving one or many agents a shared memory of company or team knowledge, building a RAG pipeline or knowledge base, answering questions from documents and databases with sources, setting up the Memic SDK, uploading documents, connecting a database, or cutting LLM token costs by replacing raw context with targeted retrieval.

## Quick Start

```bash
pip install memic
export MEMIC_API_KEY=mk_your_key_here
```

```python
from memic import Memic

client = Memic()  # API key auto-resolves org/project/environment

# Upload a document
file = client.upload_file("/path/to/doc.pdf")

# Search — returns only the relevant chunks, not the whole document
results = client.search(query="What are the key findings?", top_k=5)
for r in results:
    print(f"[{r.score:.2f}] {r.file_name} p{r.page_number}: {r.content[:100]}")
```

## First: Understand the Use Case

**Ask the developer two questions:**

### Question 1: Integration Pattern
"How are you planning to use Memic?"

1. **Knowledge for an AI agent** — Memic is the agent's knowledge base / brain; the agent searches it and answers with its own LLM (chatbot, copilot, assistant)
2. **Deterministic service** — Direct search API in your app (no LLM involved)

### Question 2: Data Source
"What type of data will you be searching?"

1. **Unstructured (Documents)** — PDFs, Word docs, text files → semantic vector search
2. **Structured (Databases)** — PostgreSQL/MySQL → plain-English questions answered from your tables
3. **Hybrid** — Both document search and database queries via a single API

## Prerequisites

- Python 3.8+
- A Memic account at https://app.memic.ai
- An API key (starts with `mk_...`)

## Step 1: Get API Key

1. Go to https://app.memic.ai → Dashboard → API Keys
2. Click "Create API Key"
3. Copy the key

**Important**: Each API key is scoped to an organization + project + environment. The SDK auto-resolves this context — you never need to pass IDs.

## Step 2: Install & Configure

```bash
pip install memic
```

```bash
# .env file
MEMIC_API_KEY=mk_your_api_key_here
```

## Step 3: Verify Setup

```python
from memic import Memic

client = Memic()

# Check what your API key resolves to
print(f"Org: {client.org_id}")
print(f"Project: {client.project_id}")
print(f"Environment: {client.environment_slug}")

# List projects in your org
projects = client.list_projects()
for p in projects:
    print(f"  - {p.name} ({p.id})")
```

### If No Data Found

**For documents:** Upload via dashboard (https://app.memic.ai → Project → Upload) or SDK (see below).

**For databases:** Go to https://app.memic.ai → Connectors → Add Connector. Enter your PostgreSQL/MySQL connection details.

## Core API Reference

### Upload Files

```python
# Upload and wait for processing to complete
file = client.upload_file(
    file_path="/path/to/document.pdf",
    reference_id="lesson_123",       # optional — for external system linking
    metadata={"category": "legal"},  # optional — custom key-value pairs
)
print(f"ID: {file.id}, Status: {file.status}")  # status = "ready" when done
```

Supported formats: PDF, DOCX, DOC, PPTX, XLSX, TXT, MD, HTML, and more.

### Check File Status

```python
file = client.get_file_status(file_id="...")
print(f"Status: {file.status}")
print(f"Processing: {file.status.is_processing}")
print(f"Failed: {file.status.is_failed}")
print(f"Chunks: {file.total_chunks}")
```

### Search Documents (Semantic)

```python
results = client.search(
    query="What are the key findings?",
    top_k=10,
    min_score=0.2,
)

print(f"Found {results.total_results} results in {results.search_time_ms}ms")
for r in results:
    print(f"[{r.score:.2f}] {r.file_name} p{r.page_number}: {r.content[:150]}")
```

### Search with Metadata Filters

```python
from memic import MetadataFilters, PageRange

results = client.search(
    query="contract terms",
    top_k=5,
    filters=MetadataFilters(
        reference_id="contract_2024",              # filter by reference
        page_range=PageRange(gte=1, lte=20),       # pages 1-20 only
        category="legal",                          # by category
    )
)
```

**Available filters:**
- `reference_id` / `reference_ids` — match file reference IDs
- `page_number` / `page_numbers` — exact page match
- `page_range` — page range with `gte`/`lte`
- `category` — filter by category
- `document_type` — filter by document type

### Search with File Scoping

```python
# Search only within specific files
results = client.search(
    query="revenue figures",
    file_ids=["file-id-1", "file-id-2"],
    top_k=5,
)
```

### Hybrid Search (Documents + Databases)

When you have both documents and database connectors configured, Memic auto-routes queries:

```python
results = client.search(query="Show me top customers by revenue")

# Check how the query was routed
if results.routing:
    print(f"Route: {results.routing.route}")        # "semantic", "structured", or "hybrid"
    print(f"Reason: {results.routing.reasoning}")

# Document results
if results.has_documents:
    for r in results.results.semantic:
        print(f"[Doc] {r.file_name}: {r.content[:100]}")

# Database results
if results.has_structured:
    print(f"SQL: {results.routing.sql_generated}")
    for row in results.results.structured.rows:
        print(f"[DB] {row}")
```

### List & Delete Files

```python
page = client.list_files(page=1, page_size=50)
print(f"{page.total} files")
for f in page:
    print(f.id, f.original_filename, f.status)

client.delete_file(file_id)  # removes the file and its indexed content
```

## Integration Patterns

### Pattern A: Knowledge Base for an AI Agent

Use Memic to inject grounded context into your LLM:

```python
from memic import Memic
from openai import OpenAI  # or anthropic, etc.

memic = Memic()
llm = OpenAI()

def ask_with_context(question: str) -> str:
    # 1. Get relevant context from Memic
    results = memic.search(query=question, top_k=5, min_score=0.2)

    # 2. Format as LLM context
    context = "\n\n".join([
        f"[Source: {r.file_name}, Page {r.page_number}]\n{r.content}"
        for r in results
    ])

    # 3. Generate grounded response
    response = llm.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": f"Answer based on this context:\n\n{context}"},
            {"role": "user", "content": question}
        ]
    )
    return response.choices[0].message.content

answer = ask_with_context("What are the key contract terms?")
```

### Pattern B: OpenClaw / AI Agent Context Optimization

Replace expensive raw-context loading with targeted search to cut token costs:

```python
from memic import Memic

memic = Memic()

# Instead of loading entire documents into context (thousands of tokens),
# search for just the relevant chunks (hundreds of tokens)
results = memic.search(query=user_question, top_k=3, min_score=0.2)

# Only inject what's relevant — typically 90%+ token savings vs raw context
context = "\n".join([r.content for r in results])
```

### Pattern C: Deterministic Search API

Direct integration for app search functionality:

```python
from memic import Memic, MetadataFilters

memic = Memic()

def search_documents(query: str, category: str = None) -> dict:
    filters = MetadataFilters(category=category) if category else None

    results = memic.search(
        query=query,
        top_k=10,
        min_score=0.2,
        filters=filters,
    )

    return {
        "results": [
            {
                "title": r.file_name,
                "snippet": r.content[:300],
                "page": r.page_number,
                "score": r.score,
            }
            for r in results
        ],
        "total": results.total_results,
    }
```

## Debugging

| Issue | Solution |
|-------|----------|
| `AuthenticationError` | Check `MEMIC_API_KEY` is set and valid |
| `NotFoundError` | API key may be scoped to wrong project |
| Empty results | Check files are uploaded and status is `READY` |
| Low scores | Lower `min_score` or rephrase query |
| Timeout on upload | Large files take longer; increase `poll_timeout` |

### Exception Handling

```python
from memic import MemicError, AuthenticationError, NotFoundError, APIError

try:
    results = client.search(query="test")
except AuthenticationError:
    print("Invalid or expired API key")
except NotFoundError:
    print("Resource not found")
except APIError as e:
    print(f"API error {e.status_code}: {e.message}")
except MemicError as e:
    print(f"SDK error: {e}")
```

## Resources

- **Docs**: https://docs.memic.ai
- **SDK**: `pip install memic` | https://pypi.org/project/memic/
- **Dashboard**: https://app.memic.ai
- **GitHub**: https://github.com/memic-ai/memic-python
