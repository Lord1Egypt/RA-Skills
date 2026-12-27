# Evidence: the lane, honestly

One page, so anyone can check the claims. Nothing here is quoted anywhere
in the skill without its source and date.

## Plain dupe-clean is dead (checked 2026-11-12)

Exact-duplicate tools and skills already exist, and a plain build would
be a weaker copy:

- **Sounder25/Foundational-Agent-Skills `14_detect_duplicate_files`**
  (repo 29 stars): SHA256 scan, Markdown report only, PowerShell,
  workspace/code context.
- **rondoflow/rondoflow `organize-deduplicate-analyze-files`** (repo
  31 stars): organize + dedup + analyze, path security, OS trash with
  metadata sidecar + undo. Strong.
- **Lucki74/draggy `duplicate-file-finder`** (repo 7 stars): exact
  dupes by size + hash, keep recommendation, user decides every
  removal. It says near-duplicates are out of scope.
- **fclones** (2,999 stars) and **ddh** (493 stars): standalone
  exact-duplicate tools.
- **Agensi Folder Auto-Organizer** ($5): hash dedup, dry-run safe,
  cross-platform.

## Near-duplicate documents: the gap

GitHub code search "near-duplicate in:path SKILL.md" (6 results,
2026-11-12):

- **baneeishaque/ai-suite `near-duplicate-file-comparison`** (0 stars),
  read in full: forensic comparison of TWO source code files, eight
  dimensions, which file is canonical, compile checks. Pairwise code
  comparison. No folder scan, no grouping, no action.
- **justapithecus/dotfiles `near-duplicate-file-detector`** (1 star),
  read in full: file NAMES and paths only, never reads contents, outputs
  pass/fail. A validator, not a cleaner.
- **lightspeedwp/.github `linear-duplicate-management-playbook`**:
  Linear issue duplicates. Different domain.
- **qhjqhj00/research-skills-pool `unsupervised-near-duplicate-eval`**:
  an evaluation skill. Different problem.
- **azborgonovo/ai-skills eval grader**: a test artifact.

Code search "near duplicate documents in:path SKILL.md": 0 results.

Agensi site search, 2026-11-12:

- **AdSense Low Value Content Recovery**: audits saved HTML pages for
  near-duplicate web content using token-Jaccard similarity (threshold
  0.6). Different problem (website pages for an AdSense rejection), but
  it independently chose the same method and threshold this skill uses.
- **CV Dataset Quality Auditor**: near-duplicate IMAGES for ML
  datasets (perceptual hashing). Different problem.
- **Obsidian Vault Cleanup** (free): exact and near-duplicate NOTES in
  an Obsidian vault, dry-run by default, backup of every touched file,
  one-command restore, 16 tests. The closest adjacent skill. Difference:
  Obsidian notes only, inside a vault. This skill works on any plain
  document folder and on .docx files.
- **Duplicate Code Detector**: exact and near-duplicate code clones.
  Different problem.
- **FAISS Vector Similarity Search** (free): near-duplicate detection
  at 10k+ scale, needs vectors, NumPy, FAISS. Infrastructure, not a
  folder cleaner.
- **Business Document & Data Intelligence System** ($5): cross-document
  consistency (conflicting figures, duplicate records). A workflow for
  analysis, not a cleaner; it does not group near-duplicates or move
  files.

## The method's provenance

Word shingles plus Jaccard similarity is the standard near-duplicate
detection method from Broder et al.'s work on web document similarity
(1997). The 5-word shingle size and the 0.6 threshold are the skill's
own choices, stated as heuristics in the similarity guide, not quoted
as anyone else's standard. The AdSense skill's independent choice of
token-Jaccard at 0.6 is noted as corroboration, not as proof.

## Figures deliberately NOT used

- No demand figures are quoted for this skill. There is no published
  benchmark for "how many near-duplicate documents does a small business
  have", and the skill does not invent one.
- No star counts are quoted as quality evidence. The lane section names
  repos and stars only so the reader can check the claims.
