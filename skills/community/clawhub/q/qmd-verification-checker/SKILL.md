---
name: qmd-verification-checker
description: Use when an agent has run Qmd (qmd by steipete) and its output is about to be trusted: verifies that collections, the index under ~/.cache/qmd, and search, vsearch, and query results reflect the current files on disk, and that retrieved passages match the source document and line range. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside qmd; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: qmd
  subject-publisher: steipete
  subject-version: 1.0.0
---

# Qmd Verification Checker

Qmd is a local search and indexing CLI that combines BM25, vector search, and reranking, with an MCP mode
through `qmd mcp`. It adds collections with commands such as `qmd collection add /path --name docs --mask
"**/*.md"`, refreshes them with `qmd update`, reports state with `qmd status`, searches three ways through
`qmd search`, `qmd vsearch`, and `qmd query`, and retrieves passages with `qmd get`. Its index lives under
`~/.cache/qmd` and its embeddings and rerank step use Ollama at `OLLAMA_URL`. Because the index is a copy of
the files at a moment in time, its answers can be fluent, well ranked, and quietly out of date, so they need
checking against the disk.

## What the subject claims

- Collections are added with a path, a name, and a file mask, in the form `qmd collection add /path --name
  docs --mask "**/*.md"`.
- `qmd update` updates the index and `qmd status` reports its state, with the index stored under
  `~/.cache/qmd` by default.
- Three search modes are distinct: BM25 through `qmd search "query"`, vector through `qmd vsearch
  "query"`, and hybrid through `qmd query "query"`.
- Retrieval uses a document path with an optional line start and length, in the form `qmd get
  docs/path.md:10 -l 40`.
- Embeddings and rerank use Ollama at `OLLAMA_URL`, defaulting to `http://localhost:11434`.

## Failure modes this checker watches

### Stale index presented as current files
Files edited, added, or deleted after the last `qmd update` will not be reflected, yet search results carry
no visible staleness warning. An agent can quote a deleted passage or miss a correction and believe it
searched the current collection.

### Collection scope different from what was asked
A mask such as `**/*.md` includes and excludes silently: files outside the mask, outside the collection
path, or in a second collection with a similar name never enter the index. Reporting "not found in your
notes" when the file was never indexed is a scope error presented as a finding.

### Search mode confusion
BM25, vector, and hybrid search answer differently: keyword search can miss paraphrases, vector search can
return near neighbours that do not contain the terms, and hybrid rerank can reorder both. Reporting a
vsearch result as an exact textual match, or a search miss as proof of absence, misstates what the tool
actually did.

### Retrieved passage cut or shifted
A `qmd get` call with a line offset and length returns a window. If the window starts late, ends early, or
the file changed since indexing, the quoted passage can lose its qualifying context or point at different
lines than the citation claims.

### Silent embedding or rerank degradation
If Ollama is unreachable at `OLLAMA_URL`, vector and hybrid modes may fail, fall back, or return weaker
results while the output still looks like a ranked answer. A degraded mode reported as a full hybrid search
overstates the evidence.

### MCP mode results without a checkable trail
In `qmd mcp` mode, results can arrive inside another tool's session with no visible command line behind
them. Without knowing the collection, mode, and query that produced a passage, a later reader cannot
reproduce it, and an unreproducible result should carry less trust.

## Procedure

1. Run `qmd status` and record the collections, their paths and masks, and the index state. Compare the
   collection list against the scope the user asked to search, naming any directory or file type the mask
   excludes.
2. Check freshness: compare the index update time against the modification times of files in the collection
   paths. If any in-scope file is newer than the last `qmd update`, mark all results stale until an update
   runs, and say which files are affected.
3. For each result relied on, open the source file on disk and confirm the quoted text exists there now, at
   the claimed location. A passage present in the index but not in the current file fails as stale.
4. For retrieval claims, repeat the `qmd get` window independently and compare line ranges: the path, the
   start line from the `:N` suffix, and the length from `-l` must match the citation, and the surrounding
   lines must not reverse its meaning.
5. Record which mode produced each result, search, vsearch, or query, and check the claim matches the mode:
   exact wording claims require a textual match in the file, not only vector closeness.
6. Probe absence claims directly: use a plain file search over the collection path for the key term. If the
   term is on disk but absent from qmd results, the finding is an index or scope problem, not absence.
7. Confirm the Ollama dependency posture for vector and hybrid runs: note the `OLLAMA_URL` in effect and
   any error or fallback in the run output, and refuse a hybrid quality claim when rerank did not run.

8. For MCP mode results, require the query, the mode, and the collection name to be recorded beside each result used. A result with none of the three is treated as unprovenanced and re-run through the CLI before use.
9. Re-run one relied on query a second time and confirm the same top result returns; unstable results
   should be reported as unstable, not quoted as settled.

## Verdict form

`QMD-VERIFY: PASS` or `QMD-VERIFY: FAIL <mode> <evidence>` with fields: collections_checked, index_freshness, results_matched_on_disk, mode_per_result, absence_claims_probed.

## Worked example

An example run: an agent answers a question from a docs collection and quotes a procedure step found by `qmd
query`. This checker compares file modification times and finds the source file was edited after the last
`qmd update`, then reads the current file and finds that step rewritten. Verdict: FAIL stale index presented
as current files, evidence being the modification time order and the differing passage. The answer is
withheld until the index updates and the quote rechecks.

## Limits

This checker cannot judge whether qmd's ranking is the best ranking, only whether results match the files
and the mode claimed. It cannot verify the quality of Ollama's embeddings, and large collections can only be
sampled, so a pass covers the results actually relied on plus the freshness and scope checks. Files changed
during the check itself can shift the ground under any single pass.

The checker keeps the status output, the freshness comparison, and the on-disk passages matched, so the pass
can be rechecked after the next update.
When a collection is very large, the checker should state its sample size plainly rather than imply the
whole index was read.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "qmd-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's
agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's
permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing;
standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where
the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent
Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog:
https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at
https://arcopengovernance.org/desk.
