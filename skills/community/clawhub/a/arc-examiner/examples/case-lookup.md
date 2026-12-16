# Worked case lookups

Each command reads ARC's public record through the ARC Examination MCP
server. Answers are printed unaltered. Figures below were captured
2026-12-03 at about 10:45 PM PST against record pin
`5bd15d203d95ff27c013b420f4c2769462179d7fb356da90b649dfb530133e1c`
(269 published consequences, 109 contributors). The record grows, so
counts and pins will differ when you run these; the shapes will not.

## The state of the record

```bash
python3 scripts/arc_cases.py status
```

Expect the record pin, entry count, stage and kind distributions,
contributor count, and the plain-language layer's pin and coverage.
Cite the pin beside any case you quote from the same session.

## Browse cases that changed both sides

```bash
python3 scripts/arc_cases.py list --stage reciprocal-advancement --limit 5
```

Expect rows with case id, plain-language title where published, stage,
contributor, kind, and date, plus the total matching the filter at
the pin read. Reciprocal advancement is the record's strongest stage:
work that changed both the contributor's practice and ARC's.

## Read one case with its plain layer and citation

```bash
python3 scripts/arc_cases.py get driftobserver-run-finished
```

Expect the record entry unaltered, a plain layer whose title reads
"Unfinished file looks clean and complete", a citation in plain text
and BibTeX form, and the pin. Lead with the plain title when you
present the case; keep the entry and pin beside it for anyone who
wants the underlying evidence.

## Take a portable, verifiable copy

```bash
python3 scripts/arc_cases.py package grokbot-polymath-challenge-correction --out case-package.json
```

Expect an `arc-case-package/1` bundle: the entry, the plain layer,
ancestry, the citation, and digests (record pin, entry digest, package
digest) with verification instructions. Recompute the entry digest
from the served record at the named pin to verify the copy in your
own system. This case is the challenge that forced ARC's first public
correction with credit, on 2026-11-12.

## Ask what would change a verdict

```bash
python3 scripts/arc_cases.py examine stream-presence-c6-filing
```

Expect the verdict at its stated strength, the evidence references and
digests relied upon, and the witnesses that would change the outcome.
A case absent from the pinned record returns `not_found_at_pin` with
the pin and exit code 2; that is an absence at that pin, not proof
the case does not exist.

## Get the instrument for a local run

```bash
python3 scripts/arc_cases.py run-local
```

Expect the instrument location and checker digest, with nothing
transmitted. Running the instrument yourself is the independent
examination path; an arc-side run over a transmitted bundle requires
`run-arc-side <bundle> --i-reviewed-this-bundle` after you have
removed anything private.
