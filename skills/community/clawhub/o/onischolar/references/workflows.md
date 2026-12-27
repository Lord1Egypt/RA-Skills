# Research workflows

Step-by-step procedures for evidence-based literature work. Each assumes the SKILL.md Connect steps have passed. Command details are in [cli.md](cli.md); citation rendering is in [citations.md](citations.md).

Examples use these real papers:

| Paper | Identifier |
| --- | --- |
| LeCun, Bengio, Hinton. Deep learning. *Nature* 521, 436–444 (2015) | DOI `10.1038/nature14539` |
| Vaswani et al. Attention Is All You Need. NeurIPS 2017 | arXiv `1706.03762` |
| Roediger, Karpicke. Test-enhanced learning. *Psychological Science* 17(3), 249–255 (2006) | DOI `10.1111/j.1467-9280.2006.01693.x` |
| Goodfellow, Bengio, Courville. *Deep Learning*. MIT Press (2016) | ISBN `9780262035613` |

`<id>` stands for a paper id taken from command output.

## 1. Literature review with page-level evidence

### 1.1 Scope the question

Write down the research question, the decision it supports, the time range, the publication types, and inclusion and exclusion criteria. Ask the user only about choices that would change the evidence set.

If the user wants a plan only, deliver: question and scope, time range, sources and publication types, concepts and draft search strings, inclusion and exclusion criteria, screening steps, extraction fields, quality appraisal, synthesis method, stopping rule. Mark it **not executed**.

### 1.2 Search the library first

```bash
oni search "retrieval practice" --limit 20 --json
oni search "testing effect" --limit 20 --json
oni papers list --query "Karpicke" --limit 50 --json
```

- Run 2–4 synonym queries. If the library may hold Chinese papers, also search in Chinese.
- Screen candidates with `oni papers abstract <id>`. Snippets and abstracts are for screening, not page evidence.
- Note the DOI, arXiv id, PMID or ISBN of every paper already present so new imports do not duplicate them.

### 1.3 Discover on the web and import

Use your own web search to find primary sources: journal articles, published proceedings, publisher pages, reputable preprint servers. Prefer records with a stable identifier.

```bash
oni add 10.1111/j.1467-9280.2006.01693.x 10.1038/nature14539 --json
```

For more than a few, write identifiers to a temp file and import in batches of 20–50:

```bash
oni add --stdin --json < "$TMPDIR/ids-batch-1.txt"
```

Check every `data.results[]` entry: keep `itemId` for `created`, and for `skipped`, where it is the paper already saved; list each `failed` identifier and its `error` in the final report after one corrected retry. A DOI saved just now carries the DOI as its title until Desktop fills in the record in the background; confirm `title` and `author` with `oni papers get <id>` before rendering its reference ([troubleshooting.md](troubleshooting.md#a-new-papers-title-is-its-doi)).

For local files the user provides:

```bash
oni import "/absolute/path/paper.pdf" --json
oni import "/absolute/path/references.bib" --json
```

After a PDF import, confirm title, authors, year and DOI with `oni papers get <id> --json` (fixes in [troubleshooting.md](troubleshooting.md#wrong-or-incomplete-metadata-after-a-pdf-import)). For papers without a PDF, try `oni pdf find <id>`.

### 1.4 Read and extract evidence

```bash
oni papers read <id> --json
oni papers annotations <id> --limit 20 --json
oni papers text <id> --max-pages 20 --json
```

1. Read the paper file first. The user's notes and highlights show what they care about, and a highlight's page is valid page evidence.
2. Start long papers with `--max-pages 20` to find the methods and results, then raise the limit if needed.
3. When there is no PDF (`hasPdf: false`, `NO_PDF`), or the PDF has no text layer, label that paper's findings abstract-only or metadata-only. A partial last page, a busy extractor and an unreadable file each need a different step: [troubleshooting.md](troubleshooting.md#papers-text-gives-less-than-the-whole-pdf).

For each important claim record: the claim in your own words, paper id and identifier, page or `page n/a` label, a short quote or faithful paraphrase, design and sample, limitations or contrary results, confidence, and evidence type (full text, abstract only, inference). Keep quotes short.

### 1.5 Write evidence back to the library

Find the file with `oni papers path <id>`. Append to the body; keep the user's text, quotes and highlight blocks as they are. If a section for the same question exists, add to it. A suggested block:

```markdown
## Research evidence: <research question>

- Claim: <what this paper supports, in your words>
- Evidence: <short paraphrase or quote> [p. N] | [page n/a — abstract-only | metadata-only]
- Method/context: <design, sample, dataset, comparison>
- Limitations: <limits or conflicting results>
- Confidence: <high | medium | low> — <reason>
- Provenance: OniScholar item `<id>`; <DOI/arXiv/PMID/ISBN>; full text | abstract only
```

Add topic tags by appending to the `tags:` list in the frontmatter, or with `oni tags add <id> <tag>...`.

### 1.6 Synthesize and report

The final answer contains:

1. The answer to the research question.
2. Findings grouped as: supported by full text; supported only by abstracts or metadata; your inferences; disagreements and gaps.
3. A claim–source table: claim | paper | page | evidence type | confidence.
4. Limitations: papers without full text, truncated reads, failed imports.
5. References rendered by `oni cite bibliography` from the library records ([citations.md](citations.md)), after each record's title and authors are filled in.

Weight findings replicated across independent studies above single-source findings.

## 2. Organize an existing library

When the user asks to tidy or group papers on a topic:

1. Collect candidates with `oni search` and `oni papers list --query`, paging with `--offset` until the list is exhausted.
2. Judge relevance from `oni papers abstract`.
3. Tag with `oni tags add <id> <topic>`; add a short summary note to a paper's body where useful.
4. Find and merge duplicates: `oni papers duplicates`, then `oni papers merge <keep-id> <other-id>...` for groups the user confirms or that share a DOI. Keep the record with the most complete metadata.
5. Report how many papers you checked, which tags you added, what you merged, and which papers you were unsure about.

Collections are listed in a paper's `collections:` frontmatter field.
