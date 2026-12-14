# Fixtures — all synthetic

Every example here is invented for demonstration. No real person's data, no
house records. `replay.py --demo` and each instrument's `--selftest` generate
their own synthetic data in code; the JSON files here show input shapes.

- `fold-config.json` — fold systems + bounds (paths will not exist; the fold
  will honestly report them impaired — that is the demonstration)
- `calibration.json` — plans, claim verdicts, and probabilistic forecasts
  (confidence, baseline probability, outcome, familiarity, one abstention)
- `ablation.json` — component proxies: matched [on, off] pairs for one
  component, legacy unpaired lists for another (same numbers, weaker
  evidence: unpaired and few, so the verdict is inconclusive)
- `misfits.jsonl` — one resolved, one open misfit
