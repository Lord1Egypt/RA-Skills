# Gemma 4 Developer Agent Skill (`gemma4-dev`)

[![ClawHub](https://img.shields.io/badge/ClawHub-gemma4--dev%20v2.0.2-blue)](https://clawhub.ai/johngreenfield/skills/gemma4-dev)

**`gemma4-dev` v2.0.2** is a lightweight, zero-dependency OpenClaw skill and CLI toolkit distilled from the Kaggle **Gemma 4 Developer Agent** competition (`v1.0`–`v1.22`). It equips local and hosted Gemma 4 coding agents (Ollama, `llama-server`, vLLM) with a proven **Locate → Anchor → Patch → Verify** workflow and fail-closed `<thought>` stream parsing.

## Installation via ClawHub

```bash
clawhub install gemma4-dev
```

## Local OpenClaw Usage

Once installed, OpenClaw automatically loads `SKILL.md` and exposes the zero-dependency Python CLI helpers in `scripts/` (strictly workspace-scoped file I/O, zero `subprocess` execution, zero network calls, no custom environment variables):

| Script | Purpose |
| :--- | :--- |
| `scripts/ast_navigator.py` | Pure-Python `os.walk` + `re` + `ast` symbol outlining and BM25/IDF workspace localization |
| `scripts/state_anchor.py` | Workspace-scoped compaction state anchor in `<workspace>/.gemma4-anchors/` (`init` + explicit `--session <id>`, symlink-checked, self-cleaning on `clear`) |
| `scripts/safe_patcher.py` | 1-strike backtick-safe exact patcher (`--workspace . --stdin` JSON heredoc, `[[BACKTICK]]` → `chr(96)` expansion, pre-write `ast.parse()` syntax check) |
| `scripts/test_verifier.py` | Pure-Python test runner detector (`--detect`), traceback compressor (`--compress --exit-code <n>`), and diff guardrail (`--diff -`) |
| `scripts/stream_parser.py` | Fail-closed `<thought>...</thought>` streaming parser for Gemma 4 applications |

### Quick CLI Examples

```bash
# 1. Locate candidate symbols in a live repository
python3 scripts/ast_navigator.py --workspace . --problem "ValidationError in parse_header"

# 2. Initialize a session ID and save a workspace-scoped breadcrumb (remember to clear before finishing)
python3 scripts/state_anchor.py init
python3 scripts/state_anchor.py --workspace . --session "<id>" write "TARGET: src/parser.py:42 | FIX: reject CR/LF"

# 3. Apply a backtick-safe patch in one turn via stdin JSON heredoc
python3 scripts/safe_patcher.py --workspace . --stdin --check-syntax <<'EOF'
{"file": "src/parser.py", "old": "return val", "new": "return val.strip()"}
EOF

# 4. Detect test commands, run in host shell, and compress output
python3 scripts/test_verifier.py --detect --workspace . --target tests/test_parser.py -k "test_header"
```

## References & Archive

- [`references/competition-tuning.md`](references/competition-tuning.md) — Competition ablation findings (`v1.0`–`v1.22`) and Ollama / `llama-server` / vLLM tuning notes.
- [`references/hardware-sizing.md`](references/hardware-sizing.md) — Gemma 4 model portfolio, VRAM footprints, and KV cache sizing.
- [`examples/`](examples/) — Standalone v1 deployment references kept in GitHub and excluded from the ClawHub skill bundle.
- [`archive/competition/`](archive/competition/) — Archived Kaggle ADK submission configs, packager, SWE-bench local eval harness, and Technical Paper draft (excluded from the ClawHub skill bundle).

## Running Tests

```bash
pytest
```

## Competition Background

Built from empirical telemetry across 13 Kaggle **Gemma 4 Developer Agent** submissions (`google/gemma-4-31b-it-qat-w4a16-ct`), preserving all five competition-validated mechanisms—single-agent focus, AST localization, 1-strike backtick-safe patching, compaction-immune state anchoring, and dual-stage verification—while stripping Kaggle/SWE-bench container scaffolding out of the publishable ClawHub bundle.
