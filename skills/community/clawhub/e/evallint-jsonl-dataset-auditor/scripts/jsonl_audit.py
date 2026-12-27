#!/usr/bin/env python3
"""
EvalLint — LLM Prompt & JSONL Fine-Tuning / Eval Dataset Auditor
Zero-dependency Python 3 validator that scans .jsonl datasets locally for
invalid JSON lines, malformed chat schemas (`messages` / `role` / `content`),
duplicate prompts, empty completions, extreme token-length outliers, and
accidental PII/API-key leaks. Outputs a 0-100 Training Readiness Score.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any


VALID_ROLES = {"system", "user", "assistant", "tool", "developer"}
SECRET_OR_PII_RE = re.compile(
    r"(?:sk-[A-Za-z0-9]{20,}|gsk_[A-Za-z0-9]{16,}|AIza[0-9A-Za-z\-_]{20,}|\b\d{3}-\d{2}-\d{4}\b|\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b)"
)


def est_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def audit_jsonl(path: Path, max_tokens: int = 8192) -> dict[str, Any]:
    raw_lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    total_rows = 0
    invalid_json = 0
    schema_errors = 0
    empty_completions = 0
    duplicate_prompts = 0
    pii_leaks = 0
    over_budget = 0
    token_counts: list[int] = []
    seen_hashes: set[str] = set()
    role_counts: Counter[str] = Counter()
    sample_issues: list[dict[str, Any]] = []

    def add_issue(rule_id: str, sev: str, line_no: int, msg: str, fix: str) -> None:
        if len(sample_issues) < 35:
            sample_issues.append({"rule_id": rule_id, "severity": sev, "line": line_no, "issue": msg, "fix": fix})

    for idx, line in enumerate(raw_lines, 1):
        s = line.strip()
        if not s:
            continue
        total_rows += 1

        try:
            row = json.loads(s)
        except json.JSONDecodeError as exc:
            invalid_json += 1
            add_issue("DATA-001", "CRITICAL", idx, f"Invalid JSON syntax: {exc.msg}", "Fix JSON escaping or remove corrupted line.")
            continue

        if not isinstance(row, dict):
            schema_errors += 1
            add_issue("DATA-002", "CRITICAL", idx, "Row is not a JSON object.", "Wrap each training example in a JSON object with `messages` or `prompt`/`completion`.")
            continue

        # Extract text depending on OpenAI chat (`messages`) or prompt/completion format
        row_text = ""
        prompt_key = ""
        if "messages" in row:
            msgs = row.get("messages")
            if not isinstance(msgs, list) or len(msgs) < 2:
                schema_errors += 1
                add_issue("DATA-002", "CRITICAL", idx, "`messages` must be a list of at least 2 turns (user + assistant).", "Provide valid multi-turn chat messages.")
                continue
            has_assistant = False
            for m in msgs:
                if not isinstance(m, dict) or m.get("role") not in VALID_ROLES or not isinstance(m.get("content"), str):
                    schema_errors += 1
                    add_issue("DATA-002", "HIGH", idx, f"Invalid message object or role `{m.get('role') if isinstance(m, dict) else type(m).__name__}`.", "Ensure every message has valid `role` and string `content`.")
                    continue
                role = m["role"]
                content = m["content"].strip()
                role_counts[role] += 1
                row_text += " " + content
                if role == "user" and not prompt_key:
                    prompt_key = content
                if role == "assistant":
                    has_assistant = True
                    if not content:
                        empty_completions += 1
                        add_issue("DATA-003", "HIGH", idx, "Assistant turn has empty content.", "Populate a valid target completion or drop this row.")
            if not has_assistant:
                empty_completions += 1
                add_issue("DATA-003", "HIGH", idx, "Row missing an `assistant` completion turn.", "Add an assistant target response for supervised fine-tuning.")
        elif "prompt" in row and "completion" in row:
            p = str(row.get("prompt") or "").strip()
            c = str(row.get("completion") or "").strip()
            prompt_key = p
            row_text = f"{p} {c}"
            if not c:
                empty_completions += 1
                add_issue("DATA-003", "HIGH", idx, "Empty `completion` field.", "Provide non-empty completion text.")
        else:
            schema_errors += 1
            add_issue("DATA-002", "HIGH", idx, "Unrecognized dataset row schema (missing `messages` or `prompt`/`completion`).", "Convert rows to OpenAI chat JSONL (`{\"messages\": [...]}`).")
            continue

        # Duplicate prompt check
        if prompt_key:
            h = hashlib.sha256(prompt_key.lower().encode("utf-8")).hexdigest()[:16]
            if h in seen_hashes:
                duplicate_prompts += 1
                if duplicate_prompts <= 5:
                    add_issue("DATA-004", "MEDIUM", idx, "Duplicate user prompt detected (causes overfitting & eval leakage).", "Deduplicate identical prompts before training.")
            else:
                seen_hashes.add(h)

        # Token length budget check
        toks = est_tokens(row_text)
        token_counts.append(toks)
        if toks > max_tokens:
            over_budget += 1
            add_issue("DATA-005", "MEDIUM", idx, f"Estimated {toks} tokens exceeds `--max-tokens {max_tokens}`.", "Truncate or chunk oversized examples to prevent silent truncation.")

        # PII / Secret leak check
        if SECRET_OR_PII_RE.search(row_text):
            pii_leaks += 1
            add_issue("DATA-006", "CRITICAL", idx, "Potential PII (email/SSN) or API key detected in training row.", "Scrub/anonymize PII and secrets before uploading dataset to any model provider.")

    score = 100
    score -= min(40, invalid_json * 15)
    score -= min(30, schema_errors * 10)
    score -= min(35, pii_leaks * 20)
    score -= min(20, empty_completions * 8)
    score -= min(15, duplicate_prompts * 4)
    score -= min(10, over_budget * 3)
    score = max(0, min(100, score))

    if score >= 85 and pii_leaks == 0 and invalid_json == 0:
        verdict = "TRAINING_READY"
    elif pii_leaks > 0 or invalid_json > 0 or score < 55:
        verdict = "BLOCK_TRAINING_UPLOAD"
    else:
        verdict = "CLEAN_DATASET_FIRST"

    return {
        "file": str(path),
        "total_rows": total_rows,
        "valid_rows": max(0, total_rows - invalid_json - schema_errors),
        "role_distribution": dict(role_counts),
        "token_stats": {
            "avg_est_tokens": round(sum(token_counts) / max(1, len(token_counts)), 1),
            "max_est_tokens": max(token_counts) if token_counts else 0,
            "over_budget_rows": over_budget,
        },
        "defect_counts": {
            "invalid_json": invalid_json,
            "schema_errors": schema_errors,
            "empty_completions": empty_completions,
            "duplicate_prompts": duplicate_prompts,
            "pii_or_secret_leaks": pii_leaks,
        },
        "readiness_score": score,
        "verdict": verdict,
        "findings": sample_issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="EvalLint — LLM JSONL Fine-Tune & Eval Dataset Auditor")
    parser.add_argument("file", help="Path to .jsonl dataset file")
    parser.add_argument("--max-tokens", type=int, default=8192, help="Maximum estimated tokens per row (default: 8192)")
    args = parser.parse_args()

    fp = Path(args.file).resolve()
    if not fp.is_file():
        print(json.dumps({"error": f"File not found: {args.file}"}), file=sys.stderr)
        return 1

    print(json.dumps(audit_jsonl(fp, max_tokens=args.max_tokens), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
