# YouTube Live Broadcast Checking v2.0.1

A no-API-key OpenClaw skill for checking public YouTube channels for live and upcoming broadcasts.

It resolves channel IDs, handles, URLs, and names; discovers candidates through RSS and streams pages; and verifies broadcasts with public watch-page metadata. This is an unofficial, best-effort source. YouTube may block or change public pages.

No API key, Google Cloud project, login, cookies, CAPTCHA bypass, proxy rotation, or stream downloading is used.

See [SKILL.md](./SKILL.md) for tools, inputs, status codes, caching, storage, and usage examples.

## v2.0.1 changelog

Fixes scheduled broadcasts misclassified as premieres, reports current live and next upcoming broadcasts together, preserves partial source results, and adds offline live/upcoming regression coverage.
