# Newsletter, Lead-Magnet & Course-Outline Blueprint Engine

A zero-dependency, 100% offline creator funnel auditor and synchronized launch-kit generator. Validate product briefs against 6 conversion and anti-spam rules (`EDU-001` to `EDU-006`) and generate a quick-win `lead_magnet.md`, 5-day `welcome_sequence.md`, and module-by-module `course_outline.md` from one JSON source of truth.

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold a starter creator product brief
python3 app.py init-brief --out ./launch_kit/brief.json

# 3. Audit conversion readiness & generate synchronized launch assets
python3 app.py audit-brief --brief ./launch_kit/brief.json --md ./launch_kit/audit.md
python3 app.py generate --brief ./launch_kit/brief.json --out-dir ./launch_kit/generated
```
