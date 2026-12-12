"""Application-level offline smoke test that rejects every non-loopback socket."""

from __future__ import annotations

import argparse
import json
import socket
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from localshield_core import inspect_request  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Run LocalShield with a non-loopback socket guard")
    parser.add_argument("--output")
    args = parser.parse_args()
    original_connect = socket.socket.connect
    attempted_non_loopback: list[str] = []

    def guarded_connect(instance: socket.socket, address: object) -> object:
        host = str(address[0]) if isinstance(address, tuple) and address else ""
        if host not in {"127.0.0.1", "localhost", "::1"}:
            attempted_non_loopback.append(host)
            raise OSError("offline smoke test blocked a non-loopback socket")
        return original_connect(instance, address)

    socket.socket.connect = guarded_connect  # type: ignore[assignment]
    try:
        result = inspect_request({
            "input_path": str(ROOT / "examples" / "risky_contract.md"),
            "action": "send",
            "destination": "external_partner",
            "mode": "gate",
            "policy": "workbuddy_contract_policy",
            "generate_sanitized": False,
            "device": "AUTO",
        }, ROOT)
    finally:
        socket.socket.connect = original_connect  # type: ignore[assignment]
    payload = {
        "decision": result["decision"],
        "backend": result["model"]["backend"],
        "selected_device": result["model"]["selected_device"],
        "reported_network_calls": result["privacy"]["network_calls"],
        "non_loopback_attempts": attempted_non_loopback,
        "passed": result["decision"] == "BLOCK" and not attempted_non_loopback,
        "scope": "Application-level socket guard; capture a separate OS network-disabled WorkBuddy demo for final submission.",
    }
    rendered = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if payload["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
