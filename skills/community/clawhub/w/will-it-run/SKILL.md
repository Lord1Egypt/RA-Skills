---
name: will-it-run
description: >-
  Checks whether a local LLM fits a GPU, Apple Silicon Mac, or unified-memory
  machine. Use when the user asks if they can run a model, what models fit
  their hardware, how much VRAM or unified memory they need, or how fast a
  model will generate. Connects to the free Will It Run MCP at
  willitrunllm.com and returns a fit verdict, memory need, offload plan, and
  measured or estimated speed.
summary: >-
  Check whether a local LLM fits a GPU or Mac using the free Will It Run MCP.
  Returns a verdict, memory, offload plan, and speed.
version: "1.0.0"
tags:
  - local-llm
  - gpu
  - vram
  - llama.cpp
  - apple-silicon
  - mcp
keywords:
  - will it run
  - can I run
  - VRAM
  - LLM fit
  - local LLM
  - GGUF
use_cases:
  - Check whether a named model fits a given GPU or Mac
  - List the models that fit a machine, best quant first
  - Look up measured community llama.cpp benchmarks
docs_url: https://willitrunllm.com/mcp/
---

# Will It Run

This skill uses the Will It Run? MCP server: a free, read-only, no-key remote server that uses the same data and code as https://willitrunllm.com.

## Network access (required and disclosed)

This skill does not compute fits locally. It must call the Will It Run MCP:

- Endpoint: `https://willitrunllm.com/api/mcp`
- Transport: Streamable HTTP, stateless
- Tools: `search_hardware`, `search_models`, `check_fit`, `what_fits`, `get_benchmarks`
- Hugging Face GGUF file-size lookups are done by that same server, not by you

Do not call any other host for this task. Do not send API keys. Do not invent fit numbers if the server is unreachable.

## When to use this skill

Use it when the user asks any of:

- Can I run [model] on [GPU / Mac / machine]?
- What models fit my [hardware]?
- How much VRAM or unified memory does [model] need?
- How fast will [model] run on [hardware]?
- Will this GGUF file from Hugging Face fit?

Do not use it for closed API models (ChatGPT, Claude, or Gemini as hosted APIs), for training or fine-tuning estimates, or for cloud-GPU rental pricing.

## Connect the MCP server first

If the Will It Run tools are not already available in this session, add the server, then call the tools. Do not reimplement the fit math yourself.

**Claude Code:**

```
claude mcp add --transport http will-it-run https://willitrunllm.com/api/mcp
```

**Cursor** — add to `~/.cursor/mcp.json` or the project `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "will-it-run": {
      "url": "https://willitrunllm.com/api/mcp"
    }
  }
}
```

**Claude Desktop** (paid plans): Settings → Connectors → Add custom connector, URL `https://willitrunllm.com/api/mcp`. For a local stdio bridge (needs Node.js):

```json
{
  "mcpServers": {
    "will-it-run": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "https://willitrunllm.com/api/mcp"]
    }
  }
}
```

**Other Streamable HTTP clients:** use `https://willitrunllm.com/api/mcp`. **stdio-only clients:** `npx -y mcp-remote https://willitrunllm.com/api/mcp`.

## Workflow

### 1. Identify the hardware

Call `search_hardware` with the user's card or Mac in `query` (for example `"3090"`, `"m4 max 128"`, or `"strix"`). Optional `type`: `gpu`, `mac`, or `unified-apu`. Use the returned `id` as `hw`.

- Multi-GPU: comma-separate ids, for example `"rtx-3090,rtx-3090"`.
- If the exact card is unknown but VRAM is known: `hw` can be `"custom-48"` (48 GB, no specific card) or `"rtx-3090:30"` (that chip with 30 GB).
- If the user pastes `nvidia-smi` or system info, parse the card name and memory, then search. Do not guess a hardware id.

### 2. Identify the model

For a model in the Will It Run database, call `search_models` with a `query` such as `"qwen 32b"`. Use the returned `slug` as `model` in `check_fit`.

For any Hugging Face GGUF file, skip the slug and pass `hf` (the repo, for example `"unsloth/Qwen3.6-35B-A3B-GGUF"`) and `file` (the GGUF file name). If you omit `file`, the server lists files in the repo.

### 3. Run the check

**One model on one machine:** call `check_fit`. Required: `hw`. Also pass `model`, or `hf` and `file`.

Useful optional arguments:

- `quant`: for example `Q4_K_M`, `IQ4_XS`, `Q8_0`, or `F16`. Omit to get the best quant that fits.
- `minq`: lowest quant allowed when picking best fit: `all`, `q3`, `q4`, `q5`, or `q8`. Default `all`.
- `ram`: system RAM in GB available for offload, discrete GPUs only. Default `0` (no offload). Ignored on Macs and unified-memory machines.
- `rambw`: RAM bandwidth in GB/s for offload speed estimates. Default `50`.
- `ctx`: context length in tokens. Default `4096`.
- `kv`: KV-cache type, one of `f16`, `q8_0`, or `q4_0`. Default `f16`.
- `engram`: for DeepSeek V4.1 Engram tables, `resident` (default, in GPU memory) or `offload`.

If the user did not specify context, KV type, or RAM, use the defaults and say so in the answer.

**What fits this machine:** call `what_fits` with `hw`. Same optional arguments. Default `minq` is `q3`. Results are fully on GPU first, then offload, biggest first.

**Measured speed:** call `get_benchmarks` with optional `hw`, `model`, and `quant`. These are community llama.cpp runs (`tg128` is generation tok/s, `pp512` is prompt tok/s), each with a source link. Prefer measured rows over estimates when they match the same hardware, model, and quant.

### 4. Report the result honestly

Lead with the verdict (`fits`, `tight`, `offload`, or `no`). Then give memory needed vs GPU-usable memory, offload placement if any, and speed.

Rules you must follow:

- If a memory or speed value is marked `ESTIMATE`, say it is an estimate. Do not present it as a measurement.
- If `speed.kind` is `measured`, say it is a community llama.cpp benchmark and keep the source link when `get_benchmarks` provided one.
- If `speed.kind` is `none`, say speed is unknown. Do not invent a tokens-per-second figure.
- Include the `checkerUrl` so the user can open the same result on the site.
- Mention Will It Run? as the source (attribution is requested for free use).
- Do not invent hardware ids, model slugs, memory figures, or speeds if a tool errors or returns nothing. Say what failed and suggest a next step: a different search query, a Hugging Face `hf` and `file` check, or opening https://willitrunllm.com/.

When the verdict is `no` or `tight`, you may suggest a lower quant, a shorter context, a different KV type, or more RAM for offload, by calling `check_fit` again with those changes. You may also call `what_fits` to show what does run. Do not recommend a specific store or purchase.

## Limits

- Free, best-effort, about 120 tool calls per minute per IP, shared with the public API.
- The free server is for personal, non-commercial use. Terms: https://willitrunllm.com/terms/
- Memory figures are estimates. Measured speeds are third-party community benchmarks, not a complete matrix; many setups have no measured speed yet.
- Hugging Face GGUF checks (`hf` and `file`) use the real file size through Will It Run's cached proxy.
- This skill does not install a model, write llama.cpp flags, or produce a full run recipe. It answers whether a model fits and how much memory it needs.
- Docs: https://willitrunllm.com/mcp/
