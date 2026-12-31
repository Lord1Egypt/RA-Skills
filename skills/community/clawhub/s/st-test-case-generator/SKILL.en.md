---
name: test-case-generator
description: "Generates test cases from a specification or fixture: given/when/then, a checklist and edge cases. Deterministic offline parsing, it does not invent facts. Keywords: locale, i18n, audit."
license: MIT
---

# Test case generator (test-case-generator)

## When to use

- a specification is written and test cases are needed
- a pre-release checklist is needed
- edge cases must be pulled out of the requirements
- tests are written by hand and always look the same

## How to use

```bash
python3 scripts/test_gen.py --spec spec.md
```

```bash
python3 scripts/test_gen.py --spec spec.md --json
```

```bash
python3 scripts/test_gen.py --self-test
```

## What it does

| Feature | Status |
|---|---|
| splits a specification into requirement sentences | implemented |
| classifies requirements: rule, branch, negative, error, boundary, deadline | implemented |
| generates cases in given / when / then form | implemented |
| picks boundary values for numeric requirements | implemented |
| builds a pre-release checklist | implemented |
| numbers the cases and keeps a stable output order | implemented |


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** none — the skill writes nothing to disk;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | success |
| 1 | bad input or missing file |
| 2 | problems found |

## When NOT to use

- test code for a specific framework is needed
- coverage of existing code is needed, not a specification parse
- the requirements still change every day

## Limits

- works with specification text, not with a machine contract
- does not write or run executable tests
- does not measure coverage and does not know the test state

Portfolio block: dev — Dev & quality.
