"""Benchmark cold and warm LocalShield inference on detected OpenVINO devices."""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import statistics
import sys
import time
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from device_probe import runtime_summary  # noqa: E402
from localshield_core import LocalShieldEngine  # noqa: E402


def working_set_mb() -> float | None:
    if os.name != "nt":
        return None

    class ProcessMemoryCounters(ctypes.Structure):
        _fields_ = [
            ("cb", ctypes.c_ulong),
            ("PageFaultCount", ctypes.c_ulong),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
            ("PrivateUsage", ctypes.c_size_t),
        ]

    counters = ProcessMemoryCounters()
    counters.cb = ctypes.sizeof(counters)
    kernel32 = ctypes.windll.kernel32
    psapi = ctypes.windll.psapi
    kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(ProcessMemoryCounters), ctypes.c_ulong]
    handle = kernel32.GetCurrentProcess()
    if not psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
        return None
    return counters.WorkingSetSize / (1024 * 1024)


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round((len(ordered) - 1) * fraction))))
    return ordered[index]


def benchmark_device(device: str, calls: int) -> dict[str, Any]:
    request = {
        "text": "客户合同包含手机号 13800138000 和内部项目代号 Aurora。",
        "action": "send",
        "destination": "external_partner",
        "mode": "gate",
        "policy": "workbuddy_contract_policy",
        "generate_sanitized": False,
        "device": device,
    }
    memory_before = working_set_mb()
    engine = LocalShieldEngine(ROOT)
    cold_start = time.perf_counter()
    first = engine.inspect(request)
    cold_ms = (time.perf_counter() - cold_start) * 1000
    latencies: list[float] = []
    decisions: list[str] = []
    for _ in range(calls):
        started = time.perf_counter()
        result = engine.inspect(request)
        latencies.append((time.perf_counter() - started) * 1000)
        decisions.append(result["decision"])
    memory_after = working_set_mb()
    return {
        "requested_device": device,
        "backend": first["model"]["backend"],
        "compile_device": first["model"].get("compile_device"),
        "selected_device": first["model"]["selected_device"],
        "execution_devices": first["model"].get("execution_devices", []),
        "device_fallback": first["model"]["device_fallback"],
        "calls": calls,
        "decision_counts": {decision: decisions.count(decision) for decision in sorted(set(decisions))},
        "cold_ms": round(cold_ms, 3),
        "warm_ms": {
            "p50": round(statistics.median(latencies), 3),
            "p95": round(percentile(latencies, 0.95), 3),
            "max": round(max(latencies), 3),
        },
        "working_set_mb": {
            "before": round(memory_before, 2) if memory_before is not None else None,
            "after": round(memory_after, 2) if memory_after is not None else None,
            "delta": round(memory_after - memory_before, 2) if memory_before is not None and memory_after is not None else None,
        },
        "model_loads": engine.health()["model_loads"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark LocalShield")
    parser.add_argument("--calls", type=int, default=100)
    parser.add_argument("--output")
    args = parser.parse_args()
    summary = runtime_summary("AUTO")
    available = [str(item).split(".", 1)[0].upper() for item in summary["hardware"]["openvino"]["available_devices"]]
    devices = ["CPU"]
    if "GPU" in available:
        devices.append("GPU")
    if "NPU" in available:
        devices.append("NPU")
    devices.append("AUTO")
    payload = {
        "schema_version": "1.0",
        "benchmark": "LocalShield OpenVINO cold/warm inference",
        "hardware": summary["hardware"],
        "results": [benchmark_device(device, args.calls) for device in devices],
        "notes": "Synthetic input, single process, model cached after the cold call; compare devices on the same machine only.",
    }
    rendered = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
