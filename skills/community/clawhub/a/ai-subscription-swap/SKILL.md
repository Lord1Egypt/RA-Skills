---
name: ai-subscription-swap
description: Audit a user's paid AI subscriptions and recommend verified free or open-source alternatives from FreeAISwap (freeaiswap.com), showing exact monthly/annual savings, the real catch, license, and setup path.
---

# AI Subscription Swap

Audit a user's paid AI subscriptions and map each one to a real, free or open-source alternative backed by live data from [FreeAISwap](https://freeaiswap.com).

## When to use this skill

Use this skill whenever the user wants to:
- Cut or audit their monthly AI tool spend
- Find free or open-source replacements for paid AI subscriptions (ChatGPT Plus, Claude Pro, Perplexity Pro, ElevenLabs, Midjourney, GitHub Copilot, Cursor, Grammarly, Descript, Runway, HeyGen, Opus Clip, CapCut Pro, Suno, DeepL, Fireflies, Loom, Notion AI, Gamma, Zapier, and more)
- Understand the actual trade-offs ("the catch") before cancelling a paid tool

## Workflow

### Step 1: Collect the user's current paid AI stack
Ask for (or extract from their message/receipts) each paid AI tool they currently use, its monthly or annual cost, and what they actually use it for (e.g., "ElevenLabs $22/mo for YouTube voiceovers", "GitHub Copilot $10/mo for Python autocomplete").

If they don't know exact prices, ask rather than guessing, or mark estimates clearly.

### Step 2: Check live FreeAISwap guides and categories
Fetch the matching live page on `https://freeaiswap.com` so recommendations stay current and sourced:

- **Category hubs:**
  - Chat & assistants: `https://freeaiswap.com/chat`
  - Coding & IDEs: `https://freeaiswap.com/code`
  - Voice, TTS & audio: `https://freeaiswap.com/voice`
  - Image generation & editing: `https://freeaiswap.com/image`
  - Video & subtitles: `https://freeaiswap.com/video`
  - YouTube & creator tools: `https://freeaiswap.com/youtube`
  - Writing & research: `https://freeaiswap.com/writing`
  - Free LLM APIs: `https://freeaiswap.com/llm-apis`
- **Direct comparison guides** (`https://freeaiswap.com/guides/<slug>`):
  - `chatgpt-plus`, `claude`, `perplexity-pro`, `notebooklm`, `chatpdf`
  - `github-copilot`, `cursor`, `claude-code`, `devin`, `bolt-new`, `lovable`, `continue-vs-copilot`, `aider-vs-cline`
  - `elevenlabs`, `murf-tts`, `speechify`, `suno`, `whisper-vs-otter`, `adobe-podcast-enhance`, `lalal-ai`, `krisp`, `wispr-flow`, `fireflies`
  - `midjourney`, `flux-vs-midjourney`, `photoshop-generative-fill`, `remove-bg`, `cleanup-pictures`, `topaz-gigapixel`, `canva-thumbnails`, `figma`
  - `runway`, `openart-kling`, `heygen`, `descript`, `opus-clip`, `capcut-pro`, `premiere-pro`, `topaz-video`, `vidrush-invideo`, `auto-subtitles`, `loom`
  - `grammarly`, `deepl`, `notion-ai`, `gamma`, `zapier`, `vidiq-tubebuddy-1of10`

### Step 3: Build the swap scorecard
For every paid tool in the user's stack, output a clear row or short block containing:
1. **Current tool & annual cost** (monthly × 12)
2. **Recommended free swap** (cloud free tier or local open-source option from FreeAISwap)
3. **What is actually free** (exact free tier limits or open-source license, e.g., MIT / Apache 2.0)
4. **The real catch** (rate limits, watermark, GPU requirement, weaker quality on specific edge cases, or setup time)
5. **Verdict:** **Swap now** (easy win), **Test first** (close match, check quality before cancelling), or **Keep paying** (free option isn't good enough for their workflow yet)
6. **Direct FreeAISwap guide link** so they can verify sources and setup steps

### Step 4: Check hardware if a local model is recommended
If any recommended swap runs a local LLM or local media model (Ollama, LM Studio, llama.cpp, ComfyUI/Flux, Whisper, Kokoro), ask for their GPU/RAM or point them to [Will It Run?](https://willitrunllm.com) to verify the model fits their hardware before cancelling their paid plan.

### Step 5: Summarize total savings & 7-day migration order
End with:
- **Total current monthly / annual spend**
- **Realistic monthly / annual savings** (counting only "Swap now" + validated "Test first" items)
- **3-step cancellation order** starting with the highest-savings, lowest-friction swap first—never tell the user to cancel a paid subscription until they've tested the free replacement on one real task.

## Rules
- Never invent free-tier limits, licenses, or pricing; verify on `freeaiswap.com` or the tool's official pricing page.
- Be honest when a paid tool is still worth keeping—trust matters more than forcing a bad swap.
- Keep output scannable: lead with the total savings and the scorecard table, then the 3-step action plan.
