# ZARZOOM for OpenClaw 🚀

> Post to Facebook, LinkedIn, X, Instagram, TikTok, YouTube, Threads,
> Bluesky, Pinterest, Reddit, and Google Business — through your
> OpenClaw assistant — with a compliance check before anything posts.

## What is this?

[ZARZOOM](https://zarzoom.com) is a multi-platform social-media
posting service. You write content once; ZARZOOM publishes it to
every social account you've connected. Every submission is checked
automatically before it posts, usually within a minute. Nobody at
ZARZOOM has to approve it. If the check is unsure about a post, you
decide, not us. If your workspace is set to review posts first, you
approve each post in the ZARZOOM dashboard before it goes out.

This Skill makes ZARZOOM available inside your OpenClaw assistant.
Once installed, you can say things like:

> "Submit a short article about my morning coffee with this picture,
> post to Facebook and LinkedIn."

> "What's the status of my last submission?"

> "How did my posts do this month?"

> "Which platforms am I connected to and what's their character limit?"

…and OpenClaw will handle the API calls for you.

## What it can do

| Capability | Example prompt |
|---|---|
| Submit an article (with images) | *"Post this article about climate tech, attach the chart, hit LinkedIn and X."* |
| Submit a short | *"Write a short about my new coffee routine, post to Threads and Bluesky."* |
| Submit a video | *"Upload this 30-second reel with the caption 'morning routine'."* |
| Create a post at a set time | *"Post this short at 2pm."* |
| Dry-run a post | *"Will this fit on all my platforms?"* |
| Check submission status | *"Did my last submission pass the check?"* |
| List pending submissions | *"Show me everything that's still waiting."* |
| List approved content | *"What articles have I posted in the last 7 days?"* |
| Check posting progress | *"Did my Monday article actually land on LinkedIn?"* |
| Cancel a post | *"Cancel the Friday article."* |
| Read or edit the content calendar | *"What's scheduled this week? Change Friday's headline."* |
| Read analytics | *"How are my posts doing this month? What's my top platform?"* |
| Check API usage | *"How many submits do I have left today?"* |
| Discover platforms | *"Which platforms am I connected to and what fits where?"* |

## Installation

```bash
openclaw skills install zarzoom
```

Then edit `~/.openclaw/openclaw.json` to add your API key:

```json5
{
  skills: {
    entries: {
      "zarzoom": {
        enabled: true,
        apiKey: {
          source: "env",
          provider: "default",
          id: "ZARZOOM_API_KEY"
        },
        env: {
          ZARZOOM_API_KEY: "zarz_live_REPLACE_WITH_YOUR_KEY"
        }
      }
    }
  }
}
```

Restart OpenClaw (or wait for hot-reload). The Skill will activate
automatically when you mention ZARZOOM-relevant intent.

## Getting an API key

1. Sign up at [zarzoom.com](https://zarzoom.com) (free trial available).
2. Go to **Dashboard → API & Integrations → Create Key**:
   [zarzoom.com/dashboard/api-keys](https://zarzoom.com/dashboard/api-keys)
3. Pick the scopes you want. New keys are read-only by default
   (`api:read:status`, `api:read:content`, `api:read:analytics`). Tick
   **Submit new content** (`api:write:content`) if you want OpenClaw to
   submit, edit or cancel posts. Scopes can't be changed after the key
   is created.
4. Copy the `zarz_live_*` key — it's shown only once.
5. Paste it into your `openclaw.json` (above).

## What happens after I submit?

Submissions don't post immediately. The flow is:

1. **You ask OpenClaw to submit** → Skill calls ZARZOOM's API.
2. **Your approval (if you've asked for it)** → if your workspace is
   set to review posts first, you approve the post in the ZARZOOM
   dashboard ([zarzoom.com/dashboard/approval](https://zarzoom.com/dashboard/approval)).
3. **Automatic safety check** → every post, including videos, is
   checked automatically, usually within a minute. If the check is
   unsure, the post is held and you decide whether it goes out.
4. **Posted** → ZARZOOM posts to every connected social platform that
   fits the content, at the next available slot or the time you set.
   Ask OpenClaw to check the posting queue for live URLs.
5. **Rejected** → only seriously harmful posts, or a fault on our side.
   You get the reason, and can change it and send a new one.

Nothing can post until you've connected your social accounts at
[zarzoom.com/dashboard/connect-accounts](https://zarzoom.com/dashboard/connect-accounts).

You can track all of this at
[zarzoom.com/my-content](https://zarzoom.com/my-content).

## Platforms supported (per content type)

| Platform | Article | Short | Video |
|---|---|---|---|
| Facebook | ✓ | ✓ | ✓ |
| LinkedIn | ✓ | ✓ | ✓ |
| X (Twitter) | — | ✓ | ✓ |
| Instagram | ✓ (image required) | ✓ (image required) | ✓ |
| TikTok | — | — | ✓ |
| YouTube | — | — | ✓ |
| Threads | — | ✓ | ✓ |
| Bluesky | — | ✓ | ✓ |
| Pinterest | — | ✓ (image required) | ✓ |
| Reddit | ✓ | ✓ | ✓ |
| Google Business | ✓ | ✓ | ✓ |

Per-platform text-length and video-duration limits are enforced
automatically — if your content doesn't fit on a platform, the Skill
will tell you (e.g. *"Your 312-character short is too long for X
(280) — it will skip X and post to the others."*).

## Troubleshooting

**"Your ZARZOOM API key isn't working"** → your key is missing,
mistyped, or revoked. Create a new one at
[/dashboard/api-keys](https://zarzoom.com/dashboard/api-keys) and
update `openclaw.json`.

**"Rate limit exceeded"** → each key can make 60 requests a minute
per endpoint, and each workspace can make 40 content submits a day
(the day resets at midnight UTC). The caps are the same on every
plan, so wait until the reset.

**"Your plan isn't active"** → the API only works while your
workspace has an active ZARZOOM plan. Renew at
[/dashboard/billing](https://zarzoom.com/dashboard/billing).

**"Image upload didn't complete"** → the presigned PUT to ZARZOOM's
storage failed. Try again with a fresh image attach.

**Anything else** → check
[/dashboard/api-keys/docs](https://zarzoom.com/dashboard/api-keys/docs)
for the full API reference, or use ZARZOOM support:
[zarzoom.com/contact](https://zarzoom.com/contact).

## Privacy & security

- The Skill speaks **only** to `https://zarzoom.com/api/v1/*` over
  HTTPS, plus the presigned upload URLs that API hands back.
- Your API key never leaves your machine except in the
  `Authorization: Bearer ...` header on requests to ZARZOOM.
- Content bytes (images, videos) are uploaded directly to ZARZOOM's
  R2 storage via presigned URLs — not through ClawHub or any
  intermediary.
- Every submission is checked automatically before it posts. When the
  check is unsure, the decision is yours.

## License

[MIT-0](LICENSE) — no rights reserved, no attribution required, fork
and rebrand freely.

## Contributing

Issues and pull requests welcome at the source repo:
[github.com/NeilDarrenLtd/ZARZOOM-WEBSITE/tree/main/openclaw-skill](https://github.com/NeilDarrenLtd/ZARZOOM-WEBSITE/tree/main/openclaw-skill).

Bug reports about the ZARZOOM API itself go to
[zarzoom.com/contact](https://zarzoom.com/contact).

---

🦞 Built for the OpenClaw ecosystem. Have fun.
