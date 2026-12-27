---
name: minics-documents
description: "Import and bulk-ingest documents into MiniCS — `minics scan` for whole directories, single-file imports, supported formats (PDF, TXT, Markdown, DOCX, LaTeX), hierarchical chunking into vector + graph indexes (ChromaDB/SQLite/Qdrant/pgvector), incremental reindexing and contextual chunking. Use when adding knowledge/source files to a MiniCS store or fixing index problems."
---

# MiniCS documents

Every imported file is converted to **clean markdown** — that markdown is what
gets chunked (structure-aware: document → section → precept/chunk), embedded
into the configured vector store (ChromaDB by default; SQLite, Qdrant or
pgvector via `vector_store.backend`) and mined for graph entities. Originals
are kept untouched in `~/.minics/documents/originals/`.

## Supported formats

`.pdf`, `.txt`/`.text`, `.md`/`.markdown`, `.docx`, `.tex`/`.latex`/`.ltx`.

## Bulk-scan a directory: `minics scan`

Imports **every compatible document** found under a directory (absolute or
relative to the current working dir), one file at a time, with live terminal
progress per file (convert → index → graph):

```bash
minics scan ./papers                  # all supported formats, recursive
minics scan /abs/path/to/docs --pdf --txt   # only PDFs and TXT
minics scan ./notes --markdown        # only Markdown
minics scan ./docs --tags manuals,v2  # tag every imported document
minics scan ./docs --dry-run          # list what would be imported, change nothing
minics scan ./docs --no-index         # import only; index later with `minics reindex`
```

Format flags: `--markdown`, `--txt`, `--pdf`, `--docx`, `--latex`. With **no
format flag, all compatible formats are used**. Hidden directories and common
vendor/venv folders are skipped. Duplicate files (same SHA-256) are detected
and skipped. Per-file failures are reported and scanning continues; a summary
table is printed at the end.

## Single files

```bash
minics documents --import paper.pdf handbook.md   # import + index (default)
minics documents --import notes.md --no-index     # import only (index later)
minics documents --index-ref 3                    # index one existing document
minics documents                      # list documents
minics documents --search "fusion"    # search titles/sources
```

Imports are indexed (vector + graph) **by default**; pass `--no-index` to import
only and index later with `minics reindex`, or `--index-ref <id|public_id>` for
a single document.

## Indexing

```bash
minics reindex                        # full rebuild (vector + graph) for ALL documents
minics reindex --incremental          # only re-embed documents/units whose hash changed
```

Chunking is **hierarchical** (default): document → section (markdown headings)
→ precept/chunk. Legal precepts (`Artículo 68`, `Art. 68`, `§ 3`) are
first-class units (`unit="art. 68"`); the small unit is retrieved and expanded
to its section parent with its route (`retrieval.parent_retrieval`, default on).
Disable with `embedding.hierarchical_chunking=false` (flat chunking) for
ablations; sizes come from `embedding.chunk_size` / `chunk_overlap`.

**Incremental indexing** (`incremental_index()`, `minics reindex --incremental`)
hashes each document (markdown + chunking config) and only embeds new/changed
units, recycling stored vectors; unchanged documents cost nothing. Deleting a
document clears its vectors, chunks and graph nodes.

**Contextual chunking** (optional, Python API): prepend an identity phrase per
unit before embedding (e.g. `Ley 58/2003 — Título II — art. 68`), batched and
incremental into the same collection:

```python
ctx.indexer.contextualize_document(document.id, llm=llm_callable)  # llm optional
```

Vector store backends are configured in `vector_store` (`backend`: `chroma`
default, `sqlite`, `qdrant`, `pgvector`); see `docs/migration-stores.md`.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| "Unsupported file type" | Only the formats above are convertible. Pre-convert others to Markdown/PDF. |
| Scan skipped a file as duplicate | Its SHA-256 already exists in the store — intended behaviour. |
| Document indexed but search is empty | Embeddings endpoint down during indexing → run `minics reindex`. |
| Graph empty | Entity extraction is offline/statistical (bold markup, phrases, acronyms, terms) and runs with the indexer; rebuild with `minics reindex`. An LLM enrichment pass is optional (`ctx.authoring.enrich_graph`). |
