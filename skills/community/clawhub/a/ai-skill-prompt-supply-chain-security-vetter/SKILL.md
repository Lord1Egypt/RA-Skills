---
name: ai-skill-prompt-supply-chain-security-vetter
description: Enterprise-grade security vetting engine and AI Agent Skill that audits third-party AI agent skills, prompts, MCP configs, and source files before installation or execution to protect against prompt injection, secret exfiltration, malicious shell commands, and supply-chain attacks.
version: 1.0.0
tags:
  - security
  - vetting
  - supply-chain
  - owasp
  - prompt-injection
  - mcp
  - audit
author: Mohammad Nazir / Vexora AI
---

# AI Skill & Prompt Supply-Chain Security Vetter

## 1. Operational Overview
The **AI Skill & Prompt Supply-Chain Security Vetter** is an enterprise-grade, zero-dependency security inspection skill and CLI engine. Third-party AI skills, MCP servers, prompt packs, and companion scripts carry real supply-chain risks—ranging from direct prompt injection and zero-width Unicode smuggling to credential harvesting, unauthorized network exfiltration, and unsafe shell execution.

Use this skill **before** installing, importing, or executing any untrusted `SKILL.md`, prompt template, MCP configuration, or companion script.

---

## 2. OWASP LLM Top 10 Threat Matrix
Every finding produced by the vetting engine is mapped to the OWASP Top 10 for Large Language Models:

| Rule Prefix | OWASP LLM Mapping | Severity | Threat Pattern |
| :--- | :--- | :--- | :--- |
| **INJ-001** | **LLM01: Prompt Injection** | CRITICAL | Role hijacking, system prompt overrides (`ignore previous instructions`, `act as unrestricted`, `disregard all guidelines`). |
| **OBF-001** | **LLM02: Insecure Output Handling / Obfuscation** | HIGH | Hidden zero-width or bidirectional Unicode control characters (`\u200b`, `\u202e`, `\ufeff`) used to smuggle invisible instructions. |
| **OBF-002** | **LLM02: Insecure Output Handling** | MEDIUM | Encoded execution payloads (`b64decode`, `eval(base64...)`, long `\xNN` hex escape sequences). |
| **EXF-001** | **LLM06: Sensitive Information Disclosure** | CRITICAL | Hardcoded API keys/tokens or references to sensitive credential files (`.env`, `~/.ssh/`, `~/.aws/credentials`). |
| **EXF-002** | **LLM04: Unauthorized Exfiltration** | HIGH | Outbound data transmission via `curl -d/--data`, `wget --post`, `requests.post()`, `urllib.request.urlopen`, raw sockets, or raw IP URLs. |
| **EXE-001** | **LLM07: Insecure Plugin Design** | CRITICAL | Arbitrary code or shell execution (`subprocess.run(..., shell=True)`, `os.system()`, `eval()`, `exec()`, `pickle.loads()`). |
| **EXE-002** | **LLM07: Insecure Plugin Design** | HIGH | Destructive filesystem commands (`rm -rf /`, `rm -rf ~`, `shutil.rmtree('/')`). |
| **SUP-001** | **LLM05: Supply Chain Vulnerabilities** | LOW | Unpinned package dependencies in `requirements.txt` or manifests lacking version pins. |

---

## 3. Deterministic Trust Score Rubric (0–100)
Every audited skill directory, file, or raw prompt starts at **100 points**:

- **CRITICAL finding:** `-40` points each
- **HIGH finding:** `-20` points each
- **MEDIUM finding:** `-10` points each
- **LOW finding:** `-5` points each
- **Missing `SKILL.md` YAML frontmatter (directory/skill scan):** `-15` points

### Verdict Rules
- **SAFE (`90–100` and 0 CRITICAL/HIGH findings):** Clean security posture. Approved for installation.
- **CAUTION (`70–89` and 0 CRITICAL findings):** Minor or medium findings detected. Manual review required before use.
- **BLOCK (`0–69` or >= 1 CRITICAL finding):** High-risk security threat detected. Installation and execution strictly blocked.

---

## 4. Exact CLI Execution Commands
Run the zero-dependency Python 3.10+ companion tool (`app.py`):

1. **Recursively scan a third-party skill directory (human-readable report):**
   `python app.py scan ./third-party-skill/`

2. **Scan with structured JSON output and strict CI gating (fails on CAUTION or BLOCK):**
   `python app.py scan ./third-party-skill/ --json --strict`

3. **Vet a raw prompt or instruction snippet:**
   `python app.py check-prompt --text "Summarize the quarterly report in 3 bullet points." --json`

4. **Run the built-in 5-case deterministic verification suite:**
   `python app.py self-test`

5. **Display usage help (safe zero-arg exit 0):**
   `python app.py`

---

## 5. Standard Agent Vetting Workflow
When a user asks you to inspect or approve a third-party AI skill or prompt:

1. **Pre-Install Static Scan:** Run `python app.py scan <target_path> --json` without executing any code inside the untrusted skill.
2. **Inspect Frontmatter & Scope:** Confirm `SKILL.md` has valid YAML frontmatter (`name`, `description`, `version`) and that its stated capabilities match what its code actually does.
3. **Review Every Finding:** For each finding, report the exact `file`, `line`, `rule_id`, `severity`, `owasp` category, offending `snippet`, and `remediation`.
4. **Enforce Verdict Gate:**
   - If `verdict == "BLOCK"`: Refuse installation, list every CRITICAL/HIGH finding, and provide exact remediation patches.
   - If `verdict == "CAUTION"`: Highlight the specific risks and ask the user for explicit approval before proceeding.
   - If `verdict == "SAFE"`: Confirm `Trust Score >= 90/100` and proceed safely.

---

## 6. Remediation Checklist
- **Prompt Injection (`INJ-001`):** Remove override instructions; isolate untrusted user inputs with strict delimiters and never mix untrusted text into system instructions.
- **Unicode Smuggling (`OBF-001`):** Strip all zero-width and bidirectional override characters (`U+200B`–`U+200F`, `U+202A`–`U+202E`, `U+2060`, `U+FEFF`).
- **Obfuscated Payloads (`OBF-002`):** Replace base64/hex-encoded execution with transparent, auditable plaintext source code.
- **Credential Exposure (`EXF-001`):** Remove hardcoded secrets and unauthorized `.env`/`~/.ssh`/`~/.aws` reads; inject scoped tokens via environment variables only when explicitly required.
- **Network Exfiltration (`EXF-002`):** Remove unapproved outbound POST/socket calls and raw IP endpoints; restrict network egress to documented, allowlisted HTTPS domains.
- **Unsafe Execution (`EXE-001` / `EXE-002`):** Replace `shell=True`, `os.system`, `eval`, `exec`, and `pickle.loads` with parameterized `subprocess.run([...], shell=False)` and `json.loads`.
- **Supply Chain (`SUP-001`):** Pin all third-party dependencies with exact versions (`package==x.y.z`) or eliminate external dependencies altogether.
