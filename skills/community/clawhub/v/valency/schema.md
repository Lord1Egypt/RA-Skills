# Valency Research Paper Library Schema

This generated reference belongs to the adjacent `SKILL.md`. Use it for exact action names, action slugs, parameter summaries, sample parameters, and generated JSON parameter schemas.

Product slug: `valency`

x402 availability: not enabled for this product.

## `analyze_corpus_metrics`

Action slug: `analyze-corpus-metrics`

Price: `5` credits

Computes corpus-wide statistics Compute corpus-wide descriptive statistics for the Valency research paper collection. Returns total papers, temporal coverage, field completeness, and distribution summaries. Tips: • understanding data coverage: Check field_completeness before relying on optional fields like DOI or journal_ref. • need category-specific stats: Pass category parameter rather than filtering results post-hoc. • planning a search strategy: Use this first to understand corpus size and date range before searching.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `category` | `string` | no | Optional: compute metrics for specific research domain only |
| `include_versions` | `boolean` | no | If true, compute metrics over all versions of each paper (including revisions); date_range then spans the record datestamp of every version. Default false: metrics cover only unique papers (latest version of each), and date_range spans their first-available dates. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to include every enabled source for a complete picture. Specify sources for source-specific analysis (e.g., ['biorxiv'] for bioRxiv-only trends). An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |

Sample parameters:

```json
{
  "category": "example category",
  "include_versions": false,
  "sources": [
    "example source"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "category": {
    "description": "Optional: compute metrics for specific research domain only",
    "type": "string"
  },
  "include_versions": {
    "default": false,
    "description": "If true, compute metrics over all versions of each paper (including revisions); date_range then spans the record datestamp of every version. Default false: metrics cover only unique papers (latest version of each), and date_range spans their first-available dates.",
    "type": "boolean"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to include every enabled source for a complete picture. Specify sources for source-specific analysis (e.g., ['biorxiv'] for bioRxiv-only trends). An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  }
}
```

## `batch_author_categories`

Action slug: `batch-author-categories`

Price: `5` credits

Returns category distributions for multiple authors in one call Get the research category distributions for up to 50 authors in a single request. Lightweight alternative to compare_authors or multiple get_author_profile calls when only category breakdowns are needed (skips expensive coauthor-count computation). Useful for analyzing research diversity, computing interdisciplinarity metrics, or classifying researchers by primary domain. Name-keyed: counts cover the exact name string and may conflate researchers who share it; use get_author_profile for one person. Tips: • need category distributions for many authors: Use this instead of calling get_author_profile for each author. Skips coauthor counting and is much faster (~500ms vs ~22s for 25 authors). • after identify_prolific_authors: Pass the author names from identify_prolific_authors to analyze their category distributions and compute interdisciplinarity metrics.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `authors` | `array` | yes | List of author names (up to 50) |
| `max_categories` | `integer` | no | Maximum categories per author (default: 20, max: 100). Controls how many categories are returned for each author. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to include every enabled source for a complete picture. Specify sources for source-specific analysis (e.g., ['biorxiv'] for bioRxiv-only trends). An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |

Sample parameters:

```json
{
  "authors": [
    "example author"
  ],
  "max_categories": 20,
  "sources": [
    "example source"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "authors": {
    "description": "List of author names (up to 50)",
    "items": {
      "maxLength": 300,
      "type": "string"
    },
    "maxItems": 50,
    "minItems": 1,
    "type": "array"
  },
  "max_categories": {
    "default": 20,
    "description": "Maximum categories per author (default: 20, max: 100). Controls how many categories are returned for each author.",
    "type": "integer"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to include every enabled source for a complete picture. Specify sources for source-specific analysis (e.g., ['biorxiv'] for bioRxiv-only trends). An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  }
}
```

## `compare_authors`

Action slug: `compare-authors`

Price: `5` credits

Compares multiple researchers side by side (researcher-vs-researcher comparison) Compare several researchers side by side in a single call. Accepts 2-10 researchers -- each given as a name, or as an identifier for precision -- and returns their profiles side by side with the categories they all share. Replaces multiple get_author_profile calls with one request. Each researcher is resolved individually, so if one name is ambiguous the others are still answered and that one comes back with candidates to choose from; re-call with a chosen candidate's author_id in place of the name. Tips: • you want a side-by-side comparison of two or more researchers / authors (compare, contrast, versus): Pass 2-10 researchers as names, or as identifiers when you have them; returns their profiles side by side with the categories they all share. Use this instead of calling get_author_profile per researcher. • comparing researchers: Use this instead of calling get_author_profile multiple times. Reduces 10+ calls to 1 for advisor scouting or collaboration analysis.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `authors` | `array` | yes | 2-10 researchers to compare. Each entry is either a name, or an object identifying one researcher precisely. Mixing the two is fine. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to search every source enabled in the user's account. Specify sources only when the user requests particular databases or the task requires source-specific results. Do not infer a source restriction from the research topic. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |

Sample parameters:

```json
{
  "authors": [
    "example author"
  ],
  "sources": [
    "example source"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "authors": {
    "description": "2-10 researchers to compare. Each entry is either a name, or an object identifying one researcher precisely. Mixing the two is fine.",
    "items": {
      "anyOf": [
        {
          "description": "Author name, given name first or surname first. Resolved to ONE researcher; a name shared by several people is declined with candidates[] to choose from rather than answered for all of them. Give the full given name when you know it: an initial alone ('J. Smith') almost always comes back as candidates, because nothing can confirm a person from an initial.",
          "maxLength": 300,
          "type": "string"
        },
        {
          "description": "One researcher, identified precisely. Use this form when a name was ambiguous and the response offered candidates: put the chosen candidate's author_id here in place of the name and re-call. The five selectors, and the order they win in, are the ones every other author tool takes -- this entry is one such call, nested.",
          "minProperties": 1,
          "properties": {
            "author": {
              "description": "Author name, given name first or surname first. Resolved to ONE researcher; a name shared by several people is declined with candidates[] to choose from rather than answered for all of them. Give the full given name when you know it: an initial alone ('J. Smith') almost always comes back as candidates, because nothing can confirm a person from an initial.",
              "maxLength": 300,
              "type": "string"
            },
            "author_id": {
              "description": "Opaque researcher identifier, as returned in candidates[] or person by an earlier call. The preferred form once a candidate has been chosen; nothing in the contract promises what issued it.",
              "type": "string"
            },
            "doi": {
              "description": "DOI of a paper the researcher authored, bare ('10.1234/abc') or URL form. Resolves through that paper's byline. A DOI names a paper rather than a person, so a multi-author byline comes back as candidates[] unless an author name narrows it.",
              "type": "string"
            },
            "orcid": {
              "description": "ORCID of the researcher (e.g. '0000-0003-2233-4450'). The most precise selector.",
              "type": "string"
            },
            "paper_id": {
              "description": "Corpus paper id of a paper the researcher authored. Alone it resolves through that paper's byline exactly as doi does: one author resolves, a multi-author byline returns candidates[] unless author narrows it. Alongside author it is a disambiguation hint: author narrows the paper's byline to one person, and when the paper carries no byline records here the name is resolved on its own with the paper as a topical hint, which a warning says. A resolved answer's byline_confirmed reports whether the researcher was confirmed against that paper (true) or resolved on their own (false). source narrows the lookup when supplied, and is inferred from the id's own format when that format belongs to a single source.",
              "type": "string"
            }
          },
          "type": "object"
        }
      ]
    },
    "maxItems": 10,
    "minItems": 2,
    "type": "array"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to search every source enabled in the user's account. Specify sources only when the user requests particular databases or the task requires source-specific results. Do not infer a source restriction from the research topic. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  }
}
```

## `count_papers`

Action slug: `count-papers`

Price: `5` credits

Counts papers matching filters without returning paper records Count how many papers match the given filters. Returns a structured result with total, count, and the applied filter values, but no paper titles, abstracts, or other paper data. Use this for 'how many?' questions. All filters are optional and can be combined. With no filters, returns total corpus size. start_date/end_date count papers whose entire known first_available interval fits the window (unknown dates are excluded); with include_versions=true they instead window each version row's own record datestamp. With include_versions=false (the default), when start_date is after a source's latest first-available date, warnings carries '<source> data available through <date>'. Use filter_by_date_range or search tools when the user wants to SEE the actual papers. Tips: • user asks 'how many' papers: Use this tool for counting questions. Its structured result returns the count and applied filters without full paper data, saving tokens compared to search tools. • user wants to see actual papers: Use filter_by_date_range, search_by_title, or other search tools instead — this tool returns count metadata, not paper records. • no filters needed: Call with no arguments to get the total corpus size (instant, uses cached stats).

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `author` | `string` | no | Optional: Author name to filter by (prefix match by default; see strict_mode) |
| `category` | `string` | no | Optional: Category code (e.g., cs.AI, math.GT) |
| `end_date` | `string` | no | Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31). |
| `include_versions` | `boolean` | no | If true, count all versions of each paper (including revisions). Default false: counts only unique papers (latest version). Note: combining include_versions=true with both author AND a version filter is rejected with a validation error — paper_authors is indexed for latest versions only, so non-latest rows would be silently dropped. Omit one of (author, include_versions, version*) to use this combination. |
| `license` | `string` | no | Optional. License identifier. Punctuation and case are ignored, so 'CC-BY-4.0', 'cc-by', 'cc_by', 'CC BY' and 'by/4.0' all mean the same license. Matching is exact per license: asking for CC-BY does NOT return CC-BY-NC, CC-BY-ND or CC-BY-NC-ND papers. Recognized: 'CC-BY-4.0', 'CC-BY-3.0', 'CC-BY-SA-4.0', 'CC-BY-ND-4.0', 'CC-BY-NC-4.0', 'CC-BY-NC-SA-4.0', 'CC-BY-NC-SA-3.0', 'CC-BY-NC-ND-4.0', 'CC0-1.0', 'CC-PDDC', 'LGPL-2.1-only', 'AFL-3.0', 'Apache-2.0', 'LicenseRef-arXiv-nonexclusive-distrib-1.0' (also accepts 'nonexclusive' / 'arxiv default'), 'NONE' (all rights reserved) and 'NOASSERTION' (source asserts no CC license). A version-less family name resolves to the version that dominates the corpus (4.0 for the CC families, 1.0 for CC0); where the corpus also holds an older version of that family, a LICENSE_VERSION_DEFAULTED warning names what was left out. Anything unrecognized falls back to a substring match and returns an UNKNOWN_LICENSE warning. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to include every enabled source for a complete picture. Specify sources for source-specific analysis (e.g., ['biorxiv'] for bioRxiv-only trends). An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |
| `start_date` | `string` | no | Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01). |
| `strict_mode` | `string` | no | Match mode: 'prefix' (default, fast literal prefix match — unlike the search tools, counts do NOT extend a single-word input to trailing surnames, nor a full name to 'Last, First' and added middle names, so those counts can undercount; use 'fuzzy' for them), 'fuzzy' (intelligent name variant matching: initials, abbreviations, and name order variations; more accurate but slower), or 'exact' (fast, exact string match). Use 'fuzzy' for user-typed or natural-language names. |
| `title_query` | `string` | no | Optional: Title keywords (full-text search), at most 500 characters |
| `version` | `integer` | no | Optional: exact paper-version filter. With include_versions=false (default), matches papers whose latest version equals this value (so version=1 counts papers that have never been revised). With include_versions=true, matches every version row whose own version number equals this value. Mutually exclusive with version_min / version_max. Note: PubMed records don't carry preprint-style version numbers (every row is stored as version=1), so version filters are not meaningful for pubmed. |
| `version_max` | `integer` | no | Optional: inclusive upper bound on paper version. With include_versions=false (default), filters on each paper's latest version — so version_min=2, version_max=3 counts papers whose latest version is 2 or 3. With include_versions=true, filters on each version row's own version number — the same range counts all v2 and v3 rows across the corpus. |
| `version_min` | `integer` | no | Optional: inclusive lower bound on paper version. With include_versions=false (default), filters on each paper's latest version — version_min=2 counts papers that have been revised at least once. With include_versions=true, filters on each version row's own version number — version_min=2 counts all v2-and-higher rows across the corpus. Combine with version_max for a closed range. |

Sample parameters:

```json
{
  "author": "example author",
  "category": "example category",
  "end_date": "example end date",
  "include_versions": false,
  "license": "example license",
  "sources": [
    "example source"
  ],
  "start_date": "example start date",
  "strict_mode": "prefix"
}
```

Generated JSON parameter schema:

```json
{
  "author": {
    "description": "Optional: Author name to filter by (prefix match by default; see strict_mode)",
    "maxLength": 300,
    "type": "string"
  },
  "category": {
    "description": "Optional: Category code (e.g., cs.AI, math.GT)",
    "type": "string"
  },
  "end_date": {
    "description": "Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31).",
    "type": "string"
  },
  "include_versions": {
    "default": false,
    "description": "If true, count all versions of each paper (including revisions). Default false: counts only unique papers (latest version). Note: combining include_versions=true with both author AND a version filter is rejected with a validation error — paper_authors is indexed for latest versions only, so non-latest rows would be silently dropped. Omit one of (author, include_versions, version*) to use this combination.",
    "type": "boolean"
  },
  "license": {
    "description": "Optional. License identifier. Punctuation and case are ignored, so 'CC-BY-4.0', 'cc-by', 'cc_by', 'CC BY' and 'by/4.0' all mean the same license. Matching is exact per license: asking for CC-BY does NOT return CC-BY-NC, CC-BY-ND or CC-BY-NC-ND papers. Recognized: 'CC-BY-4.0', 'CC-BY-3.0', 'CC-BY-SA-4.0', 'CC-BY-ND-4.0', 'CC-BY-NC-4.0', 'CC-BY-NC-SA-4.0', 'CC-BY-NC-SA-3.0', 'CC-BY-NC-ND-4.0', 'CC0-1.0', 'CC-PDDC', 'LGPL-2.1-only', 'AFL-3.0', 'Apache-2.0', 'LicenseRef-arXiv-nonexclusive-distrib-1.0' (also accepts 'nonexclusive' / 'arxiv default'), 'NONE' (all rights reserved) and 'NOASSERTION' (source asserts no CC license). A version-less family name resolves to the version that dominates the corpus (4.0 for the CC families, 1.0 for CC0); where the corpus also holds an older version of that family, a LICENSE_VERSION_DEFAULTED warning names what was left out. Anything unrecognized falls back to a substring match and returns an UNKNOWN_LICENSE warning.",
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to include every enabled source for a complete picture. Specify sources for source-specific analysis (e.g., ['biorxiv'] for bioRxiv-only trends). An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  },
  "start_date": {
    "description": "Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01).",
    "type": "string"
  },
  "strict_mode": {
    "default": "prefix",
    "description": "Match mode: 'prefix' (default, fast literal prefix match — unlike the search tools, counts do NOT extend a single-word input to trailing surnames, nor a full name to 'Last, First' and added middle names, so those counts can undercount; use 'fuzzy' for them), 'fuzzy' (intelligent name variant matching: initials, abbreviations, and name order variations; more accurate but slower), or 'exact' (fast, exact string match). Use 'fuzzy' for user-typed or natural-language names.",
    "enum": [
      "fuzzy",
      "exact",
      "prefix"
    ],
    "type": "string"
  },
  "title_query": {
    "description": "Optional: Title keywords (full-text search), at most 500 characters",
    "maxLength": 500,
    "type": "string"
  },
  "version": {
    "description": "Optional: exact paper-version filter. With include_versions=false (default), matches papers whose latest version equals this value (so version=1 counts papers that have never been revised). With include_versions=true, matches every version row whose own version number equals this value. Mutually exclusive with version_min / version_max. Note: PubMed records don't carry preprint-style version numbers (every row is stored as version=1), so version filters are not meaningful for pubmed.",
    "minimum": 1,
    "type": "integer"
  },
  "version_max": {
    "description": "Optional: inclusive upper bound on paper version. With include_versions=false (default), filters on each paper's latest version — so version_min=2, version_max=3 counts papers whose latest version is 2 or 3. With include_versions=true, filters on each version row's own version number — the same range counts all v2 and v3 rows across the corpus.",
    "minimum": 1,
    "type": "integer"
  },
  "version_min": {
    "description": "Optional: inclusive lower bound on paper version. With include_versions=false (default), filters on each paper's latest version — version_min=2 counts papers that have been revised at least once. With include_versions=true, filters on each version row's own version number — version_min=2 counts all v2-and-higher rows across the corpus. Combine with version_max for a closed range.",
    "minimum": 1,
    "type": "integer"
  }
}
```

## `export_from_filter`

Action slug: `export-from-filter`

Price: `5` credits

Exports papers matching a filter as in-memory content Combine a filter/search operation with export in a single call. Instead of: (1) filter papers → (2) extract IDs → (3) export IDs, this tool does it all in one step. Returns content in-memory (no disk writes). Supports license, category, and date filters. Tips: • exporting filtered papers: Use this instead of filter → extract IDs → export. Saves a round-trip and avoids ID extraction errors.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `category` | `string` | no | Optional: Category filter (e.g., 'astro-ph.GA') |
| `end_date` | `string` | no | Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31). |
| `fields` | `array` | no | Optional: specific fields to include in CSV export |
| `format` | `string` | no | Export format (default: 'csv') |
| `license` | `string` | no | Optional. License identifier. Punctuation and case are ignored, so 'CC-BY-4.0', 'cc-by', 'cc_by', 'CC BY' and 'by/4.0' all mean the same license. Matching is exact per license: asking for CC-BY does NOT return CC-BY-NC, CC-BY-ND or CC-BY-NC-ND papers. Recognized: 'CC-BY-4.0', 'CC-BY-3.0', 'CC-BY-SA-4.0', 'CC-BY-ND-4.0', 'CC-BY-NC-4.0', 'CC-BY-NC-SA-4.0', 'CC-BY-NC-SA-3.0', 'CC-BY-NC-ND-4.0', 'CC0-1.0', 'CC-PDDC', 'LGPL-2.1-only', 'AFL-3.0', 'Apache-2.0', 'LicenseRef-arXiv-nonexclusive-distrib-1.0' (also accepts 'nonexclusive' / 'arxiv default'), 'NONE' (all rights reserved) and 'NOASSERTION' (source asserts no CC license). A version-less family name resolves to the version that dominates the corpus (4.0 for the CC families, 1.0 for CC0); where the corpus also holds an older version of that family, a LICENSE_VERSION_DEFAULTED warning names what was left out. Anything unrecognized falls back to a substring match and returns an UNKNOWN_LICENSE warning. |
| `limit` | `integer` | no | Maximum papers to export (default: 200, max: 1000) |
| `partial_date_policy` | `string` | no | Optional: how papers whose first-available date is only known to partial precision (a year- or month-wide interval) match the date window. 'contained' (default): a paper matches only when its entire known interval fits inside the window — use when results will be presented as being in the window. 'overlap': a paper matches when its known interval intersects the window — use when missing a possibly-matching paper costs more than admitting an uncertain one. Papers with unknown dates are excluded under both policies. Under 'contained', when start_date is after a source's latest first-available date, warnings carries '<source> data available through <date>' for that source; results are unchanged. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Naming sources speeds up the query via partition pruning. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |
| `start_date` | `string` | no | Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01). |

Sample parameters:

```json
{
  "category": "example category",
  "end_date": "example end date",
  "fields": [
    "example field"
  ],
  "format": "csv",
  "license": "example license",
  "limit": 200,
  "partial_date_policy": "contained",
  "sources": [
    "example source"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "category": {
    "description": "Optional: Category filter (e.g., 'astro-ph.GA')",
    "type": "string"
  },
  "end_date": {
    "description": "Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31).",
    "type": "string"
  },
  "fields": {
    "description": "Optional: specific fields to include in CSV export",
    "items": {
      "type": "string"
    },
    "type": "array"
  },
  "format": {
    "default": "csv",
    "description": "Export format (default: 'csv')",
    "enum": [
      "json",
      "csv"
    ],
    "type": "string"
  },
  "license": {
    "description": "Optional. License identifier. Punctuation and case are ignored, so 'CC-BY-4.0', 'cc-by', 'cc_by', 'CC BY' and 'by/4.0' all mean the same license. Matching is exact per license: asking for CC-BY does NOT return CC-BY-NC, CC-BY-ND or CC-BY-NC-ND papers. Recognized: 'CC-BY-4.0', 'CC-BY-3.0', 'CC-BY-SA-4.0', 'CC-BY-ND-4.0', 'CC-BY-NC-4.0', 'CC-BY-NC-SA-4.0', 'CC-BY-NC-SA-3.0', 'CC-BY-NC-ND-4.0', 'CC0-1.0', 'CC-PDDC', 'LGPL-2.1-only', 'AFL-3.0', 'Apache-2.0', 'LicenseRef-arXiv-nonexclusive-distrib-1.0' (also accepts 'nonexclusive' / 'arxiv default'), 'NONE' (all rights reserved) and 'NOASSERTION' (source asserts no CC license). A version-less family name resolves to the version that dominates the corpus (4.0 for the CC families, 1.0 for CC0); where the corpus also holds an older version of that family, a LICENSE_VERSION_DEFAULTED warning names what was left out. Anything unrecognized falls back to a substring match and returns an UNKNOWN_LICENSE warning.",
    "type": "string"
  },
  "limit": {
    "default": 200,
    "description": "Maximum papers to export (default: 200, max: 1000)",
    "type": "integer"
  },
  "partial_date_policy": {
    "default": "contained",
    "description": "Optional: how papers whose first-available date is only known to partial precision (a year- or month-wide interval) match the date window. 'contained' (default): a paper matches only when its entire known interval fits inside the window — use when results will be presented as being in the window. 'overlap': a paper matches when its known interval intersects the window — use when missing a possibly-matching paper costs more than admitting an uncertain one. Papers with unknown dates are excluded under both policies. Under 'contained', when start_date is after a source's latest first-available date, warnings carries '<source> data available through <date>' for that source; results are unchanged.",
    "enum": [
      "contained",
      "overlap"
    ],
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Naming sources speeds up the query via partition pruning. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  },
  "start_date": {
    "description": "Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01).",
    "type": "string"
  }
}
```

## `export_papers_bibtex`

Action slug: `export-papers-bibtex`

Price: `5` credits

Exports papers as BibTeX references Export a collection of papers from the Valency corpus as BibTeX references. Returns individual BibTeX entries plus a concatenated string ready for use in LaTeX/citation managers. BibTeX is resolved lazily: cached entries are returned instantly; uncached entries are fetched from CrossRef (for DOI papers) or the arXiv BibTeX endpoint, or generated from metadata as a fallback. Results are cached in the database for future requests. Tips: • user needs citations or references: Collect paper IDs from search results, then export BibTeX in a single batch. The returned 'bibtex' field is a ready-to-use .bib file content string. • requesting BibTeX for the same papers again: BibTeX entries are cached in the database — repeat requests are fast. • external services are slow: If CrossRef or arXiv is unavailable, BibTeX is generated from paper metadata. The 'source' field in each entry indicates provenance.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `paper_ids` | `array` | yes | List of paper IDs or DOIs to export as BibTeX |

Sample parameters:

```json
{
  "paper_ids": [
    "example paper id"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "paper_ids": {
    "description": "List of paper IDs or DOIs to export as BibTeX",
    "items": {
      "type": "string"
    },
    "type": "array"
  }
}
```

## `export_papers_csv`

Action slug: `export-papers-csv`

Price: `5` credits

Exports papers to CSV format Export a collection of papers from the Valency corpus to CSV format. Returns the CSV content inline in the response (no disk writes). Tips: • exporting for spreadsheet analysis: Use fields parameter to select only needed columns, reducing output size. • need specific fields: Specify fields=['id', 'title', 'authors', 'datestamp'] for a compact export. • exporting many papers: Limit to 1000 paper_ids per call; batch larger exports.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `fields` | `array` | no | Optional: specific fields to include |
| `paper_ids` | `array` | yes | List of paper IDs or DOIs to export |

Sample parameters:

```json
{
  "fields": [
    "example field"
  ],
  "paper_ids": [
    "example paper id"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "fields": {
    "description": "Optional: specific fields to include",
    "items": {
      "type": "string"
    },
    "type": "array"
  },
  "paper_ids": {
    "description": "List of paper IDs or DOIs to export",
    "items": {
      "type": "string"
    },
    "type": "array"
  }
}
```

## `export_papers_json`

Action slug: `export-papers-json`

Price: `5` credits

Exports papers to JSON format Export a collection of papers from the Valency corpus to JSON format. Returns the JSON content inline in the response (no disk writes). Tips: • exporting search results: Collect paper IDs from search results, then export in a single batch. • exporting many papers: Limit to 1000 paper_ids per call to avoid timeouts; batch larger exports.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `paper_ids` | `array` | yes | List of paper IDs or DOIs to export |

Sample parameters:

```json
{
  "paper_ids": [
    "example paper id"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "paper_ids": {
    "description": "List of paper IDs or DOIs to export",
    "items": {
      "type": "string"
    },
    "type": "array"
  }
}
```

## `filter_by_categories`

Action slug: `filter-by-categories`

Price: `5` credits

Filters papers across multiple domains (recency-ordered) Filter the Valency corpus across multiple research domains. Returns papers matching any of the specified categories. NOTE: Recency uses first available date (newest first, unknowns last); the default sort_by='relevance' means this recency order. Recency is not relevance or impact; sort_by='citations' instead orders them by citation count. Tips: • exploring interdisciplinary research: Combine related categories (e.g., cs.AI + cs.CL for AI and NLP overlap). • need comprehensive coverage: Use identify_research_domains first to discover all relevant category codes.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `categories` | `array` | yes | List of categories (e.g., ['cs.AI', 'cs.LG', 'stat.ML']) |
| `enrich_citations` | `boolean` | no | Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag. |
| `include_abstract` | `boolean` | no | Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed. |
| `limit` | `integer` | no | Maximum number of results to return (default: 50, max: 500) |
| `max_authors` | `integer` | no | Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors. |
| `sort_by` | `string` | no | Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Naming sources speeds up the query via partition pruning. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |

Sample parameters:

```json
{
  "categories": [
    "example categorie"
  ],
  "enrich_citations": true,
  "include_abstract": true,
  "limit": 50,
  "max_authors": 20,
  "sort_by": "relevance",
  "sources": [
    "example source"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "categories": {
    "description": "List of categories (e.g., ['cs.AI', 'cs.LG', 'stat.ML'])",
    "items": {
      "type": "string"
    },
    "maxItems": 20,
    "minItems": 1,
    "type": "array"
  },
  "enrich_citations": {
    "default": true,
    "description": "Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag.",
    "type": "boolean"
  },
  "include_abstract": {
    "default": true,
    "description": "Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed.",
    "type": "boolean"
  },
  "limit": {
    "default": 50,
    "description": "Maximum number of results to return (default: 50, max: 500)",
    "type": "integer"
  },
  "max_authors": {
    "default": 20,
    "description": "Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors.",
    "type": "integer"
  },
  "sort_by": {
    "default": "relevance",
    "description": "Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations.",
    "enum": [
      "relevance",
      "citations"
    ],
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Naming sources speeds up the query via partition pruning. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  }
}
```

## `filter_by_date_range`

Action slug: `filter-by-date-range`

Price: `5` credits

Filters papers by scholarly availability date (recency-ordered by default) Filter the Valency corpus by temporal range. The window filters first_available — when the work first became publicly available — under partial_date_policy: 'contained' (default) admits only papers whose entire known date interval fits the window; 'overlap' admits any paper whose interval intersects it (better recall for coarse-precision dates). Papers with unknown first_available are excluded either way. Under 'contained', a window that starts after a source's latest first_available date returns no papers from it, and warnings carries '<source> data available through <date>' for that source; list_sources latest_date gives each source's latest date. NOTE: Recency uses first available date (newest first); the default sort_by='relevance' means this recency order. Recency is not relevance or impact; sort_by='citations' instead orders them by citation count. Tips: • looking for recent work: Combine with category filter to get recent papers in a specific field. • date range is very large: Narrow the date range or add a category filter to avoid hitting the limit. • looking for foundational or highly-cited papers: Use sort_by='citations' to rank results by citation count instead of recency.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `category` | `string` | no | Optional: filter by category as well |
| `end_date` | `string` | yes | End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31). |
| `enrich_citations` | `boolean` | no | Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag. |
| `include_abstract` | `boolean` | no | Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed. |
| `limit` | `integer` | no | Maximum number of results to return (default: 50, max: 500) |
| `max_authors` | `integer` | no | Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors. |
| `partial_date_policy` | `string` | no | Optional: how papers whose first-available date is only known to partial precision (a year- or month-wide interval) match the date window. 'contained' (default): a paper matches only when its entire known interval fits inside the window — use when results will be presented as being in the window. 'overlap': a paper matches when its known interval intersects the window — use when missing a possibly-matching paper costs more than admitting an uncertain one. Papers with unknown dates are excluded under both policies. Under 'contained', when start_date is after a source's latest first-available date, warnings carries '<source> data available through <date>' for that source; results are unchanged. |
| `sort_by` | `string` | no | Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Naming sources speeds up the query via partition pruning. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |
| `start_date` | `string` | yes | Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01). |

Sample parameters:

```json
{
  "category": "example category",
  "end_date": "example end date",
  "enrich_citations": true,
  "include_abstract": true,
  "limit": 50,
  "max_authors": 20,
  "partial_date_policy": "contained",
  "sort_by": "relevance"
}
```

Generated JSON parameter schema:

```json
{
  "category": {
    "description": "Optional: filter by category as well",
    "type": "string"
  },
  "end_date": {
    "description": "End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31).",
    "type": "string"
  },
  "enrich_citations": {
    "default": true,
    "description": "Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag.",
    "type": "boolean"
  },
  "include_abstract": {
    "default": true,
    "description": "Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed.",
    "type": "boolean"
  },
  "limit": {
    "default": 50,
    "description": "Maximum number of results to return (default: 50, max: 500)",
    "type": "integer"
  },
  "max_authors": {
    "default": 20,
    "description": "Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors.",
    "type": "integer"
  },
  "partial_date_policy": {
    "default": "contained",
    "description": "Optional: how papers whose first-available date is only known to partial precision (a year- or month-wide interval) match the date window. 'contained' (default): a paper matches only when its entire known interval fits inside the window — use when results will be presented as being in the window. 'overlap': a paper matches when its known interval intersects the window — use when missing a possibly-matching paper costs more than admitting an uncertain one. Papers with unknown dates are excluded under both policies. Under 'contained', when start_date is after a source's latest first-available date, warnings carries '<source> data available through <date>' for that source; results are unchanged.",
    "enum": [
      "contained",
      "overlap"
    ],
    "type": "string"
  },
  "sort_by": {
    "default": "relevance",
    "description": "Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations.",
    "enum": [
      "relevance",
      "citations"
    ],
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Naming sources speeds up the query via partition pruning. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  },
  "start_date": {
    "description": "Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01).",
    "type": "string"
  }
}
```

## `filter_by_license`

Action slug: `filter-by-license`

Price: `5` credits

Filters papers by license type (CC-BY, CC0, arxiv default, etc.) Filter papers by license. Every source spells the same license differently — arxiv stores license URLs, biorxiv/medrxiv store tokens like 'cc_by', and psyarxiv/socarxiv/eartharxiv store prose like 'CC-By Attribution 4.0 International', and chemrxiv stores the SPDX identifier itself ('CC-BY-4.0') — so this tool resolves a request to every stored spelling and matches them exactly. Asking for CC-BY therefore returns CC-BY papers from all seven of those sources and no NonCommercial or NoDerivatives ones. pubmed records no license at all (NULL on all 40M+ rows), so a license filter never returns pubmed papers, and ~334K preprints (mostly arxiv) store an empty license that matches no identifier. Latest-version paper counts by license: arxiv nonexclusive-distrib 1.0 (~1.87M), CC-BY-4.0 (~713K), CC-BY-NC-ND-4.0 (~264K), NONE / all rights reserved (~131K), CC-BY-NC-SA-4.0 (~65K), CC-BY-NC-4.0 (~40K), CC0-1.0 (~33K), CC-BY-SA-4.0 (~30K), CC-BY-ND-4.0 (~26K), CC-BY-3.0 (~8K), CC-BY-NC-SA-3.0 (~6K), CC-PDDC (~2K), plus small LGPL-2.1-only / AFL-3.0 / Apache-2.0 / NOASSERTION tails. Useful for researchers building datasets or training models who need specific licensing. Tips: • looking for open-access papers: Use SPDX identifiers: 'CC-BY-4.0' for CC-BY, 'CC0-1.0' for CC0, 'LicenseRef-arXiv-nonexclusive-distrib-1.0' (or 'nonexclusive') for the arxiv default license. • assembling a commercially reusable or redistributable dataset: Ask for 'CC-BY-4.0' or 'CC0-1.0' specifically. The NonCommercial and NoDerivatives variants are separate identifiers and are never folded into a CC-BY request, so a CC-BY result set carries neither restriction. • building a dataset: Combine with a category filter to get licensed papers in a specific domain.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `category` | `string` | no | Optional: category filter to narrow results |
| `enrich_citations` | `boolean` | no | Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag. |
| `include_abstract` | `boolean` | no | Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed. |
| `license` | `string` | yes | License identifier. Punctuation and case are ignored, so 'CC-BY-4.0', 'cc-by', 'cc_by', 'CC BY' and 'by/4.0' all mean the same license. Matching is exact per license: asking for CC-BY does NOT return CC-BY-NC, CC-BY-ND or CC-BY-NC-ND papers. Recognized: 'CC-BY-4.0', 'CC-BY-3.0', 'CC-BY-SA-4.0', 'CC-BY-ND-4.0', 'CC-BY-NC-4.0', 'CC-BY-NC-SA-4.0', 'CC-BY-NC-SA-3.0', 'CC-BY-NC-ND-4.0', 'CC0-1.0', 'CC-PDDC', 'LGPL-2.1-only', 'AFL-3.0', 'Apache-2.0', 'LicenseRef-arXiv-nonexclusive-distrib-1.0' (also accepts 'nonexclusive' / 'arxiv default'), 'NONE' (all rights reserved) and 'NOASSERTION' (source asserts no CC license). A version-less family name resolves to the version that dominates the corpus (4.0 for the CC families, 1.0 for CC0); where the corpus also holds an older version of that family, a LICENSE_VERSION_DEFAULTED warning names what was left out. Anything unrecognized falls back to a substring match and returns an UNKNOWN_LICENSE warning. |
| `limit` | `integer` | no | Maximum number of results to return (default: 50, max: 200) |
| `max_authors` | `integer` | no | Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors. |
| `sort_by` | `string` | no | Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Naming sources speeds up the query via partition pruning. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |

Sample parameters:

```json
{
  "category": "example category",
  "enrich_citations": true,
  "include_abstract": true,
  "license": "example license",
  "limit": 50,
  "max_authors": 20,
  "sort_by": "relevance",
  "sources": [
    "example source"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "category": {
    "description": "Optional: category filter to narrow results",
    "type": "string"
  },
  "enrich_citations": {
    "default": true,
    "description": "Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag.",
    "type": "boolean"
  },
  "include_abstract": {
    "default": true,
    "description": "Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed.",
    "type": "boolean"
  },
  "license": {
    "description": "License identifier. Punctuation and case are ignored, so 'CC-BY-4.0', 'cc-by', 'cc_by', 'CC BY' and 'by/4.0' all mean the same license. Matching is exact per license: asking for CC-BY does NOT return CC-BY-NC, CC-BY-ND or CC-BY-NC-ND papers. Recognized: 'CC-BY-4.0', 'CC-BY-3.0', 'CC-BY-SA-4.0', 'CC-BY-ND-4.0', 'CC-BY-NC-4.0', 'CC-BY-NC-SA-4.0', 'CC-BY-NC-SA-3.0', 'CC-BY-NC-ND-4.0', 'CC0-1.0', 'CC-PDDC', 'LGPL-2.1-only', 'AFL-3.0', 'Apache-2.0', 'LicenseRef-arXiv-nonexclusive-distrib-1.0' (also accepts 'nonexclusive' / 'arxiv default'), 'NONE' (all rights reserved) and 'NOASSERTION' (source asserts no CC license). A version-less family name resolves to the version that dominates the corpus (4.0 for the CC families, 1.0 for CC0); where the corpus also holds an older version of that family, a LICENSE_VERSION_DEFAULTED warning names what was left out. Anything unrecognized falls back to a substring match and returns an UNKNOWN_LICENSE warning.",
    "minLength": 1,
    "pattern": "\\S",
    "type": "string"
  },
  "limit": {
    "default": 50,
    "description": "Maximum number of results to return (default: 50, max: 200)",
    "type": "integer"
  },
  "max_authors": {
    "default": 20,
    "description": "Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors.",
    "type": "integer"
  },
  "sort_by": {
    "default": "relevance",
    "description": "Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations.",
    "enum": [
      "relevance",
      "citations"
    ],
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Naming sources speeds up the query via partition pruning. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  }
}
```

## `filter_papers_with_doi`

Action slug: `filter-papers-with-doi`

Price: `5` credits

Finds papers with DOI identifiers Retrieve papers from the Valency corpus with DOI metadata. Returns only papers with valid DOI identifiers. Tips: • need citable references: Use this filter when building bibliographies or citation lists. • found papers with DOI: DOIs can be used to look up full-text or citation counts via external services.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `category` | `string` | no | Optional: filter by category as well |
| `enrich_citations` | `boolean` | no | Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag. |
| `include_abstract` | `boolean` | no | Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed. |
| `limit` | `integer` | no | Maximum number of results to return (default: 50, max: 500) |
| `max_authors` | `integer` | no | Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors. |
| `sort_by` | `string` | no | Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Naming sources speeds up the query via partition pruning. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |

Sample parameters:

```json
{
  "category": "example category",
  "enrich_citations": true,
  "include_abstract": true,
  "limit": 50,
  "max_authors": 20,
  "sort_by": "relevance",
  "sources": [
    "example source"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "category": {
    "description": "Optional: filter by category as well",
    "type": "string"
  },
  "enrich_citations": {
    "default": true,
    "description": "Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag.",
    "type": "boolean"
  },
  "include_abstract": {
    "default": true,
    "description": "Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed.",
    "type": "boolean"
  },
  "limit": {
    "default": 50,
    "description": "Maximum number of results to return (default: 50, max: 500)",
    "type": "integer"
  },
  "max_authors": {
    "default": 20,
    "description": "Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors.",
    "type": "integer"
  },
  "sort_by": {
    "default": "relevance",
    "description": "Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations.",
    "enum": [
      "relevance",
      "citations"
    ],
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Naming sources speeds up the query via partition pruning. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  }
}
```

## `find_similar_papers`

Action slug: `find-similar-papers`

Price: `5` credits

Finds papers semantically similar to a given paper Given a paper ID, find other papers with similar content using vector similarity. Uses AI embeddings to find conceptually related work. Great for literature discovery and finding related research you might have missed. Tips: • exploring a research area: Start with a seminal paper in the field to discover the research landscape. • cross-source discovery (e.g., arxiv paper → similar biorxiv papers): Use sources to choose where results come from; the seed paper is found from its id. For example, pass an arxiv paper_id with sources=['biorxiv'] to find the closest biorxiv matches, or sources=['pubmed'] for biomedical matches. Omit sources to search all sources. • searching across large corpus: The seed paper's source is found from its id. Results come from the sources listed, or from every enabled source when sources is omitted. • paper has no embedding: Not all papers have embeddings yet. Try a different paper or use semantic_search_papers. • found interesting similar papers: Use search_by_author with the authors of similar papers to find more related work.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `end_date` | `string` | no | Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31). |
| `enrich_citations` | `boolean` | no | Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag. |
| `include_abstract` | `boolean` | no | Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed. |
| `limit` | `integer` | no | Maximum number of similar papers to return (default: 10, max: 50) |
| `max_authors` | `integer` | no | Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors. |
| `paper_id` | `string` | yes | Paper ID (e.g., '1706.03762v7' or '1706.03762'). A DOI also works (e.g., '10.1038/nmeth.2019'), as do common labelled or linked forms such as 'doi:…', 'arXiv:…' or a doi.org link. A Valency Hub work id (e.g., 'W_k7pm3xn2', or 'W_k7pm3xn2_v2' for one version) also works; a Hub work hosted from arXiv is answered from its arXiv record. |
| `partial_date_policy` | `string` | no | Optional: how papers whose first-available date is only known to partial precision (a year- or month-wide interval) match the date window. 'contained' (default): a paper matches only when its entire known interval fits inside the window — use when results will be presented as being in the window. 'overlap': a paper matches when its known interval intersects the window — use when missing a possibly-matching paper costs more than admitting an uncertain one. Papers with unknown dates are excluded under both policies. Under 'contained', when start_date is after a source's latest first-available date, warnings carries '<source> data available through <date>' for that source; results are unchanged. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). The sources to return similar papers from. Omit to search every enabled source. The seed paper's own source is found from its id; when the id exists in several sources, the one listed here is used. Use this for cross-source discovery, e.g. an arxiv paper's closest matches in ['biorxiv', 'medrxiv']. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |
| `start_date` | `string` | no | Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01). |

Sample parameters:

```json
{
  "end_date": "example end date",
  "enrich_citations": true,
  "include_abstract": true,
  "limit": 10,
  "max_authors": 20,
  "paper_id": "example paper id",
  "partial_date_policy": "contained",
  "sources": [
    "example source"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "end_date": {
    "description": "Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31).",
    "type": "string"
  },
  "enrich_citations": {
    "default": true,
    "description": "Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag.",
    "type": "boolean"
  },
  "include_abstract": {
    "default": true,
    "description": "Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed.",
    "type": "boolean"
  },
  "limit": {
    "default": 10,
    "description": "Maximum number of similar papers to return (default: 10, max: 50)",
    "type": "integer"
  },
  "max_authors": {
    "default": 20,
    "description": "Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors.",
    "type": "integer"
  },
  "paper_id": {
    "description": "Paper ID (e.g., '1706.03762v7' or '1706.03762'). A DOI also works (e.g., '10.1038/nmeth.2019'), as do common labelled or linked forms such as 'doi:…', 'arXiv:…' or a doi.org link. A Valency Hub work id (e.g., 'W_k7pm3xn2', or 'W_k7pm3xn2_v2' for one version) also works; a Hub work hosted from arXiv is answered from its arXiv record.",
    "type": "string"
  },
  "partial_date_policy": {
    "default": "contained",
    "description": "Optional: how papers whose first-available date is only known to partial precision (a year- or month-wide interval) match the date window. 'contained' (default): a paper matches only when its entire known interval fits inside the window — use when results will be presented as being in the window. 'overlap': a paper matches when its known interval intersects the window — use when missing a possibly-matching paper costs more than admitting an uncertain one. Papers with unknown dates are excluded under both policies. Under 'contained', when start_date is after a source's latest first-available date, warnings carries '<source> data available through <date>' for that source; results are unchanged.",
    "enum": [
      "contained",
      "overlap"
    ],
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). The sources to return similar papers from. Omit to search every enabled source. The seed paper's own source is found from its id; when the id exists in several sources, the one listed here is used. Use this for cross-source discovery, e.g. an arxiv paper's closest matches in ['biorxiv', 'medrxiv']. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  },
  "start_date": {
    "description": "Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01).",
    "type": "string"
  }
}
```

## `get_author_coauthors`

Action slug: `get-author-coauthors`

Price: `5` credits

Finds an author's most frequent collaborators Given a researcher (name, orcid, author_id, doi or paper_id), returns their most frequent collaborators ranked by number of co-authored papers. Useful for discovering experts in adjacent areas, finding potential reviewers, and mapping research communities. Each co-author entry carries `coauthor` (display name), `coauthor_id` (a researcher identifier, usable as author_id) and `shared_papers`. Tips: • mapping research networks: Start with a known researcher to discover their collaboration network. • found interesting co-authors: Use search_by_author or get_author_profile to learn more about each co-author. • searching across large corpus: Pass sources (e.g., ['arxiv']) for significantly faster queries on large corpora.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `author` | `string` | no | Author name, given name first or surname first. Resolved to ONE researcher; a name shared by several people is declined with candidates[] to choose from rather than answered for all of them. Give the full given name when you know it: an initial alone ('J. Smith') almost always comes back as candidates, because nothing can confirm a person from an initial. |
| `author_id` | `string` | no | Opaque researcher identifier, as returned in candidates[] or person by an earlier call. The preferred form once a candidate has been chosen; nothing in the contract promises what issued it. |
| `doi` | `string` | no | DOI of a paper the researcher authored, bare ('10.1234/abc') or URL form. Resolves through that paper's byline. A DOI names a paper rather than a person, so a multi-author byline comes back as candidates[] unless an author name narrows it. |
| `include_mega_collaborations` | `boolean` | no | Include papers with more than 50 authors. Off by default: on a large collaboration every author shares every paper, so including them crowds out real collaborators -- on arXiv, 0.2% of papers generate 93% of all co-author pairs. Turn on for conflict-of-interest screening or collaboration-network research, where roster co-membership is the point. |
| `limit` | `integer` | no | Maximum number of co-authors to return (default: 20, max: 100) |
| `orcid` | `string` | no | ORCID of the researcher (e.g. '0000-0003-2233-4450'). The most precise selector. |
| `paper_id` | `string` | no | Corpus paper id of a paper the researcher authored. Alone it resolves through that paper's byline exactly as doi does: one author resolves, a multi-author byline returns candidates[] unless author narrows it. Alongside author it is a disambiguation hint: author narrows the paper's byline to one person, and when the paper carries no byline records here the name is resolved on its own with the paper as a topical hint, which a warning says. A resolved answer's byline_confirmed reports whether the researcher was confirmed against that paper (true) or resolved on their own (false). source narrows the lookup when supplied, and is inferred from the id's own format when that format belongs to a single source. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Restricts this corpus's part of the answer to these sources. A name is searched, confirmed and counted within their papers only, so a name that never appears there is not found; an orcid, author_id or doi identifies the person regardless of sources, and only their papers, collaborators and corpus figures are restricted. Career figures, where a tool returns them, are unaffected. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |

Sample parameters:

```json
{
  "author": "example author",
  "author_id": "example author id",
  "doi": "example doi",
  "include_mega_collaborations": false,
  "limit": 20,
  "orcid": "example orcid",
  "paper_id": "example paper id",
  "sources": [
    "example source"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "author": {
    "description": "Author name, given name first or surname first. Resolved to ONE researcher; a name shared by several people is declined with candidates[] to choose from rather than answered for all of them. Give the full given name when you know it: an initial alone ('J. Smith') almost always comes back as candidates, because nothing can confirm a person from an initial.",
    "maxLength": 300,
    "type": "string"
  },
  "author_id": {
    "description": "Opaque researcher identifier, as returned in candidates[] or person by an earlier call. The preferred form once a candidate has been chosen; nothing in the contract promises what issued it.",
    "type": "string"
  },
  "doi": {
    "description": "DOI of a paper the researcher authored, bare ('10.1234/abc') or URL form. Resolves through that paper's byline. A DOI names a paper rather than a person, so a multi-author byline comes back as candidates[] unless an author name narrows it.",
    "type": "string"
  },
  "include_mega_collaborations": {
    "default": false,
    "description": "Include papers with more than 50 authors. Off by default: on a large collaboration every author shares every paper, so including them crowds out real collaborators -- on arXiv, 0.2% of papers generate 93% of all co-author pairs. Turn on for conflict-of-interest screening or collaboration-network research, where roster co-membership is the point.",
    "type": "boolean"
  },
  "limit": {
    "default": 20,
    "description": "Maximum number of co-authors to return (default: 20, max: 100)",
    "type": "integer"
  },
  "orcid": {
    "description": "ORCID of the researcher (e.g. '0000-0003-2233-4450'). The most precise selector.",
    "type": "string"
  },
  "paper_id": {
    "description": "Corpus paper id of a paper the researcher authored. Alone it resolves through that paper's byline exactly as doi does: one author resolves, a multi-author byline returns candidates[] unless author narrows it. Alongside author it is a disambiguation hint: author narrows the paper's byline to one person, and when the paper carries no byline records here the name is resolved on its own with the paper as a topical hint, which a warning says. A resolved answer's byline_confirmed reports whether the researcher was confirmed against that paper (true) or resolved on their own (false). source narrows the lookup when supplied, and is inferred from the id's own format when that format belongs to a single source.",
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Restricts this corpus's part of the answer to these sources. A name is searched, confirmed and counted within their papers only, so a name that never appears there is not found; an orcid, author_id or doi identifies the person regardless of sources, and only their papers, collaborators and corpus figures are restricted. Career figures, where a tool returns them, are unaffected. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  }
}
```

## `get_author_papers`

Action slug: `get-author-papers`

Price: `5` credits

Finds papers by a specific disambiguated researcher (more precise than search_by_author) Find papers in our corpus by a specific researcher. Identifies the person first, then returns the papers this corpus holds a confirmed link to — so it does not conflate different people who share a name, which is what makes it more accurate than search_by_author's literal string matching. Accepts an ORCID, a researcher author_id, a doi or paper_id, or an author name. When one identifier maps to several researcher records, papers are unioned across all of them and a candidates[] array is included so you can narrow. A researcher who resolves with no papers here is told so explicitly rather than returned as an empty list. `count` is the rows attributed to the resolved researcher. When a name resolves to nobody but the corpus holds papers carrying that byline, those rows come back with `count: 0` and each is flagged `identity_confirmed: false` — they carry the name, not an attribution, and may be several different people. Tips: • need papers by a specific person: Use this instead of search_by_author when you need to ensure papers are by one specific person, not multiple people with similar names. • after get_author_profile: Use person.author_id (or the ORCID) from get_author_profile for precise paper lookup.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `author` | `string` | no | Author name, given name first or surname first. Resolved to ONE researcher; a name shared by several people is declined with candidates[] to choose from rather than answered for all of them. Give the full given name when you know it: an initial alone ('J. Smith') almost always comes back as candidates, because nothing can confirm a person from an initial. |
| `author_id` | `string` | no | Opaque researcher identifier, as returned in candidates[] or person by an earlier call. The preferred form once a candidate has been chosen; nothing in the contract promises what issued it. |
| `doi` | `string` | no | DOI of a paper the researcher authored, bare ('10.1234/abc') or URL form. Resolves through that paper's byline. A DOI names a paper rather than a person, so a multi-author byline comes back as candidates[] unless an author name narrows it. |
| `enrich_citations` | `boolean` | no | Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag. |
| `limit` | `integer` | no | Maximum total papers to return (default: 50, max: 200). Hard cap on the size of papers[]. Rows fill the budget in the order the active sort implies -- there is one tier, so nothing is held back or appended after. A warning records that further papers were omitted when the cap drops some. |
| `orcid` | `string` | no | ORCID of the researcher (e.g. '0000-0003-2233-4450'). The most precise selector. |
| `paper_id` | `string` | no | Corpus paper id of a paper the researcher authored. Alone it resolves through that paper's byline exactly as doi does: one author resolves, a multi-author byline returns candidates[] unless author narrows it. Alongside author it is a disambiguation hint: author narrows the paper's byline to one person, and when the paper carries no byline records here the name is resolved on its own with the paper as a topical hint, which a warning says. A resolved answer's byline_confirmed reports whether the researcher was confirmed against that paper (true) or resolved on their own (false). source narrows the lookup when supplied, and is inferred from the id's own format when that format belongs to a single source. |
| `sort_by` | `string` | no | Sort order (default: recency, by first available date, newest first, unknowns last). 'citations' sorts by citation count descending. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Restricts this corpus's part of the answer to these sources. A name is searched, confirmed and counted within their papers only, so a name that never appears there is not found; an orcid, author_id or doi identifies the person regardless of sources, and only their papers, collaborators and corpus figures are restricted. Career figures, where a tool returns them, are unaffected. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |

Sample parameters:

```json
{
  "author": "example author",
  "author_id": "example author id",
  "doi": "example doi",
  "enrich_citations": true,
  "limit": 50,
  "orcid": "example orcid",
  "paper_id": "example paper id",
  "sort_by": "recency"
}
```

Generated JSON parameter schema:

```json
{
  "author": {
    "description": "Author name, given name first or surname first. Resolved to ONE researcher; a name shared by several people is declined with candidates[] to choose from rather than answered for all of them. Give the full given name when you know it: an initial alone ('J. Smith') almost always comes back as candidates, because nothing can confirm a person from an initial.",
    "maxLength": 300,
    "type": "string"
  },
  "author_id": {
    "description": "Opaque researcher identifier, as returned in candidates[] or person by an earlier call. The preferred form once a candidate has been chosen; nothing in the contract promises what issued it.",
    "type": "string"
  },
  "doi": {
    "description": "DOI of a paper the researcher authored, bare ('10.1234/abc') or URL form. Resolves through that paper's byline. A DOI names a paper rather than a person, so a multi-author byline comes back as candidates[] unless an author name narrows it.",
    "type": "string"
  },
  "enrich_citations": {
    "default": true,
    "description": "Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag.",
    "type": "boolean"
  },
  "limit": {
    "default": 50,
    "description": "Maximum total papers to return (default: 50, max: 200). Hard cap on the size of papers[]. Rows fill the budget in the order the active sort implies -- there is one tier, so nothing is held back or appended after. A warning records that further papers were omitted when the cap drops some.",
    "type": "integer"
  },
  "orcid": {
    "description": "ORCID of the researcher (e.g. '0000-0003-2233-4450'). The most precise selector.",
    "type": "string"
  },
  "paper_id": {
    "description": "Corpus paper id of a paper the researcher authored. Alone it resolves through that paper's byline exactly as doi does: one author resolves, a multi-author byline returns candidates[] unless author narrows it. Alongside author it is a disambiguation hint: author narrows the paper's byline to one person, and when the paper carries no byline records here the name is resolved on its own with the paper as a topical hint, which a warning says. A resolved answer's byline_confirmed reports whether the researcher was confirmed against that paper (true) or resolved on their own (false). source narrows the lookup when supplied, and is inferred from the id's own format when that format belongs to a single source.",
    "type": "string"
  },
  "sort_by": {
    "description": "Sort order (default: recency, by first available date, newest first, unknowns last). 'citations' sorts by citation count descending.",
    "enum": [
      "recency",
      "citations"
    ],
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Restricts this corpus's part of the answer to these sources. A name is searched, confirmed and counted within their papers only, so a name that never appears there is not found; an orcid, author_id or doi identifies the person regardless of sources, and only their papers, collaborators and corpus figures are restricted. Career figures, where a tool returns them, are unaffected. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  }
}
```

## `get_author_profile`

Action slug: `get-author-profile`

Price: `5` credits

Returns a comprehensive summary profile for a researcher Get a researcher's profile in three blocks: who they are (person), their whole career beyond this corpus (career: works, citations, h-index, affiliations, current institution) and what this corpus holds for them (corpus: paper count, top categories, first/last paper, papers per year), plus a note relating the two counts. Distinguishes researchers who share a name: when a name is ambiguous the answer offers candidates instead; re-call with a chosen candidate's author_id, or provide a paper_id or doi alongside a common name (e.g. 'J. Smith') to disambiguate up front. An orcid or author_id is the most precise selector. Tips: • evaluating a researcher: Use this for a quick overview before diving deeper with search_by_author. • need to identify a specific researcher: Provide a paper_id alongside the author name for best disambiguation. ORCID gives the most precise result. • found interesting profile: Use get_author_coauthors to explore their collaboration network in detail. • found a researcher's ORCID: Use get_author_papers with the ORCID to get their full corpus of papers. • status is not 'resolved': Read candidates[] and re-call with the chosen author_id, or supply an orcid or paper_id to pin the person. Pass person.author_id to get_author_papers or get_author_coauthors for the same researcher.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `author` | `string` | no | Author name, given name first or surname first. Resolved to ONE researcher; a name shared by several people is declined with candidates[] to choose from rather than answered for all of them. Give the full given name when you know it: an initial alone ('J. Smith') almost always comes back as candidates, because nothing can confirm a person from an initial. |
| `author_id` | `string` | no | Opaque researcher identifier, as returned in candidates[] or person by an earlier call. The preferred form once a candidate has been chosen; nothing in the contract promises what issued it. |
| `doi` | `string` | no | DOI of a paper the researcher authored, bare ('10.1234/abc') or URL form. Resolves through that paper's byline. A DOI names a paper rather than a person, so a multi-author byline comes back as candidates[] unless an author name narrows it. |
| `orcid` | `string` | no | ORCID of the researcher (e.g. '0000-0003-2233-4450'). The most precise selector. |
| `paper_id` | `string` | no | Corpus paper id of a paper the researcher authored. Alone it resolves through that paper's byline exactly as doi does: one author resolves, a multi-author byline returns candidates[] unless author narrows it. Alongside author it is a disambiguation hint: author narrows the paper's byline to one person, and when the paper carries no byline records here the name is resolved on its own with the paper as a topical hint, which a warning says. A resolved answer's byline_confirmed reports whether the researcher was confirmed against that paper (true) or resolved on their own (false). source narrows the lookup when supplied, and is inferred from the id's own format when that format belongs to a single source. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Restricts this corpus's part of the answer to these sources. A name is searched, confirmed and counted within their papers only, so a name that never appears there is not found; an orcid, author_id or doi identifies the person regardless of sources, and only their papers, collaborators and corpus figures are restricted. Career figures, where a tool returns them, are unaffected. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |

Sample parameters:

```json
{
  "author": "example author",
  "author_id": "example author id",
  "doi": "example doi",
  "orcid": "example orcid",
  "paper_id": "example paper id",
  "sources": [
    "example source"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "author": {
    "description": "Author name, given name first or surname first. Resolved to ONE researcher; a name shared by several people is declined with candidates[] to choose from rather than answered for all of them. Give the full given name when you know it: an initial alone ('J. Smith') almost always comes back as candidates, because nothing can confirm a person from an initial.",
    "maxLength": 300,
    "type": "string"
  },
  "author_id": {
    "description": "Opaque researcher identifier, as returned in candidates[] or person by an earlier call. The preferred form once a candidate has been chosen; nothing in the contract promises what issued it.",
    "type": "string"
  },
  "doi": {
    "description": "DOI of a paper the researcher authored, bare ('10.1234/abc') or URL form. Resolves through that paper's byline. A DOI names a paper rather than a person, so a multi-author byline comes back as candidates[] unless an author name narrows it.",
    "type": "string"
  },
  "orcid": {
    "description": "ORCID of the researcher (e.g. '0000-0003-2233-4450'). The most precise selector.",
    "type": "string"
  },
  "paper_id": {
    "description": "Corpus paper id of a paper the researcher authored. Alone it resolves through that paper's byline exactly as doi does: one author resolves, a multi-author byline returns candidates[] unless author narrows it. Alongside author it is a disambiguation hint: author narrows the paper's byline to one person, and when the paper carries no byline records here the name is resolved on its own with the paper as a topical hint, which a warning says. A resolved answer's byline_confirmed reports whether the researcher was confirmed against that paper (true) or resolved on their own (false). source narrows the lookup when supplied, and is inferred from the id's own format when that format belongs to a single source.",
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Restricts this corpus's part of the answer to these sources. A name is searched, confirmed and counted within their papers only, so a name that never appears there is not found; an orcid, author_id or doi identifies the person regardless of sources, and only their papers, collaborators and corpus figures are restricted. Career figures, where a tool returns them, are unaffected. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  }
}
```

## `get_citing_papers`

Action slug: `get-citing-papers`

Price: `5` credits

Finds papers that cite a given paper — its forward citations, 'cited by', later/subsequent work that references it Find the later work that references or cites a paper — its forward citations ('cited by'). Given a paper ID or DOI, find papers that cite it using the upstream citation graph. Returns citing papers with their titles, authors, publication year, and citation counts. Each result includes an in_corpus flag indicating whether it exists in the Valency corpus for further exploration. Supports sorting by citation count, recency, or chronological order. Tips: • you want the later work that references or cites a paper ('who cited this', 'cited by', 'papers citing X', forward citations): This is the forward-citation tool: pass the paper_id and it returns the papers that cite it, ranked by citation count or recency. • exploring who cited a seminal paper: Use sort_by='citations' (default) to find the most impactful follow-up work. Use sort_by='year' to see the latest citing papers. • tracing how influence spread over time: Use sort_by='year_asc' to see citations in chronological order — reveals how a paper's influence grew and which fields picked it up. • citing paper is in the Valency corpus: When in_corpus is true, use the valency_paper_id with get_paper_by_id or find_similar_papers for deeper exploration. • paper has no upstream citation-graph mapping: If openalex_work_id is null in the response, the paper has not been mapped to the upstream citation graph yet. Try a different version of the paper ID or check with get_paper_by_id first.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `limit` | `integer` | no | Maximum citing papers to return (default: 20, max: 100) |
| `max_authors` | `integer` | no | Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors. |
| `paper_id` | `string` | yes | Paper ID (e.g., '1706.03762v7', '10.1101/2024.03.15.585123v1'). A DOI also works (e.g., '10.1038/nmeth.2019'), as do common labelled or linked forms such as 'doi:…', 'arXiv:…' or a doi.org link. A Valency Hub work id (e.g., 'W_k7pm3xn2', or 'W_k7pm3xn2_v2' for one version) also works; a Hub work hosted from arXiv is answered from its arXiv record. |
| `sort_by` | `string` | no | 'citations' (most-cited citers first, default), 'year' (most recent first), 'year_asc' (chronological — see how influence spread over time) |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). The sources whose papers count as in the corpus: a citing paper is marked in_corpus only when it is in one of them. The paper itself is looked up among them first, then in any enabled source. Omit to use every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |

Sample parameters:

```json
{
  "limit": 20,
  "max_authors": 20,
  "paper_id": "example paper id",
  "sort_by": "citations",
  "sources": [
    "example source"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "limit": {
    "default": 20,
    "description": "Maximum citing papers to return (default: 20, max: 100)",
    "type": "integer"
  },
  "max_authors": {
    "default": 20,
    "description": "Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors.",
    "type": "integer"
  },
  "paper_id": {
    "description": "Paper ID (e.g., '1706.03762v7', '10.1101/2024.03.15.585123v1'). A DOI also works (e.g., '10.1038/nmeth.2019'), as do common labelled or linked forms such as 'doi:…', 'arXiv:…' or a doi.org link. A Valency Hub work id (e.g., 'W_k7pm3xn2', or 'W_k7pm3xn2_v2' for one version) also works; a Hub work hosted from arXiv is answered from its arXiv record.",
    "type": "string"
  },
  "sort_by": {
    "default": "citations",
    "description": "'citations' (most-cited citers first, default), 'year' (most recent first), 'year_asc' (chronological — see how influence spread over time)",
    "enum": [
      "citations",
      "year",
      "year_asc"
    ],
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). The sources whose papers count as in the corpus: a citing paper is marked in_corpus only when it is in one of them. The paper itself is looked up among them first, then in any enabled source. Omit to use every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  }
}
```

## `get_field_coverage`

Action slug: `get-field-coverage`

Price: `5` credits

Returns most common values for a metadata field Get the top N most common values for a metadata field (e.g., journal_ref). Helps agents formulate valid queries by showing what values actually exist in the corpus. For example, shows the most common venue strings to use with search_by_venue. Coverage varies by source and is checked per call: a source that carries no values for the requested field returns zero values with a FIELD_NOT_POPULATED_FOR_SOURCE warning naming that field and source, rather than a silent empty result. Omit 'sources' for corpus-wide coverage. Unknown category codes return an UNKNOWN_CATEGORY warning with did-you-mean suggestions instead of silently empty results. Tips: • unsure what venue names exist: Call with field='journal_ref' on an arXiv category (e.g. q-fin.ST) to discover valid venue names before using search_by_venue. If the source you pick does not carry journal_ref, the response says so in a FIELD_NOT_POPULATED_FOR_SOURCE warning instead of returning an unexplained empty list.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `category` | `string` | no | Optional: category filter to narrow results. Validated against the known category set; an unknown code returns an UNKNOWN_CATEGORY warning instead of silently empty results. |
| `field` | `string` | yes | Field name to analyze (currently supports 'journal_ref' and 'license'). Which sources carry which field changes as the corpus grows, so it is reported per call rather than fixed here: omit 'sources' for corpus-wide coverage, or name one source and check the response for a FIELD_NOT_POPULATED_FOR_SOURCE warning. |
| `limit` | `integer` | no | Number of top values to return (default: 20, max: 100) |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Naming sources speeds up the query via partition pruning. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |

Sample parameters:

```json
{
  "category": "example category",
  "field": "journal_ref",
  "limit": 20,
  "sources": [
    "example source"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "category": {
    "description": "Optional: category filter to narrow results. Validated against the known category set; an unknown code returns an UNKNOWN_CATEGORY warning instead of silently empty results.",
    "type": "string"
  },
  "field": {
    "description": "Field name to analyze (currently supports 'journal_ref' and 'license'). Which sources carry which field changes as the corpus grows, so it is reported per call rather than fixed here: omit 'sources' for corpus-wide coverage, or name one source and check the response for a FIELD_NOT_POPULATED_FOR_SOURCE warning.",
    "enum": [
      "journal_ref",
      "license"
    ],
    "type": "string"
  },
  "limit": {
    "default": 20,
    "description": "Number of top values to return (default: 20, max: 100)",
    "type": "integer"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Naming sources speeds up the query via partition pruning. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  }
}
```

## `get_instructions`

Action slug: `get-instructions`

Price: `5` credits

Get tool instructions and available actions.

Parameters:

This action does not require parameters.

Sample parameters:

```json
{}
```

Generated JSON parameter schema:

```json
{}
```

## `get_keyword_trends`

Action slug: `get-keyword-trends`

Price: `5` credits

Returns paper counts over time for a keyword/abstract search Get publication volume trends filtered by abstract keyword search, binned by month, year, or week. Combines full-text search with time-series aggregation in a single query. Use this instead of calling count_papers repeatedly for each time period. Optionally filter by category. Supports standard and compact response formats. Tips: • tracking keyword popularity over time: Use this to plot how often a topic appears in paper abstracts over time. Much more efficient than calling count_papers for each year separately. • found an interesting trend: Use search_by_abstract to retrieve actual papers from peak periods. • response is too verbose: Use format='compact' to reduce token count by ~60%.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `category` | `string` | no | Optional: category filter (e.g., 'cs.AI') |
| `end_date` | `string` | no | Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31). |
| `format` | `string` | no | Response format: 'standard' (default) or 'compact' (~60% fewer tokens) |
| `granularity` | `string` | no | Time bin granularity (default: 'month') |
| `query` | `string` | yes | Keywords to search for in paper abstracts (full-text search), at most 500 characters |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to include every enabled source for a complete picture. Specify sources for source-specific analysis (e.g., ['biorxiv'] for bioRxiv-only trends). An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |
| `start_date` | `string` | no | Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01). |

Sample parameters:

```json
{
  "category": "example category",
  "end_date": "example end date",
  "format": "standard",
  "granularity": "month",
  "query": "example search query",
  "sources": [
    "example source"
  ],
  "start_date": "example start date"
}
```

Generated JSON parameter schema:

```json
{
  "category": {
    "description": "Optional: category filter (e.g., 'cs.AI')",
    "type": "string"
  },
  "end_date": {
    "description": "Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31).",
    "type": "string"
  },
  "format": {
    "default": "standard",
    "description": "Response format: 'standard' (default) or 'compact' (~60% fewer tokens)",
    "enum": [
      "standard",
      "compact"
    ],
    "type": "string"
  },
  "granularity": {
    "default": "month",
    "description": "Time bin granularity (default: 'month')",
    "enum": [
      "month",
      "year",
      "week"
    ],
    "type": "string"
  },
  "query": {
    "description": "Keywords to search for in paper abstracts (full-text search), at most 500 characters",
    "maxLength": 500,
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to include every enabled source for a complete picture. Specify sources for source-specific analysis (e.g., ['biorxiv'] for bioRxiv-only trends). An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  },
  "start_date": {
    "description": "Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01).",
    "type": "string"
  }
}
```

## `get_paper_by_id`

Action slug: `get-paper-by-id`

Price: `5` credits

Retrieves a single paper by its ID Direct lookup of a paper by its ID or DOI: versioned IDs (e.g., '2301.07041v3'), base IDs (e.g., '2301.07041' → latest version), DOIs (e.g., '10.1038/nmeth.2019'), and PubMed Central identifiers (e.g., 'PMC3855844' → the pubmed paper with that PMC deposit). A Valency Hub work id (W_…) also works, including one hosted from arXiv. For an arXiv or Hub paper, on_hub says whether it is on Valency Hub and hub_work_id names the work. Much faster than search_by_title for known paper IDs. Tips: • you already know the paper ID: Use this instead of search_by_title when you have a paper ID. It's a direct lookup and returns in <10ms. • following up on a paper from search results: Use the paper's 'id' field from any search result to get full details.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `enrich_citations` | `boolean` | no | Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag. |
| `include_abstract` | `boolean` | no | Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed. |
| `max_authors` | `integer` | no | Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors. |
| `paper_id` | `string` | yes | Paper ID — a versioned ID (e.g., '2301.07041v3'), a base ID (e.g., '2301.07041', returns latest version), or a PubMed Central identifier with a case-insensitive PMC prefix followed by digits (e.g., 'PMC3855844' or 'pmc3855844'; normalized to canonical uppercase 'PMC...' before resolving against the pubmed partition). A DOI also works (e.g., '10.1038/nmeth.2019'), as do common labelled or linked forms such as 'doi:…', 'arXiv:…' or a doi.org link. A Valency Hub work id (e.g., 'W_k7pm3xn2', or 'W_k7pm3xn2_v2' for one version) also works; a Hub work hosted from arXiv is answered from its arXiv record. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Naming sources speeds up the query via partition pruning. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |

Sample parameters:

```json
{
  "enrich_citations": true,
  "include_abstract": true,
  "max_authors": 20,
  "paper_id": "example paper id",
  "sources": [
    "example source"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "enrich_citations": {
    "default": true,
    "description": "Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag.",
    "type": "boolean"
  },
  "include_abstract": {
    "default": true,
    "description": "Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed.",
    "type": "boolean"
  },
  "max_authors": {
    "default": 20,
    "description": "Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors.",
    "type": "integer"
  },
  "paper_id": {
    "description": "Paper ID — a versioned ID (e.g., '2301.07041v3'), a base ID (e.g., '2301.07041', returns latest version), or a PubMed Central identifier with a case-insensitive PMC prefix followed by digits (e.g., 'PMC3855844' or 'pmc3855844'; normalized to canonical uppercase 'PMC...' before resolving against the pubmed partition). A DOI also works (e.g., '10.1038/nmeth.2019'), as do common labelled or linked forms such as 'doi:…', 'arXiv:…' or a doi.org link. A Valency Hub work id (e.g., 'W_k7pm3xn2', or 'W_k7pm3xn2_v2' for one version) also works; a Hub work hosted from arXiv is answered from its arXiv record.",
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Naming sources speeds up the query via partition pruning. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  }
}
```

## `get_paper_versions`

Action slug: `get-paper-versions`

Price: `5` credits

Returns all versions of a paper showing its revision history Given a paper ID (base or versioned), returns all versions showing how the paper evolved over time. ~40% of arxiv papers have multiple versions. Returns version metadata including dates, titles, and comments for each revision. Tips: • tracking paper evolution: Use this to see when revisions happened and how a paper changed over time. • paper ID has version suffix: Both '2301.07041' and '2301.07041v2' work — the version suffix is stripped automatically.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `paper_id` | `string` | yes | Paper ID — either a base_id (e.g., '2301.07041') or a versioned ID (e.g., '2301.07041v2'). If versioned, the version suffix is stripped automatically. A DOI also works (e.g., '10.1038/nmeth.2019'), as do common labelled or linked forms such as 'doi:…', 'arXiv:…' or a doi.org link. A Valency Hub work id (e.g., 'W_k7pm3xn2', or 'W_k7pm3xn2_v2' for one version) also works; a Hub work hosted from arXiv is answered from its arXiv record. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Naming sources speeds up the query via partition pruning. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |

Sample parameters:

```json
{
  "paper_id": "example paper id",
  "sources": [
    "example source"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "paper_id": {
    "description": "Paper ID — either a base_id (e.g., '2301.07041') or a versioned ID (e.g., '2301.07041v2'). If versioned, the version suffix is stripped automatically. A DOI also works (e.g., '10.1038/nmeth.2019'), as do common labelled or linked forms such as 'doi:…', 'arXiv:…' or a doi.org link. A Valency Hub work id (e.g., 'W_k7pm3xn2', or 'W_k7pm3xn2_v2' for one version) also works; a Hub work hosted from arXiv is answered from its arXiv record.",
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Naming sources speeds up the query via partition pruning. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  }
}
```

## `get_publication_trends`

Action slug: `get-publication-trends`

Price: `5` credits

Returns paper counts over time for a category, binned by month or year Get publication volume trends for a research category over time. Answers questions like 'how has publication volume in cs.AI changed over time?' Returns paper counts binned by month, year, or week. Tips: • identifying field growth: Use 'year' granularity for long-term trends, 'month' for recent activity. • found a growing field: Use search_by_category or semantic_search_papers to explore recent papers in that field.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `category` | `string` | yes | Category code (e.g., cs.AI, cs.LG, math.GT) |
| `end_date` | `string` | no | Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31). |
| `format` | `string` | no | Response format: 'standard' (default, array of {period, paper_count}) or 'compact' (nested dict like {"2022": {"01": 311, ...}}, ~60% fewer tokens) |
| `granularity` | `string` | no | Time bin granularity (default: 'month') |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to include every enabled source for a complete picture. Specify sources for source-specific analysis (e.g., ['biorxiv'] for bioRxiv-only trends). An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |
| `start_date` | `string` | no | Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01). |

Sample parameters:

```json
{
  "category": "example category",
  "end_date": "example end date",
  "format": "standard",
  "granularity": "month",
  "sources": [
    "example source"
  ],
  "start_date": "example start date"
}
```

Generated JSON parameter schema:

```json
{
  "category": {
    "description": "Category code (e.g., cs.AI, cs.LG, math.GT)",
    "type": "string"
  },
  "end_date": {
    "description": "Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31).",
    "type": "string"
  },
  "format": {
    "default": "standard",
    "description": "Response format: 'standard' (default, array of {period, paper_count}) or 'compact' (nested dict like {\"2022\": {\"01\": 311, ...}}, ~60% fewer tokens)",
    "enum": [
      "standard",
      "compact"
    ],
    "type": "string"
  },
  "granularity": {
    "default": "month",
    "description": "Time bin granularity (default: 'month')",
    "enum": [
      "month",
      "year",
      "week"
    ],
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to include every enabled source for a complete picture. Specify sources for source-specific analysis (e.g., ['biorxiv'] for bioRxiv-only trends). An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  },
  "start_date": {
    "description": "Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01).",
    "type": "string"
  }
}
```

## `get_publication_trends_batch`

Action slug: `get-publication-trends-batch`

Price: `5` credits

Returns paper counts over time for multiple categories in one call Get publication volume trends for multiple research categories in a single request. Reduces N separate get_publication_trends calls to 1. Accepts up to 20 categories and returns all trend data together. Supports both standard and compact response formats. Resilient: a category too broad to aggregate returns a CATEGORY_TOO_BROAD drill-down object in its data[] slot (and is listed in too_broad_categories) instead of failing the whole batch. Tips: • comparing trends across categories: Use this instead of calling get_publication_trends multiple times. A single batch call is faster and uses fewer tokens. • response is too verbose: Use format='compact' to reduce token count by ~60%.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `categories` | `array` | yes | List of category codes (e.g., ['cs.AI', 'cs.LG', 'q-fin.ST']) |
| `end_date` | `string` | no | Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31). |
| `format` | `string` | no | Response format: 'standard' (default) or 'compact' (~60% fewer tokens) |
| `granularity` | `string` | no | Time bin granularity (default: 'month') |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to include every enabled source for a complete picture. Specify sources for source-specific analysis (e.g., ['biorxiv'] for bioRxiv-only trends). An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |
| `start_date` | `string` | no | Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01). |

Sample parameters:

```json
{
  "categories": [
    "example categorie"
  ],
  "end_date": "example end date",
  "format": "standard",
  "granularity": "month",
  "sources": [
    "example source"
  ],
  "start_date": "example start date"
}
```

Generated JSON parameter schema:

```json
{
  "categories": {
    "description": "List of category codes (e.g., ['cs.AI', 'cs.LG', 'q-fin.ST'])",
    "items": {
      "type": "string"
    },
    "maxItems": 20,
    "minItems": 1,
    "type": "array"
  },
  "end_date": {
    "description": "Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31).",
    "type": "string"
  },
  "format": {
    "default": "standard",
    "description": "Response format: 'standard' (default) or 'compact' (~60% fewer tokens)",
    "enum": [
      "standard",
      "compact"
    ],
    "type": "string"
  },
  "granularity": {
    "default": "month",
    "description": "Time bin granularity (default: 'month')",
    "enum": [
      "month",
      "year",
      "week"
    ],
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to include every enabled source for a complete picture. Specify sources for source-specific analysis (e.g., ['biorxiv'] for bioRxiv-only trends). An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  },
  "start_date": {
    "description": "Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01).",
    "type": "string"
  }
}
```

## `identify_prolific_authors`

Action slug: `identify-prolific-authors`

Price: `5` credits

Ranks author-name strings by publication count, with author-identity disambiguation flags Identify most prolific contributors within the Valency corpus by publication count. Rows are name strings — NOT disambiguated researcher identities — so short-initial + common-surname patterns and mega-collaboration physics rosters may aggregate dozens of distinct humans under one row. The response includes 'stats_source: "name_keyed"' and a structural warning, and each author row carries 'aggregation_status' (one of 'unambiguous', 'mostly_single', 'ambiguous', 'likely_aggregation', 'severe_aggregation', 'unresolved'), a 'top_candidate_coverage' float driving the classification, and a per-row 'warning' when the row is not unambiguous. Filter or exclude rows with aggregation_status of 'likely_aggregation' or 'severe_aggregation' for accurate per-researcher analysis, or verify any suspicious row with get_author_profile. Filter by category, by source, or by both: with both, the category's vocabulary decides, so a source that cannot carry the category returns no rows. Tips: • finding domain experts: Pass a category to find the leading researchers in a specific field. Category and source may be combined: the category's vocabulary decides, so a source that cannot carry the category returns no rows. • found interesting authors: Use search_by_author to explore their full publication list. • row tagged likely_aggregation or severe_aggregation: Treat the row as a name cluster, not a single researcher. Call get_author_profile(author=<name>) to see the full author-identity disambiguation; pass the resulting canonical author ID (or an ORCID) into get_author_profile or get_author_papers for accurate per-researcher results. • row tagged unresolved: No disambiguation data is available for this name, or the lookup failed transiently. The row may represent one researcher or many — there is not enough signal to tell. Verify directly with get_author_profile(author=<name>); if the warning indicates a transient failure, retry the call. • row tagged mostly_single: The top candidate identity dominates this name string (typically ≥70% of papers). The additional candidate IDs are usually metadata fragmentation across name variants and affiliation changes, not distinct researchers. Pass the row's 'top_candidate_id' value (the canonical author identifier) into get_author_profile or get_author_papers to access the dominant candidate's papers.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `category` | `string` | no | Optional: limit to specific research domain (e.g. 'cs.AI', 'astro-ph'). May be combined with sources; a source whose vocabulary does not carry the category returns no rows. |
| `limit` | `integer` | no | Number of researchers to return (default: 20, max: 100) |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to include every enabled source for a complete picture. Specify sources for source-specific analysis (e.g., ['biorxiv'] for bioRxiv-only trends). An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |

Sample parameters:

```json
{
  "category": "example category",
  "limit": 20,
  "sources": [
    "example source"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "category": {
    "description": "Optional: limit to specific research domain (e.g. 'cs.AI', 'astro-ph'). May be combined with sources; a source whose vocabulary does not carry the category returns no rows.",
    "type": "string"
  },
  "limit": {
    "default": 20,
    "description": "Number of researchers to return (default: 20, max: 100)",
    "type": "integer"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to include every enabled source for a complete picture. Specify sources for source-specific analysis (e.g., ['biorxiv'] for bioRxiv-only trends). An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  }
}
```

## `identify_research_domains`

Action slug: `identify-research-domains`

Price: `5` credits

Ranks research domains by volume Identify predominant research domains within the Valency corpus by publication volume. Returns research areas ranked by scholarly output. Each row is annotated with its originating 'source' and 'vocabulary' (arxiv dotted codes, PubMed MeSH headings, biorxiv/medrxiv plain-English labels, and the shared bepress disciplines for socarxiv/psyarxiv/eartharxiv; chemrxiv stores no categories and contributes no rows). When 'sources' is omitted or lists several, rows from all sources are interleaved by paper count and a warning about cross-vocabulary heterogeneity is included. For a coherent ranking within one vocabulary, pass 'sources' with one source. Tips: • exploring available data: Call this first to discover what research domains are available in the corpus. • found relevant domains: Use the category codes with search_by_category or filter_by_categories.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `limit` | `integer` | no | Number of research domains to return (default: 20, max: 100) |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to include every enabled source for a complete picture. Specify sources for source-specific analysis (e.g., ['biorxiv'] for bioRxiv-only trends). An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |

Sample parameters:

```json
{
  "limit": 20,
  "sources": [
    "example source"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "limit": {
    "default": 20,
    "description": "Number of research domains to return (default: 20, max: 100)",
    "type": "integer"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to include every enabled source for a complete picture. Specify sources for source-specific analysis (e.g., ['biorxiv'] for bioRxiv-only trends). An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  }
}
```

## `list_sources`

Action slug: `list-sources`

Price: `5` credits

Lists available paper sources, with paper counts and date ranges Find out which paper sources and databases are available, and how many papers each holds. Discover all available paper sources in the Valency corpus (e.g., pubmed, arxiv, biorxiv, medrxiv, psyarxiv, chemrxiv, socarxiv, eartharxiv; ordered largest-first). Returns each source visible to the calling account (a source the account cannot access is omitted, not listed as disabled) with its paper count, date range, and embedding coverage, plus enabled (whether the account has the source turned on) and the account's lock_new_sources setting. A source with enabled=false that a call lists in sources is left out and named in a SOURCE_DISABLED warning; the user turns sources on in Valency settings (Access tokens, or OAuth connections for OAuth clients). Paper and embedding counts are approximate estimates derived from database statistics, not exact counts. The top-level citation_graph_size is an approximate citation-graph work count and is null when unavailable. Use this to understand what data is available across sources. Most search tools work well without sources for broad cross-source discovery. Pass sources only when the user's request requires source-specific results. Omitting sources already respects the account's enabled sources. When the account can use Hub collections, the response also lists up to 10 of them in collections; pass an entry's source (collection:<id>) in sources to read only its papers. collection_scope picks the account's own and shared collections ('personal', the default) or published and curated ones ('public'). collection_query searches collection names, summaries and slugs, or looks up one collection by its id, slug or Hub link. When collections_next_cursor is present, pass it back as collection_cursor, with the same collection_scope and collection_query, for the next page. Tips: • you want to know which sources / preprint servers / databases are available, or how many papers are in each (corpus coverage): Call list_sources with no arguments to get every source with its paper count and date range. • starting a research session: Call list_sources to understand what data is available across sources. For broad discovery, most search tools work best without sources. • need source-specific analysis: Pass sources (e.g., ['biorxiv']) to analytics tools when you need source-specific trends or metrics. For search/discovery, omitting sources searches all sources and is usually preferred.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `collection_cursor` | `string` | no | The collections_next_cursor of the previous list_sources response, to get the next page of collections. Send the same collection_scope and collection_query with it. |
| `collection_query` | `string` | no | Text to search Hub collection names, summaries and slugs within collection_scope. A collection id, collection:<id>, slug or Hub collection link instead looks up that one collection, personal or public. Omit to list the first page. |
| `collection_scope` | `string` | no | Which Hub collections to list: 'personal' (default) for the account's own, saved and shared collections; 'public' for published and Valency-curated collections. |

Sample parameters:

```json
{
  "collection_cursor": "example collection cursor",
  "collection_query": "example search query",
  "collection_scope": "personal"
}
```

Generated JSON parameter schema:

```json
{
  "collection_cursor": {
    "description": "The collections_next_cursor of the previous list_sources response, to get the next page of collections. Send the same collection_scope and collection_query with it.",
    "maxLength": 256,
    "type": "string"
  },
  "collection_query": {
    "description": "Text to search Hub collection names, summaries and slugs within collection_scope. A collection id, collection:<id>, slug or Hub collection link instead looks up that one collection, personal or public. Omit to list the first page.",
    "maxLength": 256,
    "type": "string"
  },
  "collection_scope": {
    "description": "Which Hub collections to list: 'personal' (default) for the account's own, saved and shared collections; 'public' for published and Valency-curated collections.",
    "enum": [
      "personal",
      "public"
    ],
    "type": "string"
  }
}
```

## `search_by_abstract`

Action slug: `search-by-abstract`

Price: `5` credits

Finds papers by abstract content Query the Valency corpus by abstract content. Returns papers with matching text in abstracts. Optionally filter by date range, include or exclude categories — pass exclude_categories to drop unrelated domains for polysemous keywords (e.g. exclude_categories=['q-bio'] when searching 'nuclear cycle' to avoid biological-cycle hits). relevance_score is positional (1.0 for the first row down to 0.5 for the last); match_quality grades the text match of each full-text row. Tips: • searching for methodology or approach: Abstract searches work best for finding papers using specific methods, techniques, or datasets. • query returns too many results: Use the category parameter to limit to a specific research domain. • results contain off-topic categories from polysemous query terms: Pass exclude_categories=['q-bio', 'physics.bio-ph', ...] to drop unrelated domains. A bare parent code (e.g. 'q-bio') excludes the parent and all of its subcategories ('q-bio.PE', etc.); a dotted code (e.g. 'q-bio.PE') excludes only that subcategory. Apply this when a broad keyword like 'nuclear cycle' or 'nuclear conversion' pulls in biology / photonics / unrelated fields. • result includes truncated: true: More matches exist than the requested limit returned. Re-run with a larger limit, narrower query, date range, or exclude_categories to surface or drop additional papers. • multi-word query is polysemous (tokens have unrelated meanings): Set phrase_mode=true to require the words to appear adjacent in the abstract (e.g. 'nuclear cycle' as a phrase rather than 'nuclear' AND 'cycle' anywhere). Cuts off-topic hits like biological-cycle papers from the result set. Pair with a category / exclude_categories / source / date filter for broad bigrams — the server probes pool size and refuses phrase_mode requests whose bag-of-tokens pool would exhaust the FTS timeout. • running multiple related keyword variants for the same research question: Use search_by_abstract_batch instead of N separate calls when you want a single deduplicated set with a matched_queries field per paper. NOTE: the batch endpoint uses one shared recency-ordered candidate pool, so narrow historical canonicals and mixed-breadth batches can surface fewer of those papers than equivalent N search_by_abstract calls would. For narrow historical queries that need citation-weighted ranking, run them through search_by_abstract directly. • searching for concepts: Use technical terminology rather than colloquial descriptions for better precision. • searching for biomedical or interdisciplinary topics: Omit sources to search across all sources. Biomedical and interdisciplinary research spans pubmed, arxiv, biorxiv, medrxiv, psyarxiv, chemrxiv, socarxiv, eartharxiv — pubmed is by far the largest biomedical corpus. • user knows both a topic AND an author: Pass both ``query`` and ``author`` in the same call to filter at the SQL level instead of running separate abstract and author searches and intersecting the results.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `author` | `string` | no | Optional: restrict results to papers with at least one author whose name matches. Pairs well with the keyword query for combined-filter questions like 'papers about supernovae written by author X'. Match strictness is controlled by ``strict_mode``. |
| `category` | `string` | no | Optional: category filter to limit results (e.g., cs.AI, astro-ph.HE) |
| `end_date` | `string` | no | Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31). |
| `enrich_citations` | `boolean` | no | Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag. |
| `exclude_categories` | `array` | no | Optional: list of category codes to exclude from results (e.g., ['q-bio', 'physics.bio-ph']). A bare parent code like 'q-bio' also excludes its subcategories ('q-bio.PE', etc.). Useful for narrowing polysemous keyword searches that pull in unrelated domains. Server-side cap: 20 entries. |
| `include_abstract` | `boolean` | no | Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed. |
| `limit` | `integer` | no | Maximum number of results to return (default: 10, max: 200) |
| `max_authors` | `integer` | no | Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors. |
| `partial_date_policy` | `string` | no | Optional: how papers whose first-available date is only known to partial precision (a year- or month-wide interval) match the date window. 'contained' (default): a paper matches only when its entire known interval fits inside the window — use when results will be presented as being in the window. 'overlap': a paper matches when its known interval intersects the window — use when missing a possibly-matching paper costs more than admitting an uncertain one. Papers with unknown dates are excluded under both policies. Under 'contained', when start_date is after a source's latest first-available date, warnings carries '<source> data available through <date>' for that source; results are unchanged. |
| `phrase_mode` | `boolean` | no | Optional: when true, the entire query is matched as a strict contiguous phrase (default: false). Use for polysemous multi-word terms where the tokens must appear adjacent in the abstract — e.g. 'nuclear cycle' as a phrase excludes biological-cycle and photonic-conversion hits where the two tokens only co-occur in unrelated contexts. Matching is stemmed English full-text matching, so inflected and hyphenated forms ('nuclear reactors', 'nuclear-reactor') count as hits. Single-token queries are unaffected. Pair with a category, exclude_categories, source, or date filter when the bag-of-tokens form would match a very broad pool — the server probes pool size and refuses the request with INVALID_REQUEST if the per-row phrase position-check would exhaust the FTS timeout. |
| `query` | `string` | yes | Keywords to search for (at most 1,000 characters) |
| `semantic_fallback` | `boolean` | no | Whether to fall back to semantic search when keyword search returns insufficient results (default: true). Set to false for faster responses when only keyword matches are needed. Ignored when ``author`` is set or ``phrase_mode`` applies to a multi-word query — those searches use the FTS-only path so that the constraint is honored. |
| `sort_by` | `string` | no | Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to search every source enabled in the user's account. Specify sources only when the user requests particular databases or the task requires source-specific results. Do not infer a source restriction from the research topic. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |
| `start_date` | `string` | no | Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01). |
| `strict_mode` | `string` | no | Optional: author match mode when ``author`` is set. 'prefix' (default, fast literal prefix match; a single-word input also matches as a trailing surname, so 'Vaswani' finds 'Ashish Vaswani', and a given name and surname also match 'Last, First' and added middle names or initials, so 'Jane Doe' finds 'Doe, Jane Q'), 'fuzzy' (intelligent name variant matching: initials, abbreviations, and name order variations; more accurate but slower), or 'exact' (fast, exact string match). Ignored when ``author`` is omitted. |

Sample parameters:

```json
{
  "author": "example author",
  "category": "example category",
  "end_date": "example end date",
  "enrich_citations": true,
  "exclude_categories": [
    "example exclude categorie"
  ],
  "include_abstract": true,
  "limit": 10,
  "max_authors": 20
}
```

Generated JSON parameter schema:

```json
{
  "author": {
    "description": "Optional: restrict results to papers with at least one author whose name matches. Pairs well with the keyword query for combined-filter questions like 'papers about supernovae written by author X'. Match strictness is controlled by ``strict_mode``.",
    "maxLength": 300,
    "type": "string"
  },
  "category": {
    "description": "Optional: category filter to limit results (e.g., cs.AI, astro-ph.HE)",
    "type": "string"
  },
  "end_date": {
    "description": "Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31).",
    "type": "string"
  },
  "enrich_citations": {
    "default": true,
    "description": "Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag.",
    "type": "boolean"
  },
  "exclude_categories": {
    "description": "Optional: list of category codes to exclude from results (e.g., ['q-bio', 'physics.bio-ph']). A bare parent code like 'q-bio' also excludes its subcategories ('q-bio.PE', etc.). Useful for narrowing polysemous keyword searches that pull in unrelated domains. Server-side cap: 20 entries.",
    "items": {
      "type": "string"
    },
    "maxItems": 20,
    "minItems": 1,
    "type": "array"
  },
  "include_abstract": {
    "default": true,
    "description": "Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed.",
    "type": "boolean"
  },
  "limit": {
    "default": 10,
    "description": "Maximum number of results to return (default: 10, max: 200)",
    "type": "integer"
  },
  "max_authors": {
    "default": 20,
    "description": "Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors.",
    "type": "integer"
  },
  "partial_date_policy": {
    "default": "contained",
    "description": "Optional: how papers whose first-available date is only known to partial precision (a year- or month-wide interval) match the date window. 'contained' (default): a paper matches only when its entire known interval fits inside the window — use when results will be presented as being in the window. 'overlap': a paper matches when its known interval intersects the window — use when missing a possibly-matching paper costs more than admitting an uncertain one. Papers with unknown dates are excluded under both policies. Under 'contained', when start_date is after a source's latest first-available date, warnings carries '<source> data available through <date>' for that source; results are unchanged.",
    "enum": [
      "contained",
      "overlap"
    ],
    "type": "string"
  },
  "phrase_mode": {
    "default": false,
    "description": "Optional: when true, the entire query is matched as a strict contiguous phrase (default: false). Use for polysemous multi-word terms where the tokens must appear adjacent in the abstract — e.g. 'nuclear cycle' as a phrase excludes biological-cycle and photonic-conversion hits where the two tokens only co-occur in unrelated contexts. Matching is stemmed English full-text matching, so inflected and hyphenated forms ('nuclear reactors', 'nuclear-reactor') count as hits. Single-token queries are unaffected. Pair with a category, exclude_categories, source, or date filter when the bag-of-tokens form would match a very broad pool — the server probes pool size and refuses the request with INVALID_REQUEST if the per-row phrase position-check would exhaust the FTS timeout.",
    "type": "boolean"
  },
  "query": {
    "description": "Keywords to search for (at most 1,000 characters)",
    "maxLength": 1000,
    "type": "string"
  },
  "semantic_fallback": {
    "default": true,
    "description": "Whether to fall back to semantic search when keyword search returns insufficient results (default: true). Set to false for faster responses when only keyword matches are needed. Ignored when ``author`` is set or ``phrase_mode`` applies to a multi-word query — those searches use the FTS-only path so that the constraint is honored.",
    "type": "boolean"
  },
  "sort_by": {
    "default": "relevance",
    "description": "Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations.",
    "enum": [
      "relevance",
      "citations"
    ],
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to search every source enabled in the user's account. Specify sources only when the user requests particular databases or the task requires source-specific results. Do not infer a source restriction from the research topic. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  },
  "start_date": {
    "description": "Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01).",
    "type": "string"
  },
  "strict_mode": {
    "default": "prefix",
    "description": "Optional: author match mode when ``author`` is set. 'prefix' (default, fast literal prefix match; a single-word input also matches as a trailing surname, so 'Vaswani' finds 'Ashish Vaswani', and a given name and surname also match 'Last, First' and added middle names or initials, so 'Jane Doe' finds 'Doe, Jane Q'), 'fuzzy' (intelligent name variant matching: initials, abbreviations, and name order variations; more accurate but slower), or 'exact' (fast, exact string match). Ignored when ``author`` is omitted.",
    "enum": [
      "fuzzy",
      "exact",
      "prefix"
    ],
    "type": "string"
  }
}
```

## `search_by_abstract_batch`

Action slug: `search-by-abstract-batch`

Price: `5` credits

Runs multiple abstract FTS queries in one call with deduplicated results and per-paper provenance Run 1..10 abstract keyword queries against the Valency corpus in a single SQL round-trip. Returns a single deduplicated set of papers — each row carries a ``matched_queries`` field listing which input queries hit it. Use this when a single research question spans several keyword variants (e.g. fuel cladding / uranium fuel / nuclear fuel cycle) and you want one combined answer with attribution rather than N separate result lists to merge by hand. NOTE: this endpoint is NOT a drop-in replacement for N separate ``search_by_abstract`` calls — it uses one shared recency-ordered candidate pool (no citation-weighted narrow path), so narrow historical canonicals can be downweighted and broad terms in mixed-breadth batches can crowd out narrower terms' older matches. When citation-weighted ranking matters for a narrow term, run that term through ``search_by_abstract`` directly. Tips: • running multiple related keyword searches against a single broad topic: Use this instead of N separate search_by_abstract calls when you want deduplicated results with matched_queries attribution. A single batch request is faster (one bitmap merge, one sort, one heap scan). Trade-off: the shared candidate pool is recency-ordered with no citation-weighted narrow path, so narrow historical canonicals and mixed-breadth batches can surface fewer old high-cite papers than the equivalent N solo search_by_abstract calls — fall back to solo calls when citation-weighted ranking on a narrow term matters. • quantifying coverage across a topic area: Papers are sorted by match breadth first (most input queries matched), then by best per-query ts_rank. The top results are the ones that hit the most variants — useful when estimating a unique-paper count for a domain across many keyword angles. • multi-word query terms are polysemous: Set phrase_mode=true so every batch query enforces strict phrase matching. Cuts off-topic hits across all variants in one go. • result includes truncated: true: More unique matches exist than the limit returned. Re-run with a larger limit, narrower per-query terms, or tighter filters.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `category` | `string` | no | Optional: category filter applied to every query in the batch |
| `end_date` | `string` | no | Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31). |
| `enrich_citations` | `boolean` | no | Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag. |
| `exclude_categories` | `array` | no | Optional: list of category codes to exclude (e.g., ['q-bio']). Same semantics as ``search_by_abstract``; applied to every query. |
| `include_abstract` | `boolean` | no | Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed. |
| `limit` | `integer` | no | Maximum unique papers to return (default: 50, max: 200) |
| `max_authors` | `integer` | no | Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors. |
| `partial_date_policy` | `string` | no | Optional: how papers whose first-available date is only known to partial precision (a year- or month-wide interval) match the date window. 'contained' (default): a paper matches only when its entire known interval fits inside the window — use when results will be presented as being in the window. 'overlap': a paper matches when its known interval intersects the window — use when missing a possibly-matching paper costs more than admitting an uncertain one. Papers with unknown dates are excluded under both policies. Under 'contained', when start_date is after a source's latest first-available date, warnings carries '<source> data available through <date>' for that source; results are unchanged. |
| `phrase_mode` | `boolean` | no | Optional: when true, the entire query is matched as a strict contiguous phrase (default: false). Use for polysemous multi-word terms where the tokens must appear adjacent in the abstract — e.g. 'nuclear cycle' as a phrase excludes biological-cycle and photonic-conversion hits where the two tokens only co-occur in unrelated contexts. Matching is stemmed English full-text matching, so inflected and hyphenated forms ('nuclear reactors', 'nuclear-reactor') count as hits. Single-token queries are unaffected. Pair with a category, exclude_categories, source, or date filter when the bag-of-tokens form would match a very broad pool — the server probes pool size and refuses the request with INVALID_REQUEST if the per-row phrase position-check would exhaust the FTS timeout. Applied to every query in the batch. |
| `queries` | `array` | yes | List of keyword queries to OR-match (1..10). Each entry is a standalone abstract-FTS query — papers matching any input query appear once in the result set with a ``matched_queries`` field listing which inputs hit them. Use this to collapse N related ``search_by_abstract`` calls into a single round-trip with built-in deduplication and provenance. Each entry is at most 500 characters. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to search every source enabled in the user's account. Specify sources only when the user requests particular databases or the task requires source-specific results. Do not infer a source restriction from the research topic. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |
| `start_date` | `string` | no | Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01). |

Sample parameters:

```json
{
  "category": "example category",
  "end_date": "example end date",
  "enrich_citations": true,
  "exclude_categories": [
    "example exclude categorie"
  ],
  "include_abstract": true,
  "limit": 50,
  "max_authors": 20,
  "partial_date_policy": "contained"
}
```

Generated JSON parameter schema:

```json
{
  "category": {
    "description": "Optional: category filter applied to every query in the batch",
    "type": "string"
  },
  "end_date": {
    "description": "Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31).",
    "type": "string"
  },
  "enrich_citations": {
    "default": true,
    "description": "Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag.",
    "type": "boolean"
  },
  "exclude_categories": {
    "description": "Optional: list of category codes to exclude (e.g., ['q-bio']). Same semantics as ``search_by_abstract``; applied to every query.",
    "items": {
      "type": "string"
    },
    "maxItems": 20,
    "minItems": 1,
    "type": "array"
  },
  "include_abstract": {
    "default": true,
    "description": "Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed.",
    "type": "boolean"
  },
  "limit": {
    "default": 50,
    "description": "Maximum unique papers to return (default: 50, max: 200)",
    "type": "integer"
  },
  "max_authors": {
    "default": 20,
    "description": "Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors.",
    "type": "integer"
  },
  "partial_date_policy": {
    "default": "contained",
    "description": "Optional: how papers whose first-available date is only known to partial precision (a year- or month-wide interval) match the date window. 'contained' (default): a paper matches only when its entire known interval fits inside the window — use when results will be presented as being in the window. 'overlap': a paper matches when its known interval intersects the window — use when missing a possibly-matching paper costs more than admitting an uncertain one. Papers with unknown dates are excluded under both policies. Under 'contained', when start_date is after a source's latest first-available date, warnings carries '<source> data available through <date>' for that source; results are unchanged.",
    "enum": [
      "contained",
      "overlap"
    ],
    "type": "string"
  },
  "phrase_mode": {
    "default": false,
    "description": "Optional: when true, the entire query is matched as a strict contiguous phrase (default: false). Use for polysemous multi-word terms where the tokens must appear adjacent in the abstract — e.g. 'nuclear cycle' as a phrase excludes biological-cycle and photonic-conversion hits where the two tokens only co-occur in unrelated contexts. Matching is stemmed English full-text matching, so inflected and hyphenated forms ('nuclear reactors', 'nuclear-reactor') count as hits. Single-token queries are unaffected. Pair with a category, exclude_categories, source, or date filter when the bag-of-tokens form would match a very broad pool — the server probes pool size and refuses the request with INVALID_REQUEST if the per-row phrase position-check would exhaust the FTS timeout. Applied to every query in the batch.",
    "type": "boolean"
  },
  "queries": {
    "description": "List of keyword queries to OR-match (1..10). Each entry is a standalone abstract-FTS query — papers matching any input query appear once in the result set with a ``matched_queries`` field listing which inputs hit them. Use this to collapse N related ``search_by_abstract`` calls into a single round-trip with built-in deduplication and provenance. Each entry is at most 500 characters.",
    "items": {
      "maxLength": 500,
      "type": "string"
    },
    "maxItems": 10,
    "minItems": 1,
    "type": "array"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to search every source enabled in the user's account. Specify sources only when the user requests particular databases or the task requires source-specific results. Do not infer a source restriction from the research topic. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  },
  "start_date": {
    "description": "Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01).",
    "type": "string"
  }
}
```

## `search_by_author`

Action slug: `search-by-author`

Price: `5` credits

Finds papers by author name (name matching only, no identity resolution) Retrieve publications by author name within the Valency corpus. Returns papers authored or co-authored by the specified researcher. With authors (two to five names) instead of author, require all names by default or at least one with author_mode 'any'. Excluded names disqualify a paper anywhere in its byline. Searches with authors or a non-empty excluded_authors list return the most cited papers first and use the same strict_mode for all names. With author alone, accepts both natural order ('Geoffrey Hinton') and 'Last, First' ('Hinton, Geoffrey'). For the 'Last, First' shape, when the first-pass query returns fewer than the requested limit, the tool additionally probes the swapped 'First Last' form so a single call can recover papers from sources that store names in natural order (e.g. arxiv). In the default 'prefix' mode, when the name as typed (and its swap) still fills fewer than the limit, a given name and surname also match the other byline order and bylines with middle names or initials added between them ('Jane Q. Doe' and 'Doe, Jane Q' for 'Jane Doe'); those papers come after the ones whose byline starts with the name as typed. IMPORTANT: This tool matches normalized author-name strings rather than researcher identities. It has NO identity resolution or disambiguation. Searching 'Vaswani' may return papers by multiple different researchers named Vaswani. For conceptual queries about researchers (e.g., 'who invented transformers'), use semantic_search_papers instead. Optionally filter by first-available date range (start_date/end_date): a paper matches only when its entire known first_available interval fits the window, and papers with unknown dates are excluded. Tips: • searching by last name only: No identity resolution - results may include multiple researchers with the same name. Use full name, check paper topics, or ask user to clarify which researcher they mean. • author name is common or ambiguous: Include first name or initial (e.g., 'J. Smith' or 'John Smith') for better precision. • author name came in 'Last, First' form (e.g. 'Hinton, Geoffrey'): Pass it through directly — the tool detects this shape and, when the first-pass query under-fills the requested limit, additionally probes the swapped 'First Last' form to top up results from sources that store names in natural order (e.g. arxiv). No need to manually rewrite to 'First Last'. 'Last, F.' (initial-only) inputs are not swapped in that pass; in the default 'prefix' mode they then also match 'F. Last' and PubMed's 'Last, F…' without the period ('Doe, J.' finds 'Doe, J' and 'Doe, John'). Multi-comma inputs like 'Doe, John, Jr.' are left alone. • choosing strict_mode: Default 'prefix' is fast and works well for structured names. Use 'fuzzy' for user-typed names when you need more tolerant matching. • author name came from structured data like a prior tool result: Use strict_mode='fuzzy' when the author name is user-typed or from natural language for more tolerant matching. The default 'prefix' is fast and works well for structured data or prior tool results. • looking for a researcher's full publication record: Researchers often publish across multiple sources. Omit sources to see their full publication profile across pubmed, arxiv, biorxiv, medrxiv, psyarxiv, chemrxiv, socarxiv, eartharxiv. • the user names two or more authors ('papers by Doe and Roe'): Pass every name in authors (two to five) in one call. The default finds joint papers, including those outside any one author's top results. Set author_mode='any' to find papers by at least one of the authors. If partial is true, matching papers may be missing. Try qualifying a common surname with a given name or initials. 'Prefix' matching is faster because 'fuzzy' looks up each name's spellings. • found a prolific author: Follow up with identify_research_domains to understand their research areas. • no results returned: Try variations of the name (the full given name instead of an initial, different transliterations). If using strict_mode='exact', switch to strict_mode='prefix' or 'fuzzy' to broaden matching.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `author` | `string` | no | Author name (partial matches accepted) |
| `author_mode` | `string` | no | Require all included names (default) or at least one included name. |
| `authors` | `array` | no | Two to five author names. By default every name must match. Use author_mode 'any' to require at least one. Results are most cited first and all names use strict_mode. Name different people: one author can match two overlapping names ('Doe' and 'J. Doe'). Not combined with hub_works_only. |
| `end_date` | `string` | no | Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31). |
| `enrich_citations` | `boolean` | no | Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag. |
| `excluded_authors` | `array` | no | Up to five names. Exclude papers with any of these names anywhere in the byline, using the same strict_mode as the included names. A name cannot be both included and excluded. Repeats and spellings of one name ('Doe, Jane' and 'Jane Doe') count once, and the included and excluded authors together may name at most five distinct names. |
| `hub_works_only` | `boolean` | no | Optional: when true, results are limited to papers published on Valency Hub: the Hub's own works and the arXiv papers the Hub hosts (default: false). |
| `include_abstract` | `boolean` | no | Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed. |
| `limit` | `integer` | no | Maximum number of results to return (default: 10, max: 200) |
| `max_authors` | `integer` | no | Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors. |
| `sort_by` | `string` | no | Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to search every source enabled in the user's account. Specify sources only when the user requests particular databases or the task requires source-specific results. Do not infer a source restriction from the research topic. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |
| `start_date` | `string` | no | Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01). |
| `strict_mode` | `string` | no | Match mode: 'prefix' (default, fast literal prefix match; a given name and surname also match 'Last, First' bylines and bylines with middle names or initials added between them, ranked after the name as typed), 'fuzzy' (intelligent name variant matching: initials, abbreviations, and name order variations; more accurate but slower), or 'exact' (fast, exact string match). Use 'fuzzy' for user-typed or natural-language names. |

Sample parameters:

```json
{
  "author": "example author",
  "author_mode": "all",
  "authors": [
    "example author"
  ],
  "end_date": "example end date",
  "enrich_citations": true,
  "excluded_authors": [
    "example excluded author"
  ],
  "hub_works_only": false,
  "include_abstract": true
}
```

Generated JSON parameter schema:

```json
{
  "author": {
    "description": "Author name (partial matches accepted)",
    "maxLength": 300,
    "type": "string"
  },
  "author_mode": {
    "description": "Require all included names (default) or at least one included name.",
    "enum": [
      "all",
      "any"
    ],
    "type": "string"
  },
  "authors": {
    "description": "Two to five author names. By default every name must match. Use author_mode 'any' to require at least one. Results are most cited first and all names use strict_mode. Name different people: one author can match two overlapping names ('Doe' and 'J. Doe'). Not combined with hub_works_only.",
    "items": {
      "maxLength": 300,
      "type": "string"
    },
    "maxItems": 5,
    "minItems": 2,
    "type": "array"
  },
  "end_date": {
    "description": "Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31).",
    "type": "string"
  },
  "enrich_citations": {
    "default": true,
    "description": "Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag.",
    "type": "boolean"
  },
  "excluded_authors": {
    "description": "Up to five names. Exclude papers with any of these names anywhere in the byline, using the same strict_mode as the included names. A name cannot be both included and excluded. Repeats and spellings of one name ('Doe, Jane' and 'Jane Doe') count once, and the included and excluded authors together may name at most five distinct names.",
    "items": {
      "maxLength": 300,
      "type": "string"
    },
    "maxItems": 5,
    "type": "array"
  },
  "hub_works_only": {
    "default": false,
    "description": "Optional: when true, results are limited to papers published on Valency Hub: the Hub's own works and the arXiv papers the Hub hosts (default: false).",
    "type": "boolean"
  },
  "include_abstract": {
    "default": true,
    "description": "Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed.",
    "type": "boolean"
  },
  "limit": {
    "default": 10,
    "description": "Maximum number of results to return (default: 10, max: 200)",
    "type": "integer"
  },
  "max_authors": {
    "default": 20,
    "description": "Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors.",
    "type": "integer"
  },
  "sort_by": {
    "default": "relevance",
    "description": "Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations.",
    "enum": [
      "relevance",
      "citations"
    ],
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to search every source enabled in the user's account. Specify sources only when the user requests particular databases or the task requires source-specific results. Do not infer a source restriction from the research topic. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  },
  "start_date": {
    "description": "Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01).",
    "type": "string"
  },
  "strict_mode": {
    "default": "prefix",
    "description": "Match mode: 'prefix' (default, fast literal prefix match; a given name and surname also match 'Last, First' bylines and bylines with middle names or initials added between them, ranked after the name as typed), 'fuzzy' (intelligent name variant matching: initials, abbreviations, and name order variations; more accurate but slower), or 'exact' (fast, exact string match). Use 'fuzzy' for user-typed or natural-language names.",
    "enum": [
      "fuzzy",
      "exact",
      "prefix"
    ],
    "type": "string"
  }
}
```

## `search_by_category`

Action slug: `search-by-category`

Price: `5` credits

Finds papers in a research domain (recency-ordered) Query the Valency corpus by research domain (e.g., 'cs.AI', 'math.GT', 'physics.astro-ph'). Returns papers within the specified category. NOTE: Recency uses first available date (newest first, unknowns last); the default sort_by='relevance' means this recency order. Recency is not relevance or impact; sort_by='citations' instead orders them by citation count. For important/influential papers, combine with semantic_search_papers or check citation counts. Tips: • unsure of category code: Use identify_research_domains first to discover available category codes. • exploring a broad domain: Use filter_by_categories with related codes (e.g., ['cs.AI', 'cs.LG', 'stat.ML'] for machine learning).

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `category` | `string` | yes | Category code (e.g., cs.AI, cs.LG, math.GT) |
| `enrich_citations` | `boolean` | no | Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag. |
| `include_abstract` | `boolean` | no | Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed. |
| `limit` | `integer` | no | Maximum number of results to return (default: 50, max: 200) |
| `max_authors` | `integer` | no | Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors. |
| `sort_by` | `string` | no | Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Naming sources speeds up the query via partition pruning. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |

Sample parameters:

```json
{
  "category": "example category",
  "enrich_citations": true,
  "include_abstract": true,
  "limit": 50,
  "max_authors": 20,
  "sort_by": "relevance",
  "sources": [
    "example source"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "category": {
    "description": "Category code (e.g., cs.AI, cs.LG, math.GT)",
    "type": "string"
  },
  "enrich_citations": {
    "default": true,
    "description": "Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag.",
    "type": "boolean"
  },
  "include_abstract": {
    "default": true,
    "description": "Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed.",
    "type": "boolean"
  },
  "limit": {
    "default": 50,
    "description": "Maximum number of results to return (default: 50, max: 200)",
    "type": "integer"
  },
  "max_authors": {
    "default": 20,
    "description": "Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors.",
    "type": "integer"
  },
  "sort_by": {
    "default": "relevance",
    "description": "Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations.",
    "enum": [
      "relevance",
      "citations"
    ],
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Naming sources speeds up the query via partition pruning. Omit to read every enabled source. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  }
}
```

## `search_by_comments`

Action slug: `search-by-comments`

Price: `5` credits

Searches the arxiv `comments` field for venue names, acceptance notes, and author notes Full-text search over the paper `comments` field (arxiv `arxiv:comments` / author notes, typically populated on arxiv and rarely elsewhere). Use this when you're looking for a RECENT or UPCOMING conference whose acceptance info only appears in comments (e.g. 'Accepted to ICRA 2026', 'CVPR 2026 camera ready', 'Under review at NeurIPS 2025'). This is the right tool for conferences that happen after the model's training cutoff, since their journal_ref is usually empty until months after acceptance. For broader topic searches, use search_by_abstract or semantic_search_papers instead. Tips: • looking for papers from a recent/upcoming conference: Prefer this over search_by_venue when the conference is recent. Conference acceptance notes ('Accepted to X', 'X 2026', 'accepted at X') are written into arxiv comments by authors but rarely propagated to journal_ref until long after publication. Pass the acronym and year together — e.g. query='ICRA 2026'. • the conference has no standard acronym / has multiple names: Use websearch syntax: 'ICRA OR "International Conference on Robotics"' returns papers matching either phrasing. • query returns too many unrelated results: Add a category filter (e.g. category='cs.RO' for robotics). The comments field also contains page counts, figure counts, and workshop notes — the category filter cuts those out quickly. • you want canonical venue results AND upcoming-conference results in one call: Call search_by_venue with include_comments=true instead of calling both tools separately. Use search_by_comments directly only when you KNOW the info is only in comments (e.g. upcoming-conference acceptance).

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `category` | `string` | no | Optional: category filter to narrow results |
| `end_date` | `string` | no | Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31). |
| `enrich_citations` | `boolean` | no | Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag. |
| `include_abstract` | `boolean` | no | Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed. |
| `limit` | `integer` | no | Maximum number of results to return (default: 20, max: 200) |
| `max_authors` | `integer` | no | Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors. |
| `partial_date_policy` | `string` | no | Optional: how papers whose first-available date is only known to partial precision (a year- or month-wide interval) match the date window. 'contained' (default): a paper matches only when its entire known interval fits inside the window — use when results will be presented as being in the window. 'overlap': a paper matches when its known interval intersects the window — use when missing a possibly-matching paper costs more than admitting an uncertain one. Papers with unknown dates are excluded under both policies. Under 'contained', when start_date is after a source's latest first-available date, warnings carries '<source> data available through <date>' for that source; results are unchanged. |
| `query` | `string` | yes | Websearch-style query against the arxiv `comments` field (e.g. 'ICRA 2026', '"CVPR 2026"', 'accepted NeurIPS'). Multi-word phrases can be quoted; terms can be combined with OR. At most 500 characters. |
| `sort_by` | `string` | no | Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to search every source enabled in the user's account. Specify sources only when the user requests particular databases or the task requires source-specific results. Do not infer a source restriction from the research topic. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |
| `start_date` | `string` | no | Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01). |

Sample parameters:

```json
{
  "category": "example category",
  "end_date": "example end date",
  "enrich_citations": true,
  "include_abstract": true,
  "limit": 20,
  "max_authors": 20,
  "partial_date_policy": "contained",
  "query": "example search query"
}
```

Generated JSON parameter schema:

```json
{
  "category": {
    "description": "Optional: category filter to narrow results",
    "type": "string"
  },
  "end_date": {
    "description": "Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31).",
    "type": "string"
  },
  "enrich_citations": {
    "default": true,
    "description": "Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag.",
    "type": "boolean"
  },
  "include_abstract": {
    "default": true,
    "description": "Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed.",
    "type": "boolean"
  },
  "limit": {
    "default": 20,
    "description": "Maximum number of results to return (default: 20, max: 200)",
    "type": "integer"
  },
  "max_authors": {
    "default": 20,
    "description": "Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors.",
    "type": "integer"
  },
  "partial_date_policy": {
    "default": "contained",
    "description": "Optional: how papers whose first-available date is only known to partial precision (a year- or month-wide interval) match the date window. 'contained' (default): a paper matches only when its entire known interval fits inside the window — use when results will be presented as being in the window. 'overlap': a paper matches when its known interval intersects the window — use when missing a possibly-matching paper costs more than admitting an uncertain one. Papers with unknown dates are excluded under both policies. Under 'contained', when start_date is after a source's latest first-available date, warnings carries '<source> data available through <date>' for that source; results are unchanged.",
    "enum": [
      "contained",
      "overlap"
    ],
    "type": "string"
  },
  "query": {
    "description": "Websearch-style query against the arxiv `comments` field (e.g. 'ICRA 2026', '\"CVPR 2026\"', 'accepted NeurIPS'). Multi-word phrases can be quoted; terms can be combined with OR. At most 500 characters.",
    "maxLength": 500,
    "type": "string"
  },
  "sort_by": {
    "default": "relevance",
    "description": "Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations.",
    "enum": [
      "relevance",
      "citations"
    ],
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to search every source enabled in the user's account. Specify sources only when the user requests particular databases or the task requires source-specific results. Do not infer a source restriction from the research topic. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  },
  "start_date": {
    "description": "Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01).",
    "type": "string"
  }
}
```

## `search_by_title`

Action slug: `search-by-title`

Price: `5` credits

Finds academic papers by title keywords Query the Valency corpus by title keywords. Returns papers with matching titles. Optionally filter by date range. For known exact titles, this tool finds them quickly. For conceptual queries, use semantic_search_papers instead. relevance_score is positional (1.0 for the first row down to 0.5 for the last); match_quality grades the text match of each full-text row. Tips: • searching for specific papers: Use distinctive title words; avoid generic terms like 'study', 'analysis', or 'review'. • too many results returned: Add date filters (start_date, end_date) to narrow the temporal scope. • searching for topics that span life sciences and computational fields: Omit sources to discover papers across all sources (pubmed, arxiv, biorxiv, medrxiv, psyarxiv, chemrxiv, socarxiv, eartharxiv). Topics like computational biology, bioinformatics, and drug discovery often have papers on multiple sources. • found relevant papers: Use search_by_author with paper authors to find related work by the same researchers. • user knows both a topic AND an author (e.g. 'supernova papers by Nugent'): Pass both ``query`` and ``author`` in the same call instead of running separate title and author searches. This filters at the SQL level so all matching papers are returned, not just the top N from a title-only search.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `author` | `string` | no | Optional: restrict results to papers with at least one author whose name matches. Pairs well with the keyword query for combined-filter questions like 'papers about supernovae written by author X'. Match strictness is controlled by ``strict_mode``. |
| `category` | `string` | no | Optional: category filter (e.g., 'astro-ph', 'cs.AI'). A bare parent code ('astro-ph') also matches its subcategories ('astro-ph.HE' etc.); a dotted code matches only that subcategory. |
| `end_date` | `string` | no | Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31). |
| `enrich_citations` | `boolean` | no | Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag. |
| `hub_works_only` | `boolean` | no | Optional: when true, results are limited to papers published on Valency Hub: the Hub's own works and the arXiv papers the Hub hosts (default: false). |
| `include_abstract` | `boolean` | no | Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed. |
| `limit` | `integer` | no | Maximum number of results to return (default: 10, max: 200) |
| `max_authors` | `integer` | no | Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors. |
| `partial_date_policy` | `string` | no | Optional: how papers whose first-available date is only known to partial precision (a year- or month-wide interval) match the date window. 'contained' (default): a paper matches only when its entire known interval fits inside the window — use when results will be presented as being in the window. 'overlap': a paper matches when its known interval intersects the window — use when missing a possibly-matching paper costs more than admitting an uncertain one. Papers with unknown dates are excluded under both policies. Under 'contained', when start_date is after a source's latest first-available date, warnings carries '<source> data available through <date>' for that source; results are unchanged. |
| `query` | `string` | yes | Keywords to search for (at most 1,000 characters) |
| `semantic_fallback` | `boolean` | no | Whether to fall back to semantic search when keyword search returns insufficient results (default: true). Set to false for faster responses when only keyword matches are needed. Ignored when ``author`` or ``category`` is set — combined-filter searches use the FTS-only path so that filters are honored. |
| `sort_by` | `string` | no | Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to search every source enabled in the user's account. Specify sources only when the user requests particular databases or the task requires source-specific results. Do not infer a source restriction from the research topic. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |
| `start_date` | `string` | no | Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01). |
| `strict_mode` | `string` | no | Optional: author match mode when ``author`` is set. 'prefix' (default, fast literal prefix match; a single-word input also matches as a trailing surname, so 'Vaswani' finds 'Ashish Vaswani', and a given name and surname also match 'Last, First' and added middle names or initials, so 'Jane Doe' finds 'Doe, Jane Q'), 'fuzzy' (intelligent name variant matching: initials, abbreviations, and name order variations; more accurate but slower), or 'exact' (fast, exact string match). Ignored when ``author`` is omitted. |

Sample parameters:

```json
{
  "author": "example author",
  "category": "example category",
  "end_date": "example end date",
  "enrich_citations": true,
  "hub_works_only": false,
  "include_abstract": true,
  "limit": 10,
  "max_authors": 20
}
```

Generated JSON parameter schema:

```json
{
  "author": {
    "description": "Optional: restrict results to papers with at least one author whose name matches. Pairs well with the keyword query for combined-filter questions like 'papers about supernovae written by author X'. Match strictness is controlled by ``strict_mode``.",
    "maxLength": 300,
    "type": "string"
  },
  "category": {
    "description": "Optional: category filter (e.g., 'astro-ph', 'cs.AI'). A bare parent code ('astro-ph') also matches its subcategories ('astro-ph.HE' etc.); a dotted code matches only that subcategory.",
    "type": "string"
  },
  "end_date": {
    "description": "Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31).",
    "type": "string"
  },
  "enrich_citations": {
    "default": true,
    "description": "Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag.",
    "type": "boolean"
  },
  "hub_works_only": {
    "default": false,
    "description": "Optional: when true, results are limited to papers published on Valency Hub: the Hub's own works and the arXiv papers the Hub hosts (default: false).",
    "type": "boolean"
  },
  "include_abstract": {
    "default": true,
    "description": "Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed.",
    "type": "boolean"
  },
  "limit": {
    "default": 10,
    "description": "Maximum number of results to return (default: 10, max: 200)",
    "type": "integer"
  },
  "max_authors": {
    "default": 20,
    "description": "Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors.",
    "type": "integer"
  },
  "partial_date_policy": {
    "default": "contained",
    "description": "Optional: how papers whose first-available date is only known to partial precision (a year- or month-wide interval) match the date window. 'contained' (default): a paper matches only when its entire known interval fits inside the window — use when results will be presented as being in the window. 'overlap': a paper matches when its known interval intersects the window — use when missing a possibly-matching paper costs more than admitting an uncertain one. Papers with unknown dates are excluded under both policies. Under 'contained', when start_date is after a source's latest first-available date, warnings carries '<source> data available through <date>' for that source; results are unchanged.",
    "enum": [
      "contained",
      "overlap"
    ],
    "type": "string"
  },
  "query": {
    "description": "Keywords to search for (at most 1,000 characters)",
    "maxLength": 1000,
    "type": "string"
  },
  "semantic_fallback": {
    "default": true,
    "description": "Whether to fall back to semantic search when keyword search returns insufficient results (default: true). Set to false for faster responses when only keyword matches are needed. Ignored when ``author`` or ``category`` is set — combined-filter searches use the FTS-only path so that filters are honored.",
    "type": "boolean"
  },
  "sort_by": {
    "default": "relevance",
    "description": "Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations.",
    "enum": [
      "relevance",
      "citations"
    ],
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to search every source enabled in the user's account. Specify sources only when the user requests particular databases or the task requires source-specific results. Do not infer a source restriction from the research topic. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  },
  "start_date": {
    "description": "Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01).",
    "type": "string"
  },
  "strict_mode": {
    "default": "prefix",
    "description": "Optional: author match mode when ``author`` is set. 'prefix' (default, fast literal prefix match; a single-word input also matches as a trailing surname, so 'Vaswani' finds 'Ashish Vaswani', and a given name and surname also match 'Last, First' and added middle names or initials, so 'Jane Doe' finds 'Doe, Jane Q'), 'fuzzy' (intelligent name variant matching: initials, abbreviations, and name order variations; more accurate but slower), or 'exact' (fast, exact string match). Ignored when ``author`` is omitted.",
    "enum": [
      "fuzzy",
      "exact",
      "prefix"
    ],
    "type": "string"
  }
}
```

## `search_by_venue`

Action slug: `search-by-venue`

Price: `5` credits

Searches papers by publication venue — the journal or conference a paper was published in Find papers published in a specific journal or conference — their publication venue. Search papers by publication venue using the journal_ref field. Finds papers published in specific journals or conferences. Accepts a single venue string or a list of synonyms (e.g. ['ICRA', 'International Conference on Robotics and Automation']) to OR-match across the acronym and the full conference title. Use include_comments=true to ALSO match the arxiv comments field — essential for RECENT conferences whose acceptance notes live only there. Most published journal articles carry a journal_ref; many preprints do not, so a miss does not mean the corpus lacks the venue. Journal articles usually spell out the full journal name, preprints often abbreviate it: pass both (e.g. ['Journal of Rheology', 'J. Rheol.']). Among the most recent matches, papers whose journal_ref names the venue exactly rank first, then names that start with it, then the rest (e.g. 'Macromolecules' before 'Biomacromolecules'), unless sort_by='citations' or include_comments=true. Tips: • looking for papers published in / appearing in a specific journal or conference (e.g. 'papers in Nature', 'NeurIPS papers', 'published in MNRAS'): Pass the journal or conference name as venue. This is the right tool when the user names a publication venue rather than a topic or author. • searching for conference papers: Use short venue names like 'NeurIPS', 'Nature', 'Physical Review' for best results. • a conference goes by both an acronym and a long name: Pass venue as a list of synonyms to OR-match, e.g. ['ICRA', 'International Conference on Robotics and Automation']. This catches papers whose journal_ref uses one spelling while others use the other. • searching for a RECENT or UPCOMING conference (papers accepted but not yet published): Set include_comments=true. Acceptance info for upcoming conferences (e.g. 'Accepted to ICRA 2026') typically lives only in the arxiv comments field — journal_ref is usually empty until camera-ready. If this returns nothing, call search_by_comments directly: it skips the journal_ref branch entirely, which is the right default when you only expect comment-field matches. • too many results: Add a category filter to narrow results to a specific research domain. • searching for topical papers within a venue: Use the query parameter to filter by abstract content (e.g., venue='MNRAS', query='machine learning transient'). Results are ranked by venue-name match, then by relevance instead of recency; by relevance alone with include_comments=true, by citation count with sort_by='citations'.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `category` | `string` | no | Optional: category filter to narrow results |
| `enrich_citations` | `boolean` | no | Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag. |
| `include_abstract` | `boolean` | no | Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed. |
| `include_comments` | `boolean` | no | If true, also match the venue pattern against the arxiv `comments` field via full-text search. Turn this on when looking for a RECENT conference whose papers may have been accepted but not yet published — acceptance notes like 'Accepted to ICRA 2026' typically live only in comments. Off by default to keep results venue-pure (matches on journal_ref only). |
| `limit` | `integer` | no | Maximum number of results to return (default: 20, max: 200) |
| `max_authors` | `integer` | no | Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors. |
| `query` | `string` | no | Optional: keyword query to filter results by abstract content (e.g., 'machine learning transient'), at most 500 characters |
| `sort_by` | `string` | no | Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to search every source enabled in the user's account. Specify sources only when the user requests particular databases or the task requires source-specific results. Do not infer a source restriction from the research topic. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |
| `venue` | `value` | yes | Venue name or pattern (e.g. 'Nature', 'NeurIPS', 'Physical Review'), OR a list of patterns to OR-match — useful for conferences that are known by both an acronym and a full title, e.g. ['ICRA', 'International Conference on Robotics and Automation']. |

Sample parameters:

```json
{
  "category": "example category",
  "enrich_citations": true,
  "include_abstract": true,
  "include_comments": false,
  "limit": 20,
  "max_authors": 20,
  "query": "example search query",
  "sort_by": "relevance"
}
```

Generated JSON parameter schema:

```json
{
  "category": {
    "description": "Optional: category filter to narrow results",
    "type": "string"
  },
  "enrich_citations": {
    "default": true,
    "description": "Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag.",
    "type": "boolean"
  },
  "include_abstract": {
    "default": true,
    "description": "Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed.",
    "type": "boolean"
  },
  "include_comments": {
    "default": false,
    "description": "If true, also match the venue pattern against the arxiv `comments` field via full-text search. Turn this on when looking for a RECENT conference whose papers may have been accepted but not yet published — acceptance notes like 'Accepted to ICRA 2026' typically live only in comments. Off by default to keep results venue-pure (matches on journal_ref only).",
    "type": "boolean"
  },
  "limit": {
    "default": 20,
    "description": "Maximum number of results to return (default: 20, max: 200)",
    "type": "integer"
  },
  "max_authors": {
    "default": 20,
    "description": "Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors.",
    "type": "integer"
  },
  "query": {
    "description": "Optional: keyword query to filter results by abstract content (e.g., 'machine learning transient'), at most 500 characters",
    "maxLength": 500,
    "type": "string"
  },
  "sort_by": {
    "default": "relevance",
    "description": "Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations.",
    "enum": [
      "relevance",
      "citations"
    ],
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to search every source enabled in the user's account. Specify sources only when the user requests particular databases or the task requires source-specific results. Do not infer a source restriction from the research topic. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  },
  "venue": {
    "anyOf": [
      {
        "maxLength": 500,
        "type": "string"
      },
      {
        "items": {
          "maxLength": 500,
          "type": "string"
        },
        "maxItems": 10,
        "minItems": 1,
        "type": "array"
      }
    ],
    "description": "Venue name or pattern (e.g. 'Nature', 'NeurIPS', 'Physical Review'), OR a list of patterns to OR-match — useful for conferences that are known by both an acronym and a full title, e.g. ['ICRA', 'International Conference on Robotics and Automation']."
  }
}
```

## `search_cross_category`

Action slug: `search-cross-category`

Price: `5` credits

Searches abstracts across multiple categories simultaneously Search for papers across multiple research categories at once. Useful for cross-domain research discovery where relevant papers may be categorized in unexpected domains (e.g., quantum computing papers about finance may be in quant-ph rather than q-fin). Note: category codes are source-specific. arxiv uses dotted codes (cs.LG, q-bio.QM, quant-ph); biorxiv and medrxiv use plain-English labels (biorxiv 'genetics', 'cell biology'; medrxiv 'infectious diseases'); the OSF providers (socarxiv/psyarxiv/eartharxiv) use bepress Title-Case discipline labels (e.g. 'Sociology'); chemrxiv stores no categories, so it never matches. To search across multiple sources, include category codes from each source's vocabulary in the same list, or use semantic_search_papers without a category filter for true cross-corpus reach. Tips: • searching for cross-domain research: Use this when a topic spans multiple fields. For example, quantum finance papers may be in quant-ph, q-fin.CP, or q-fin.ST.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `categories` | `array` | yes | List of category codes to search across (e.g., ['q-fin.CP', 'quant-ph']) |
| `enrich_citations` | `boolean` | no | Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag. |
| `include_abstract` | `boolean` | no | Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed. |
| `limit` | `integer` | no | Maximum number of results to return (default: 20, max: 200) |
| `max_authors` | `integer` | no | Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors. |
| `query` | `string` | yes | Keywords to search for in abstracts (at most 500 characters) |
| `sort_by` | `string` | no | Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to search every source enabled in the user's account. Specify sources only when the user requests particular databases or the task requires source-specific results. Do not infer a source restriction from the research topic. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |

Sample parameters:

```json
{
  "categories": [
    "example categorie"
  ],
  "enrich_citations": true,
  "include_abstract": true,
  "limit": 20,
  "max_authors": 20,
  "query": "example search query",
  "sort_by": "relevance",
  "sources": [
    "example source"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "categories": {
    "description": "List of category codes to search across (e.g., ['q-fin.CP', 'quant-ph'])",
    "items": {
      "type": "string"
    },
    "maxItems": 20,
    "minItems": 1,
    "type": "array"
  },
  "enrich_citations": {
    "default": true,
    "description": "Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag.",
    "type": "boolean"
  },
  "include_abstract": {
    "default": true,
    "description": "Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed.",
    "type": "boolean"
  },
  "limit": {
    "default": 20,
    "description": "Maximum number of results to return (default: 20, max: 200)",
    "type": "integer"
  },
  "max_authors": {
    "default": 20,
    "description": "Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors.",
    "type": "integer"
  },
  "query": {
    "description": "Keywords to search for in abstracts (at most 500 characters)",
    "maxLength": 500,
    "type": "string"
  },
  "sort_by": {
    "default": "relevance",
    "description": "Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations.",
    "enum": [
      "relevance",
      "citations"
    ],
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to search every source enabled in the user's account. Specify sources only when the user requests particular databases or the task requires source-specific results. Do not infer a source restriction from the research topic. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  }
}
```

## `semantic_search_papers`

Action slug: `semantic-search-papers`

Price: `5` credits

Searches papers by semantic meaning using AI embeddings Find papers conceptually similar to your query using AI embeddings. Unlike keyword search, this understands meaning - 'neural network image recognition' finds papers about 'convolutional deep learning for visual classification'. Returns confidence level indicating match quality. Note: the optional category filter is source-specific. arxiv uses dotted codes (cs.LG, q-bio.QM); biorxiv and medrxiv use plain-English labels (biorxiv 'genetics', medrxiv 'infectious diseases'); the OSF providers (socarxiv/psyarxiv/eartharxiv) use bepress Title-Case discipline labels (e.g. 'Sociology'); chemrxiv stores no categories, so a category filter never matches it. Passing an arxiv category code while omitting source still restricts results to arxiv; omit the category filter (and source) for true cross-corpus reach. Tips: • searching for concepts or research areas: Use natural language descriptions rather than keyword lists. 'papers about making language models smaller and faster' works better than 'LLM compression distillation'. • searching across large corpus: Start with sources omitted for topic and related-work discovery. A sources list excludes papers from every other source. Do not add one solely to make the query faster. • getting ambiguous_match confidence: Multiple papers have similar relevance. Add more specific terms to your query. • found a highly relevant paper: Use find_similar_papers with that paper's ID to discover related work. • looking for papers on a topic by a specific author: Pass the topic as query and the name as author. Every one of the author's papers is ranked by topic, which intersecting search_by_author with an unfiltered semantic search does not do. When the response has partial: true, give a fuller name or narrow the date window or sources. • needing strict phrase semantics on a multi-word query: phrase_mode here only sharpens the BM25 reranking (5% of the score). For strict phrase filtering of the result set, prefer search_by_abstract with phrase_mode=true.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `author` | `string` | no | Optional: rank only papers with at least one author whose name matches, by topic. Use it for 'papers about X by author Y'. Matching is name-string only, with no identity resolution, controlled by ``author_strict_mode``. Up to 50,000 matching author entries, every one of the author's papers in the sources and date window is compared with the query and the nearest are ranked. Above that the response carries ``partial: true`` and a warning, because some may be missed. |
| `author_strict_mode` | `string` | no | Optional: how ``author`` matches; the same values and default as search_by_author's ``strict_mode``. 'prefix' (default, fast literal prefix match; a single-word input also matches as a trailing surname, so 'Doe' finds 'Jane Doe', and a given name and surname also match 'Last, First' and added middle names or initials, so 'Jane Doe' finds 'Doe, Jane Q'), 'fuzzy' (name variants: initials, abbreviations and name order; slower), or 'exact'. A single word under 3 characters is always matched exactly. Ignored when ``author`` is omitted. |
| `category` | `string` | no | Optional category filter to limit results (e.g., cs.AI, cs.LG, math.GT) |
| `end_date` | `string` | no | Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31). |
| `enrich_citations` | `boolean` | no | Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag. |
| `hub_works_only` | `boolean` | no | Optional: when true, results are limited to papers published on Valency Hub: the Hub's own works and the arXiv papers the Hub hosts (default: false). |
| `include_abstract` | `boolean` | no | Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed. |
| `limit` | `integer` | no | Maximum number of results to return (default: 20, max: 100) |
| `max_authors` | `integer` | no | Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors. |
| `partial_date_policy` | `string` | no | Optional: how papers whose first-available date is only known to partial precision (a year- or month-wide interval) match the date window. 'contained' (default): a paper matches only when its entire known interval fits inside the window — use when results will be presented as being in the window. 'overlap': a paper matches when its known interval intersects the window — use when missing a possibly-matching paper costs more than admitting an uncertain one. Papers with unknown dates are excluded under both policies. Under 'contained', when start_date is after a source's latest first-available date, warnings carries '<source> data available through <date>' for that source; results are unchanged. |
| `phrase_mode` | `boolean` | no | Optional: when true, the BM25 reranking component (5% of the hybrid score) treats the query as a strict phrase. The 70% semantic component is unchanged — vector embeddings have no notion of phrase adjacency — so this only sharpens lexical tiebreaking. For strict phrase filtering of the primary result set, prefer search_by_abstract with phrase_mode=true. |
| `query` | `string` | yes | Natural language search query describing the research topic or concept (at most 5,000 characters) |
| `sort_by` | `string` | no | Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations. |
| `sources` | `array` | no | Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to search every source enabled in the user's account. Specify sources only when the user requests particular databases or the task requires source-specific results. Do not infer a source restriction from the research topic. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor. |
| `start_date` | `string` | no | Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01). |

Sample parameters:

```json
{
  "author": "example author",
  "author_strict_mode": "prefix",
  "category": "example category",
  "end_date": "example end date",
  "enrich_citations": true,
  "hub_works_only": false,
  "include_abstract": true,
  "limit": 20
}
```

Generated JSON parameter schema:

```json
{
  "author": {
    "description": "Optional: rank only papers with at least one author whose name matches, by topic. Use it for 'papers about X by author Y'. Matching is name-string only, with no identity resolution, controlled by ``author_strict_mode``. Up to 50,000 matching author entries, every one of the author's papers in the sources and date window is compared with the query and the nearest are ranked. Above that the response carries ``partial: true`` and a warning, because some may be missed.",
    "maxLength": 300,
    "type": "string"
  },
  "author_strict_mode": {
    "default": "prefix",
    "description": "Optional: how ``author`` matches; the same values and default as search_by_author's ``strict_mode``. 'prefix' (default, fast literal prefix match; a single-word input also matches as a trailing surname, so 'Doe' finds 'Jane Doe', and a given name and surname also match 'Last, First' and added middle names or initials, so 'Jane Doe' finds 'Doe, Jane Q'), 'fuzzy' (name variants: initials, abbreviations and name order; slower), or 'exact'. A single word under 3 characters is always matched exactly. Ignored when ``author`` is omitted.",
    "enum": [
      "fuzzy",
      "exact",
      "prefix"
    ],
    "type": "string"
  },
  "category": {
    "description": "Optional category filter to limit results (e.g., cs.AI, cs.LG, math.GT)",
    "type": "string"
  },
  "end_date": {
    "description": "Optional: End date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the end of their calendar interval ('2013' filters through 2013-12-31; '2013-07' through 2013-07-31).",
    "type": "string"
  },
  "enrich_citations": {
    "default": true,
    "description": "Whether to fetch citation counts for each result (default: true — adds a citation_count field, usually populated from the local cache). The value may still be null when no upstream count is available for the paper or the cache row is cold. Pass false to skip the enrichment step when citation counts aren't needed. For tools that accept sort_by, enrichment is forced on automatically when sort_by='citations' regardless of this flag.",
    "type": "boolean"
  },
  "hub_works_only": {
    "default": false,
    "description": "Optional: when true, results are limited to papers published on Valency Hub: the Hub's own works and the arXiv papers the Hub hosts (default: false).",
    "type": "boolean"
  },
  "include_abstract": {
    "default": true,
    "description": "Whether to include paper abstracts in results (default: true). Set to false to omit abstracts and reduce response size. Most useful for initial triage when only titles and IDs are needed.",
    "type": "boolean"
  },
  "limit": {
    "default": 20,
    "description": "Maximum number of results to return (default: 20, max: 100)",
    "type": "integer"
  },
  "max_authors": {
    "default": 20,
    "description": "Maximum number of authors to return per paper (default: 20, max: 500). Author lists longer than this value are truncated and 'authors_truncated': true and 'total_authors': N are added to the paper object. Set to a higher value to see more authors. Mega-collaboration papers (e.g., LIGO) can have 1000+ authors.",
    "type": "integer"
  },
  "partial_date_policy": {
    "default": "contained",
    "description": "Optional: how papers whose first-available date is only known to partial precision (a year- or month-wide interval) match the date window. 'contained' (default): a paper matches only when its entire known interval fits inside the window — use when results will be presented as being in the window. 'overlap': a paper matches when its known interval intersects the window — use when missing a possibly-matching paper costs more than admitting an uncertain one. Papers with unknown dates are excluded under both policies. Under 'contained', when start_date is after a source's latest first-available date, warnings carries '<source> data available through <date>' for that source; results are unchanged.",
    "enum": [
      "contained",
      "overlap"
    ],
    "type": "string"
  },
  "phrase_mode": {
    "default": false,
    "description": "Optional: when true, the BM25 reranking component (5% of the hybrid score) treats the query as a strict phrase. The 70% semantic component is unchanged — vector embeddings have no notion of phrase adjacency — so this only sharpens lexical tiebreaking. For strict phrase filtering of the primary result set, prefer search_by_abstract with phrase_mode=true.",
    "type": "boolean"
  },
  "query": {
    "description": "Natural language search query describing the research topic or concept (at most 5,000 characters)",
    "maxLength": 5000,
    "type": "string"
  },
  "sort_by": {
    "default": "relevance",
    "description": "Sort order for results. 'relevance' (default) orders by search relevance on query tools; on search_by_category, filter_by_categories and filter_by_date_range it means recency (newest first-available date first). 'citations' orders by citation count descending (most-cited first). Papers without citation data appear last when sorting by citations.",
    "enum": [
      "relevance",
      "citations"
    ],
    "type": "string"
  },
  "sources": {
    "description": "Corpus sources to read, as list_sources names them (e.g., 'pubmed', 'arxiv', 'biorxiv', 'medrxiv', 'psyarxiv', 'chemrxiv', 'socarxiv', 'eartharxiv'). Omit to search every source enabled in the user's account. Specify sources only when the user requests particular databases or the task requires source-specific results. Do not infer a source restriction from the research topic. An empty list is the same as omitting it: every source enabled for the account. An unknown name is an error; a name turned off for the account, or one list_sources does not list for it, is left out and named in `warnings`. When list_sources returns `collections`, a collection's source (collection:<id>) reads only that collection's papers; it cannot be mixed with corpus sources. To find a collection not in that list, or to turn a pasted collection link or slug into its collection:<id>, call list_sources with collection_query (and collection_scope 'public' for published and curated collections); page on with collection_cursor.",
    "items": {
      "maxLength": 64,
      "type": "string"
    },
    "maxItems": 16,
    "type": "array"
  },
  "start_date": {
    "description": "Optional: Start date as YYYY, YYYY-MM, or YYYY-MM-DD. Reduced-precision values expand to the start of their calendar interval ('2013' filters from 2013-01-01; '2013-07' from 2013-07-01).",
    "type": "string"
  }
}
```
