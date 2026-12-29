# Zotero Parent-Only Serial Write Rules

Read this reference ONLY in the parent agent right before committing prepared papers and generated HTML notes into Zotero.

## 1. Runtime Zotero CLI Check

- Run the installed Zotero CLI's `--help` first to discover exact commands, flags, note/attachment/collection parameters, and image-handling support.
- Never assume subcommand names, IDs, or output formats without checking `--help` output.

## 2. Serial Execution & Idempotency

- Execute all Zotero mutations **sequentially in the parent agent** after all subagents finish and pass self-checks.
- **Deduplicate before creating items** (Flow A): Search existing Zotero items by DOI, arXiv ID, or normalized title first.
  - If an item already exists, attach missing PDF/collection membership/child note rather than creating a duplicate entry.
- **Preserve existing notes** (Flow B & updates): Never silently overwrite or delete a user's handwritten Zotero child note. If a deep-read note already exists and the user requested an update, either confirm or attach alongside with a clear timestamp/tag unless overwrite was explicitly requested.

## 3. Collection Placement & Attachments

- **Collection assignment**: Assign every ingested item to the user's requested Collection (if the Collection does not exist and creation is supported/intended, create it once upfront before looping through items).
- **PDF attachment**: Ensure the source PDF is attached to the parent Zotero item (link/import according to the Zotero CLI's supported attachment behavior).
- **Safe image handling**: Raw local filesystem `<img>` paths inside Zotero notes frequently break across devices or Zotero sync. Use the installed Zotero CLI's supported image-embedding or child-attachment mechanism when writing the HTML note; if the CLI cannot embed images natively, report that limitation clearly alongside the local image paths.

## 4. Verification & Final Report

- Verify each item write succeeded (check CLI exit status/returned note key) before moving to the next item.
- Return a concise final ledger separating:
  1. **Written to Zotero** (item title, collection, note status, tags)
  2. **Skipped** (e.g., already had deep-read note)
  3. **Failed / Blocked** (missing PDF, auth-blocked download, or write error — never silently dropped)
