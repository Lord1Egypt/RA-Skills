---
name: sales-discovery-call-script-objection-bant-scorer
description: Zero-dependency offline B2B sales discovery-call analyzer, BANT qualification scorer, objection-rebuttal playbook generator, and coaching auditor using exact Decimal math. Audits transcripts against 6 revenue-coaching rules (DISC-001 to DISC-006) catching rep talk-ratio monologues, missing next steps, unquantified pain, and unhandled objections with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Sales Discovery-Call Script, Objection & BANT Scorer

## Purpose
An enterprise-grade, 100% offline, zero-dependency Python 3.10+ B2B sales enablement and call-coaching engine. Evaluates discovery-call transcripts with exact `decimal.Decimal` metrics for rep-vs-prospect talk ratio, open-ended question density, BANT (Budget, Authority, Need, Timeline) readiness, and prospect objections — while generating tailored rebuttal playbooks and follow-up discovery scripts without sending sensitive customer transcripts to external APIs.

## Capabilities
1. **Talk-to-Listen & Discovery Analytics:** Measures exact rep vs. prospect word counts, talk ratio (`%`), longest uninterrupted rep monologue, and open-ended discovery question count.
2. **Deterministic BANT Qualification Scorecard (0-100):** Scores Budget (`25`), Authority (`25`), Need/Pain (`25`), and Timeline (`25`) and assigns a deal stage readiness verdict (`Commit-Ready`, `Qualified - Gaps Remain`, `Early Discovery`, `At-Risk / Unqualified`).
3. **Automatic Objection Detection & Rebuttal Playbook:** Detects 6 core B2B objection categories (`price_budget`, `timing_not_now`, `incumbent_competitor`, `no_authority_committee`, `security_compliance`, `status_quo_diy`) and outputs structured LAER rebuttal scripts.
4. **6 Deterministic Coaching Rules (`DISC-001` to `DISC-006`):**
   - `DISC-001` (**CRITICAL**, `-25` pts): Rep talk-ratio exceeds `60.00%` (pitching over listening).
   - `DISC-002` (**HIGH**, `-15` pts): No booked next step / BAMFAM violation.
   - `DISC-003` (**HIGH**, `-15` pts): Missing quantified business pain or ROI impact.
   - `DISC-004` (**MEDIUM**, `-10` pts): Fewer than `3` open-ended discovery questions asked.
   - `DISC-005` (**MEDIUM**, `-10` pts): Detected prospect objection lacks a clear follow-up question or rebuttal plan.
   - `DISC-006` (**LOW**, `-5` pts): Single rep monologue exceeds `120` words.
5. **Custom Follow-Up Discovery Script & Executive Exports:** Exports `discovery_report.md` and `discovery_report.json`.

## Usage

### Run Built-In Verification Suite (5 Isolated Tests)
```bash
python3 app.py --self-test
```

### Generate Sample Discovery Call JSON
```bash
python3 app.py --init-sample discovery_call.json
```

### Audit Call Transcript & Generate BANT + Objection Report
```bash
python3 app.py --input discovery_call.json --output-md discovery_report.md --output-json discovery_report.json
```

## Security & Privacy Scope
- **100% Offline & Zero External Network Calls:** Uses only Python 3.10+ standard library modules (`argparse`, `dataclasses`, `decimal`, `json`, `pathlib`, `re`, `sys`, `tempfile`).
- **Local Scoped File Access Only:** Reads only the user-specified `--input` JSON file and writes only to user-specified output paths.
- **No Credential or Secret Access:** Never inspects environment variables, system credentials, or files outside the explicitly supplied paths.
