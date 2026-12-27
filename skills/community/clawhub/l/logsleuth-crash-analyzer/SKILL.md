---
name: logsleuth-crash-analyzer
description: Parse server logs and stack traces locally to cluster error signatures, detect 5xx spikes, compute p95 latency, and pinpoint root causes with a 0-100 Stability Score.
version: 1.0.1
allowed-tools:
  - Read
  - Bash(python3 *)
---

# LogSleuth — Crash Log, Stack-Trace & Error Spike Analyzer

Turn noisy megabyte-sized server logs into a clean incident brief in seconds. LogSleuth runs a deterministic, zero-dependency Python 3 parser (`scripts/log_analyzer.py`) locally on `.log`, `.txt`, `.out`, or `.err` files—no log data ever leaves the user's machine.

## When to Use This Skill
- Production or staging is throwing 5xx errors, timeouts, or crash loops.
- You have raw Docker, Kubernetes, Node.js, Python, Nginx, or systemd logs to triage.
- You need to cluster repetitive error noise into unique root causes and p95 latency metrics.

## Workflow
1. Run the deterministic analyzer on the log file or log directory:
   ```bash
   python scripts/log_analyzer.py <path-to-log-or-dir> --json
   ```
2. Review the **0–100 Service Stability Score** (`HEALTHY`, `DEGRADED`, or `CRITICAL`), total `FATAL`/`ERROR`/`HTTP 5xx` counts, and stack-trace block count.
3. Inspect `root_causes` (DB pool exhaustion, OOM, null dereferences, upstream 504 timeouts, auth failures, disk full, rate limiting) and `error_spikes` (per-minute bursts).
4. Present a crisp incident report with:
   - **Immediate Triage Summary** (Score, top root cause, spike window, p95 latency).
   - **Deduplicated Top Error Clusters** (signature + occurrence count + sample line).
   - **Prioritized Fix Checklist** (concrete code or infra remediation steps).

## Safety & Privacy
- 100% offline/local execution; zero external network requests.
- Never paste raw secrets or bearer tokens found in logs into external issue trackers—redact them first.

---

## Security & Privacy Scope
- **Allowed Tools (Least Privilege):** `Read, Bash(python3 *)`
- **Execution & Privacy Disclosure:** 100% offline read-only log and stack-trace analyzer; avoid pasting raw credentials in logs.




