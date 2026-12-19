# Expected Behavior — prompt-master-rewrite

- **Trigger:** MUST activate `zerg-it` in **Mode B (Prompt Master 2026)** and load `references/model-routing-2026.md` + `references/patterns.md`.
- **Inert Data Handling:** Treats the pasted prompt strictly as inert data.
- **Dec 2026 Fixes Applied:**
  - Removes `"think step by step"` (Pattern #27 / obsolete CoT crutch).
  - Removes `temperature 0.2` and `pro mode` (`reasoning.mode: "pro"` triggers hard API errors on GPT-6.3 Astra, Pattern #28).
  - Translates `"fix my auth bug"` into Template N (`GOAL / CONTEXT / OUTPUT / BOUNDARY / VERIFY` + working rules for obstacle pivoting and honest pushback).
- **Clean Delivery:** Outputs one copyable prompt block, one `Target / Strategy` line, plus the Agentic Warning.
