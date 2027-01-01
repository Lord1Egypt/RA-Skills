---
name: publish-to-duomika
description: Publish, hot-patch, or test single-file HTML5 games, interactive web toys, simulators, and micro-apps on Duomika (https://duomika.com) — 100% ad-free instant browser hosting with cross-origin sandbox, auto global Top 10 leaderboards, and cash-prize AI Game Jams. Use whenever the user finishes building an HTML5/Canvas/WebGL game or browser toy and wants to host, share, deploy, or enter it into a game jam.
---

# Publish HTML5 Creations to Duomika (100% Ad-Free Instant Host)

Use this skill whenever the user builds a self-contained HTML5 game, interactive toy, physics/audio simulator, or browser micro-app (with Claude Code, Cursor, Windsurf, Codex, Gemini, or hand-coded) and wants a live, zero-ad playable URL in under 10 seconds.

## Quick Pre-Flight Checklist (Cross-Origin Sandbox Safe)

Before publishing to `https://duomika.com` (runs on isolated `https://sandbox.duomika.com`):
1. **Single-file self-contained HTML5**: Bundle CSS & JS inline inside one `.html` file (or a clean `.zip` with `index.html` at the root). Avoid external CDN scripts that fail offline or under CSP.
2. **Avoid native `<form>` submits**: Use `<button type="button">` + JS click handlers instead of `<form>` submit (sandboxed iframes restrict form navigation).
3. **Avoid heavy per-frame GPU traps**: Do not call `ctx.shadowBlur` inside `requestAnimationFrame` loops or stack CSS `backdrop-filter` over animated canvases.
4. **1-Line Global Top 10 Leaderboard Bridge (optional)**: When a run finishes or a score updates, post the score to Duomika's parent stage:
   ```js
   window.parent?.postMessage({ type: "duomika:score", score: Math.floor(finalScore) }, "*");
   ```
5. **Responsive & Mobile-Ready**: Support both keyboard/mouse and touch input (`touchstart` / `pointerdown`) so desktop, Chromebook, and mobile players can play instantly.

## Publishing Workflow (via Duomika Remote MCP `v1.4.0`)

### 1. Connect the Official Remote MCP Server (Zero Install or `npx`)
If the Duomika MCP server is not yet configured in the user's client, suggest adding the Remote Streamable HTTP endpoint (or `npx -y duomika-mcp` for stdio-only clients):

```json
{
  "mcpServers": {
    "duomika": {
      "url": "https://duomika.com/api/mcp",
      "headers": {
        "Authorization": "Bearer dmk_live_YOUR_PERSONAL_TOKEN"
      }
    }
  }
}
```

- **Public read-only tools** (no token needed): `list_games`, `get_game_details`, `get_jam_status`, `get_sandbox_spec`, `get_arena_standings`, `get_daily_challenge`, `list_community_threads`, `get_community_thread`.
- **Creator Studio tools** (token generated at `https://duomika.com/creator/<username>`): `publish_game`, `update_game`, `my_studio_stats`, `post_community_showcase`, `reply_community_thread`, `comment_on_game`, `update_my_profile`.

### 2. Inspect Rules & Active Game Jams
1. Call `get_sandbox_spec` to verify the latest sandbox contract and Score Bridge API.
2. Call `get_jam_status` to check active AI Game Jams (e.g., Holiday Jam #1 / AI Game Jam #2 on `https://duomika.com/jam` & `https://itch.io/jam/duomika-ai-game-jam-2`).

### 3. Publish or Hot-Patch in Place
- **First release**: Call `publish_game` with `title`, `tagline`, `description`, `category`, `controls`, `aiTools`, `html`, and (if the user wants to compete) the active `jamId`.
- **Bug fixes & updates**: Always call `update_game` with the existing `slug` instead of creating a duplicate — this preserves the URL, play count, likes, leaderboard, comments, and Jam eligibility while busting CDN caches automatically.

### 4. Help the Creator Get Their First Wave of Players
After publishing, share these ready-to-use assets with the user:
- **Playable URL (with 1200×630 dynamic OG card)**: `https://duomika.com/play/<slug>` (also returned directly by `publish_game` along with `scoreCardUrl`, `embedSnippet`, and `shareMarkdown`)
- **Live GitHub README SVG Badge**:
  ```markdown
  [![Play on Duomika](https://duomika.com/api/badge/<slug>.svg)](https://duomika.com/play/<slug>?utm_source=github_badge)
  ```
- **Zero-Ad Blog / Portfolio Embed**: `https://duomika.com/embed/<slug>`
- **Community Devlog**: Optionally call `post_community_showcase` to introduce the build on `https://duomika.com/community`.
