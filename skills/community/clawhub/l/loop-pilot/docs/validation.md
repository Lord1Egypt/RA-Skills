# Validation

LoopPilot has no runtime dependency. The tools below are lightweight,
maintenance-only checks for repository syntax, protocol structure, Mermaid
diagrams, and cross-platform installation packaging. They do not certify
universal host or model behavior.

## Local Checks

```text
python -m pip install -r requirements-dev.txt
python scripts/validate.py
python -m unittest discover -s tests -p "test_*.py"
git diff --check
```

To verify Mermaid diagram extraction locally:

```text
python scripts/validate.py --extract-mermaid .tmp/mermaid
```

## What `scripts/validate.py` Checks

- Required core files, `SKILL.md` frontmatter and word budget (`1,500`–`2,500`
  words; `tests/test_rc11_a2_evolution.py`, `tests/test_rc13_closure_clarity.py`,
  and `tests/test_v1_1_methods.py` enforce `1,500`–`2,000` words, while
  `tests/test_v1_2_living_arch.py` and `tests/test_v1_3_full_loop_ergonomics.py`
  enforce the tighter pruned `1,500`–`1,880` target), and `agents/openai.yaml`
  mapping integrity (via PyYAML with duplicate-key rejection).
- Markdown hygiene across repository docs: balanced code fences, trailing LF,
  zero trailing horizontal whitespace, valid relative links and heading anchors,
  and extractable Mermaid blocks.
- Shared-state, delegation, Loop Engineering, Full Loop contracts/ledgers,
  delivery/review/closure, Checkpoint recovery, Project Closure, and Lifecycle
  Consistency static invariants (keeping templates inactive, preserving role
  boundaries, rejecting competing lifecycle authorities, and checking declared
  `## Lifecycle Projections` / `## Lifecycle Consistency` snapshots).
- Protocol Constitution (`docs/protocol-constitution.md`) `Canonical Ownership Map`
  integrity: unique concept rows, single Canonical Definition link per concept,
  valid target heading anchors, required canonical owner coverage, and existing
  `Maintenance Validation` script/test paths.
- Installation documentation and managed-manifest consistency.

Markdown and YAML discovery excludes `.git`, `.tmp`, `.venv`, `node_modules`,
and `__pycache__`.

## Cross-Platform Installation Checks

`scripts/verify_installation.py` exercises real `install`, `status`, `update`,
and `uninstall` lifecycles in isolated temporary directories across Linux (Ubuntu,
PowerShell 7 + Bash), macOS (PowerShell 7 + `/bin/bash`), and Windows
(PowerShell 5.1 + Git Bash), verifying managed-file hashes,
customization preservation, backup/rollback behavior, and C2 runtime payload
isolation (excluding development/test assets from shipped installs).
