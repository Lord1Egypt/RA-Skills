# SwiftScholar Web Export Schema Map (v1)

Read this reference in Step 1 to inventory an export archive using top-level index files without touching hundreds of individual paper directories.

## 1. Root Files & Index Fast Path

| Path | Role | Inventory Use |
| --- | --- | --- |
| `manifest.json` | Export metadata (`version: 1`, `scopes`, `includeBinaryFiles`, `summary`, `canonicalIndexPath`, `migration`, `errors`) | Check available scopes, binary flag, and `migration.recoverablePapers` |
| `papers/canonical-index.json` | **Primary deduplicated paper inventory** (`version: 1`, `papers[]`) | Read this single file first when present — avoids cross-joining `owned` + `favorites` |
| `favorites/folders.json` | User's multi-level favorite folder tree (`id`, `name`, `path`, `order`) | Reconstruct topic folders / Zotero nested Collections |
| `favorites/items.json` | Folder memberships, notes, `accessible`, and `exportPath` | Fallback metadata if `canonical-index.json` is absent |
| `papers/owned/index.json` | Index of user-owned papers | Fallback inventory if `canonical-index.json` is absent |
| `notes/index.json` | Standalone Markdown notes hierarchy | Count and map `notes/` |
| `rss/subscriptions.json` & `subscriptions.opml` | Subscribed feeds & OPML export | Convert feeds into `swiftscholar-digest` watchlist |

## 2. Canonical Paper Entry (`papers/canonical-index.json`)

Each element in `papers[]` is uniquely keyed by `paperId`:

- **Identity & access**: `paperId`, `title`, `authors`, `originalUrl`, `sourceType`, `status`, `ownership` (`owner` | `favorite` | `other-personal`), `accessible`, `restricted`, `exportPath`.
- **Organization**: `folderPaths[]` (may contain multiple folders if the paper was favorited into several folders), `favoriteNotes[]` (`{ folderPath, note }`), `tags[]` (`{ id, nameZh, nameEn }`). When an owned paper is also favorited, `exportPath` points to `papers/owned/...` (which has no `favorite-note.md`), so `favoriteNotes[]` is the canonical source for its favorite notes.
- **Assets** *(nested under the `assets` object)*:
  - `assets.pdfPath`, `assets.markdownPath`, `assets.translatedMarkdownPath`, `assets.bibtexPath`, `assets.imagesDir`, `assets.imageCount`
  - `assets.publicAnalysisZhPath`, `assets.publicAnalysisEnPath`
  - `assets.privateAnalyses[]` (`id`, `modelName`, `modelDisplayName`, `status`, `updatedAt`, `zhPath`, `enPath`)
  - `assets.preferredAnalysisPath`, `assets.preferredAnalysisLang` (`zh` | `en`), `assets.preferredAnalysisKind` (`private` | `public`)
- **Recoverable hint**: `recoverable` (`needsFetch`, `reason`: `failed_parse` | `missing_pdf` | `binary_excluded` | `null`, `originalUrl`).

### Backward-Compatible Fallback (Early v1 ZIPs Without `canonical-index.json`)

If `papers/canonical-index.json` is missing:

1. Build a map keyed by `paperId` starting from `papers/owned/index.json` (using each directory's `aipaper.json`), then merge `favorites/items.json` (adding `folderPath` into `folderPaths[]` and non-empty `note` into `favoriteNotes[]`), then merge `papers/other-personal/*/meta.json` + `private-analyses.json`.
2. Deduplicate strictly by `paperId` (do NOT import the same paper twice just because it appears in both `owned/` and `favorites/`, or in multiple favorite folders).
3. Select the single preferred analysis (`assets.preferredAnalysisPath` equivalent) using strict priority:
   1. Latest `completed` `private-analysis.*.zh.md`
   2. Latest `completed` `private-analysis.*.en.md`
   3. Incomplete `private-analysis.*` (`.zh.md` > `.en.md`)
   4. `analysis.zh.md`
   5. `analysis.en.md`
4. Treat a paper as recoverable if `accessible` is true, `originalUrl` starts with `http://` or `https://` (never `uploaded://`), and either `status === "failed"` or `paper.pdf` is missing when PDF access is allowed.

## 3. Per-Paper Directory Anatomy

Inside `<exportPath>` (e.g., `papers/owned/<slug>-<id>/` or `papers/favorites/<folder>/<slug>-<id>/`):

- `aipaper.json`: Title, authors, abstract, URL, tags, TL;DR, ownership, and `images[]` (with `relativePath`, `isFormula`, `latex`, `captionZh`, `captionEn`, `altText`).
- `paper.pdf`: Original PDF (when exported with binaries and permitted).
- `paper.md` / `paper.zh.md`: Parsed original & translated Markdown (image URLs already rewritten to relative `images/...`).
- `analysis.zh.md` / `analysis.en.md`: Public AI deep-read Markdown.
- `private-analysis.<model>-<shortId>.zh.md` / `.en.md`: User's private AI deep-read Markdown.
- `mindmap.zh.md` / `mindmap.en.md`, `bibtex.bib`, `favorite-note.md`, `pdf-annotations.json`.
- `images/*`: Extracted figures & formula crops referenced via relative links.

## 4. Redaction & Non-Paper Scopes

- Entries with `accessible: false` or `restricted: true` have `title: null` and `originalUrl: null` by design; preserve that redaction and skip them during content migration (keep only a count/ID note in the ledger).
- Non-paper scopes (`study/`, `chats/`, `activity/`, `account/`, `records/`, `annotations/`) should never pollute the paper library; park them cleanly under `archive/`.
