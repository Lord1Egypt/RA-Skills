# Commentary Spec JSON Schema (`spec.json`)

This file defines the structure passed to `scripts/build_reader.py --spec spec.json`.

## Top-Level Fields

| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `page_title` | string | Yes | Browser `<title>` (e.g. `"书名·篇次｜《中文篇名》双语笺注精读本"`) |
| `seal_char` | string | No | Single character shown in top-left vermilion seal badge (e.g. `"焚"`, default `"笺"`) |
| `kicker` | string | No | Small uppercase header above title (e.g. `"Book Title · Section · Annotated Bilingual Edition"`) |
| `zh_title` | string | Yes | Target-language / Chinese title |
| `en_title` | string | Yes | Original-language title |
| `top_title` | string | No | Sticky topbar title |
| `top_sub` | string | No | Sticky topbar subtitle |
| `orig_lang` | string | No | HTML `lang` code for original column (default `"en"`; e.g. `"ja"`, `"fr"`, `"lzh"`) |
| `orig_label` | string | No | Term label inside note cards for original text (default `"EN"`) |
| `trans_label` | string | No | Term label inside note cards for translated text (default `"ZH"`) |
| `orig_btn_label` | string | No | Topbar single-language toggle label for original text (default `"仅原文"`) |
| `trans_btn_label` | string | No | Topbar single-language toggle label for translation (default `"仅中文"`) |
| `meta` | string[] | No | Metadata items shown under title (author, translator, year, paragraph & note counts) |
| `preface_title` | string | No | Summary line for collapsible preface |
| `preface_html` | string | No | HTML paragraphs for opening background/guide (`<p>...</p>`) |
| `preface_cards` | object[] | No | Array of `{ "title": "...", "body": "..." }` reference cards (e.g. character/subculture map) |
| `sections` | object | No | Map of 1-based paragraph number string (`"1"`, `"19"`) to `{ "num": "壹", "title": "...", "sub": "..." }` |
| `annotations` | object[] | Yes | Ordered array of annotation objects (see below) |
| `afterword_html` | string | No | HTML block (`<h2>...</h2><h3>...</h3><p>...</p><ul>...</ul>`) rendered below the text |
| `categories` | object | No | Optional custom category overrides `{ "key": { "label": "...", "color": "#..." } }` |

## Default Annotation Categories (5 Scholarly Lenses)

- `culture`: **科普·时代** (`#2B5B6C`) — Historical background, subcultures, institutions, geography, material culture
- `allusion`: **典故·神思** (`#7A3E48`) — Myth, scripture, literary archetypes, thematic motifs
- `translation`: **校勘·译笔** (`#8C5A1B`) — Idioms, omissions, mistranslations, wordplay, register shifts
- `critique`: **细读·文法** (`#3E5C46`) — Pacing, tone shifts, syntax, gothic/cinematic framing
- `original_note`: **原书译注** (`#6A5B4B`) — Preserved original translator footnotes plus modern expansion

## Annotation Object Fields

```json
{
  "id": "a01",
  "p": 1,
  "cat": "original_note",
  "orig_note": "原注(1)",
  "en_match": "exact substring in en[p-1]",
  "zh_match": "exact substring in zh[p-1]",
  "title": "Short scholarly title",
  "en_term": "Original phrase displayed in card",
  "zh_term": "Translated phrase displayed in card",
  "body": "<strong>【原书译注(1)】</strong>...<br><br><strong>【补释】</strong>..."
}
```

## Strict Validation Rules (Enforced by `build_reader.py`)

1. **`p` is 1-indexed** (`1..len(paragraphs)`).
2. **Never modify source text**: Never append synthetic text like `（原书译注 (1)）` to `zh.json` or `en.json` to attach a footnote. Instead, anchor `original_note` directly to the exact word/phrase in paragraph `p` where the footnote originally belonged, and optionally set `"orig_note": "原注(1)"`.
3. **Both `en_match` and `zh_match` are required** so clicking any highlighted phrase highlights the matching counterpart on the other side.
4. **Balanced inline HTML tags**: If a paragraph contains `<em>...</em>` or `<sup>...</sup>`, `en_match` / `zh_match` must either wrap the full `<em>...</em>` pair or stay strictly inside/outside it—never split an `<em>` tag in half.
5. **Non-overlapping spans**: Multiple annotations in the same paragraph `p` must have disjoint `en_match` spans and disjoint `zh_match` spans.
6. **Non-empty `en_term` and `zh_term`**: Always fill both display fields cleanly.
