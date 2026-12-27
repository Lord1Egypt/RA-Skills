# Backends and troubleshooting

| Backend | Start server | Default port | Context length |
|---|---|---|---|
| Ollama | `ollama serve` | 11434 | `OLLAMA_CONTEXT_LENGTH` on the server, or `num_ctx` |
| LM Studio | `lms server start` | 1234 | set when loading: `lms load MODEL --context-length N` |
| llama.cpp | `llama-server -m model.gguf` | 8080 | `-c N` |

## Problems
- **Connection refused:** server not running, or the host variable points elsewhere.
- **Slow generation:** check `gpu_percent` from `bench` (Ollama). Below 100 means part runs on CPU: use a smaller model or quantization, or a shorter context.
- **Out of memory:** lower the context length first, then use a smaller quantization.
- **Truncated or forgetful answers:** the server context is probably shorter than the prompt.
- **AMD GPUs:** check the backend's log to see which GPUs and which runtime (ROCm or Vulkan) it picked up.
- **Multiple GPUs:** llama.cpp splits by layer by default; adjust with `--split-mode` and `--tensor-split`.

llama.cpp source: https://github.com/ggml-org/llama.cpp
