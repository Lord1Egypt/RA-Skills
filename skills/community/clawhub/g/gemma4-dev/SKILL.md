---
name: gemma4-dev
version: 2.0.2
description: "Gemma 4 coding toolkit: pure-Python AST search, workspace session anchors, safe patching, test detection/compression, and <thought> stream parsing."
metadata:
  openclaw:
    homepage: https://github.com/johngreenfield/gemma4-dev
    requires:
      bins:
        - git
      anyBins:
        - python3
        - python
---

# Gemma 4 Developer Agent Skill (`gemma4-dev`)

A lean, single-agent software engineering workflow engineered for local and hosted **Gemma 4** models (Ollama, `llama-server`, vLLM).

> **Tip:** On Windows where `python3` is not aliased, invoke `python` instead.

## Scope & Boundaries
- **Strictly workspace-scoped file I/O**: All bundled Python scripts operate exclusively within the target workspace (use `--workspace .` on `safe_patcher.py` to enforce directory containment).
- **Zero `subprocess` execution**: None of the bundled scripts spawn child processes; test commands and optional `rg` searches are executed directly by the host agent shell under host permissions.
- **Zero `/tmp` writes**: Session anchors are stored inside `<workspace>/.gemma4-anchors/` with symlink and containment checks and cleaned up on `clear`.
- **Zero network or custom env-var access**: All bundled scripts use strictly the Python standard library, make zero network requests, and read no custom environment variables.

## Core Loop: Locate → Anchor → Patch → Verify

Keep exploration focused, apply your first surgical edit early (aim for within ~8–12 tool calls on typical defects), and iterate cleanly on test feedback rather than stalling in open-ended search loops.

### 1. Locate (Pure-Python AST & Symbol Search)
Batch symbol discovery instead of querying one symbol per turn. Prioritize implementation modules over test files and check parallel sync/async or sibling packages. For huge monorepos, you can also run `rg -n -e "pattern" -- .` directly in the host shell.

```bash
# Pure-Python workspace search + on-the-fly AST BM25 ranking
python3 "{baseDir}/scripts/ast_navigator.py" --workspace . --problem "<issue summary>" --top-k 5

# Fast regex/literal search (pure Python, skips vendor/build/binary files)
python3 "{baseDir}/scripts/ast_navigator.py" --workspace . --query "sym1|sym2"

# Structural class/function outline without reading an entire file
python3 "{baseDir}/scripts/ast_navigator.py" --outline path/to/module.py
```

### 2. Anchor (Compaction-Immune Workspace Session State)
Initialize a random session ID once per task (`init`), then pass `--session <id>` explicitly on every `write`, `read`, `append`, `clear`, or `path` call. Anchors are stored in `<workspace>/.gemma4-anchors/<id>.anchor.txt` with symlink protection. **Never run `git add .gemma4-anchors/`**, **re-read the anchor immediately after context compaction** to restore target files and edit progress without re-searching, and **always run `clear` before finalizing** (which also removes `.gemma4-anchors/` when empty).

```bash
# Generate a fresh cryptographically random session ID
python3 "{baseDir}/scripts/state_anchor.py" init

# Persist, re-read after compaction, and clean up using explicit --session <id>
python3 "{baseDir}/scripts/state_anchor.py" --workspace . --session "<id>" write "TARGET: pkg/module.py:42-68 | FIX: validate newline in header"
python3 "{baseDir}/scripts/state_anchor.py" --workspace . --session "<id>" read
python3 "{baseDir}/scripts/state_anchor.py" --workspace . --session "<id>" clear
```

### 3. Patch (1-Strike Backtick-Safe Fallback)
- Keep `edit_file` blocks compact (3–15 lines) and avoid editing unrelated docstrings.
- Backtick characters (`` ` ``) inside structured edit tool arguments frequently trigger parser failures on quantized Gemma 4 backends (vLLM, Ollama, `llama-server`).
- **1-Strike Rule:** If an edit tool fails once—or if the target block contains backticks—do **not** retry the same edit call. Apply the patch in one shell turn via `{baseDir}/scripts/safe_patcher.py` with `--workspace . --stdin` (optionally replacing `[[BACKTICK]]` with `chr(96)` and validating Python syntax via `ast.parse()` before writing):

```bash
python3 "{baseDir}/scripts/safe_patcher.py" --workspace . --stdin --check-syntax <<'EOF'
{
  "file": "path/to/module.py",
  "old": "exact existing lines",
  "new": "exact replacement lines",
  "backtick_token": "[[BACKTICK]]"
}
EOF
```

### 4. Verify (Test Detection, Compression & Diff Guardrail)
Detect the project test commands with `--detect`, execute **Stage 1** (targeted failure repro) and **Stage 2** (broader regression suite) directly in the host shell, and pipe raw output into `--compress --exit-code <n>` for a compact failure digest:

```bash
# 1. Detect recommended Stage 1 / Stage 2 test commands (pytest, unittest, phpunit, composer, npm, cargo, go)
python3 "{baseDir}/scripts/test_verifier.py" --detect --workspace . --target tests/test_module.py -k "test_case"

# 2. Run Stage 1 (then Stage 2) in the host shell and compress output while preserving the exit code
out=$(pytest --tb=short -q --no-header tests/test_module.py -k "test_case" 2>&1); rc=$?
printf '%s\n' "$out" | python3 "{baseDir}/scripts/test_verifier.py" --compress --exit-code "$rc" --json

# 3. Validate diff cleanliness before finalizing
git diff | python3 "{baseDir}/scripts/test_verifier.py" --diff -
```

If an isolated environment lacks optional test-only packages (`ModuleNotFoundError` / `ImportError`), `--compress` strictly keeps `passed: false` and preserves the non-zero exit code while setting `dependency_error: true` in the JSON report so you can distinguish environment gaps from code regressions.

## Thinking Stream Isolation
When building apps that stream Gemma 4 `<thought>...</thought>` output, isolate reasoning fail-closed using `{baseDir}/scripts/stream_parser.py` (`GemmaThoughtStreamParser`) so unclosed or split tags never leak into user-facing text.

## References (Load On Demand)
- `{baseDir}/references/competition-tuning.md` — Deep rationale for the 5 competition mechanisms, Kaggle ablation findings, and Ollama / `llama-server` / vLLM sampling tips.
- `{baseDir}/references/hardware-sizing.md` — Gemma 4 model tiers (31B QAT, 31B, 26B A4B MoE, 12B, E4B, E2B), VRAM, and KV cache sizing.
