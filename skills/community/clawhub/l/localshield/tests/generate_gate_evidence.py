"""Generate reproducible fixed-entry evidence for the competition package."""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ENTRY = ROOT / "scripts" / "run.ps1"
EVIDENCE_DIR = ROOT / "evidence"
ARTIFACT_DIR = EVIDENCE_DIR / "gate_artifacts"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def invoke(arguments: list[str]) -> dict[str, Any]:
    command = [
        "powershell",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(ENTRY),
        *arguments,
        "-Compact",
    ]
    process = subprocess.run(
        command,
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=45,
        check=False,
    )
    output = process.stdout.strip().lstrip("\ufeff")
    if not output:
        raise RuntimeError(f"Fixed entry returned no JSON: {process.stderr.strip()}")
    try:
        return json.loads(output)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Fixed entry returned invalid JSON: {output[-1000:]}") from exc


def portable(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: portable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [portable(item) for item in value]
    if isinstance(value, str):
        root = str(ROOT)
        if value.lower().startswith(root.lower()):
            suffix = value[len(root):].lstrip("\\/").replace("\\", "/")
            return f"./{suffix}"
    return value


def main() -> int:
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    risky = ROOT / "examples" / "risky_contract.md"
    before = sha256(risky)
    block = invoke([
        "-InputPath", str(risky),
        "-Action", "send",
        "-Destination", "external_partner",
        "-Mode", "gate",
        "-Policy", "workbuddy_contract_policy",
        "-Device", "AUTO",
        "-OutputDir", str(ARTIFACT_DIR),
    ])
    after = sha256(risky)
    passing = invoke([
        "-InputPath", str(ROOT / "examples" / "clean_public_note.md"),
        "-Action", "publish",
        "-Destination", "public_web",
        "-Mode", "gate",
        "-Policy", "default_policy",
        "-Device", "AUTO",
        "-NoSanitizedCopy",
    ])
    warning = invoke([
        "-Text", "合同金额：人民币 120000 元",
        "-Action", "send",
        "-Destination", "external_partner",
        "-Mode", "gate",
        "-Policy", "default_policy",
        "-Device", "AUTO",
        "-NoSanitizedCopy",
    ])
    review = invoke([
        "-InputPath", str(ROOT / "examples" / "missing-file-for-review.txt"),
        "-Action", "upload",
        "-Destination", "external_cloud",
        "-Mode", "gate",
        "-Policy", "default_policy",
        "-Device", "AUTO",
        "-NoSanitizedCopy",
    ])

    checks = {
        "fixed_entry_used": True,
        "block_decision": block.get("decision") == "BLOCK",
        "sanitized_copy_created": bool(block.get("artifacts", {}).get("sanitized_file")),
        "sanitized_recheck_passed": block.get("artifacts", {}).get("sanitized_recheck", {}).get("decision") == "PASS",
        "original_hash_unchanged": before == after == block.get("input", {}).get("sha256"),
        "original_overwritten_false": block.get("privacy", {}).get("original_overwritten") is False,
        "network_calls_zero": block.get("privacy", {}).get("network_calls") == 0,
        "openvino_backend": block.get("model", {}).get("backend") == "openvino-linear",
        "telemetry_disabled": block.get("model", {}).get("telemetry", {}).get("disabled") is True,
        "all_decisions_covered": [
            passing.get("decision"),
            warning.get("decision"),
            block.get("decision"),
            review.get("decision"),
        ] == ["PASS", "WARN", "BLOCK", "REVIEW_REQUIRED"],
    }
    payload = {
        "schema_version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "entry_point": "./scripts/run.ps1",
        "checks": checks,
        "passed": all(checks.values()),
        "original_sha256_before": before,
        "original_sha256_after": after,
        "decision_matrix": {
            "PASS": portable(passing),
            "WARN": portable(warning),
            "BLOCK": portable(block),
            "REVIEW_REQUIRED": portable(review),
        },
    }
    output = EVIDENCE_DIR / "gate_result.json"
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), "passed": payload["passed"], "checks": checks}, ensure_ascii=False, indent=2))
    return 0 if payload["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
