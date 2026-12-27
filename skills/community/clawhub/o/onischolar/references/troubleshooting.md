# Troubleshooting

Recovery steps by symptom. When a command returns an error code, look it up in [cli.md](cli.md#7-error-codes) first; this file covers what the code alone does not settle. Retry any one failure at most once; if it persists, stop that step and tell the user exactly what was not done.

## Connection

### `oni` is not found

Use the app's launcher ([setup.md](setup.md#locate-oni)). If that path does not exist either, Desktop is not installed or sits in a custom folder: ask the user, or offer to install it ([setup.md](setup.md#install-onischolar-desktop)).

### `ONI_UNREACHABLE`, `ONI_TOKEN_MISSING` or `UNAUTHORIZED` after a restart

1. Ask the user to quit and reopen OniScholar Desktop, wait a few seconds, run `oni status --json`.
2. If `ONI_URL`, `ONI_TOKEN` or `ONI_CONFIG` are set in your environment, they override `agent.json` and may be stale. Run without them.

### `Incompatible OniScholar API version`

The launcher belongs to a different Desktop version. Use the launcher inside the installed app, or ask the user to update Desktop.

### You run on a remote machine or in a container

The local service accepts loopback connections only. Work on the library files if they are mounted; run `oni` commands on the computer with Desktop ([setup.md](setup.md#remote-and-cloud-agents)).

## Finding and reading

### `search` returns nothing

Try synonyms, the other language (English or Chinese), an author surname, a year, and `oni papers list --query`. If the library truly lacks the work, discover and import it.

### A phrase from the paper's body is not found

`search` does not index PDF text. Read candidates with `oni papers text <id>` and look for the phrase there.

### `papers text` gives less than the whole PDF

Three cases, told apart by the response:

| Response | What it is | Next step |
| --- | --- | --- |
| `truncated: true` | A limit was reached. With `truncatedReason: "MAX_CHARS"` the last page in `extractedPages` may end mid-page. | Raise `--max-pages` or `--max-chars`, or state which pages were read and cite the last one only for text you saw. |
| `ok: true`, but pages hold only `--- Page N ---` markers or a few characters | The PDF has no text layer (usually a scan). | Label evidence abstract-only; the user can read it in Desktop's reader. |
| `PDF_EXTRACT_FAILED` with `message: "PDF extraction queue is full"` | Desktop is busy reading other PDFs. | Wait a few seconds and run the same command again. |
| `PDF_EXTRACT_FAILED` with any other message | The file could not be parsed (damaged or encrypted). | Label evidence abstract-only and tell the user which paper. |

## Importing

### Wrong or incomplete metadata after a PDF import

1. Look at the result: `oni papers get <id> --json`.
2. If you can find the paper's DOI, fix the paper's frontmatter directly (`doi`, `title`, `authors`, `year` ...), or `oni add <DOI>` to create a complete record and then `oni papers merge <new-id> <old-id>` to move the PDF, notes and highlights onto it.
3. For better automatic recognition, the user can sign in to an OniScholar account in Desktop ([account-and-limits.md](account-and-limits.md#what-the-account-adds)).

### An identifier in `add` fails

Check spelling. Strip `https://doi.org/` from DOIs; write arXiv ids as `1706.03762` or `arXiv:1706.03762`. For a free-text reference, search the web for its DOI first.

### `add` reports `skipped`, or `import` reports `duplicate: true`

The work is already in the library: `itemId` (or `item.id`) is the paper already saved, so use that id. With `pdfSkipped: true` the existing paper already had a PDF, so the new file was not attached.

### A new paper's title is its DOI

`add` saves a DOI at once, with the DOI as a placeholder title, and Desktop fills in the title, authors and journal in the background (usually within seconds). Before rendering a bibliography, run `oni papers get <id>` and wait until `csl.title` and `csl.author` are filled; a record that stays a placeholder has a DOI that public sources could not resolve.

## Citations

### Fewer entries than ids

Some ids are no longer in the library. Check each with `oni papers get`.

### "et al." on Chinese entries, or wrong punctuation for a Chinese style

Add `--lang zh-CN`.

### `papers journal` has `rankings: null` and `rankingsNeedSignIn: true`

Journal divisions and rankings come with the OniScholar account. Rankings Desktop fetched before are answered signed out; for a journal not looked up yet, the user signs in to Desktop and you run the command again. `impact` is answered either way.

### `CSL_RENDER_FAILED` for a style id

The id is misspelled, or a non-built-in style is used for the first time while offline. Use a built-in id ([citations.md](citations.md#1-choose-a-style-and-locale)) or retry online.

### Entries lack volume, issue or pages

The record lacks those fields. Add them to the paper's frontmatter, or tell the user which records are incomplete.

## Manuscripts

### `check` or `typeset` returns `NOT_FOUND` or `AMBIGUOUS`

Pass the manuscript id, or the `fileName` from `oni manuscripts list` (the path inside `Manuscripts/`, such as `Thesis/Ch1.md`). A file you just created gets its id on Desktop's next scan; run `oni manuscripts list` and try again. `AMBIGUOUS` lists the manuscripts sharing that name in `details.candidates`: ask the user which one and pass its id.

### A manuscript is listed with `id: null`

Its frontmatter does not parse, so Desktop cannot give it an id. Fix the YAML; the id is assigned on the next scan. `oversized: true` means the file is over 8 MB and is only listed.

### Literal `[@key]` in the PDF

The key is not mapped in `citekeys`. Fix it as `manuscripts check` reports, then typeset again.

## Skill installation

| Symptom | Fix |
| --- | --- |
| `/onischolar` missing in Claude Code | `oni setup claude --json`, then restart Claude Code. |
| `$onischolar` missing in Codex | `oni setup codex --json`, then restart Codex. |
| Another agent | `oni setup codex --target <that agent's Skill folder>/onischolar --json`, or follow https://onischolar.com/skills/onischolar/install.md. |
| The Skill seems outdated | Run `oni setup <claude|codex> --target <this Skill's folder> --json`; it rewrites the copy only when Desktop ships a newer one (`data.updated: true`). If it stays `false` and the problem remains, update Desktop. |
