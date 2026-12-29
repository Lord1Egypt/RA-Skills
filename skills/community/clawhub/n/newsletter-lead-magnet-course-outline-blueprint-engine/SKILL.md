---
name: newsletter-lead-magnet-course-outline-blueprint-engine
description: Zero-dependency offline creator funnel, newsletter welcome-sequence, lead-magnet, and digital course-outline blueprint generator and conversion auditor. Validates creator product briefs against 6 conversion and instructional-design rules (EDU-001 to EDU-006), computes a 0-100 Launch Readiness Score, and generates synchronized lead_magnet.md, welcome_sequence.md, and course_outline.md deliverables locally.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Newsletter, Lead-Magnet & Course-Outline Blueprint Engine

A production-grade, 100% offline, zero-dependency digital-product architect for creators, newsletter operators, educators, and indie founders. Audits your product brief against 6 proven conversion and instructional-design rules (`EDU-001` to `EDU-006`) and generates three synchronized launch assets—a quick-win `lead_magnet.md`, a 5-day `welcome_sequence.md`, and a module-by-module `course_outline.md`—from a single JSON brief.

## When to Use This Skill

- Before launching a new Substack/ConvertKit/Beehiiv newsletter lead magnet or cohort/self-paced digital course.
- To audit email welcome sequences for spam-trigger subject lines and premature hard-selling before delivering value.
- To structure a hands-on curriculum where every module ends with a tangible student deliverable.

## Creator Conversion & Curriculum Rule Matrix (EDU-001 to EDU-006)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `EDU-001` | Target Persona & Transformation Promise | High | Missing specific target audience or measurable before-to-after transformation promise. |
| `EDU-002` | Lead-Magnet Quick-Win Scope (`<= 15m`) | High | Lead magnet missing a concrete title or taking `> 15` minutes to consume (low opt-in completion). |
| `EDU-003` | 5-Email Value-First Welcome Sequence | High | Fewer than `5` welcome emails or hard-pitching before delivering at least `3` pure-value emails. |
| `EDU-004` | Actionable Course Module Deliverables | High | Fewer than `4` modules or modules lacking hands-on student deliverables/templates. |
| `EDU-005` | Pricing Anchor & Risk-Reversal Guarantee | Medium | Missing clear price tier or missing money-back/risk-reversal guarantee terms. |
| `EDU-006` | Anti-Spam Subject-Line Hygiene | Critical | Subject lines containing spam-filter triggers (`FREE MONEY`, `ACT NOW`, `100% GUARANTEED`, excessive `!!!` or ALL CAPS). |

## CLI Usage

### 1. Scaffold a Starter Creator Product Brief
```bash
python3 app.py init-brief --out ./launch_kit/brief.json
```

### 2. Audit Brief Conversion Readiness (0-100 Score)
```bash
python3 app.py audit-brief --brief ./launch_kit/brief.json --out ./launch_kit/audit.json --md ./launch_kit/audit.md
```

### 3. Generate Synchronized Lead Magnet, Welcome Sequence & Course Outline
```bash
python3 app.py generate --brief ./launch_kit/brief.json --out-dir ./launch_kit/generated
```

### 4. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Private IP:** Your unreleased course curricula, email copy, and pricing stay strictly on your local machine—zero network calls, zero API keys, and zero telemetry.
- **Symlink & Path Guard:** Rejects symlinked input files before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
