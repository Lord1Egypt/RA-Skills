# Changelog

## 1.2.0 — 2026-02-17

### New Tools
- `reset_video` — Reset a video slot back to blank/pending state (clears all config, keeps the slot)
- `list_account_bundles` — List all bundles for a saved account with video slot summaries

## 1.1.0 — 2026-02-17

### Improvements
- Added "Important Rules" section with clear guidelines to prevent accidental bulk creation
- Clarified `create_bundle` vs `create_bulk_bundles` descriptions — agent must confirm count and cost before creating
- Updated `unschedule_video` to reflect support for accepted status
- Added country alias documentation (US→USA, GB→UK)
- Updated `add_video_slots` minimum (5 slots)

## 1.0.0 — 2026-02-14

### Initial Release

- Full TokPortal API coverage via MCP server
- Bundle management: create, configure, publish, unpublish
- Account configuration: username, bio, profile picture, finalization
- Video management: configure, batch configure, schedule, unschedule
- Analytics: account-level and video-level metrics with refresh
- Upload tools: video and image upload from local files
- Delivered accounts: list, credentials, TokMail verification codes
- Credit system: balance, history, cost grid
- Support for TikTok and Instagram platforms
