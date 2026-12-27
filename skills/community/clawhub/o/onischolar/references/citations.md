# Citations and bibliographies

How to choose a style, render citations from library records, and deliver them for Word, WPS, LaTeX or plain text. Command flags and errors are in [cli.md](cli.md), section 6.

## 1. Choose a style and locale

| Use | `--style` | `--lang` |
| --- | --- | --- |
| Chinese theses and journals, numeric (the Chinese national standard GB/T 7714) | `gb-t-7714-2025-numeric` | `zh-CN` |
| Chinese, author-date | `gb-t-7714-2025-author-date` | `zh-CN` |
| Chinese, notes | `gb-t-7714-2025-note` | `zh-CN` |
| A school that still requires the 2015 edition | `gb-t-7714-2015-numeric`, `gb-t-7714-2015-author-date`, `gb-t-7714-2015-note` | `zh-CN` |
| Psychology, education, social sciences | `apa` | `en-US` |
| Engineering, computer science | `ieee` | `en-US` |
| Humanities | `modern-language-association`, `chicago-notes-bibliography`, `chicago-author-date` | `en-US` |
| A specific journal | its Zotero Style Repository id, such as `nature`, `vancouver`, `elsevier-harvard` | the journal's language |
| A custom style | the file name, without `.csl`, of a file in the library's `Styles/` | as the style requires |

- Built-in styles, available offline: `apa`, `ieee`, `chicago-author-date`, `chicago-notes-bibliography`, `modern-language-association`, `gb-t-7714-2025-numeric`, `gb-t-7714-2025-author-date`, `gb-t-7714-2025-note`, `gb-t-7714-2015-numeric`, `gb-t-7714-2015-author-date`, `gb-t-7714-2015-note`, `oni-minimal`.
- The Zotero ids `china-national-standard-gb-t-7714-2025-numeric` (and the other five GB/T variants) map to the built-in styles. Other Zotero ids are downloaded on first use and cached, so the first use needs a network connection.
- `--lang` sets the locale terms. Under GB/T 7714 it decides conventions such as "等" for Chinese and "et al." for English authors; use `zh-CN` for mixed Chinese and English reference lists.
- Desktop's default style is `gb-t-7714-2025-numeric` when its interface is Chinese and `apa` otherwise. When the user names no style, ask only if the target (journal, school, course) is unknown.

## 2. Render

```bash
oni cite citation <id1> <id2> --style apa --json
oni cite bibliography <id1> <id2> <id3> --style gb-t-7714-2025-numeric --lang zh-CN --json
```

Use the returned `citation` and `bibliography` text verbatim. For orientation only, APA renders the LeCun et al. paper as `(LeCun et al., 2015)` and

```text
LeCun, Y., Bengio, Y., & Hinton, G. (2015). Deep learning. Nature, 521(7553), 436–444. https://doi.org/10.1038/nature14539
```

and GB/T 7714-2025 numeric as

```text
[1] LECUN Y, BENGIO Y, HINTON G. Deep learning[J]. Nature, 2015, 521(7553): 436-444.
```

## 3. Verify before delivering

- **Count.** Fewer entries than ids means some ids are not in the library; check each with `oni papers get`.
- **Order.** The style decides sorting and numbering. For numeric styles that number by first citation, pass ids in the order they are first cited in the text, then confirm the numbers.
- **Missing fields.** If an entry lacks volume, issue or pages, look at `csl` in `oni papers get`. Add a known value to the paper's frontmatter, or import the DOI again with `oni add` and compare.
- **Locale artifacts.** "et al." on Chinese entries under GB/T 7714 means `--lang zh-CN` was not set.

## 4. Word and WPS

OniScholar Desktop installs an **OniScholar** tab in Microsoft Word and WPS Writer. Its **Cite**, **References** and **Update** buttons insert citations and a bibliography as fields that update when the style or the sources change; **Style** picks the citation style; **Import Zotero** (under **Tools** in Word) converts Zotero citations in an existing document. Desktop must be running while the user writes. The CLI prepares the citations and the user places them in Word, so choose by need:

**Updatable citations (for theses and submissions).**

1. Make sure every source is in the library (section 1 of [workflows.md](workflows.md)).
2. Give the user a citation list in text order: where it goes (the first words of the sentence), title, first author and year, DOI, page if any.
3. The user places the cursor, clicks **OniScholar → Cite**, searches for the title or DOI and adds a page if needed; then **References** inserts the bibliography and **Style** sets the style (for example GB/T 7714 numeric with Chinese locale).

**Static text (drafts, email, slides).** Render with `oni cite citation` and `oni cite bibliography --format text` and paste the result into the draft. It is plain text that **Update** does not manage; re-run the commands to change style. Use `--format html` to keep italics, then convert to rich text.

**Documents with Zotero citations.** Suggest the user work on a copy and use **Import Zotero**.

## 5. LaTeX

**BibTeX (preferred).** Export the cited papers, or the whole library, and cite the keys from the file:

```bash
oni export --out "/absolute/path/refs.bib" <id1> <id2> --json
```

Read the generated keys from `refs.bib` and write `\cite{key}`. Use biblatex or natbib; for GB/T 7714 a package such as `biblatex-gb7714-2015` with `ctex`.

**`thebibliography` (no BibTeX).** Render, then write each line of `data.bibliography` as one `\bibitem`:

```bash
oni cite bibliography <id1> <id2> --style ieee --format text --json
```

```latex
\begin{thebibliography}{9}
\bibitem{lecun2015} <entry text exactly as returned>
\end{thebibliography}
```

Make keys from first-author surname plus year (`lecun2015`), add `a`, `b` for clashes, and escape `& % $ # _ { } ~ ^ \` in the entry text. For Chinese styles, render with `--style gb-t-7714-2025-numeric --lang zh-CN` and compile with `ctex`.

## 6. Plain text and Markdown

Render with `--format text` and paste. For a manuscript inside OniScholar, do not paste bibliographies: cite with `[@key]` and let typesetting build the list ([manuscripts.md](manuscripts.md)).
