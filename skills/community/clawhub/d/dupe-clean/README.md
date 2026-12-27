# dupe-clean

**The same contract, saved four times.** Find near-duplicate business
documents in a folder - contracts, proposals and invoices saved with
small edits - group them by content similarity, recommend which copy to
keep, and move the rest to a quarantine folder with a receipt. Nothing is
ever deleted, and one command puts everything back.

Free, local, no API key. Python standard library only, offline, your
files never leave your machine.

## Quickstart (under 2 minutes, offline)

```bash
git clone https://github.com/3447nazmul/dupe-clean && cd dupe-clean
python3 scripts/dupe_clean.py samples/documents
python3 -m unittest tests.test_dupe_clean
```

## Input format

A folder, scanned recursively. Reads `.txt`, `.md` and `.docx` files.
Everything else is counted as ignored. Default excludes: `.git`,
`node_modules`, `__pycache__`, `.venv`.

## Options

| Flag | Meaning |
|---|---|
| `--threshold 0.6` | Jaccard similarity needed to group two documents (default 0.6) |
| `--exclude <part>` | Skip any path containing this part (repeatable) |
| `--quarantine <dir>` | Move non-keeper files here, write `receipt.json` |
| `--restore <receipt>` | Move every file in the receipt back to its original path |
| `--out report.md` | Save the Markdown report |
| `--json` | Machine-readable output |

## Sample output (12 files in `samples/documents`)

```
Exact duplicate groups: 1. Near-duplicate groups: 2.
Reclaimable space: 2303 bytes.
Keep: service-agreement-final.txt (newest).
  service-agreement-v1.txt - 0.836, service-agreement-v2.txt - 0.697,
  contract-docx.docx - 0.836.
Keep: proposal-final.md (newest). proposal-draft.md - 0.672.
Keep: invoice-1042.txt (newest). invoice-1042-copy.txt - exact copy.
1 file too short to judge (notes-short.txt, under 50 words).
```

See `samples/sample_output.md` for the full report.

## How it works

- **Shingles.** Each document is lowercased, stripped of punctuation
  and split into words. Shingles are sets of 5 consecutive words.
- **Similarity.** Jaccard: shared shingles divided by all shingles.
  Two documents are grouped at 0.6 or above (configurable). Groups
  form through chains: if A matches B and B matches C, all three are
  one group even when A and C score below the threshold.
- **Exact duplicates.** Same SHA256 hash, reported as an exact group
  with similarity 1.0.
- **The keeper.** Newest modification time wins; ties go to the longest
  text, then the shortest path. The reason is stated in the report.
- **Quarantine.** Non-keepers move to a folder of your choice with a
  JSON receipt (original path, hash, group, keep reason). Restore moves
  everything back and refuses to overwrite.

## What makes this different

Exact-duplicate tools already exist, and they miss every edited copy.
On GitHub, the closest skills are `Sounder25/Foundational-Agent-Skills`
`14_detect_duplicate_files` (report only, PowerShell),
`rondoflow/rondoflow` `organize-deduplicate-analyze-files` (organizer
with undo) and `Lucki74/draggy` `duplicate-file-finder` (exact only, and
it says near-duplicates are out of scope). The two near-duplicate skills
are for code, not documents: `baneeishaque/ai-suite`
`near-duplicate-file-comparison` compares two source files by a forensic
rubric, and `justapithecus/dotfiles` `near-duplicate-file-detector`
reads file names only, never contents. On Agensi, the closest are
Obsidian Vault Cleanup (notes in a vault, not business documents) and
the AdSense Low Value Content Recovery skill (near-duplicate web pages,
not a document folder).

This skill is the one for a business document folder:

- **Content similarity, not names or hashes.** Word shingles plus
  Jaccard catch the edited copy, the renamed copy and the "final_FINAL"
  copy. Exact-hash tools catch none of them.
- **Business documents.** Contracts, proposals, invoices, notes. .txt,
  .md and .docx (docx read with stdlib zipfile).
- **A keep recommendation with a stated reason,** per group.
- **Quarantine with a receipt and one-command restore.** The decision
  stays reversible, which matters when two documents look alike and
  both are legally needed.
- **Tested, deterministic, stdlib only.** 27 tests with hand-computed
  Jaccard values.

## Honest limits

- Similarity is a heuristic. A contract and its amendment can look
  near-identical and both be legally needed. Review each group first.
- Files under 50 words are left alone; the similarity of a short file
  is mostly noise.
- .docx reading is paragraph text only. Tables, headers and footers are
  not read in v0.1.0.
- PDFs are not read in v0.1.0 (no stdlib PDF text extraction).
- Pairwise comparison is O(n-squared). Fine for a business folder of a
  few hundred files, not built for 10,000-file archives.

## Tests

27 tests, all green across 4 consecutive runs (~1.9s). Every expected
value is hand-computed. See `MEASUREMENTS.md`.
