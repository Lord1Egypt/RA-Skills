# Target Guide: Local Markdown / Obsidian Topic Library

Read this reference in Step 3 when the user chooses to migrate their Web export into a local Markdown / Obsidian / Git topic workspace compatible with `swiftscholar-read` and `swiftscholar-compare`.

## 1. Target Directory Layout

Organize the destination root cleanly so both humans (Obsidian/Git) and downstream skills can navigate it immediately:

```text
<target-root>/
├── index.md                     # Library-wide summary, topic map, recoverable list
├── topics/                      # Mirrors favorites/folders.json hierarchy
│   └── <Topic>/<Subtopic>/
│       └── index.md             # Topic paper list (links into papers/<paper-slug>/)
├── papers/                      # Canonical deduplicated per-paper directories
│   └── <paper-slug>-<shortId>/
│       ├── analysis.md          # Preferred analysis (copied from assets.preferredAnalysisPath)
│       ├── versions/            # Other analyses (public/older private), mindmaps, paper.md/.zh.md
│       ├── paper.pdf            # Copied if present
│       ├── images/              # Copied verbatim so relative ![](images/...) links work immediately
│       ├── bibtex.bib           # If present
│       ├── favorite-note.md     # Copied from exportPath or generated from canonical favoriteNotes[]
│       └── aipaper.json         # Preserved metadata & figure captions
├── notes/                       # Copied from export notes/ preserving folder tree
├── digest-sources.opml          # Copied from rss/subscriptions.opml (if present & requested)
└── archive/                     # Non-paper scopes: study/, chats/, activity/, account/, records/
```

## 2. Deduplication & Multi-Folder Linking

- **Single canonical directory per `paperId`**: Store each accessible paper's heavy files (`paper.pdf`, `images/`, analyses) **once** under `papers/<paper-slug>-<shortId>/`.
- **Multi-folder membership**: When a paper belongs to multiple `folderPaths[]` (or `Unsorted` when `folderPaths` is empty), reference its canonical directory via relative links from each matching `topics/<folderPath>/index.md` instead of duplicating `paper.pdf` and `images/` across folders.
- **Keep secondary versions without losing them**: Promote `assets.preferredAnalysisPath` to `analysis.md` (preserving all formulas and relative `images/...` links intact), and place any additional language/model analyses, `mindmap.*.md`, and `paper.md` / `paper.zh.md` inside `versions/` (rewriting `images/` links to `../images/` when moving inside `versions/`). If `exportPath` has no `favorite-note.md` (e.g., an owned paper that was also favorited), synthesize `favorite-note.md` from `favoriteNotes[]` in `papers/canonical-index.json`.

## 3. Topic `index.md` Format (Ready for `swiftscholar-compare`)

Each `topics/<folder>/index.md` should list every paper in that folder cleanly:

- Paper title & short ID
- Authors / year / venue (from `aipaper.json` or `bibtex.bib`; `未能核实` if absent)
- Tags & status (`ready` | `missing_pdf` | `failed_parse`)
- Relative links to `analysis.md` and `paper.pdf` (if available)
- Favorite note snippet (if present)

Because each paper keeps a standalone `analysis.md` and `aipaper.json` while `topics/<folder>/index.md` indexes the group, `swiftscholar-compare` can inspect any topic directory directly.

## 4. Execution Rules & Conflict Safety

- **Deterministic execution at scale (> 20 papers)**: Write and run a single local script (e.g., Python/Node) to copy assets, build canonical folders, and generate `index.md` files deterministically — do not burn LLM turns reading and copying papers one by one.
- **No silent overwrites**: If `<target-root>` already contains files, check before overwriting existing `analysis.md` or `favorite-note.md` (skip or write side-by-side and report in the migration ledger).
- **Skip `restricted` entries**: Never create empty or guessed directories for `accessible: false` items; record only the skipped count in `index.md` / final report.
