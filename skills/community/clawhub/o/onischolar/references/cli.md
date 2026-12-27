# `oni` command reference

Every command `oni help --json` lists, with its flags, limits and output. Write `oni` as shown, or substitute the launcher from [setup.md](setup.md#locate-oni). `oni help <command>` (for example `oni help papers text`) and `oni help <group>` (`papers`, `cite`, `manuscripts`, `pdf`, `tags`, `history`, `trash`, `templates`, `library`) print the same information at runtime.

Ids in examples are placeholders. Paper ids are opaque strings: always take them from `search`, `papers list`, `add` or `import` output. Manuscript ids look like `m_` followed by hex digits.

## 1. Conventions

### Output envelope

Pass `--json` to every command. stdout then carries exactly one JSON object and stderr stays empty, on success and on failure.

Success:

```json
{ "ok": true, "command": "papers.get", "version": "0.1.0", "data": { "ok": true, "item": { } } }
```

- `command` is the Desktop capability the command ran, as `oni tools` names it (`papers.search`, `papers.get`, `related`, `journal`, `merge`, `export`, `manuscripts.write` ...). Commands outside the capability table use their own name: `status`, `setup`, `help`, `version`, `tools`, `add`, `import`, `cite.citation`, `cite.bibliography`, `typeset`.
- `data` is Desktop's response, which usually contains its own `ok: true`. Ignore fields you do not recognize.

Failure:

```json
{ "ok": false, "error": "NOT_FOUND", "message": "This file has no saved version 2001-01-01T00-00-00-000Z.", "status": 404 }
```

- `error`: stable code; branch on it (section 7).
- `message`: Desktop's explanation (a compiler error, for example), or `OniScholar request failed (<status> <reason>)`. The token is replaced with `<redacted>`.
- `status`: HTTP status; absent for connection-level and CLI errors.
- `details`: present only with structured data: `diagnostics`, `warnings`, `missingFonts` (typeset), `contentHash` (manuscript `CONFLICT`, when Desktop sends it), `candidates` (`AMBIGUOUS`: `[{ id, fileName }]`).

### Exit codes

| Exit | Meaning |
| --- | --- |
| `0` | Success. A partly failed `add` batch also exits 0: read `data.results[].status`. |
| `1` | Failure (`ok: false`), or a manuscript has error-severity problems (`manuscripts check`, `typeset`), in which case `ok` is `true`. |

`ok` says whether the command ran; the exit code says whether the result is usable as is.

### Options

Every command accepts `--json` (`-j`), `--color auto|always|never`, `--help` (`-h`) and `--version`. Commands that contact Desktop also accept `--url`, `--token` and `--config` ([setup.md](setup.md#connection)). An option that belongs to a different command, an unknown option, or an option given twice is rejected before anything is sent (`CLI_ERROR`).

## 2. Connect and set up

### `oni status`

Checks the connection. It exits 0 whenever Desktop answers, so read the flags: `connected`, `authenticated`, `authError` (when the token is rejected), `baseUrl`, `connectionSource`, `server` (`name`, `version`, `apiVersion`). An unreachable service fails the whole command with `ONI_UNREACHABLE`; a CLI and Desktop with different API versions fail with `CLI_ERROR` and a message starting `Incompatible OniScholar API version`.

### `oni setup claude|codex`

Installs or refreshes this Skill. No connection needed. Options: `--scope user|project` (default `user`), `--target <dir>`, `--source <dir>`. Data: `agent`, `scope`, `source`, `target`, `updated`. Details in [setup.md](setup.md#install-and-refresh-this-skill).

### `oni version`, `oni help [command]`

No connection needed. `oni help --json` returns `data.text`, `data.topic` and `data.commands` (`{ command, summary, usage }` for every command).

### `oni tools`, `oni call <name> [key=value]... [--input JSON]`

`oni tools` lists every Desktop capability with its description and parameters (`data.tools[]`). `oni call` runs one by name. Each `key=value` value is parsed as JSON when it parses (numbers, `true`, `["a","b"]`) and is text otherwise; `--input '{"key": ...}'` gives all parameters at once. `out` is resolved against the current directory; `path` is taken from the current directory when that file exists there, otherwise relative to the library root. The dedicated commands below are shortcuts for these capabilities; use `oni call` for parameters they do not expose (for example `manuscripts.create` with `metadata`, or `related` with a bare `doi`).

## 3. Find and read

### `oni search <query>`

Full-text search over each paper's metadata (title, authors, journal, abstract, publisher, DOI, URL, ISSN, ISBN, year), tags, and the body of its Markdown file (notes and highlights). PDF text is not searched.

| Option | Range | Default |
| --- | --- | --- |
| `--limit N` | 1–100 | 20 |

Data: `query`, `scope` (`"library"`), `count`, `items[]` with `id`, `csl` (`type`, `title`, `container-title`, `author`, `issued`, `DOI`), `hasPdf`, `snippet` (matches wrapped in `«` `»`, or `null`), `updatedAt`.

### `oni papers list`

| Option | Range | Default |
| --- | --- | --- |
| `--query TEXT` | same index as `search` | all papers |
| `--limit N` | 1–500 | 50 |
| `--offset N` | 0–1000000 | 0 |

Without `--query`, newest first; with `--query`, best match first. Data: `items[]` (`id`, full `csl`, `tags`, `isFavorite`, `hasPdf`, `createdAt`, `updatedAt`) and `count`. When `count` equals the limit, fetch the next page with `--offset` increased by the limit.

### `oni papers get <id>`

Data: `item` with every `papers list` field plus `path` (the paper's Markdown file), `pdfPath` and `annotationCount`. `csl` is complete CSL-JSON (`DOI`, `ISBN`, `URL`, `volume`, `issue`, `page`, `abstract` ... where known).

### `oni papers abstract <id>`

Data: `itemId`, `abstract` (`null` when the record has none).

### `oni papers text <id>`

Desktop reads the paper's PDF and returns its text.

| Option | Range | Default |
| --- | --- | --- |
| `--max-pages N` | 1–200 | 80 |
| `--max-chars N` | 1000–2000000 | 200000 |

Data: `itemId`, `text`, `totalPages`, `extractedPages`, `truncated`, `truncatedReason` (`MAX_PAGES`, `MAX_CHARS` or `null`).

- `text` separates pages with `--- Page N ---`. N is the PDF page number, starting at 1; it can differ from the printed page number. These markers are the only valid page boundaries.
- With `truncatedReason: "MAX_CHARS"`, the last page counted in `extractedPages` can end mid-page. A page with only its marker and no text means the PDF has no text layer there (a scan).
- No file path is returned. PDFs above 250 MB fail with `PDF_TOO_LARGE`.
- Errors: `NOT_FOUND`, `NO_PDF`, `PDF_NOT_FOUND`, `PDF_TOO_LARGE`, `NOT_A_PDF`, `ACCESS_DENIED`, `PDF_EXTRACT_FAILED` (`message: "PDF extraction queue is full"` means Desktop is busy: run it again shortly; any other message means the file could not be parsed). Steps for each: [troubleshooting.md](troubleshooting.md#papers-text-gives-less-than-the-whole-pdf).

### `oni papers annotations <id>`

`--limit` 1–50 (default 20), `--offset` (default 0). Data: `itemId`, `annotations[]` (`id`, `type`, `page`, `color`, `text` = the selected PDF text, `comment`, `createdAt`, `updatedAt`), `count`, `total`, `limit`, `offset`. Page through while `offset + count < total`.

### `oni papers related <id>`

References and citing works, looked up by the paper's DOI. `--limit N` 1–200 (default 20) caps each list. Data: `related`. Fails with `NO_DOI` when the paper has no DOI.

### `oni papers journal <id>`

Data: `journal`, `issn`, `impact` (impact factor data), `rankings` (`casDivision` = the Chinese Academy of Sciences journal division, `casTop`, `jcr` quartile, `impactFactor`, `indexing` = lists the journal is indexed in, such as CSSCI, CSCD and the Peking University core list, `citeScore`, `hIndex`, `oa`; `null` when unknown), and `rankingsNeedSignIn: true` when the rankings come with the OniScholar account and this journal has not been looked up before: the user signs in to Desktop, then run it again. Fails with `NO_JOURNAL` when the paper has neither ISSN nor journal name.

## 4. Library files

The library folder layout is described in SKILL.md. Editing files directly is usually simplest; these commands do the same through Desktop.

### `oni library path`

Data: `path`, the library root.

### `oni papers path <id>`, `oni papers read <id>`

`path` returns the paper's Markdown file (`data.path`). `read` returns `data.path`, `data.text` (the whole file, frontmatter included) and `data.hash`. Errors: `PAPER_NOT_FOUND`, or `NOT_FOUND` for an id the library does not know.

### `oni papers write <id> (--file PATH | --stdin | --text TEXT) [--base-file PATH]`

Replaces the whole paper file (frontmatter and body) with exactly one source of UTF-8 Markdown, at most 8 MiB. Pass `--base-file` with the text you started editing from: changes made in the meantime are merged, and overlapping edits land in `[!conflict]` blocks. Data: `path`, `hash`. Errors: `PAPER_NOT_FOUND`, `PAPER_TOO_LARGE`, `MISSING_TEXT`, `INVALID` (unparseable frontmatter; `message` names the line).

### `oni history list <file>`, `oni history read <file> <version>`, `oni history restore <file> <version>`

Saved versions of any paper or manuscript file. `<file>` is a path from the current directory or relative to the library root (`Papers/LeCun 2015 - Deep learning.md`, `Manuscripts/Review.md`). `list` returns `data.versions[]`, newest first, each `{versionId, at, bytes}`; pass a `versionId` to `read` (data: `versionId`, `text`) or `restore`. Restoring first saves the current text as a version, so a restore can be undone. Errors: `FILE_NOT_IN_LIBRARY`, `NOT_FOUND` (no saved version with that id), `INVALID_ID` (not a version id as `list` prints it).

While Desktop is running it saves a file's previous text before a change replaces it, at most one version every two minutes per file, and thins out older versions over time.

### `oni trash list`, `oni trash restore <paper-id | trash-file>`

`list` returns `data.items[]`: papers (`kind: "paper"`, `id`, `title`, `path`) and manuscripts (`kind: "manuscript"`, `title`, absolute `path`), including manuscripts deleted from a subfolder. Restore a paper by id, a manuscript by the `path` from `list` (or that path relative to the trash folder); a manuscript goes back to the subfolder it was deleted from. Data: `path`, where it was restored. Errors: `NOT_IN_TRASH`, `NAME_TAKEN` (a manuscript with that path exists).

## 5. Collect and organize

### `oni add <identifier>...`, `oni add --stdin`

Imports by DOI, arXiv id, PMID or ISBN (ADS bibcodes also resolve). Give identifiers as arguments, one per line on stdin, or both. The complete JSON request must fit in 25 MiB. Desktop resolves them against public sources; no sign-in needed. Strip `https://doi.org/` if a DOI fails; arXiv ids work as `arXiv:1706.03762` or `1706.03762`.

```bash
oni add 10.1038/nature14539 arXiv:1706.03762 --json
oni add --stdin --json < "$TMPDIR/batch-1.txt"
```

Data: `created`, `skipped`, `items[]` (`id`, `csl`), `results[]`:

| `results[].status` | Meaning |
| --- | --- |
| `created` | New paper; `itemId` is its id. |
| `skipped` | Already in the library (matched by DOI, arXiv id, PMID, ISBN or ADS bibcode, also when the record found names an identifier the library holds); `itemId` is the paper already saved. |
| `failed` | Not resolved; `error` says why (`NOT_FOUND`, `UNRECOGNIZED`, `IDENTIFIER_IMPORT_FAILED`). |

A `created` DOI starts with the DOI as its title while Desktop fills in the record in the background; check `oni papers get <id>` for `title` and `author` before rendering it. Whole-command failures: `NO_IDENTIFIERS` or `EMPTY` (422, nothing recognizable), `IDENTIFIER_IMPORT_FAILED`. Free-text references ("LeCun Y, Bengio Y ... Deep learning ...") are not identifiers: find the DOI first.

### `oni import <file> [--source-url URL]`

| Format | Extensions | Max size |
| --- | --- | --- |
| PDF | `.pdf` | 100 MiB |
| BibTeX | `.bib` | 25 MiB JSON request |
| RIS | `.ris` | 25 MiB JSON request |
| Refer / EndNote | `.refer`, `.enw` | 25 MiB JSON request |
| Zotero RDF | `.rdf`, `.xml` | 25 MiB JSON request |

`--source-url` records where the file came from. For reference files, the limit includes JSON escaping and the source URL. `oni` checks the size before sending and returns `CLI_ERROR` if the request is too large.

- **PDF.** Data: `item` (`id`, `csl`), `duplicate`, and when `duplicate` is `true`, `duplicateKey` (for example `doi:10.1038/nature14539`) and `pdfSkipped` (`true` when the existing paper already had a PDF, so this file was not attached). Desktop reads the metadata from the PDF ([account-and-limits.md](account-and-limits.md#what-the-account-adds)); when it cannot, the PDF is still saved with the file name as title. Check the result with `oni papers get`. Error: `PDF_IMPORT_FAILED` (413 when too large).
- **Reference files.** Data: `created`, `skipped`, `items[]`, `results[]` (`index`, `status: created|duplicate|failed`, `itemId`, `duplicateKey`, `error`). Errors: `REFERENCE_PARSE_FAILED` (no usable records), `REFERENCE_IMPORT_FAILED`.

### `oni tags add <id> <tag>...`, `oni tags set <id> [tag]...`

Both trim and de-duplicate. `add` keeps existing tags and needs at least one tag. `set` replaces all tags, and with no tags clears them; use it only when the user asks for a replacement. Data: `itemId`, `updatedAt`, `tags` (the full stored set).

### `oni pdf find <id>`

Looks for an open-access PDF and attaches it. A paper whose linked PDF file is gone from disk gets a new search. Data: `item` (with `pdfPath`), `sourceUrl`, `method`. Errors: `ALREADY_HAS_PDF` (the linked PDF is on disk), `IN_TRASH`, `NOT_FOUND` (no open-access copy found, or unknown id).

### `oni pdf markdown <id> [--out PATH]`

Extracts PDF text locally, grouped by page. The result includes `item` and `cached: false`. Without `--out`, read `markdown` from the result. With `--out`, Desktop writes the file and returns `path`.

### `oni papers duplicates`, `oni papers merge <keep-id> <other-id>...`

`duplicates` returns `data.groups[]`, each with a `reason` (DOI, ISBN, arXiv id or title fingerprint) and `items[]` (`id`, `title`). `merge` moves the notes, highlights, tags and PDF of the other papers onto the first, and sends the others to the trash. Data: `master`, `trashed`, `warnings`.

### `oni export --out PATH [--format NAME] [--include-notes] [id...]`

Writes the whole library, or the listed papers, to a file. `--format`: `bibtex` (default), `ris`, `csl-json`, `zotero-rdf`, `csv`. Data: `format`, `items`, `path`, `itemsExported`, `filesExported`, `notesExported`, `fileErrors`. Errors: `MISSING_OUT`, `UNKNOWN_FORMAT`.

### `oni templates list`, `oni templates install <template-id>`

`list` returns `data.templates[]` (`id`, `installed`, `name`), installed and available, and `data.remoteConfigured` (whether an online catalog is set up). The six built-in templates are always installed. `install` downloads a template from the catalog into the library's `Templates/` (data: `id`, `alreadyInstalled`). Errors: `INVALID_TEMPLATE_ID`, `TEMPLATE_NOT_FOUND` (not in the catalog), `TEMPLATE_NOT_INSTALLABLE` (listed without a package to download).

## 6. Cite and write

### `oni cite citation <id>...`, `oni cite bibliography <id>...`

| Option | Meaning | Default |
| --- | --- | --- |
| `--style STYLE` | CSL style id, or a style URL | `apa` |
| `--lang LOCALE` | CSL locale, for example `en-US`, `zh-CN` | `en-US` |
| `--format text\|html` | Output format | `text` |

Data for `citation`: `citation`, `styleClass` (`in-text`, `note` or `unknown`), `styleTitle`. Data for `bibliography`: `bibliography` (one entry per line in `text`), `styleClass`, `styleTitle`.

- Unknown ids are skipped silently. Compare the number of entries with the number of ids you passed. When none exist: `NO_ITEMS` (404).
- A style that cannot be fetched or parsed: `CSL_RENDER_FAILED` (500), with the reason in `message`.
- Style ids and choice of style: [citations.md](citations.md).

### Manuscripts and typesetting

| Command | Options | Notes |
| --- | --- | --- |
| `oni manuscripts list` | `--limit` 1–100 (default 50), `--offset` | `data.manuscripts[]`, `count`, `total` |
| `oni manuscripts create <title>` | `--style`, `--lang`, `--template` | `data.manuscript` |
| `oni manuscripts read <manuscript-id>` | | `data.markdown`, `data.contentHash` |
| `oni manuscripts write <manuscript-id>` | `--base-hash HASH` plus one of `--file`, `--stdin`, `--text` | within the loopback JSON transport budget |
| `oni manuscripts check <manuscript>` | | exits 1 on error-severity problems |
| `oni typeset <manuscript>` | `--out PATH` (`-o`), `--template ID` | writes a PDF |

`<manuscript>` is the id (best), the `fileName` from `list` (the path inside `Manuscripts/`, such as `Thesis/Ch1.md`), or a file name only one manuscript has. A name several manuscripts share returns `AMBIGUOUS` (409) with `details.candidates`; pick one and pass its id.

Fields, problem kinds and the typeset result: [manuscripts.md](manuscripts.md).

## 7. Error codes

`message` adds detail; the code decides what to do. Capability failures (commands that run a Desktop capability, including `oni call`) are HTTP 422 unless noted; a missing target (`NOT_FOUND`, `PAPER_NOT_FOUND`) is 404.

### Connection and CLI

| Code | HTTP | Action |
| --- | --- | --- |
| `ONI_UNREACHABLE` | – | Desktop is not running. Ask the user to open it, then retry once. |
| `ONI_TOKEN_MISSING` | – | No `agent.json`. Ask the user to restart Desktop. |
| `UNAUTHORIZED` | 401 | Token rejected. Ask the user to restart Desktop; clear stale `ONI_URL`/`ONI_TOKEN`. |
| `ONI_TIMEOUT` | – | No answer in time. Before retrying a write, check with a read whether it took effect. |
| `ONI_ABORTED` | – | Cancelled before Desktop answered. |
| `ONI_RESPONSE_TOO_LARGE` | – | Lower `--limit`, `--max-pages` or `--max-chars`. |
| `CLI_ERROR` | – | Wrong usage, a local file problem, or a CLI/Desktop version mismatch. `message` shows the fix or the correct usage. |
| `BAD_REQUEST` | 400 | A parameter is out of range or the wrong type. Compare with the ranges listed for the command (or `oni tools`). |
| `UNKNOWN_TOOL` | 404 | No such capability; check `oni tools`. |
| `INTERNAL_ERROR` | 500 | Desktop failed; report `message`. |
| `HTTP_<status>` | any | Desktop answered without a code; report `message`. |

### Papers and PDFs

| Code | Action |
| --- | --- |
| `NOT_FOUND`, `PAPER_NOT_FOUND` | Unknown or deleted id. Get the id again from `search` or `papers list`. |
| `NO_PDF` | No attachment. Try `oni pdf find`; otherwise use the abstract and label evidence abstract-only. |
| `PDF_NOT_FOUND` | The attachment file is gone. Try `oni pdf find`, or put the PDF in `PDFs/` and set the paper's `pdf:` field. |
| `PDF_TOO_LARGE` | Over the read limit. Ask the user to read it in Desktop. |
| `NOT_A_PDF`, `ACCESS_DENIED` | The `pdf:` field points at something that is not a PDF in the library. Read PDFs through `oni`; fix the field or ask the user. |
| `PDF_EXTRACT_FAILED` | No text layer (often a scan). Label evidence abstract-only and tell the user. |
| `ALREADY_HAS_PDF`, `IN_TRASH` | `pdf find` has nothing to do. |
| `NO_DOI`, `NO_JOURNAL` | The record lacks the field `related` or `journal` needs. |
| `PAPER_TOO_LARGE`, `INVALID`, `MISSING_TEXT` | `papers write` input is over 8 MiB, has broken frontmatter, or is missing. |
| `FILE_NOT_IN_LIBRARY` | `history` was given a file outside `Papers/` or `Manuscripts/`. |
| `NOT_FOUND` from `history read` or `history restore` | No saved version with that id, for a paper or a manuscript alike. Run `oni history list <file>` and use a listed `versionId`. |
| `NOT_IN_TRASH`, `NAME_TAKEN` | `trash restore` target is wrong, or a manuscript with that name exists. |
| `MISSING_QUERY`, `MISSING_TAGS`, `MISSING_BASE_MTIME`, `MISSING_OUT`, `UNKNOWN_FORMAT`, `INVALID_TEMPLATE_ID` | A required parameter is missing or invalid (mostly from `oni call`). Check `oni tools`. |
| `TEMPLATE_NOT_FOUND`, `TEMPLATE_NOT_INSTALLABLE` | `templates install`: the id is not in the catalog, or has no package. Check `oni templates list`. |

### Import and citations

| Code | HTTP | Action |
| --- | --- | --- |
| `NO_IDENTIFIERS`, `EMPTY` | 422 | Nothing recognizable in the `add` input. Find DOIs first. |
| `IDENTIFIER_IMPORT_FAILED` | 400, 500 | The `add` request failed as a whole. Retry once with a smaller batch. |
| `PDF_IMPORT_FAILED` | 400, 413, 500 | For HTTP 413, use a PDF up to 100 MiB. Otherwise check that the PDF is readable. |
| `REFERENCE_PARSE_FAILED` | 422 | No records with a title or DOI. Check that the extension matches the content and the file is UTF-8. |
| `REFERENCE_IMPORT_FAILED` | 400, 413, 500 | For HTTP 413, split the file to fit the 25 MiB JSON request limit. Otherwise check format and encoding. |
| `NO_ITEMS` | 404 | None of the ids exist. |
| `CSL_RENDER_FAILED` | 500 | Use a built-in style id, or retry when online. |

### Manuscripts and typesetting

| Code | HTTP | Action |
| --- | --- | --- |
| `CONFLICT` | 422 | The file changed in a way that could not be merged. Read it again, reapply the edit, and write with the `contentHash` from that read (`details.contentHash` carries it when present). |
| `INVALID_ID` | 422, 400 | Not a full manuscript id (`m_` plus hex). |
| `NOT_FOUND` | 404 | No manuscript has that id, path or file name. Take one from `oni manuscripts list`. |
| `AMBIGUOUS` | 409 | Several manuscripts share that file name; `details.candidates` lists them. Pass the chosen id. |
| `INVALID_TITLE`, `INVALID_MARKDOWN`, `FRONTMATTER_UNSAFE` | 422 | Fix the title or frontmatter. |
| `TOO_LARGE` | 422 | Over 8 MB. |
| `NAME_COLLISION`, `UNSAFE_PATH`, `IO_ERROR` | 422 | File system problem; report `message`. From `typeset`, `IO_ERROR` with HTTP 413 means the PDF is over 64 MiB: shrink the images and typeset again. |
| `COMPILE_FAILED` | 422 | No PDF written. Fix the lines in `details.diagnostics`, run again. |
| `TYPESET_BUSY` | 503 | Retry the same command once. |
| `TYPESET_UNAVAILABLE` | 501 | This build has no typesetting. Suggest the Word/WPS add-in. |
