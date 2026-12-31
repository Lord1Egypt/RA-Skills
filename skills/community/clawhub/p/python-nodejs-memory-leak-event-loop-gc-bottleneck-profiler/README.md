# Python & Node.js Memory-Leak, Event-Loop & GC Profiler

A **zero-dependency, 100% offline** Python 3.10+ runtime telemetry and static memory-leak profiler for Node.js and Python services using exact `decimal.Decimal` arithmetic.

## Key Features
- **Exact `Decimal` Leak Slope & Time-to-OOM:** Computes heap growth (`MB/hr`), monotonic rise consistency, peak RSS utilization, and projected hours until OOMKill.
- **Event-Loop & GC Pause Analysis:** Calculates p95 event-loop lag (`ms`), p95 stop-the-world GC pauses (`ms`), and open FD / handle growth.
- **6 Runtime Stability Rules (`PERF-MEM-001` to `PERF-MEM-006`):** Catches confirmed leaks, blocking sync calls (`fs.readFileSync`, `time.sleep` in async), GC thrashing, FD/handle leaks, unbounded caches, and short telemetry windows.

## Quick Start
```bash
# 1. Verify all 5 built-in isolated self-tests pass
python3 app.py --self-test

# 2. Create a starter runtime profile JSON
python3 app.py --init-sample runtime_profile.json

# 3. Profile memory, event loop & GC and export reports
python3 app.py --input runtime_profile.json --output-md memory_gc_audit.md --output-json memory_gc_audit.json
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
