#!/usr/bin/env python3
"""Validate film score briefs and Suno/Udio prompts for detail floor (unlimited length), instrumental lock, composer-name & Higgsfield safety."""

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

BUDGET_SCRIPT = Path(__file__).resolve().parents[2] / "00-cinema-pipeline" / "scripts" / "check_prompt_budget.py"
spec = importlib.util.spec_from_file_location("check_prompt_budget", BUDGET_SCRIPT)
budget_mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(budget_mod)

BANNED_COMPOSERS = [
    "Hans Zimmer", "John Williams", "Howard Shore", "Danny Elfman",
    "Hildur Gudnadottir", "Hildur Guðnadóttir", "Ludwig Goransson", "Ludwig Göransson",
    "Daniel Pemberton", "Nicholas Britell", "Colin Stetson", "Jonny Greenwood",
    "Jon Brion", "Gustavo Santaolalla", "Mac Quayle", "Ennio Morricone",
    "Joe Hisaishi", "Ryuichi Sakamoto", "Max Richter", "Jóhann Jóhannsson",
    "Trent Reznor", "Atticus Ross", "Thomas Newman", "Alexandre Desplat",
]


def _scan_banned_names(text: str) -> list[str]:
    return [name for name in BANNED_COMPOSERS if re.search(re.escape(name), text, re.I)]


def validate_json_brief(data: dict, platform: str, lang: str) -> dict:
    errors: list[str] = []
    warnings: list[str] = []

    leaks = budget_mod.find_higgsfield_leaks(json.dumps(data, ensure_ascii=False))
    if leaks:
        errors.append(f"Forbidden platform identifier(s) detected {leaks}. Remove immediately!")

    if not data.get("anti_references"):
        errors.append("Missing anti-reference blacklist (anti_references).")
    if not data.get("silence_spots"):
        errors.append("Missing silence spot plan (silence_spots); high risk of listener fatigue.")
    for ch in data.get("characters", []):
        if not ch.get("motif"):
            errors.append(f"Character '{ch.get('name', '?')}' is missing a leitmotif (motif).")

    prompts = data.get("prompts", [])
    if not prompts:
        errors.append("Missing playable music prompts list (prompts).")

    for p in prompts:
        pid = p.get("id", "unknown")
        ptext = str(p.get("text", "")).strip()
        if not ptext:
            errors.append(f"[{pid}] Prompt text is empty.")
            continue
        if not re.search(r"\b(instrumental|no\s+vocals?)\b", ptext, re.I):
            errors.append(f"[{pid}] Missing mandatory instrumental lock ('instrumental' / 'no vocals').")
        hits = _scan_banned_names(ptext)
        if hits:
            errors.append(
                f"[{pid}] Prompt contains real composer name(s) {hits}; replace with acoustic descriptors to avoid copyright rejection!"
            )
        bres = budget_mod.evaluate_budget(ptext, platform, lang)
        if bres["status"] == "FAIL_BRAND_LEAK":
            errors.append(f"[{pid}] {bres['advice']}")
        elif bres["status"] != "PASS":
            warnings.append(f"[{pid}] {bres['advice']}")

    if not data.get("stems_and_mixing"):
        warnings.append("Consider adding stems & DAW mixing notes (stems_and_mixing).")

    return {"passed": len(errors) == 0, "prompt_count": len(prompts), "errors": errors, "warnings": warnings}


def validate_md_brief(md_text: str, platform: str, lang: str) -> dict:
    errors: list[str] = []
    warnings: list[str] = []

    leaks = budget_mod.find_higgsfield_leaks(md_text)
    if leaks:
        errors.append(f"Forbidden platform identifier(s) detected {leaks}. Remove immediately!")

    if not re.search(r"\bAnti-Reference", md_text, re.I):
        errors.append("Brief is missing an Anti-Reference section.")
    if not re.search(r"\bSilence\s+Spot", md_text, re.I):
        errors.append("Brief is missing a Silence Spot plan.")

    code_blocks = re.findall(r"```(?:text|prompt)?\n(.*?)```", md_text, re.S)
    if not code_blocks:
        errors.append("No ``` fenced code blocks containing music prompts were found.")

    for idx, block in enumerate(code_blocks, start=1):
        b = block.strip()
        if not b or "{{" in b:
            continue
        if not re.search(r"\b(instrumental|no\s+vocals?)\b", b, re.I):
            errors.append(f"[Prompt #{idx}] Missing mandatory instrumental lock ('instrumental' / 'no vocals').")
        hits = _scan_banned_names(b)
        if hits:
            errors.append(f"[Prompt #{idx}] Banned real composer name(s) detected {hits}!")
        bres = budget_mod.evaluate_budget(b, platform, lang)
        if bres["status"] == "FAIL_BRAND_LEAK":
            errors.append(f"[Prompt #{idx}] {bres['advice']}")
        elif bres["status"] != "PASS":
            warnings.append(f"[Prompt #{idx}] {bres['advice']}")

    return {"passed": len(errors) == 0, "prompt_count": len(code_blocks), "errors": errors, "warnings": warnings}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate film score briefs and Suno/Udio prompts for copyright safety and detail completeness (unlimited length)."
    )
    parser.add_argument("brief", help="Path to Score Brief .json or .md file")
    parser.add_argument("--platform", default="suno", choices=["suno", "suno_compact", "udio"])
    parser.add_argument("--lang", default="en", choices=["zh", "en"])
    parser.add_argument("--json", action="store_true", help="Output result as JSON")
    args = parser.parse_args()

    p = Path(args.brief)
    raw = p.read_text(encoding="utf-8")
    res = (
        validate_json_brief(json.loads(raw), args.platform, args.lang)
        if p.suffix.lower() == ".json"
        else validate_md_brief(raw, args.platform, args.lang)
    )

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"[{'PASS' if res['passed'] else 'FAIL'}] prompts={res.get('prompt_count', 0)} | errors={len(res['errors'])}")
        for e in res["errors"]:
            print("  ERROR:", e)
        for w in res["warnings"]:
            print("  WARN:", w)
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
