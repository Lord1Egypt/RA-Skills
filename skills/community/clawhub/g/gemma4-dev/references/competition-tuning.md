# Competition Mechanisms, Ablation Findings & Local Model Tuning

This reference documents the empirical rationale behind the five mechanisms bundled in `gemma4-dev` v2.0.2, distilled from 13 controlled iterations (`v1.0`–`v1.22`) on the Kaggle **Gemma 4 Developer Agent** SWE benchmark using `google/gemma-4-31b-it-qat-w4a16-ct`.

---

## 1. The Five Proven Competition Mechanisms

### 1.1 Streamlined Single-Agent Loop (vs. Multi-Agent Delegation)
- **Finding (`v1.1` → `v1.2`)**: Nested sub-agent delegation (`code_analyzer`) introduced turn starvation and duplicated tool outputs across shared session history, triggering premature context compaction. Collapsing into a single-agent loop with concise instructions lifted resolution from `0.00` to `0.15` (`0.20` in `v1.5`).
- **Prompt Over-Specification Penalty (`v1.5` → `v1.6`)**: Expanding system instructions by +47% with static repository maps caused a 40% relative score drop due to filename anchoring bias. Keep the active runbook lean (`SKILL.md`) and load deep references only on demand.

### 1.2 Hybrid Ripgrep + Source-Body BM25 AST Localization
- **Finding**: Matching bug reports against symbol names alone achieved **41.09%** Top-10 localization across 129 benchmark tasks (`fastapi`, `rich`, `requests`, `httpx`). Adding source-body IDF/BM25 scoring over AST node bodies, 1-hop `calls` centrality, and implementation-over-test prioritization raised Top-10 localization to **67.44% (87/129)**—and **92.31%** on `psf/requests`—at ~222 ms/task on CPU.
- **v2.0.2 Implementation (`scripts/ast_navigator.py`)**: Works directly on any live workspace using pure-Python `os.walk` + `re` (skipping vendor/build/binary files) plus on-the-fly Python `ast` outlining and BM25 ranking, with zero subprocess execution.

### 1.3 1-Strike Backtick-Safe Python Fallback Patcher
- **Finding (`v1.20`–`v1.22`)**: Quantized Gemma 4 tool-call parsers (notably vLLM `tool_call_parser="gemma4"`) exhibited a **25.6% failure rate** on structured `edit_file` calls whenever arguments contained markdown backticks (`` ` ``), corrupting parameter delimiters and returning `"mandatory input parameters are not present"`. Shell command execution had a **0.0%** parser failure rate.
- **v2.0.2 Implementation (`scripts/safe_patcher.py`)**: Accepts a single-turn `--stdin` JSON heredoc (or `--json` / `--old-file` / `--new-file`), supports placeholder backtick expansion (`[[BACKTICK]]` → `chr(96)`), enforces exact single-match replacement and optional `--workspace` containment, validates Python syntax via `ast.parse()` before writing, and writes atomically with LF line endings.

### 1.4 Compaction-Immune Session-Scoped State Anchor
- **Finding (`v1.8` vs. `v1.20`)**: Emitting visible `[JOURNAL]` text prefixes caused the model to end turns without tool calls (triggering continuation nudges and accelerating context compaction). Externalizing a compact breadcrumb outside the workspace survived sliding-window compaction with zero extra turns and zero `git diff` pollution.
- **v2.0.2 Implementation (`scripts/state_anchor.py`)**: Stores session breadcrumbs strictly inside `<workspace>/.gemma4-anchors/<session>.anchor.txt` with symlink and containment checks, requiring an explicit `--session <id>` (initialized via `init`) with no custom environment variables and automatic directory cleanup on `clear`.

### 1.5 Dual-Stage Test Verification & Fail-Closed Thought Isolation
- **Finding (`v1.5` vs. `v1.9` vs. `v1.20`)**: Running broad full-file test suites immediately in partially provisioned containers triggered pre-existing `ModuleNotFoundError` failures for optional test wheels, causing the agent to revert valid patches. Running a targeted failure reproducer first (Stage 1) and broader regression checks second (Stage 2)—with compact traceback compression—prevents false-negative reverts and stdout truncation.
- **v2.0.2 Implementation (`scripts/test_verifier.py`, `scripts/stream_parser.py`)**: Pure-Python, zero-subprocess helper that auto-detects `pytest`, `unittest`, `phpunit`/`composer test`, `npm test`, `cargo test`, and `go test` (`--detect`), compresses host-executed test logs (`--compress --exit-code <n>`) while flagging `dependency_error: true` on missing test modules without masking failures, validates diffs (`--diff -`), and isolates `<thought>` streams fail-closed.

---

## 2. Local & Hosted Gemma 4 Serving Tips

| Backend | Recommended Settings | Notes |
| :--- | :--- | :--- |
| **vLLM** | `tool_call_parser="gemma4"`, `reasoning_parser="gemma4"`, `max_model_len=32768` | Maintain `thinking_budget >= 4096` and `max_output_tokens >= 8192`–`16384`. Halving thinking budget to 2048 truncated multi-file reasoning mid-thought. |
| **Ollama** | `num_ctx 32768`, `temperature 0.6–1.0` | Use `scripts/safe_patcher.py --stdin` with `backtick_token` if your Ollama template drops backticks in JSON tool arguments. |
| **`llama-server` (llama.cpp)** | `--jinja`, `--ctx-size 32768`, `--temp 0.7–1.0` | Enable `--jinja` for native Gemma 4 tool-calling templates; pair with `scripts/stream_parser.py` when parsing raw streaming output. |

### Temperature & Reasoning Calibration
- **Exploration vs. Determinism**: `temperature: 1.0` with `thinking_budget: 4096` outperformed `temperature: 0.2–0.4` on multi-file localization tasks because higher sampling diversity prevented locking onto a single wrong file hypothesis.
- **Guardrail Pacing**: In interactive OpenClaw sessions (without a hard 7-minute Kaggle cap), aim to produce your first verified edit within 8–12 tool calls, then iterate cleanly using Stage 1 and Stage 2 verification.
