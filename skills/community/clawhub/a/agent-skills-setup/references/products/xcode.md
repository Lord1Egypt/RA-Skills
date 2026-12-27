# xcode

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**Xcode Coding Intelligence and external-agent bridge** · Evidence: `documented-subset` · Runtime: `not-run`.

Identify Xcode release and agent harness (built-in Claude/Codex, external ACP, or external client calling Xcode MCP). Apple stores agent-specific configs, extra MCP servers, and custom skills under `~/Library/Developer/Xcode/CodingAssistant/` (e.g., `ClaudeAgentConfig`), distinct from normal `$HOME`. Inventory project instructions, plug-ins (**Intelligence settings → Agents → Plug-ins**), permissions, and exported skills (`xcrun agent skills export`); check `xcrun mcpbridge` vs Xcode 27 MCP server release notes locally, and never copy simulator state, Apple-built Skills, or keychain/security grants.

Official sources: [1](https://developer.apple.com/documentation/xcode/extending-and-customizing-agents/) · [2](https://developer.apple.com/documentation/xcode/giving-external-agents-access-to-xcode) · [3](https://developer.apple.com/documentation/xcode/setting-up-coding-intelligence) · [4](https://developer.apple.com/documentation/xcode-release-notes/xcode-27-release-notes)
