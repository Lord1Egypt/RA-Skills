---
name: dupe-clean
description: Find near-duplicate business documents in a folder - contracts, proposals and invoices saved with small edits - group them by content similarity, recommend which copy to keep, and move the rest to a quarantine folder with a receipt so nothing is ever deleted. Deterministic stdlib CLI, offline, free, no API key.
---

# dupe-clean

## When to use this skill

A small business's document folder has grown copies: the same contract
saved as v1, v2 and "final", a proposal drafted three times, an invoice
saved twice. Use it to find the near-duplicates, decide which copy to
keep, and move the rest somewhere safe.

Do not use it for code files, photos, or system folders. Do not use it
to delete anything; the skill never deletes. Do not use it on a folder
you have not backed up, if the documents are the only copy of something
legally important.

## The workflow

### 1. Point it at the folder

```bash
python3 scripts/dupe_clean.py ~/Documents/contracts
```

Useful flags:

- `--threshold 0.6` - Jaccard similarity needed to group two documents
  (default 0.6). Lower finds more groups, higher finds fewer.
- `--exclude <part>` - skip any path containing this part (repeatable).
- `--out report.md` to save the report, `--json` for machine-readable
  output.

The tool reads .txt, .md and .docx files, recursively. Everything else
is counted as ignored. The default run changes nothing on disk.

### 2. Read the report

The report lists, per group: the keeper and why it was kept, every
member with its similarity to the keeper, and the reclaimable bytes.
It also lists files too short to judge (under 50 words) and files it
could not read. Review every group before moving anything. A contract
and its amendment can look near-identical and both be legally needed.

### 3. Quarantine, never delete

```bash
python3 scripts/dupe_clean.py ~/Documents/contracts \
  --quarantine ~/Documents/quarantine
```

Every non-keeper moves to the quarantine folder and a `receipt.json`
is written there, recording each file's original path, hash, group and
keep reason. The quarantine folder must not be inside the scanned
folder.

### 4. Restore if you change your mind

```bash
python3 scripts/dupe_clean.py --restore ~/Documents/quarantine/receipt.json
```

Every file goes back to its original path. If a file already exists at
the original path, the restore stops and reports it instead of
overwriting.

## Rules

- The folder is the only evidence. Never quote a similarity the report
  does not contain.
- The keeper is never quarantined. Newest wins; ties go to the longest
  text, then the shortest path.
- Newest means latest file modification time. Copying a folder resets
  modification times, so keepers can change after a copy or a ZIP
  download; the shipped samples carry set modification times.
- Similarity is a heuristic, not a verdict. The owner decides each
  group; the quarantine makes the decision reversible.
- Never delete. Never overwrite on restore. Never quarantine into the
  scanned folder.
- Files under 50 words are left alone. PDFs are not read in v0.1.0.
