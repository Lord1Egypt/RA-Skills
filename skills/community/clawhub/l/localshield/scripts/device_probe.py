"""Hardware and OpenVINO runtime detection for LocalShield."""

from __future__ import annotations

import argparse
import json
import platform
import re
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

from runtime_privacy import disable_openvino_telemetry


ROOT = Path(__file__).resolve().parents[1]


def _configure_streams() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8")


def choose_openvino_device(preference: str, available_devices: list[str]) -> dict[str, Any]:
    requested = (preference or "AUTO").upper()
    normalized = [str(item).upper() for item in available_devices]
    has_cpu = any(item == "CPU" or item.startswith("CPU.") for item in normalized)
    has_gpu = any(item == "GPU" or item.startswith("GPU.") for item in normalized)
    has_npu = any(item == "NPU" or item.startswith("NPU.") for item in normalized)
    if requested == "AUTO":
        priority = [name for name, present in (("NPU", has_npu), ("GPU", has_gpu), ("CPU", has_cpu)) if present]
        return {
            "requested": requested,
            "compile_device": "AUTO" if normalized else "CPU",
            "priority": priority or ["CPU"],
            "fallback": not bool(normalized),
            "reason": "OpenVINO AUTO selects from available Intel devices." if normalized else "OpenVINO is unavailable; use Python CPU baseline.",
        }
    if requested == "NPU" and not has_npu:
        return {"requested": requested, "compile_device": "CPU", "priority": ["CPU"], "fallback": True, "reason": "Requested NPU is unavailable."}
    if requested == "GPU" and not has_gpu:
        return {"requested": requested, "compile_device": "CPU", "priority": ["CPU"], "fallback": True, "reason": "Requested OpenVINO GPU is unavailable."}
    if requested == "CPU" and not has_cpu and normalized:
        return {"requested": requested, "compile_device": normalized[0], "priority": [normalized[0]], "fallback": True, "reason": "Requested CPU plugin is unavailable."}
    return {"requested": requested, "compile_device": requested, "priority": [requested], "fallback": False, "reason": "Requested device is available."}


def _powershell_json(script: str) -> Any:
    if platform.system() != "Windows":
        return None
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=6,
            check=False,
        )
        if result.returncode != 0 or not result.stdout.strip():
            return None
        return json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return None


def _as_list(value: Any) -> list[dict[str, Any]]:
    if value is None:
        return []
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    return [value] if isinstance(value, dict) else []


@lru_cache(maxsize=1)
def probe_hardware() -> dict[str, Any]:
    cpu = _as_list(_powershell_json("Get-CimInstance Win32_Processor | Select-Object Name,Manufacturer,NumberOfCores,NumberOfLogicalProcessors | ConvertTo-Json -Compress"))
    gpu = _as_list(_powershell_json("Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM,DriverVersion | ConvertTo-Json -Compress"))
    devices = _as_list(_powershell_json("Get-PnpDevice -PresentOnly | Select-Object Status,Class,FriendlyName,InstanceId | ConvertTo-Json -Compress"))
    npu_pattern = re.compile(r"(?:Intel\(R\) AI Boost|Neural Processing Unit|\bNPU\b|\bVPU\b|Movidius)", re.IGNORECASE)
    npu = [item for item in devices if npu_pattern.search(str(item.get("FriendlyName", "")))]
    telemetry = disable_openvino_telemetry(ROOT)
    openvino_info: dict[str, Any] = {
        "installed": False,
        "version": None,
        "available_devices": [],
        "error": None,
        "telemetry": telemetry,
    }
    try:
        import openvino as ov

        core = ov.Core()
        openvino_info.update({
            "installed": True,
            "version": getattr(ov, "__version__", None),
            "available_devices": list(core.available_devices),
        })
    except ImportError:
        openvino_info["error"] = "openvino_not_installed"
    except Exception as exc:
        openvino_info["error"] = f"openvino_probe_failed:{type(exc).__name__}"
    return {
        "os": {"system": platform.system(), "release": platform.release(), "machine": platform.machine()},
        "cpu": cpu,
        "gpu": gpu,
        "npu": npu,
        "openvino": openvino_info,
    }


def runtime_summary(preference: str = "AUTO") -> dict[str, Any]:
    hardware = probe_hardware()
    available = list(hardware["openvino"].get("available_devices", []))
    selection = choose_openvino_device(preference, available)
    return {"hardware": hardware, "selection": selection}


def main() -> int:
    parser = argparse.ArgumentParser(description="Probe LocalShield AI PC runtime")
    parser.add_argument("--device", default="AUTO", choices=["AUTO", "CPU", "GPU", "NPU"])
    parser.add_argument("--compact", action="store_true")
    parser.add_argument("--output")
    args = parser.parse_args()
    rendered = json.dumps(runtime_summary(args.device), ensure_ascii=False, indent=None if args.compact else 2) + "\n"
    if args.output:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    _configure_streams()
    raise SystemExit(main())
