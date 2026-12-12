# Fixtures — all synthetic

Every example here is invented for demonstration. No real person's data, no
house records. `replay.py --demo` and each instrument's `--selftest` generate
their own synthetic data in code; the JSON files here show input shapes.

- `fold-config.json` — fold systems + bounds (paths will not exist; the fold
  will honestly report them impaired — that is the demonstration)
- `calibration.json` — plans + claim verdicts
- `ablation.json` — component proxies, on vs off
- `misfits.jsonl` — one resolved, one open misfit
