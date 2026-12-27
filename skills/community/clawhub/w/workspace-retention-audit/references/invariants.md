# Version2.1.0: invariants, counterexamples and measurements

## Scope — 2026-12-20

Same publisher/slug, MIT-0, helper CLI/schema1.0, no-follow traversal and10000-entry/32-depth ceilings. No mutation executor or new authority. Baseline Git commit135685089c889c32a17abe345fb06792641c6a2c is the published2.0.0 source; exact candidate commit/file hashes belong to the release manifest. This document is not a publication receipt or security certification.

## Classification equivalence by induction

Let P(s) be the first recognized protected component under the existing _protection rules; let G(s) mean some component has a generated name. The root context construction is unchanged, including ignoring generic user/users ancestors but not a root so named.

Frame invariant: each directory frame holds root protection if present, otherwise the first protection in its relative path; generated equals root-generated OR G(relative path). Base: the root frame receives the existing root values. Step: POSIX scandir supplies a single name n, with no slash. Thus P(parent/n) is parent protection OR P(n), and G(parent/n) is parent-generated OR G(n). _child_context implements exactly these recurrences. Only after unchanged no-follow open/fstat identity checks does the child receive that context.

_classification preserves decision order: protection first, generated hints only for regular/directory, otherwise UNKNOWN. Empty-directory completion changes only REVIEW_GENERATED to EMPTY-EXPECTED/retain. Failed stat stays UNKNOWN; device boundaries still force retain and skip bytes/traversal. Context stores name heuristics only, never cached filesystem metadata, content, ownership or disposal authority.

This proves classification equivalence under the stated single-component/name-rule premises by induction, not complete machine-checked program correctness, filesystem containment or model adherence. Context tests enumerate30,144 synthetic path/root/kind combinations at depths1–3 against a separate pre-2.1 decision-order reference, plus precedence/work-bound and real synthetic traversal cases. Root/context semantics remain intentionally conservative, not a proof of disuse.

## Counterexamples to unsafe shortcuts

| Shortcut | Counterexample / retained contract |
|---|---|
| Leaf-only classification | src/opaque.blob remains SOURCE. |
| Generated ancestor wins | cache/memory/opaque remains ACTIVE. |
| Strongest-looking leaf/global priority | src/memory/x and src/data/x remain SOURCE; data/src/x is REQUIRED-RECOVERY: first protection wins. |
| Every generated descendant can be reviewed for deletion | cache/link of symlink type remains UNKNOWN/retain; even REVIEW_GENERATED is not disposal approval. |
| Identical bytes imply duplicate roots may retire | Independently referenced roots can both remain required. |
| Metadata complete implies cleanup safe | A live lease, consumer or missing recovery source still blocks disposal. |
| Current tree can replace interrupted baseline | Extra/replaced destination files must block, not rebind approval. |
| Successful move proves present custody | Destination may later change; reverify identity and membership before restore or permanent retirement. |
| Trash moves reclaim capacity | They preserve recoverability, not physical free-space savings. |
| Prior reversible approval covers permanent deletion | Exact irreversible batch/path confirmation remains separate. |

No exhaustive list of every implicit assumption is claimed. Unchanged [safety](safety.md), [retention](retention-evidence.md), [cleanup](cleanup-protocol.md), [retirement](permanent-retirement.md) and [API](api-contract.md) contracts remain mandatory. In particular, lexical no-follow root opening, directory descriptor flags, stat/open/fstat checks, device/repeated-directory boundaries, accounting, issue handling and descriptor cleanup remain unchanged. Tests are evidence of selected cases, not universal guarantees.

## Cost model

For N observed entries and relative depth D, repeated protection checks can inspect O(ND) components. Inherited context inspects at most one new component per successful stat, O(N), plus unchanged root work. Two additional frame values occupy O(D) live slots. Full path construction/JSON and filesystem calls remain; names, Python overhead and storage latency matter. No runtime metadata cache, parallel traversal or relaxed identity checks are introduced.

Synthetic9000-leaf fixtures model protection-component inspections (not time): depth1 neutral18001→9001; depth30 neutral279465→9030; depth30 protected-first9030→1. Ratios are not wall-clock speedups. The classifier-only [benchmark](../benchmarks/benchmark_classification.py) asserts equivalent outputs, then reports medians; its context dictionary is illustrative, while production uses its existing DFS stack.

## Observed local acceptance

On one macOS host/Python3.9.6, all79 tests passed with zero skips, including prior body-open/no-follow/race/accounting/bounds/schema regressions. The schema is byte-identical. These are functional regressions, not independent security certification or agent-behavior equivalence.

Full-audit before/after measurement used identical temporary synthetic1-byte files and neutral names, seven alternating-order runs per version after warmup:

| Relative directory depth | Observed entries | Baseline median | Candidate median | Speedup |
|---|---:|---:|---:|---:|
| 1 | 9001 | 0.081276s | 0.063572s | 1.28x |
| 30 | 9030 | 0.556614s | 0.065240s | 8.53x |

All reports were exactly equal, including metadata/classification/accounting. This is warm-cache same-device synthetic evidence on one host, not real workspace, cold-cache, all-platform, tail-latency or hostile-filesystem testing. No100x end-to-end claim is supported. Filesystem-dominated/protected/shallow workloads may gain little or regress; classifier-only ratios must not replace full-audit measurements.

SKILL.md is6719→3537 UTF-8 bytes (47.36% less). The shortened entrypoint removes repeated explanation, not linked gates. The unused full-path classifier wrapper is removed; independent legacy test/benchmark oracles remain. The entire package is not halved: tests, benchmark and invariant evidence add content. UTF-8 bytes are not tokens. New hosted CI, extracted-package tests and exact registry byte/scan results must be recorded separately before their outcomes are claimed; no new runtime install, cleanup, restore, service change or live data access occurred.
