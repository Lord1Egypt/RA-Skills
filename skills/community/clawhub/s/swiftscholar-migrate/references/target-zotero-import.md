# Target Guide: Serial Zotero Library Migration

Read this reference in Step 3 when the user chooses to import their Web export archive into Zotero.

## 1. Runtime CLI Discovery & Single-Writer Rule

- **Discover CLI interface first**: Run the installed Zotero CLI's built-in `--help` before issuing any write commands. Never hardcode subcommands, flags, or database paths.
- **Serial execution only**: Execute all Zotero reads, deduplication checks, Collection creations, item writes, attachment uploads, and child-note additions **serially in the parent agent** (or via a single non-concurrent deterministic import flow). Never dispatch parallel writers to Zotero.

## 2. Pre-Migration Preparation

1. **Nested Collection tree**: Parse `favorites/folders.json` (sorted by `path` depth ascending) and ensure every required nested Collection exists (e.g., `/embodied AI/VLA model`) before adding papers. Map papers with empty `folderPaths[]` to a top-level fallback Collection if the user wants them grouped (e.g., `SwiftScholar Import`), or ask if they belong in Unfiled.
2. **Filter out restricted items**: Skip `accessible: false` / `restricted: true` entries cleanly and list them as skipped in the final ledger.
3. **Deduplicate before creating items**: For each accessible canonical paper (`paperId`), search Zotero first using DOI, arXiv ID (extracted from `originalUrl` or `bibtex.bib`), or normalized title before creating a new parent item.
   - If an item already exists in Zotero, add missing Collection membership, missing `paper.pdf` attachment, or the migrated child note instead of creating a duplicate parent entry.
   - **Never overwrite existing handwritten notes**: If the item already has user notes, attach the migrated note separately unless the user explicitly requested replacement.

## 3. Deterministic Markdown → Zotero HTML Child Note Conversion

Convert `preferredAnalysisPath` (or secondary analyses if requested) **deterministically** without re-running LLM deep reading, following [`fidelity-guardrails.md`](fidelity-guardrails.md):

- **Top heading & quick overview**: Ensure the HTML note starts with an `<h1>` one-sentence core contribution (if the exported Markdown lacks one, promote or synthesize it strictly from the exported TL;DR/`aipaper.json` or opening summary without inventing facts). Keep section hierarchy as `<h2>` / `<h3>` and pure HTML tags (`<strong>`, `<ul>`, `<ol>`, `<p>` — strip leftover Markdown syntax).
- **Math & tables**: Keep `$...$` / `$$...$$` untouched (never wrap formulas in `<code>`); convert Markdown tables to HTML `<table>`, following [`table-html.md`](table-html.md) for any merged or multi-level headers.
- **Append `favorite-note.md`**: If `favoriteNotes[]` is non-empty, include a dedicated `<h2>个人收藏备注</h2>` block at the bottom (or top overview) preserving the user's original notes verbatim.
- **Tags**: Attach `精读`, `swiftscholar`, `migrated-from-web`, plus any `tags[]` from `aipaper.json` (`nameZh` / `nameEn`).

## 4. Attachments & Safe Image Handling

- **PDF attachment**: Attach `paper.pdf` when present on disk. If `paper.pdf` is missing (`recoverable`), still import the bibliographic metadata + existing analysis note and mark the item for optional follow-up recovery.
- **Images inside notes**: Check via `--help` how the installed Zotero CLI attaches or embeds local images from `images/` inside HTML child notes (avoid leaving fragile raw filesystem `<img>` paths when the CLI supports native attachment/embedding). If the CLI cannot embed images natively, report the local `imagesDir` limitation honestly in the ledger.

## 5. Final Verification Ledger

Verify each write exit status and return a clear breakdown:

1. **Imported / Updated in Zotero** (title, Collection(s), PDF attached?, note attached?)
2. **Skipped / Deduplicated** (already present or `restricted`)
3. **Needs Follow-Up (`recoverable`)** (e.g., Web `failed_parse` or missing PDF ready for `swiftscholar` recovery)
