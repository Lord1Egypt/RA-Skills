# Examples

All data in this folder is FICTIONAL SAMPLE DATA. The
people, companies, numbers, and postings do not exist.
Never present them as real candidates, real employers, or
real results. They exist to show the chain working, and to
prove the checkers pass on clean drafts and fail on
planted faults.

## 01-full-chain

One posting, end to end, with a PROCEED gate and a Yes
verdict. Files:

- `master-profile.md`: the kitchen-sink profile, with
  evidence IDs.
- `posting.txt`: the posting text.
- `requirement-map.md`: MATCH, PARTIAL, and GAP labels.
- `resume.txt`: the tailored resume, plain text.
- `cover-letter.txt`: 117 words, grounded, anchor traced
  to the posting.
- `honesty-report.md`: strong fit, transferable, gaps, Yes
  verdict.
- `interview-brief.md`: questions, STAR outlines, gap
  prep, questions to ask.
- `gate-report.txt` and `coverage-report.txt`: the real
  output of the scripts on these files, saved at build
  time.

Verify it yourself:

```text
python3 scripts/fit_gate.py gate --master examples/01-full-chain/master-profile.md --jd examples/01-full-chain/posting.txt
python3 scripts/keyword_coverage.py check examples/01-full-chain/resume.txt --jd examples/01-full-chain/posting.txt
python3 scripts/evidence_check.py check examples/01-full-chain/resume.txt --master examples/01-full-chain/master-profile.md
python3 scripts/evidence_check.py check examples/01-full-chain/cover-letter.txt --master examples/01-full-chain/master-profile.md --posting examples/01-full-chain/posting.txt
```

## 02-gap-verdict

One posting where the honest answer is No. The gate holds,
no tailoring is done, the gaps are named, and a better-fit
title is offered. The refusal script is shown as used.

## Rules for example data

- Every file carries the fictional-data banner.
- No example number, skill, or employer matches a real
  person. Names use "Sample" and "Example" throughout.
- Example files are never used as test fixtures for the
  checker suite, except where a test says so explicitly,
  so a change to an example cannot silently change a
  measured figure.
