---
name: python-nodejs-memory-leak-event-loop-gc-bottleneck-profiler
description: Zero-dependency offline Python and Node.js memory-leak, event-loop lag, and GC pause bottleneck profiler using exact Decimal math. Computes heap growth slope (MB/hr), Time-to-OOM forecasts, p95 GC pauses, and FD/handle leaks, scans code snippets for blocking sync calls and unbounded caches against 6 rules (PERF-MEM-001 to PERF-MEM-006), and exports Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Python & Node.js Memory-Leak, Event-Loop & GC Profiler

## Purpose
An enterprise-grade, 100% offline, zero-dependency Python 3.10+ backend performance profiler and memory-leak detector for Node.js and Python production services. Uses exact `decimal.Decimal` arithmetic to calculate heap growth slopes (`MB/hr`), forecast Time-to-OOM crashes, evaluate p95 GC pause and event-loop lag budgets, and audit runtime snapshots plus source snippets against 6 deterministic stability rules (`PERF-MEM-001` to `PERF-MEM-006`).

## Capabilities
1. **Exact `Decimal` Heap-Growth & Time-to-OOM Forecasting:** Computes RSS utilization (`%` of container limit), heap leak rate (`MB/hr`), monotonic growth consistency, and projected hours remaining before OOMKill.
2. **Event-Loop & GC Pause Telemetry Analysis:** Calculates p95 event-loop lag (`ms`), p95 stop-the-world GC pause (`ms`), and file-descriptor / active-handle growth ratios.
3. **Static Blocking & Memory-Leak Pattern Scanner:** Flags `fs.readFileSync`, `execSync`, `time.sleep()` inside `async def`, unbounded in-memory caches, and uncleaned `EventEmitter` listeners.
4. **6 Deterministic Runtime Stability Rules (`PERF-MEM-001` to `PERF-MEM-006`):**
   - `PERF-MEM-001` (**CRITICAL**, `-25` pts): Confirmed monotonic heap leak (`>= 5 MB/hr`) or imminent OOM (`peak RSS >= 85%` of container limit).
   - `PERF-MEM-002` (**HIGH**, `-15` pts): Event-loop starvation (`p95 lag > budget`) or blocking sync call in async code.
   - `PERF-MEM-003` (**HIGH**, `-15` pts): GC stop-the-world pause thrashing (`p95 GC pause > budget`).
   - `PERF-MEM-004` (**MEDIUM**, `-10` pts): File descriptor or active handle leak (`>= 50%` growth across window).
   - `PERF-MEM-005` (**MEDIUM**, `-10` pts): Static unbounded cache or event-listener leak pattern in source snippets.
   - `PERF-MEM-006` (**LOW**, `-5` pts): Short telemetry window (`< 5` snapshots).
5. **Dual Executive Exports:** Generates `memory_gc_audit.md` and `memory_gc_audit.json`.

## Usage

### Run Built-In Verification Suite (5 Isolated Tests)
```bash
python3 app.py --self-test
```

### Generate Sample Runtime Profile JSON
```bash
python3 app.py --init-sample runtime_profile.json
```

### Profile Memory, Event-Loop & GC Telemetry
```bash
python3 app.py --input runtime_profile.json --output-md memory_gc_audit.md --output-json memory_gc_audit.json
```

## Security & Privacy Scope
- **100% Offline & Zero External Network Calls:** Uses only Python 3.10+ standard library modules (`argparse`, `dataclasses`, `decimal`, `json`, `math`, `pathlib`, `re`, `sys`, `tempfile`).
- **Local Scoped File Access Only:** Reads only the user-specified `--input` JSON file and writes only to user-specified output paths.
- **No Credential or Secret Access:** Never accesses environment variables, live process memory, or files outside the explicitly supplied paths.
