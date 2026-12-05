# Paper Research and Evidence Verification

## Purpose

Use this workflow when an article needs to discover research, verify a DOI or citation, judge whether a source supports a claim, obtain open-access full text, or establish figure licensing.

The output of this workflow is an internal evidence ledger, not a list of links pasted into the article. Every central claim should be traceable to a source that was actually checked.

Do not use unauthorized full-text repositories. Use publisher pages, PubMed Central, Europe PMC, arXiv, institutional access, or other sources that the user is permitted to access.

## When to Use

Run this workflow when:

- The article cites a study, dataset, systematic review, or preprint.
- A broad claim such as "research shows" needs a concrete source.
- A citation's DOI, authors, year, journal, sample, or result is uncertain.
- The article needs an open-access figure or table.
- Two sources appear to disagree.
- A paper may have been corrected, retracted, or superseded.

For a formatting-only request, do not reopen the literature unless the user asks for fact checking or a factual defect is obvious enough to block publication.

## Source Roles

| Need | Primary channel | Role |
|---|---|---|
| Broad discovery | Google Scholar, Semantic Scholar, OpenAlex | Find candidate papers and citation networks |
| Cross-disciplinary discovery | OpenAlex | Open metadata, concepts, institutions, citation graph |
| Canonical bibliographic record | Crossref, publisher page | Verify DOI, title, authors, journal, year, and version |
| Life sciences and medicine | PubMed, Europe PMC, PMC | Find indexed papers and open full text |
| Preprints | arXiv, bioRxiv, medRxiv, SSRN | Locate early findings that require explicit preprint labeling |
| Open-access status | Unpaywall, PMC, publisher page | Verify lawful full-text access |
| Journal quality | DOAJ, Scopus, Web of Science | Check indexing and open-access status when available |
| Retractions and corrections | Publisher page, Crossref record, Retraction Watch | Check whether a source is still safe to cite |
| Chinese scholarship | CNKI, Wanfang, VIP | Discovery and Chinese-language context |

Google Scholar, news coverage, WeChat posts, ResearchGate, and Academia.edu are discovery aids. They are not sufficient final confirmation of bibliographic metadata or figure rights.

## Search Protocol

### 1. Turn the article question into evidence claims

Write the central claims before searching. For each claim, record:

- The population or setting.
- The proposed relationship, mechanism, or effect.
- Whether the claim is descriptive, correlational, causal, or predictive.
- The evidence that would weaken or falsify it.

Do not search only for confirmation. Search for the strongest counterevidence and for reviews that summarize disagreement.

### 2. Build concept blocks

Use English and Chinese synonyms where relevant:

```text
Population: young adults / adolescents / knowledge workers / 年轻人
Intervention or exposure: generative AI / LLM assistance / AI 辅助写作
Outcome: diversity / originality / learning / 多样性 / 创造性
Study type: experiment / longitudinal / meta-analysis / 元分析
```

Combine blocks with `AND`, synonyms with `OR`, and add methodological terms when needed. Avoid relying on one exact wording.

### 3. Search at least two discovery channels

Useful API entry points:

```text
OpenAlex:
https://api.openalex.org/works?search=<query>

Semantic Scholar:
https://api.semanticscholar.org/graph/v1/paper/search?query=<query>

Europe PMC:
https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=<query>&format=json
```

Use Google Scholar or the publisher site through the browser when an API does not cover the field. Keep the search date, query, database, filters, and included or excluded records.

If an API times out or rate-limits, fall back to its web interface or another discovery channel and record the failed attempt. Do not treat a temporary access failure as evidence that no paper exists.

### 4. Screen in this order

1. Title and abstract: relevance to the claim.
2. Methods: design, sample, comparison, measures, and analysis.
3. Results: direction, effect size, confidence interval, and uncertainty.
4. Limitations: population, setting, measurement, generalizability, and conflicts.
5. Citation context: whether later work replicates, contradicts, or qualifies it.

Read the full text before making a specific numerical claim. Do not cite a paper from its abstract alone when the article depends on the method or scope.

## Metadata Verification

For every cited journal article:

1. Resolve the DOI on the publisher page.
2. Check the Crossref record at:

```text
https://api.crossref.org/works/<doi>
```

3. Confirm title, authors, year, journal, volume, issue, and page or article number.
4. Check the publication status, version, corrections, and retraction notices.
5. Prefer a DOI or publisher stable link in the reference list.

Do not use a search-result snippet as the final citation. If Crossref and the publisher disagree, inspect the publisher's version and record the discrepancy.

## Access and Licensing

For a DOI, check Unpaywall:

```text
https://api.unpaywall.org/v2/<doi>?email=<contact-email>
```

Use the configured contact email or ask the user for one. Do not hardcode a personal email into the skill.

If an open-access copy exists:

- Prefer the publisher's version of record.
- Use PMC, Europe PMC, or the repository copy when the publisher links to it.
- Record whether the license is CC BY, CC BY-NC, CC BY-ND, all rights reserved, or unclear.
- Do not reuse a figure under CC BY-NC unless the user confirms the use is non-commercial.
- Do not redraw or adapt a figure unless the license or explicit permission allows it.

When no lawful full text is available, cite the verified metadata and do not reproduce the figure or long passages.

## Evidence Ledger

Maintain a compact internal record for each included source:

```text
Claim:
Citation:
DOI or stable URL:
Publication type: peer-reviewed / review / preprint / report / dataset
Design:
Sample or data:
Comparison or measure:
Main finding:
Effect size or uncertainty:
Key limitation:
Supports: direct / partial / background / contradictory
Retraction or correction checked:
Figure license:
Date checked:
```

The article does not need to expose the entire ledger. It must, however, reflect the source's actual design and limits.

## Claim-to-Evidence Rules

- A descriptive claim needs representative data or a clear source.
- A correlational claim must not be written as causation.
- A causal claim needs an experiment, a strong quasi-experimental design, or an explicit causal-inference argument.
- A broad population claim needs evidence from that population or a stated reason for extrapolation.
- Animal or in-vitro findings must not be generalized to humans without a clear bridge.
- A single study supports a bounded finding, not a universal law.
- A preprint must be labeled as a preprint in the article.
- A review should be described by what it reviewed, not as a new experiment.
- If evidence is mixed, the article should say so instead of selecting one convenient result.

## Cross-Checking

For a central claim, prefer at least two independent lines of evidence:

- A primary study plus a review or replication.
- Two studies using different samples or methods.
- A result plus a later correction, extension, or boundary condition.

For a narrow numerical claim, one direct source may be enough if the article states the sample and scope. For a broad social or scientific conclusion, one study is rarely enough.

Check the citing literature when a paper is older or highly consequential. A later meta-analysis may overturn the paper's apparent significance.

## Figure Workflow

1. Identify the exact figure or table and its source.
2. Open the publisher or PMC version and verify the license.
3. Record the original figure number, author, year, journal, DOI, and license.
4. Prefer the original figure when reuse is permitted.
5. Redraw only when the license permits adaptation or the user has explicit permission.
6. Keep axes, units, labels, and data relationships faithful.
7. Add a caption with source and license.
8. Remove decorative screenshots, watermarks, and unverified social-media crops.

## When to Stop

Stop the search and report the uncertainty when:

- No source directly supports the claim after a reasonable search.
- Only a news summary or social post repeats the claim.
- The full text is inaccessible and the abstract is insufficient.
- The paper is retracted or its status is unclear.
- The source measures a different population, outcome, or construct.
- The evidence supports only a weaker version of the article's claim.

Revise the claim, narrow the scope, or state that the evidence is insufficient. Do not fill the gap with invented citations.

## Completion Checklist

- [ ] Central claims are written before searching.
- [ ] At least two discovery channels were used for major claims.
- [ ] DOI and bibliographic metadata were verified.
- [ ] Full text was read for specific numerical or methodological claims.
- [ ] Sample, design, effect direction, and limitation were recorded.
- [ ] Preprints and non-peer-reviewed sources are labeled.
- [ ] Retractions and corrections were checked for consequential sources.
- [ ] Broad claims have independent corroboration or an explicit limit.
- [ ] Open-access status and figure license were verified.
- [ ] The article does not overstate what the source can support.
