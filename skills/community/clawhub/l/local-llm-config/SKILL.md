---
name: local-llm-config
description: Detect local LLM backends (Ollama, LM Studio, llama.cpp), check which models fit the hardware, benchmark them, and save the chosen model for agents to use. Use when setting up, switching, benchmarking or troubleshooting a local model.
version: 2.0.0
metadata: {"openclaw":{"requires":{"bins":["python3"]}}}
---

# Local LLM Config

Run every command as `python3 {baseDir}/scripts/llm_config.py <command>`. Add `--json` when you need to parse the output.

## Workflow

1. `detect` - hardware, backends and whether each is running.
2. `recommend [--backend NAME]` - which installed models fit in GPU or system memory.
3. `bench --model NAME` - measure the best 2-3 candidates on the same prompt.
4. Tell the user the numbers and let them choose.
5. `select --model NAME [--context-length N]` - save the choice (previous file kept as `.bak`).
6. `show` - print the saved config.

`list` shows installed models. `--backend` is `ollama`, `lmstudio`, `llamacpp` or `auto` (first one running, in that order).

## Rules

- Ask before installing software, downloading a model, starting a server or changing service settings.
- `recommend` is a size estimate, not a quality ranking. Say so.
- Speed is not quality. For quality, run the user's own task on each candidate and compare the answers.
- `bench` loads models into memory and can evict one that is in use. Ask first if the machine is busy.
- For privacy, keep hosts on loopback and do not select Ollama cloud models.
- If something fails or is slow, read `{baseDir}/references/backends.md`.

## Using the saved config

`~/.config/local-llm-config/llm.yaml` holds `backend`, `model`, `base_url`, `openai_base_url` and optionally `context_length`.
Point OpenAI-compatible clients at `openai_base_url`. `context_length` records what the user wants; it does not change the server, so set it there too.

## Environment variables

`OLLAMA_HOST`, `LMSTUDIO_HOST`, `LLAMACPP_HOST`, `LOCAL_LLM_CONFIG_FILE`, `LOCAL_LLM_CACHE_DIR` (benchmark history), `LOCAL_LLM_VERBOSE`.
