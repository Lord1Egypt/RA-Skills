# Monorepo Dependency, Circular-Import & Dead-Code Auditor

A zero-dependency, 100% offline static architecture analyzer for Python and JS/TS repositories. Detect circular import cycles via DFS, uncover unreachable orphan dead modules, catch clean-architecture layer violations (`domain -> api/ui`), flag high fan-out God Modules, and generate Mermaid dependency graphs.

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Audit a source directory and export Mermaid + Markdown report
python3 app.py audit --path ./src --out ./dep_report.json --md ./dep_report.md
```
