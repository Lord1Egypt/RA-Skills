# Sales Discovery-Call Script, Objection & BANT Scorer

A **zero-dependency, 100% offline** Python 3.10+ B2B sales discovery analyzer that scores talk-to-listen ratios, BANT qualification readiness, and prospect objections using exact `decimal.Decimal` math.

## Key Features
- **Talk-Ratio & Discovery Metrics:** Exact rep vs. prospect word share, longest monologue length, and open-ended question count.
- **BANT Qualification Scorecard (0-100):** Scores Budget, Authority, Need/Pain, and Timeline with an instant deal-readiness verdict.
- **6 Objection Detectors + LAER Rebuttals:** Automatically flags pricing, timing, competitor, committee, security, and DIY objections with tailored rebuttal scripts.
- **6 Coaching Rules (`DISC-001` to `DISC-006`):** Catches monologue pitch-traps, missing booked next steps (BAMFAM), unquantified pain, and unhandled objections.

## Quick Start
```bash
# 1. Verify all 5 built-in isolated self-tests pass
python3 app.py --self-test

# 2. Create a starter discovery call JSON
python3 app.py --init-sample discovery_call.json

# 3. Audit transcript and export reports
python3 app.py --input discovery_call.json --output-md discovery_report.md --output-json discovery_report.json
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
