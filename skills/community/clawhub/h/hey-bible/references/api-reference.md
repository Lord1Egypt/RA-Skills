# Hey Bible API reference

Base URL: `https://api.heybible.app` · Auth: header `X-Hey-Bible-Api-Key`
(the CLI handles auth from `HEY_BIBLE_API_KEY`). Every endpoint is `GET` except
`POST /images` (`generate-image`).

## Endpoints

### `search` — look up verses
CLI: `hey-bible search <book> <chapter> [--start-verse n] [--end-chapter n] [--end-verse n] [--bible-id id] --json`

| Param | Required | Notes |
|-------|----------|-------|
| `book` | yes | e.g. `John`, `Genesis`, `1 Corinthians` |
| `start_chapter` | yes | the CLI's `<chapter>` argument; where the passage starts |
| `end_chapter` | no | `--end-chapter`; defaults to `start_chapter`. At most five chapters in all |
| `start_verse` | no | defaults to 1 |
| `end_verse` | no | in `end_chapter`; defaults to that chapter's last verse |
| `bible_id` | no | defaults to CSB; see `bibles` |

Returns `{ verse: { book, startChapter, endChapter, startVerse, endVerse, bibleId, content, isFavorite, fumsToken, ... } }`.
Genesis 8:20-9:17 comes back as `startChapter: 8, startVerse: 20, endChapter: 9, endVerse: 17`.
`content` is HTML; in a passage that crosses chapters, the first verse of each
later chapter is numbered `chapter:verse` (`<sup>9:1</sup>`). **Side effect:**
saves the passage to the user's account.

### `verses` — passages the user has looked up
CLI options: `--id`, `--limit` (1–100, default 10), `--offset`.
Returns `{ verses: [...], count, offset, limit }`, most recently updated first.
With `--id`, `verses` holds that one verse with its `notes` and `images`.

### `bibles` — list translations
Returns `{ bibles: [{ id, name, abbreviation, description, source }] }`.
`source` is `private` or `api.bible`.

### `books` — list books
Returns `{ books: [{ name, code, chapters }] }`. `code` is the 3-letter book
code (e.g. `GEN`).

### `favorites` — user's favorited verses
CLI options: `--tag`, `--limit` (1–100, default 10), `--offset`.
Returns favorites with nested `notes`, `images`, `conversations`, and `tags`.

### `notes` — user's verse notes
CLI options: `--id`, `--limit`, `--offset`.

### `images` — AI-generated verse images
CLI options: `--id` (returns a 24h signed URL), `--limit`, `--offset`.

### `credits` — balance and image prices
Free. Returns `{ balance, imageModels: [{ id, name, costCredits }] }`, cheapest
model first. Pass a model's `id` to `generate-image --model`.

### `generate-image` — draw a verse picture (`POST /images`)
CLI: `hey-bible generate-image <book> <chapter> [--start-verse n] [--end-verse n] [--bible-id id] [--theme t] [--theme-content text] [--size s] [--model id] [--quote text] [--source text] [--copyright text] --json`

**Spends the account's credits** (the cost depends on the model; refunded if
drawing fails). Ask the user first, and check `credits` to see the balance and
each model's cost.

| Param | Required | Notes |
|-------|----------|-------|
| `book`, `chapter` | yes | the passage to draw |
| `start_verse` / `end_verse` | no | `end_verse` defaults to `start_verse` |
| `bible_id` | no | see `bibles` |
| `theme` | no | `hey_bible` (default), `animals`, `celestial`, `custom`, `fantasy`, `flowers`, `landscape`, `literal`, `medieval`, `minimalist`, `stained_glass`, `watercolor` |
| `theme_content` | with `custom` | what to draw |
| `size` | no | `portrait` (9:16), `square` (1:1, default), `landscape` (16:9) |
| `model` | no | image model ID; models cost different numbers of credits |
| `quote` | no | text on the picture; defaults to the verse text (≤40 words square, ≤70 otherwise) |
| `source` | no | citation under the quote; defaults to the reference |
| `copyright` | no | ignored when the translation has its own |

Returns `{ image: { id, verseId, signedUrl, signedUrlError, size, model, ... }, creditsCharged }`.
`signedUrl` works for 24 hours; if it is null, fetch the image later with
`images --id`. A `402` means the account is out of credits.

### `chats` — conversations with verse context
CLI options: `--id` (UUID; returns the full message list), `--limit`, `--offset`.

### `tags` — user-defined tags
Returns `{ tags: [{ id, name, color }] }`. Used to filter `favorites`.

## Pagination

List endpoints accept `limit` (1–100, default 10) and `offset` (default 0).

## Related tools

- **REST API** — <https://docs.heybible.app>
- **MCP server** — [`@hey-bible/mcp`](https://www.npmjs.com/package/@hey-bible/mcp) (same surface, for MCP-native clients)
- **TypeScript SDK** — [`@hey-bible/client`](https://www.npmjs.com/package/@hey-bible/client)
