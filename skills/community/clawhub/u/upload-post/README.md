# Upload-Post Skill for Claude Code / AI Agents

A skill for AI agents (Claude Code, Clawdbot, etc.) to upload content to social media platforms via the Upload-Post API.

## Supported Platforms

| Platform | Videos | Photos | Text | Documents |
|----------|--------|--------|------|-----------|
| TikTok | ✓ | ✓ | - | - |
| Instagram | ✓ | ✓ | - | - |
| YouTube | ✓ | - | - | - |
| LinkedIn | ✓ | ✓ | ✓ | ✓ |
| Facebook | ✓ | ✓ | ✓ | - |
| X (Twitter) | ✓ | ✓ | ✓ | - |
| Threads | ✓ | ✓ | ✓ | - |
| Pinterest | ✓ | ✓ | - | - |
| Reddit | ✓ | ✓ | ✓ | - |
| Bluesky | ✓ | ✓ | ✓ | - |
| Discord | ✓ | ✓ | ✓ | - |
| Telegram | ✓ | ✓ | ✓ | ✓ |
| Google Business | ✓ | ✓ | ✓ | - |
| Mastodon | ✓ | ✓ | ✓ | - |
| WordPress | ✓ | ✓ | ✓ | - |

## Features

- Upload videos, photos, carousels, text posts, and documents
- Schedule posts for later
- Cross-post to multiple platforms simultaneously
- FFmpeg media processing (resize, transcode, etc.)
- Analytics: account, totals across platforms, per post, audience; best time to post
- Retry, edit, delete and repost published posts
- List and answer comments; DMs on Instagram, WhatsApp, Messenger and Bluesky
- Comment-to-DM and auto-reply rules
- Ads on X, LinkedIn, TikTok, Pinterest and ChatGPT, created paused
- Upload history tracking

## Installation

### For Claude Code / skills.sh
```bash
npx skills add Upload-Post/upload-post-skill
```

### For OpenClaw / ClawHub
```bash
openclaw skills install upload-post
```

### Manual Installation
Copy `SKILL.md` and `references/` to your agent's skills directory.

## Setup

1. Create account at [upload-post.com](https://upload-post.com)
2. Connect your social media accounts
3. Create a **Profile** (links your connected accounts)
4. Generate an **API Key** from dashboard
5. Expose the key to the agent as `UPLOAD_POST_API_KEY` (and optionally the profile name as
   `UPLOAD_POST_PROFILE`). On OpenClaw, set them in `~/.openclaw/openclaw.json` under
   `skills.entries.upload-post` (`apiKey` + `env`) — the skill stays ineligible until the key
   is present. See the *Configuration* section of `SKILL.md`.

## Usage

The skill provides comprehensive API documentation in `SKILL.md`. Your AI agent can:

```bash
# Upload a video
curl -X POST "https://api.upload-post.com/api/upload" \
  -H "Authorization: Apikey YOUR_KEY" \
  -F "user=profile_name" \
  -F "platform[]=instagram" \
  -F "platform[]=tiktok" \
  -F "video=@video.mp4" \
  -F "title=My caption"

# Upload photos
curl -X POST "https://api.upload-post.com/api/upload_photos" \
  -H "Authorization: Apikey YOUR_KEY" \
  -F "user=profile_name" \
  -F "platform[]=instagram" \
  -F "photos[]=@photo1.jpg" \
  -F "title=My caption"

# Check upload status
curl "https://api.upload-post.com/api/uploadposts/status?request_id=XXX" \
  -H "Authorization: Apikey YOUR_KEY"
```

## Documentation

- Full API docs: https://docs.upload-post.com
- LLM-friendly: https://docs.upload-post.com/llms.txt

## License

MIT

## Maintenance

`references/` is generated from [upload-post-skill](https://github.com/Upload-Post/upload-post-skill),
which is updated with every API change. Before publishing a new version, run
`scripts/sync-upload-post-reference.sh` from the root of the repository.
