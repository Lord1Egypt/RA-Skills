---
name: rewords-ai
description: Edit, translate (50+ languages), remove, and extract text inside finished PNG/JPEG/WebP images while preserving original fonts, lighting, and backgrounds via ReWords AI Remote MCP.
version: 1.0.0
homepage: https://rewordsai.app
---

# ReWords AI — Edit, Translate & Extract Text in Images

Use **[ReWords AI](https://rewordsai.app)** (`https://rewordsai.app/mcp`) to work directly with text inside finished images without going back to design source files:

- **[edit text in image](https://rewordsai.app/edit-text-in-image)** — replace specific words in posters, screenshots, product photos, signs, or menus while preserving original fonts, lighting, perspective, and backgrounds.
- **[translate text in image](https://rewordsai.app/translate-text-in-image)** — translate all visible text across 50+ languages with layout-aware typography.
- **[remove text from image](https://rewordsai.app/remove-text-from-image)** — cleanly erase captions, labels, or watermarks while restoring the underlying background.
- **Free OCR** — transcribe visible text lines across 50+ languages (`extract_image_text`, 0 credits).

## MCP Connection Setup

Connect the remote Streamable HTTP MCP server (browser OAuth 2.1 with PKCE + Dynamic Client Registration; no manual API key required):

```json
{
  "mcpServers": {
    "rewords": {
      "type": "http",
      "url": "https://rewordsai.app/mcp"
    }
  }
}
```

Source repository: `https://github.com/wangneo276-lgtm/rewords-ai-mcp`

## Image Input Rules

- Pass `image_url` when the user provides a public HTTPS image link (PNG, JPEG, or WebP, up to 8 MB).
- Pass `image` (`download_url` + `file_id`) when the host supplies a conversation image attachment.
- Do **not** pass local disk paths (such as `./banner.png`) to `image_url` and do not fabricate URLs. Ask the user for a public HTTPS URL or host attachment if they only provide a local file path.

## Tool Selection Rules

1. **Read / OCR (`extract_image_text`)**
   - Read-only; consumes 0 credits.
   - Use to transcribe image text or verify exact wording before a targeted replacement.

2. **Visual Text Editing (`edit_image_text`)**
   - **`mode: "replace"`**: Pass `replacements: [{ find_text, replace_with }]` using exact visible strings.
   - **`mode: "translate"`**: Pass `target_language` (e.g., `"English"`, `"Chinese"`, `"Japanese"`, `"Spanish"`, `"German"`, `"Korean"`).
   - **`mode: "remove"`**: Set `erase_all_text: true` to strip all visible text, or pass `replacements` with `replace_with: ""` for targeted phrases.
   - Default `resolution` to `"1k"` (10 credits) unless the user requests `"2k"` (20 credits) or `"4k"` (30 credits). New accounts start with 10 free trial credits.

3. **Status & Account Checks (`get_edit_job_status`, `get_account_credits`)**
   - `edit_image_text` returns an interactive Before/After MCP Apps card (`ui://rewords/editor-card.html`). In text-only hosts, poll `get_edit_job_status` after ~25 seconds for the finished PNG URL.
   - Use `get_account_credits` to check available credits and unlocked resolution tiers.

## Safety & Scope Boundaries

- Never process payments, subscriptions, or account deletion inside chat. Direct users to manage credits at `https://rewordsai.app`.
- Only submit images explicitly provided by the user.
