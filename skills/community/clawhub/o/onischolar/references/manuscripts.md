# Manuscripts

OniScholar manuscripts are Markdown files in the library's `Manuscripts/` folder or its subfolders (`oni library path` gives the root). Desktop shows them as you edit, keeps their saved versions, and typesets them to PDF with real citations from the library. Use this workflow only when the user wants the document written in OniScholar; for Word or LaTeX see [citations.md](citations.md).

## 1. Workflow

1. **Create or edit the file directly.** Write `Manuscripts/<title>.md` with the frontmatter below; Desktop gives a new file its `oniManuscriptId` on its next scan. Edit an existing manuscript in place, or move it into a subfolder; it keeps its id. Edits made in Desktop at the same time are merged; overlapping edits land in `[!conflict]` blocks, from which you keep the intended text.
2. **Make sure every cited paper is in the library** and note its id (`oni add` first when needed).
3. **Add citations** (section 3).
4. **Check:** `oni manuscripts check <manuscript> --json`. Fix every error-severity problem.
5. **Typeset:** `oni typeset <manuscript> --out "/absolute/path/draft.pdf" --json`.

```bash
oni manuscripts list --json                       # ids and file names
oni manuscripts check m_3f9a0c1d2e4b5a67 --json
oni typeset m_3f9a0c1d2e4b5a67 --out "/absolute/path/review.pdf" --json
```

Address a manuscript by its id (best), or by its path inside `Manuscripts/` exactly as `list` shows it in `fileName` (`Thesis/Ch1.md`; a leading `Manuscripts/` also works). A bare file name works when only one manuscript has it; when several subfolders share it, the command returns `AMBIGUOUS` with `details.candidates[]` (`id`, `fileName`). Show the candidates to the user and run again with the chosen id.

Without file access, use the CLI: `oni manuscripts create <title> [--style ID] [--lang LOCALE] [--template ID]`, then `oni manuscripts read <id>` (returns `markdown` and `contentHash`) and `oni manuscripts write <id> --base-hash <contentHash> --file <edited.md>`. Pass the `contentHash` from the read you edited; edits made since are merged, and an unmergeable change returns `CONFLICT` (read again and reapply). A write returns the new `contentHash`, plus `mergedMarkdown` and `conflicts` when it merged.

Rename or delete a manuscript when the user asks. A manuscript deleted in Desktop, or deleted while Desktop is running, goes to the library trash with its subfolder, and `oni trash restore` puts it back in that subfolder.

While Desktop is running it saves a version of a manuscript before each change replaces it, at most one every two minutes, and thins out older versions over time; `oni history list <file>` shows what is kept. Edit with Desktop running so each step can be restored.

## 2. Frontmatter

```markdown
---
oniManuscriptId: m_3f9a0c1d2e4b5a67
title: "Retrieval practice and long-term retention: a review"
style: apa
lang: en-US
templateId: article
author: Jane Doe
citekeys:
  roediger2006: 2b7d0e94-5c1a-4f38-9e62-a0c4d81f3b55
  lecun2015: 7c1e4a52-9b3d-4f0e-8a61-2d5f3b9e0c47
---
```

| Key | Meaning |
| --- | --- |
| `oniManuscriptId` | Identity. Assigned by Desktop; keep it as is. |
| `title` | Required. |
| `style` | CSL style id ([citations.md](citations.md)); `apa` when omitted. |
| `lang` | Citation locale, such as `en-US` or `zh-CN`. |
| `templateId` | Typeset template (section 5). |
| `citekeys` | Map of `citekey: paper id`. |

Frontmatter is YAML: quote a value that contains `: ` (as `title` above) or starts with `[`, `{`, `@`, `*`, `&`, `!`, `%`, `#` or a quote mark.

Any other key is passed to the template (author, date, abstract, cover-page fields; see section 5).

## 3. Citations

| Syntax | Meaning |
| --- | --- |
| `[@roediger2006]` | Citation |
| `[@roediger2006; @lecun2015]` | Several works in one citation |
| `[see @roediger2006, p. 3]` | Prefix and page |
| `[@roediger2006, pp. 10-12]` | Page range |
| `[@roediger2006, 33]` | A bare number is a page |
| `[@roediger2006, 第33页]` | Chinese page locator |
| `[-@roediger2006]` | Suppress the author (when the sentence names them) |

A bare `@key` outside brackets counts only when the key is in `citekeys`. An `@` inside links, images, inline code, code blocks, math or email addresses is never a citation. Citekeys may contain CJK characters.

To add a citation:

1. Get the paper id (`oni search`, or `oni add` to import it).
2. Make a key from the first author's surname and the year (`roediger2006`); for a clash add `a`, `b`, `c`. Reuse the existing key when the paper is already mapped.
3. Add `key: paper-id` under `citekeys` and write `[@key]` in the text, in the same edit.
4. Run `oni manuscripts check` and clear every error before typesetting.

The template renders the bibliography from the cited records, so the text holds only the citations.

## 4. Check and typeset results

### `manuscripts check`

Data: `manuscriptId`, `valid`, `errorCount`, `warningCount`, `missingFonts`, `problems[]`. Any error makes `valid` false and the exit code 1. Each problem has `source` (`manuscript`, `typst`, `citeproc`, `retraction`, `font`), `severity`, `kind`, `key` (when about a citekey), `message`, `line` and `col` (1-based, counted in the whole file including frontmatter; `line: 0` means no single location, such as a template or bibliography problem).

| `kind` | Severity | Fix |
| --- | --- | --- |
| `unknown-citekey` | error | The text uses a key not in `citekeys`. Add the mapping or correct the key. |
| `unmapped-citekey` | error | The mapped paper is no longer in the library. Import it again and update the id. |
| `frontmatter-error` | error, or warning for a missing recommended field | Fix the YAML or add the field at the reported line. |
| `missing-title` | error | Add `title`. |
| `orphan-citekey` | warning | A mapped key is never cited. Cite it or remove the line. |
| `unknown-template` | warning | The template is not installed; `article` is used. Install it or change `templateId`. |
| `retracted-item` | warning | A cited paper has been retracted. Tell the user. |

Go by `severity`, `line` and `message` for any other kind.

### `typeset`

| Option | Meaning |
| --- | --- |
| `--out PATH`, `-o PATH` | Where to write the PDF. Default: `<argument>.pdf` in the current directory. |
| `--template ID` | Use another template for this run only. |

Output is PDF only, identical to Desktop's preview. Data: `manuscriptId`, `format`, `path`, `bytes`, `pages`, `timingMs`, `diagnostics`, `warnings`, `missingFonts`.

| Outcome | `ok` | Exit | PDF written | Next step |
| --- | --- | --- | --- | --- |
| Clean | `true` | 0 | yes | Deliver. |
| Compiled with errors (an unmapped key appears as literal `[@key]`) | `true` | 1 | yes | Fix `data.diagnostics`, typeset again. |
| `COMPILE_FAILED` | `false` | 1 | no | Fix `details.diagnostics`, typeset again. |

`TYPESET_BUSY` (503): retry once. `TYPESET_UNAVAILABLE` (501): tell the user and suggest the Word/WPS add-in. `IO_ERROR` with HTTP 413: the PDF is over 64 MiB; reduce or compress the images and typeset again.

**Fonts.** When `missingFonts` is not empty, the PDF is still produced with fallback fonts. If the school requires specific fonts, the user puts the font files in `typeset/fonts/` inside the OniScholar data folder (on macOS `~/Library/Application Support/OniScholar/typeset/fonts/`, on Windows `%APPDATA%\OniScholar\typeset\fonts\`) and restarts Desktop.

## 5. Templates

| id | For | Frontmatter keys it uses |
| --- | --- | --- |
| `article` | General research article, Chinese or English | `author`, `date`, `abstract`, `keywords`, `toc` |
| `apa-7-student-2026` | APA 7 student paper | `author`, `affiliation`, `course`, `instructor`, `date`, `abstract`, `keywords` |
| `mla-9-paper-2026` | MLA 9 paper | `author`, `last_name`, `instructor`, `course`, `date` |
| `thesis-zh-gb` | Chinese degree thesis in GB style: cover, Chinese and English abstracts, table of contents | `title_en`, `author`, `student_id`, `university`, `school`, `major`, `degree`, `supervisor`, `date`, `abstract`, `keywords`, `abstract_en`, `keywords_en`, `toc` |

`oni templates list` shows these and any others available from the catalog; `oni templates install <id>` adds one. Custom templates are folders in the library's `Templates/`, laid out like the bundled ones; edits apply on the next typeset.

## 6. Editing rules

- When asked to revise one section, change only that section. Keep the rest of the text and the frontmatter as they are.
- Keep `oniManuscriptId` and existing `citekeys` lines; only add mappings.
- Image paths are relative to the `Manuscripts/` folder (`![](figures/plot.png)`); paths outside it are rejected.
- Run `manuscripts check` after every change to citations, and pass retraction and font warnings on to the user.
- When the user needs an editable Word document, use the Word/WPS add-in instead ([citations.md](citations.md#4-word-and-wps)).
