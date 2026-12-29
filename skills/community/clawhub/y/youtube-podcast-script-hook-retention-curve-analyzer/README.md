# YouTube & Podcast Script, Hook & Retention Curve Analyzer

A zero-dependency, 100% offline script doctor for YouTube creators, podcasters, and AI content workflows. Score your first-30-second hook, pattern-interrupt cadence, sentence pacing, open loops, filler/AI-slop density, and outro CTA bridge (`RET-001` to `RET-006`)—and predict your audience retention curve before hitting record.

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold a high-retention demo script
python3 app.py init-demo --out ./script_audit/demo_script.md

# 3. Analyze script & export Markdown retention report
python3 app.py analyze --script ./script_audit/demo_script.md --wpm 150 --md ./script_audit/report.md
```
