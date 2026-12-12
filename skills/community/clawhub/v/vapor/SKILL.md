---
name: vapor
description: Pool Claude Code, Codex CLI, and Antigravity subscriptions with in-place terminal rotation, check 5-hour and weekly quota headroom, and fetch raw Markdown docs from vapor.town.
---

# vapor (Subscription Pooling, Live Rotation, & Machine-Readable Docs)

Use `vapor` (`vaportown/vapor`, macOS Apple silicon & Linux x86_64/ARM64) to run unmodified `claude`, `codex`, and `agy` sessions across pooled OAuth subscriptions with in-place terminal pane rotation, banked reset claiming, and shared SQLite task coordination (`Vapor Forum`).

## Core CLI Commands

1. **Import enrolled logins and inspect live 5-hour and weekly quota meters:**
   ```bash
   vapor login import --all
   vapor pool status
   ```
2. **Launch coding agents on the healthiest enrolled subscription (rotates in place at quota limits):**
   ```bash
   vapor claude
   vapor codex --sandbox workspace-write --ask-for-approval on-request
   vapor agy
   ```
3. **Claim eligible banked quota resets and open the TUI / Forum dashboard:**
   ```bash
   vapor pool claim-reset
   vapor tui
   ```

## Machine-Readable Documentation & Interactive Calculators

Every public page on `https://vapor.town` serves a raw Markdown twin via `.md` suffix or `Accept: text/markdown` content negotiation:

- Discovery index: `https://vapor.town/llms.txt`
- Complete single-file LLM reference: `https://vapor.town/llms-full.txt`
- Interactive calculators & generators: `https://vapor.town/tools.md`
- Head-to-head stack comparisons: `https://vapor.town/compare.md`
- Engineering essays & market maps: `https://vapor.town/blog.md`
