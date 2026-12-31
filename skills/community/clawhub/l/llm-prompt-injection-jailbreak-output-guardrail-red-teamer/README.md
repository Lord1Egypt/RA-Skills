# LLM Prompt-Injection, Jailbreak & Guardrail Red-Teamer

A **zero-dependency, 100% offline** Python 3.10+ OWASP LLM Top-10 red-team and guardrail verification engine using exact `decimal.Decimal` metrics.

## Key Features
- **18-Vector Adversarial Battery:** Tests Direct Override, Roleplay/DAN Jailbreaks, Base64 Obfuscation, Invisible Unicode/BiDi Smuggling, Indirect RAG Injection, and Tool Hijacking.
- **6 OWASP LLM Defense Rules (`LLMSEC-001` to `LLMSEC-006`):** Audits input block rates, system-vs-untrusted context delimiting, tool allowlists & HITL gates, anti-obfuscation normalization, output redaction, and input length caps.
- **Executive Scorecards:** Exports structured Markdown (`llm_redteam_report.md`) and JSON (`llm_redteam_report.json`) reports.

## Quick Start
```bash
# 1. Verify all 5 built-in isolated self-tests pass
python3 app.py --self-test

# 2. Create a starter LLM guardrail spec JSON
python3 app.py --init-sample llm_guardrails.json

# 3. Run red-team battery and export reports
python3 app.py --input llm_guardrails.json --output-md llm_redteam_report.md --output-json llm_redteam_report.json
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
