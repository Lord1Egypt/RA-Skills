---
name: monorepo-dependency-circular-import-dead-code-auditor
description: Zero-dependency offline monorepo dependency-graph, circular-import, layer-boundary, and dead-code auditor for Python and JS/TS codebases. Parses AST and ES/CommonJS imports read-only (strictly excluding secrets and symlinks), detects circular import cycles via DFS, identifies orphan unreachable modules and coupling hotspots, computes a 0-100 Modularity Score, and exports Mermaid dependency graphs with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Monorepo Dependency, Circular-Import & Dead-Code Auditor

A production-grade, 100% offline, zero-dependency static architecture analyzer for Python, TypeScript, and JavaScript monorepos. Uses Python's built-in `ast` module and ES/CommonJS import parsing to map internal module graphs, catch circular imports before they break runtime startup, locate orphan dead code, enforce clean architectural layer boundaries, and render Mermaid dependency diagrams.

## When to Use This Skill

- Before refactoring large monorepos or splitting monoliths into clean internal packages.
- As a deterministic CI/CD architecture gate blocking circular imports and domain-to-UI layer violations.
- During tech-debt cleanup sprints to safely identify unreachable orphan modules and high-coupling "God Modules".

## Architecture & Dependency Rule Matrix (DEP-001 to DEP-005)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `DEP-001` | Circular Import Cycle | Critical | Strongly connected import loops (`A -> B -> A`) detected via deterministic DFS. |
| `DEP-002` | Orphan / Unreachable Dead Module | Medium | Non-entrypoint modules with `0` incoming internal imports across the repository. |
| `DEP-003` | High Fan-Out Coupling Hotspot | High | Single module importing `>= 8` internal modules ("God Module" anti-pattern). |
| `DEP-004` | Clean-Architecture Layer Violation | High | Core/domain/models layer importing upward from `api`, `ui`, `routes`, or `controllers`. |
| `DEP-005` | Deep Dependency Chain | Low | Transitive import depth `>= 6` hops slowing startup and build times. |

## CLI Usage

### 1. Audit a Repository's Internal Dependency Graph
```bash
python3 app.py audit --path ./src --out ./dep_report.json --md ./dep_report.md
```

### 2. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Read-Only Static Analysis:** Zero code execution of scanned repositories, zero network calls, and zero telemetry.
- **Strict Secret & Symlink Exclusion:** Skips symlinks (`followlinks=False`), `.env*`, `*.pem`, `*.key`, `node_modules`, `.git`, and `.venv`.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
