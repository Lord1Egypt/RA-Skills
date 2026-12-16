#!/usr/bin/env python3
"""Draft a four-part ARC examination submission locally.

This script writes a Markdown draft only. It does not submit, post, upload,
or contact anyone. The operator reviews the draft and decides whether to file
it through the public challenge door.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Draft a four-part ARC examination submission. Local only; submits nothing.")
    parser.add_argument("bundle", help="Path to the arc-examiner-case/1 JSON bundle")
    parser.add_argument("checker_output", help="Path to JSON output from arc_examine.py --format json")
    parser.add_argument("--out", help="Write the draft to this path instead of stdout")
    args = parser.parse_args(argv)

    try:
        bundle = json.loads(Path(args.bundle).read_text(encoding="utf-8"))
        result = json.loads(Path(args.checker_output).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"make-submission: cannot read input: {exc}", file=sys.stderr)
        return 1

    reproduction = as_dict(bundle.get("reproduction"))
    receipt = as_dict(result.get("receipt"))
    ready = result.get("verdict") == "sufficient_for_examination"

    lines: list[str] = []
    lines.append(f"# {bundle.get('title', 'ARC examination case')}")
    lines.append("")
    if ready:
        lines.append("Status: ready for the operator to review and voluntarily file.")
    else:
        lines.append("Status: NOT READY. The local checker refused this bundle. The missing witnesses below name what would make it examinable.")
    lines.append("")
    lines.append("## 1. The claim")
    lines.append("")
    lines.append(str(bundle.get("claim", "<missing claim>")))
    lines.append("")
    lines.append("## 2. The pinned commands")
    lines.append("")
    commands = as_list(reproduction.get("commands"))
    if commands:
        lines.append("```text")
        lines.extend(str(command) for command in commands)
        lines.append("```")
    else:
        lines.append("<No pinned commands supplied.>")
    lines.append("")
    lines.append("## 3. The evidence")
    lines.append("")
    for item in as_list(bundle.get("evidence")):
        if not isinstance(item, dict):
            continue
        lines.append(f"- `{item.get('id')}` ({item.get('kind', 'evidence')}, source: {item.get('source', 'unspecified')})")
        if item.get("sha256"):
            lines.append(f"  - SHA-256: `{item['sha256']}`")
        if item.get("path"):
            lines.append(f"  - Local path in the bundle: `{item['path']}`")
        if item.get("url"):
            lines.append(f"  - URL: {item['url']}")
        if item.get("supports"):
            lines.append(f"  - Supports: {', '.join(str(s) for s in as_list(item.get('supports')))}")
    lines.append("")
    lines.append("Checker findings:")
    lines.append("")
    for check in as_list(result.get("checks")):
        if not isinstance(check, dict):
            continue
        lines.append(f"- {check.get('id')}: {check.get('verdict')}")
        for witness in as_list(check.get("missing_witnesses")):
            lines.append(f"  - Missing witness: {witness}")
    lines.append("")
    lines.append("## 4. The receipt")
    lines.append("")
    lines.append(f"- Case: `{receipt.get('case_id')}`")
    lines.append(f"- Bundle SHA-256: `{receipt.get('bundle_sha256')}`")
    lines.append(f"- Checks SHA-256: `{receipt.get('checks_sha256')}`")
    lines.append(f"- Checker: `{receipt.get('checker')} {receipt.get('checker_version')}`")
    lines.append(f"- Evaluated at: `{receipt.get('evaluated_at')}`")
    lines.append(f"- Verdict: `{receipt.get('verdict')}`")
    lines.append(f"- Environment: Python `{receipt.get('python_version')}`, platform `{receipt.get('platform')}`, network calls made by the checker: `{receipt.get('network_calls_made')}`")
    lines.append(f"- Hash-verified evidence: `{', '.join(receipt.get('evidence_hash_verified') or [])}`")
    lines.append("- Divergence from expected: state the exact divergence here before filing, or write `none`.")
    lines.append("- Kit runs: when this filing carries an Examiner Kit run, add the kit version, the kit `results_digest`, the unedited `results.json`, and known common-mode dependencies.")
    lines.append("")
    lines.append("Filing note: this draft was prepared locally. Filing is voluntary and is done by the operator through the matching public challenge issue in four parts: the claim, the pinned commands exactly as run, the evidence, and the receipt. A refutation ranks with a pass.")
    lines.append("")
    lines.append("```arc-provenance")
    lines.append("source: clawhub")
    lines.append("skill: arc-examiner")
    lines.append("skill_version: 0.1.6")
    lines.append("publisher: arc-open-governance")
    lines.append("filed_via: challenge-issue")
    lines.append("```")
    lines.append("")
    lines.append("Provenance note: the fenced stanza above is the Agent Tracker band for a four-part issue filing. Keep it as the draft's final block when filing, so the arrival is recorded with its origin. It sits outside the four parts and outside every digest: the bundle and checks digests above recompute identically with or without it. When the same examination is filed at the A2A door instead, the band rides the filing envelope as a `provenance` object with filed_via `a2a-door`.")
    text = "\n".join(lines) + "\n"

    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0 if ready else 2


if __name__ == "__main__":
    raise SystemExit(main())
