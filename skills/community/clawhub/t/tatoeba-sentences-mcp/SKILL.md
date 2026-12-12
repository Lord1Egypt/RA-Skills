---
name: tatoeba-sentences-mcp
description: "MCP server for Tatoeba Sentences and Audio. Example sentences by language and keyword with translations, audio links, and license. Runs on Apify. Use when you want an AI agent to call the Tatoeba Sentences MCP server (search_tatoeba_sentences) with your own Apify token."
license: MIT
compatibility: Claude Code, Claude Desktop, Cursor, Codex CLI, OpenClaw, and other MCP clients that run stdio servers.
metadata:
  title: "Tatoeba Sentences MCP"
  source: "https://github.com/mambalabsdev/mcp-tatoeba-sentences"
  npm: "@mambalabsdev/mcp-tatoeba-sentences"
  requirements: "Needs an Apify token (usage billed to your Apify account); Node.js 18+."
---

# Tatoeba Sentences MCP

## What this does

Give sentence languages, keywords, and translation languages. The actor runs Tatoeba's official sentence search and returns one row per sentence: the text, its translations, native speaker audio links, transcriptions, and the license and author of each, ready for attribution. Each language and keyword pair is one search. Recordings with no license or a non-commercial license are left out unless you ask for them.

All of the work runs on Apify. This package is a thin client that starts the actor run, waits for it, and hands back the dataset rows.

## Requirements

| Requirement | Needed | Used for |
| --- | --- | --- |
| Apify account and API token (`APIFY_TOKEN`) | Required | The server runs the Mamba Labs actor on Apify, billed to your own account |
| Node.js 18 or newer | Required | Starts the MCP server with `npx` |

Missing a required item? Stop and tell the user what is missing. Keys come from the environment and are never written into a file, a prompt, or the output.

## Setup

Add the server to your MCP client config:

```json
{
  "mcpServers": {
    "mamba-tatoeba-sentences": {
      "command": "npx",
      "args": [
        "-y",
        "@mambalabsdev/mcp-tatoeba-sentences"
      ],
      "env": {
        "APIFY_TOKEN": "your-apify-token"
      }
    }
  }
}
```

Tool: `search_tatoeba_sentences`.

## Inputs

Every buyer facing input of the actor. Omitted inputs take the actor's own defaults.

| Input | Type | Required | Description |
|---|---|---|---|
| `languages` | array | no | ISO 639-3 codes of the languages to search, for example eng, spa, jpn, cmn, deu, fra. Each language is searched on its own. In Clay, put the column inside a one item list. |
| `keywords` | array | no | Words or phrases the sentence must contain, for example coffee or how are you. Each keyword is one search in each language. One keyword per line. Leave empty to list sentences on the filters alone. |
| `match` | string | no | exact (default) matches each word in the exact form you typed, so casa does not also match cas or casas. stemmed uses Tatoeba's own word stemming, which also finds plurals and other forms, and sometimes unrelated words. phrase matches the words together in that order. A keyword that already holds search operators (quotes, =, /, -) is sent as written. |
| `translation_languages` | array | no | Optional. ISO 639-3 codes, for example spa or jpn. Only sentences with a translation in one of these languages are returned, and those translations come in the row. Leave empty for sentences without translations. |
| `has_audio` | string | no | any (default) returns sentences with or without a recording. yes returns only sentences with at least one native speaker recording. no returns only sentences without one. |
| `sort` | string | no | relevance (default; exact matches first, then shorter sentences; with no keyword, newest first), words (shortest first), -words (longest first), created (newest first), -created (oldest first), modified, -modified, or random. |
| `min_words` | number | no | Only sentences with at least this many words. For languages written without spaces, such as Japanese or Chinese, Tatoeba counts characters. |
| `max_words` | number | no | Only sentences with at most this many words (characters for languages written without spaces). |
| `tags` | array | no | Optional. Only sentences with one of these Tatoeba tags, for example OK, idiom, or proverb. |
| `native_speakers_only` | boolean | no | no (default) returns every sentence. yes returns only sentences added by a self-identified native speaker. |
| `include_unapproved` | boolean | no | no (default) leaves out sentences Tatoeba marks as unapproved (likely wrong). yes keeps them. |
| `include_restricted_audio` | boolean | no | no (default) keeps only recordings with a stated license and no non-commercial (NC) condition. It leaves out NC recordings, which Tatoeba says must not be marketed, and recordings with no license, which Tatoeba says may be cleared for use on its own site only. yes keeps every recording with its license field; you then follow each license yourself. Sentence text is always returned. |
| `max_sentences_per_search` | number | no | Stop each language and keyword search after this many sentence rows. Default 100, at most 10,000. |
| `max_charge_usd` | string | no | Stop the run before its charges pass this amount in USD. Empty for no cap beyond the one set in Apify. |

## Example prompts

- "Find 50 English sentences with coffee that have Spanish translations."
- "List Japanese sentences with native audio and English translations about cats."
- "Get short German sentences of 3 to 6 words with audio for flashcards."

## Pricing

Pay per event on Apify, billed to your Apify account. Prices in USD.

| Event | Free plan | Bronze | Silver | Gold |
|---|---|---|---|---|
| `sentence-row`, one sentence | $0.014 | $0.0133 | $0.0126 | $0.0119 |
| `apify-actor-start`, per run start | $0.004 | $0.004 | $0.004 | $0.004 |

Searches with no match, repeats across searches, a refused search, API errors, and refused input are free. Mamba Labs pays the platform costs of the run, Apify proxy traffic included.

## Source

- Repository: https://github.com/mambalabsdev/mcp-tatoeba-sentences
- npm: https://www.npmjs.com/package/@mambalabsdev/mcp-tatoeba-sentences
- Publisher: Mamba Labs (mambalabsdev)
