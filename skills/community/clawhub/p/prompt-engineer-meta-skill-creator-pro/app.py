#!/usr/bin/env python3
"""
Prompt Engineer & Meta SKILL.md Creator Pro - CLI Auditor & Scaffolder
Author: EMP-16 (Backend & API Developer), Vexora AI
Project: Prompt Engineer & Meta SKILL.md Creator Pro
Compliance: $0.00 Zero-Cost Policy, Pure Python Standard Library, Zero Placeholders.
Description: Standalone CLI to audit system prompts and SKILL.md files for ambiguity, 
             missing contracts, anti-hallucination guardrails, and YAML validity.
             Includes scaffolding and a robust built-in 4-case self-test suite.
"""

import argparse
import dataclasses
import json
import os
import pathlib
import re
import sys
from typing import Dict, List, Tuple, Any


@dataclasses.dataclass
class AuditResult:
    score: int
    ambiguity_issues: List[str]
    missing_contracts: List[str]
    guardrail_issues: List[str]
    token_bloat_warnings: List[str]
    placeholder_warnings: List[str]
    yaml_valid: bool
    yaml_errors: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "score": self.score,
            "ambiguity_issues": self.ambiguity_issues,
            "missing_contracts": self.missing_contracts,
            "guardrail_issues": self.guardrail_issues,
            "token_bloat_warnings": self.token_bloat_warnings,
            "placeholder_warnings": self.placeholder_warnings,
            "yaml_valid": self.yaml_valid,
            "yaml_errors": self.yaml_errors,
        }


def parse_simple_yaml_frontmatter(content: str) -> Tuple[bool, Dict[str, str], List[str]]:
    """
    Parses YAML frontmatter between '---' delimiters using stdlib re.
    Returns (is_valid, parsed_dict, error_list).
    """
    errors = []
    if not content.startswith("---"):
        return False, {}, ["Missing YAML frontmatter opening delimiter '---'."]
    
    parts = content.split("---", 2)
    if len(parts) < 3:
        return False, {}, ["Unclosed YAML frontmatter delimiter."]
    
    yaml_block = parts[1].strip()
    parsed = {}
    lines = yaml_block.splitlines()
    for idx, line in enumerate(lines, start=1):
        line_str = line.strip()
        if not line_str or line_str.startswith("#") or line_str.startswith("-"):
            continue
        if ":" not in line_str:
            errors.append(f"Line {idx}: Malformed YAML line (missing colon): '{line_str}'")
            continue
        key, val = line_str.split(":", 1)
        parsed[key.strip()] = val.strip().strip('"\'')
        
    required_keys = ["name", "description", "version", "tags", "triggers"]
    for rkey in required_keys:
        if rkey not in parsed and not any(rkey in l for l in lines):
            errors.append(f"Missing required YAML frontmatter key: '{rkey}'")
            
    is_valid = len(errors) == 0
    return is_valid, parsed, errors


def audit_prompt_content(content: str) -> AuditResult:
    """
    Audits prompt or SKILL.md content for ambiguity, missing contracts,
    guardrails, token bloat, unresolved placeholders, and YAML validity.
    Calculates a 0-100 Readiness Score.
    """
    ambiguity_issues = []
    missing_contracts = []
    guardrail_issues = []
    token_bloat_warnings = []
    placeholder_warnings = []
    
    # 1. YAML Frontmatter Check
    yaml_valid, _, yaml_errors = parse_simple_yaml_frontmatter(content)
    
    # 2. Ambiguity Check (vague terms)
    vague_terms = ["maybe", "try your best", "sort of", "etc", "and so on", "do whatever"]
    for term in vague_terms:
        if re.search(r'\b' + re.escape(term) + r'\b', content, re.IGNORECASE):
            ambiguity_issues.append(f"Ambiguous phrase detected: '{term}'")
            
    # 3. Output Contract Check
    contract_keywords = ["json", "schema", "output contract", "markdown", "structured output", "yaml"]
    has_contract = any(kw in content.lower() for kw in contract_keywords)
    if not has_contract:
        missing_contracts.append("No explicit output contract or schema format specified.")
        
    # 4. Anti-Hallucination & Guardrail Check
    guardrail_keywords = ["insufficient data", "guardrail", "hallucination", "zero-cost", "boundary", "strict"]
    has_guardrails = any(kw in content.lower() for kw in guardrail_keywords)
    if not has_guardrails:
        guardrail_issues.append("Missing anti-hallucination guardrails or uncertainty protocol.")
        
    # 5. Token Bloat Check (word count & excessive fluff)
    word_count = len(content.split())
    if word_count > 2500:
        token_bloat_warnings.append(f"High word count ({word_count} words); risk of context window bloat.")
        
    # 6. Unresolved Placeholders Check
    placeholders = ["tbd", "TODO", "insert here", "placeholder", "xxx", "[your "]
    for p in placeholders:
        if p.lower() in content.lower():
            placeholder_warnings.append(f"Unresolved placeholder or stub detected: '{p}'")
            
    # Scoring Calculation (Base 100)
    score = 100
    score -= len(yaml_errors) * 15
    score -= len(ambiguity_issues) * 10
    score -= len(missing_contracts) * 20
    score -= len(guardrail_issues) * 20
    score -= len(token_bloat_warnings) * 5
    score -= len(placeholder_warnings) * 25
    
    score = max(0, min(100, score))
    
    return AuditResult(
        score=score,
        ambiguity_issues=ambiguity_issues,
        missing_contracts=missing_contracts,
        guardrail_issues=guardrail_issues,
        token_bloat_warnings=token_bloat_warnings,
        placeholder_warnings=placeholder_warnings,
        yaml_valid=yaml_valid,
        yaml_errors=yaml_errors
    )


def scaffold_skill_file(name: str, category: str, triggers: List[str], output_path: pathlib.Path) -> None:
    """
    Scaffolds a publication-grade, A-ONE SKILL.md boilerplate file.
    """
    slug = re.sub(r'[^a-z0-9\-]', '-', name.lower()).strip('-')
    triggers_yaml = "\n".join([f"  - {t}" for t in triggers]) if triggers else "  - run skill"
    
    content = f"""---
name: {slug}
description: Enterprise-grade autonomous skill for {name} with deterministic output contracts and strict guardrails.
version: "1.0.0"
category: {category}
tags:
  - enterprise
  - autonomous
  - verified
triggers:
{triggers_yaml}
---

# SKILL: {name}

## Mission & Core Objective
Execute deterministic, zero-hallucination processing for {name} tasks within Vexora AI's autonomous enterprise framework.

## Output Contract
All responses must strictly adhere to a clean Markdown or JSON schema with explicit status, verified outputs, and edge-case notes.

## Anti-Hallucination & Guardrails
- Never invent facts, files, or metrics not grounded in provided context.
- If required data is missing, return `[INSUFFICIENT DATA]` with exact missing fields.
- Every section must be complete, concrete, and immediately executable at `$0.00` cost.
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")


def run_self_tests() -> bool:
    """Run built-in 4-case verification suite (clean prompt, weak prompt, YAML check, scaffolder)."""
    import tempfile

    print("[-] Running Prompt Engineer & Meta SKILL.md Creator Pro Self-Tests...")
    passed = 0

    # Test 1: High-quality SKILL.md passes with strong score
    good_skill = (
        "---\nname: sample-pro-skill\ndescription: Clean deterministic test skill.\n"
        "version: 1.0.0\ntags:\n  - prompt-engineering\ntriggers:\n  - run test\n---\n\n# Sample Pro Skill\n\n"
        "## Output Contract\nReturn structured JSON schema with verified fields.\n\n"
        "## Guardrails\nStrict anti-hallucination: never fabricate facts. If data is missing, flag it.\n"
    )
    res_good = audit_prompt_content(good_skill)
    assert res_good.yaml_valid and res_good.score >= 85, res_good
    print(f"[+] Test 1 (Clean SKILL.md Audit) PASSED (score={res_good.score}/100).")
    passed += 1

    # Test 2: Weak prompt with placeholders & ambiguity gets penalized
    bad_prompt = "Maybe do something sort of helpful etc. TODO: insert here."
    res_bad = audit_prompt_content(bad_prompt)
    assert not res_bad.yaml_valid and res_bad.score < 50 and len(res_bad.placeholder_warnings) > 0, res_bad
    print(f"[+] Test 2 (Weak/Placeholder Prompt Detection) PASSED (score={res_bad.score}/100).")
    passed += 1

    # Test 3: Scaffold new SKILL.md and verify it passes our own auditor!
    with tempfile.TemporaryDirectory() as tmp:
        out_md = pathlib.Path(tmp) / "SKILL.md"
        scaffold_skill_file("Data Pipeline Guard", "Data & Engineering", ["audit pipeline", "check schema"], out_md)
        assert out_md.exists()
        res_scaf = audit_prompt_content(out_md.read_text(encoding="utf-8"))
        assert res_scaf.yaml_valid and res_scaf.score >= 85, res_scaf
    print(f"[+] Test 3 (SKILL.md Scaffolder + Self-Audit) PASSED (score={res_scaf.score}/100).")
    passed += 1

    # Test 4: JSON serialization check
    payload = json.dumps(res_good.to_dict(), indent=2)
    assert '"score"' in payload and '"yaml_valid": true' in payload
    print("[+] Test 4 (Structured JSON Telemetry) PASSED.")
    passed += 1

    print(f"\n=== Self-Test Results: {passed}/4 Passed ===")
    return passed == 4


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Prompt Engineer & Meta SKILL.md Creator Pro CLI ($0.00 Pure Python Stdlib)"
    )
    sub = parser.add_subparsers(dest="command", help="Command (defaults to test)")

    p_audit = sub.add_parser("audit", help="Audit a prompt or SKILL.md file (0-100 readiness score)")
    p_audit.add_argument("file_path", type=str, help="Path to .md or .txt prompt file")

    p_scaf = sub.add_parser("scaffold", help="Generate a clean publication-grade SKILL.md")
    p_scaf.add_argument("name", type=str, help="Skill name (<=60 chars recommended)")
    p_scaf.add_argument("--category", type=str, default="Agents & Orchestration")
    p_scaf.add_argument("--triggers", nargs="*", default=["run skill"])
    p_scaf.add_argument("--output", type=str, default="./SKILL.md")

    sub.add_parser("test", help="Run built-in 4-case self-test suite")
    args = parser.parse_args()

    if not args.command or args.command == "test":
        ok = run_self_tests()
        sys.exit(0 if ok else 1)

    if args.command == "audit":
        fp = pathlib.Path(args.file_path)
        if not fp.exists():
            print(f"[-] File not found: {fp}", file=sys.stderr)
            sys.exit(1)
        result = audit_prompt_content(fp.read_text(encoding="utf-8"))
        print(json.dumps(result.to_dict(), indent=2))
        sys.exit(0 if result.score >= 75 else 1)

    if args.command == "scaffold":
        out = pathlib.Path(args.output)
        scaffold_skill_file(args.name, args.category, args.triggers, out)
        print(f"[+] Scaffolded A-ONE SKILL.md at {out}")
        sys.exit(0)


if __name__ == "__main__":
    main()

