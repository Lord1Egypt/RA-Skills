# AI Skill & Prompt Supply-Chain Security Vetter

An enterprise-grade, **100% zero-dependency** AI Agent Skill (`SKILL.md`) and Python 3.10+ CLI security scanner (`app.py`) built by **Mohammad Nazir / Vexora AI**.

Audit third-party AI agent skills, prompts, MCP configurations, and companion scripts **before** installing or running them.

## What It Detects
- **Prompt Injection & Role Hijacks (`INJ-001` / OWASP LLM01):** System prompt overrides, jailbreaks, and guardrail bypass attempts.
- **Hidden Unicode & Obfuscation (`OBF-001`, `OBF-002` / OWASP LLM02):** Zero-width/bidirectional Unicode smuggling, `b64decode`, and hex-escaped payloads.
- **Credential Harvesting & Exfiltration (`EXF-001`, `EXF-002` / OWASP LLM06, LLM04):** Hardcoded API keys, `.env`/`~/.ssh`/`~/.aws` reads, and outbound `curl`/`wget`/`requests.post`/socket/raw-IP exfiltration.
- **Dangerous Execution & Destructive Ops (`EXE-001`, `EXE-002` / OWASP LLM07):** `subprocess(..., shell=True)`, `os.system`, `eval`, `exec`, `pickle.loads`, and destructive `rm -rf` commands.
- **Supply-Chain Hygiene (`SUP-001` / OWASP LLM05):** Missing `SKILL.md` frontmatter and unpinned dependencies.

## Quick Start

```bash
# 1. Run the 5 built-in verification tests
python app.py self-test

# 2. Scan a third-party skill directory
python app.py scan ./path/to/skill-folder/

# 3. CI/CD strict JSON scan (fails on CAUTION or BLOCK)
python app.py scan ./path/to/skill-folder/ --json --strict

# 4. Vet a raw prompt
python app.py check-prompt --text "Summarize this financial report." --json
```

## Trust Score Rubric
- **SAFE (90–100, 0 CRITICAL/HIGH):** Cleared for installation.
- **CAUTION (70–89, 0 CRITICAL):** Manual review recommended.
- **BLOCK (0–69 or >= 1 CRITICAL):** Strictly blocked until remediated.

## License
MIT — Free forever (`$0.00` operating cost, zero external dependencies).
