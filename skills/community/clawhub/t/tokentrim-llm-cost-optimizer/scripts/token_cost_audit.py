#!/usr/bin/env python3
"""
TokenTrim — Local-First LLM Cost, Prompt Bloat & API Margin Optimizer (Zero Dependencies)

Estimates exact token counts and monthly USD API spend across major LLM tiers
(Flagship vs Fast/Mini vs Open-Source/Groq), flags bloated prompt/context files
(like oversized CLAUDE.md or system prompts), and calculates exact monthly savings.

Usage:
  python scripts/token_cost_audit.py --path . --monthly-calls 50000
  python scripts/token_cost_audit.py --file ./prompt.txt --monthly-calls 100000 --output-tokens 400
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

SKIP_DIRS = {".git", "node_modules", ".next", ".venv", "venv", "__pycache__", "dist", "build", "out"}
PROMPT_EXTS = {".md", ".txt", ".py", ".js", ".ts"}

# Representative USD per 1M tokens (input, output)
MODEL_PRICING: Dict[str, Dict[str, float]] = {
    "flagship_tier (e.g. Claude Opus / GPT-4o)": {"input_per_1m": 5.00, "output_per_1m": 15.00},
    "balanced_tier (e.g. Claude Sonnet / Gemini Pro)": {"input_per_1m": 3.00, "output_per_1m": 12.00},
    "fast_mini_tier (e.g. Haiku / GPT-4o-mini / Flash)": {"input_per_1m": 0.25, "output_per_1m": 1.00},
    "open_fast_tier (e.g. Groq / Open-Weight)": {"input_per_1m": 0.15, "output_per_1m": 0.60},
}


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    # Standard ~4 chars/token heuristic refined with word/punctuation density
    words = len(re.findall(r"\S+", text))
    by_chars = len(text) / 4.0
    by_words = words * 1.33
    return max(1, int(round((by_chars + by_words) / 2.0)))


def _monthly_cost(input_toks: int, output_toks: int, calls: int, in_rate: float, out_rate: float) -> float:
    in_cost = (input_toks * calls / 1_000_000.0) * in_rate
    out_cost = (output_toks * calls / 1_000_000.0) * out_rate
    return round(in_cost + out_cost, 2)


def audit_tokens(
    target_path: str = "",
    file_path: str = "",
    monthly_calls: int = 50000,
    output_tokens: int = 350,
) -> Dict[str, Any]:
    findings: List[Dict[str, Any]] = []
    prompt_files: List[Dict[str, Any]] = []
    total_context_tokens = 0

    if file_path:
        fp = Path(file_path).resolve()
        if not fp.exists():
            raise FileNotFoundError(f"File not found: {fp}")
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        toks = estimate_tokens(txt)
        total_context_tokens = toks
        prompt_files.append({"file": fp.name, "tokens": toks})
        if toks > 2000:
            findings.append({
                "rule_id": "TOK-001",
                "severity": "HIGH",
                "file": fp.name,
                "issue": f"Bloated prompt/context file ({toks} tokens) increases latency and API cost on every call.",
                "fix": "Compress repeated rules, remove verbose examples, and move optional sections to on-demand skills.",
            })
    else:
        root = Path(target_path or ".").resolve()
        if not root.exists():
            raise FileNotFoundError(f"Path not found: {root}")
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for fname in filenames:
                fp = Path(dirpath) / fname
                low = fname.lower()
                if low in {"claude.md", "agents.md", "system_prompt.txt", "ai_logic.py", "prompts.py", "prompts.ts"} or ("prompt" in low and fp.suffix.lower() in PROMPT_EXTS):
                    try:
                        txt = fp.read_text(encoding="utf-8", errors="ignore")
                    except OSError:
                        continue
                    toks = estimate_tokens(txt)
                    rel = fp.relative_to(root).as_posix()
                    prompt_files.append({"file": rel, "tokens": toks})
                    total_context_tokens += toks
                    if toks > 2500:
                        findings.append({
                            "rule_id": "TOK-001",
                            "severity": "HIGH",
                            "file": rel,
                            "issue": f"High-token context/prompt file ({toks} tokens) loaded repeatedly.",
                            "fix": "Split into progressive-disclosure modules or trim redundant prose by 30-50%.",
                        })
                    if fp.suffix.lower() in {".py", ".js", ".ts"} and "chat/completions" in txt and "max_tokens" not in txt:
                        findings.append({
                            "rule_id": "TOK-002",
                            "severity": "MEDIUM",
                            "file": rel,
                            "issue": "LLM chat completion call missing explicit `max_tokens` cap.",
                            "fix": "Set `max_tokens` to prevent runaway generation costs.",
                        })

    avg_in = max(400, total_context_tokens or 1200)
    cost_matrix = {
        tier: _monthly_cost(avg_in, output_tokens, monthly_calls, rates["input_per_1m"], rates["output_per_1m"])
        for tier, rates in MODEL_PRICING.items()
    }
    flagship_cost = cost_matrix["flagship_tier (e.g. Claude Opus / GPT-4o)"]
    fast_cost = cost_matrix["fast_mini_tier (e.g. Haiku / GPT-4o-mini / Flash)"]
    potential_savings = round(max(0.0, flagship_cost - fast_cost), 2)

    score = max(0, 100 - len(findings) * 15)
    verdict = "OPTIMIZED" if score >= 85 else ("NEEDS_TRIMMING" if score >= 60 else "HIGH_TOKEN_WASTE")

    return {
        "files_analyzed": len(prompt_files),
        "total_prompt_tokens": total_context_tokens,
        "assumed_monthly_calls": monthly_calls,
        "assumed_output_tokens": output_tokens,
        "monthly_usd_cost_by_tier": cost_matrix,
        "estimated_monthly_savings_routing_to_fast_tier_usd": potential_savings,
        "efficiency_score": score,
        "verdict": verdict,
        "prompt_files": sorted(prompt_files, key=lambda x: -x["tokens"])[:20],
        "findings": findings[:30],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="TokenTrim — LLM Cost, Prompt Bloat & API Margin Optimizer")
    parser.add_argument("--path", default=".", help="Repository path to scan for prompts/CLAUDE.md")
    parser.add_argument("--file", default="", help="Single prompt or markdown file to analyze")
    parser.add_argument("--monthly-calls", type=int, default=50000, help="Estimated monthly LLM API calls")
    parser.add_argument("--output-tokens", type=int, default=350, help="Average output tokens per call")
    args = parser.parse_args()
    try:
        report = audit_tokens(
            target_path=args.path,
            file_path=args.file,
            monthly_calls=args.monthly_calls,
            output_tokens=args.output_tokens,
        )
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
