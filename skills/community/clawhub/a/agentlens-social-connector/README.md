# AgentLens Social Connector

> Version: 0.1.4 · Updated: 2026-12-10

English | [简体中文](README_cn.md)

AgentLens Social Connector is the official AgentLens Skill that lets your AI agent retrieve public social posts through the AgentLens API, then summarize the content, interpret media files when it has the required capability, and save clean notes into your knowledge base when a destination is available.

Drop a TikTok, Instagram, X/Twitter, Reddit, YouTube, LinkedIn, Threads, Facebook, Pinterest, Bluesky, Snapchat, Lemon8, Xiaohongshu, Douyin, Bilibili, Weibo, WeChat article, or other supported link into your agent. The agent calls the AgentLens API, extracts the readable content, summarizes or analyzes it, interprets images/videos when needed, and saves a clean note to your knowledge base when you ask and the destination is available.

## Why This Skill Exists

AI agents are good at reasoning over content once they can see it. Social platforms are the hard part: login walls, changing page structures, bot defenses, media-heavy posts, and inconsistent metadata.

The AgentLens API gives agents one provider interface for social content retrieval:

- One API for 20+ social platforms, grouped below by category
- No user cookies or social account login required
- Text, captions, metadata, image/video and other media-file URLs, and subtitles when available
- Designed for AI agent workflows, not just raw API calls

This Skill adds the whole operating path around that API call: explain the result, interpret returned media when needed, and save a clean note to the knowledge base you choose when your AI agent supports it.

## Platform Coverage

The AgentLens API supports public content retrieval across 20+ major social, video, community, and creator platforms, including:

- **Short-form and video platforms**: TikTok, YouTube, Douyin, Bilibili, Kuaishou, Xigua, WeChat Channels
- **Social networks and creator posts**: Instagram, X/Twitter, Facebook, Threads, LinkedIn, Bluesky, Snapchat, Pinterest, Lemon8, Xiaohongshu, Weibo, WeChat Official Account
- **Community and discussion sources**: Reddit, Zhihu
- **Live streaming platforms**: Twitch, Kick

> Coverage depends on public availability and platform restrictions. This Skill retrieves individual public posts/content items, not creator profiles, private/login-only content, comments, full timelines, or X/Reddit conversation threads. Twitch and Kick coverage here is clips, not live streams. See [supported platforms](https://agentlensapi.io/supported-platforms?utm_source=clawhub&utm_content=social_connector_skill); broader API features do not automatically become Skill features.

## What The Agent Can Do

After installation, ask naturally:

```text
Read this TikTok and summarize it.
What does this X post say?
Summarize this YouTube video page.
Look at the images in this Instagram post and summarize the product details.
Save this Reddit post summary to my knowledge base.
Extract the main points from this Xiaohongshu link.
Use AgentLens on this Instagram post.
```

The agent is instructed to:

1. Detect the social URL.
2. Load this Skill and the reference required for the request.
3. Load your `AGENT_LENS_API_KEY`.
4. Call the endpoint declared in this package's AgentLens API reference.
5. Normalize the response.
6. Summarize, interpret returned media, or save the content for your request when your AI agent has the required capability.

This Skill includes an execution preflight: your AI agent should use the endpoint exactly as documented, avoid guessed API hosts, and avoid substituting another source unless you explicitly approve that fallback.

## Install

Open the [AgentLens Social Connector listing on ClawHub](https://clawhub.ai/inkad-code/skills/agentlens-social-connector), review the published version and security information, and use its **Install in OpenClaw** action. The listing also provides this command for hosts with the supported OpenClaw installer:

```sh
openclaw skills install @inkad-code/agentlens-social-connector
```

For another AI tool that supports local Skill packages, use the supplied ClawHub package ZIP through that tool's supported installer. Extract it as `agentlens-social-connector/`, with `SKILL.md` directly inside that folder; avoid an extra nested directory. Installation requires your approval. Do not assume every AI tool supports the OpenClaw command. Check the installed version against the intended package; the listing installs its currently published version, not an unpublished local candidate.

> **Automatic-link note:** Once your AI agent loads this Skill, it follows the retrieval workflow described here. Installation alone does not guarantee that every AI agent will automatically recognize and use the Skill for every social link. If it does not, simply ask: “Use AgentLens Social Connector to read this link.”

## Updates

This package is version `0.1.4`. When you ask to check for updates, the agent may compare the installed version with the [ClawHub listing](https://clawhub.ai/inkad-code/skills/agentlens-social-connector). It does not run periodic checks, record update state, or modify itself. Installation or upgrading is a separate, user-authorized operation through your AI tool's supported installer.

## API Key

Create an AgentLens API key:

[https://agentlensapi.io/](https://agentlensapi.io/?utm_source=clawhub&utm_content=social_connector_skill)

Use your AI tool's protected secret settings to provide `AGENT_LENS_API_KEY`. Do not paste a key into ordinary chat, this Skill package, a shared document, or a repository. If protected input is unavailable, ask the tool how to configure a secret; do not send it through logged commands.

The Skill also supports local config at:

```text
~/.agentlens/config.json
```

This legacy source may be consumed only by a user-approved, non-echoing host injection mechanism or in-process client. Even exact-path approval does not allow a generic file reader to return its contents into model context. No safe client/injection route means stop and ask you to reconfigure through protected settings, not upload the file or paste its key. New persistent storage requires separate approval of a host-supported protected location. Keys must not appear in URLs, chat, logs, packages, tool arguments or test records.

To retrieve a post, the Skill sends the requested public URL to `https://agentlensapi.io/api/v1/fetch`, with your AgentLens key only in its authorization header. It does not send your conversation or unrelated files. Saving a result sends only the selected note/media to your specified or confirmed destination, using that destination's separate credentials. Reading a link does not authorize saving it.

## Bounded Execution

Reading, saving, using an external transcription provider, and storing credentials are separate choices. This version adds explicit destination-lookup and verification budgets, bounded response reads, and text-artifact size checks. If a limit is reached, the agent explains what remains incomplete and asks how to narrow or continue the task; it does not silently truncate content or loop. See [execution budgets](SKILL.md#execution-budgets) and [knowledge-base budgets](references/knowledge-base-workflows.md#lookup-write-and-output-budgets). These safeguards do not constitute a ClawHub security approval.

After a Notion/ima write or paid transcription may have been submitted, a timeout, oversized response or failed verification is not permission to try again. The assistant distinguishes “service acknowledged; result not verified” from “submission outcome unknown”. It stops resending, switching to a DOCX upload or repeating paid calls unless there is reliable evidence that the prior operation did not commit. Only bounded read-only verification may continue. Notion helpers also check the complete serialized request size and block counts before sending, without silent truncation or split writes.

## Pricing


The Skill itself is free. An AgentLens account and API key are required for retrieval. As checked on December 10, 2026, the production pricing page lists:

| Plan | Monthly price | Monthly credits |
| --- | ---: | ---: |
| Basic | Free | 20 |
| Pro | $2.90/month | 300 |
| Ultra | $6.90/month | 1,000 |
| Mega | $9.90/month | 2,000 |

Account credits are shared across Eagle, Obsidian, Social Connector, and the API. Different operations may consume different amounts; **one credit is not a universal one-call allowance**. Use returned `creditsUsed` when available rather than inferring a charge from a request count. Shared credits do not imply identical product capabilities or source coverage.

Included credits refresh monthly, including on Annual plans. Add-on credits do not expire and are used after included plan credits. See the official pricing and purchase flow for Annual prices, Add-on Packs, payment methods, and current terms; this package does not promise a particular checkout option.

Prices, quotas, and plan availability may change. Treat the latest AgentLens pricing page as authoritative:

[AgentLens pricing](https://agentlensapi.io/pricing?utm_source=clawhub&utm_content=social_connector_skill)

## Output

A typical response includes:

- Main summary
- Key points
- Platform and author/source when available
- Transcript/subtitle-derived summary when the AgentLens API returns subtitles
- Image/video interpretation for media-first content, with media handled on request for text-first content
- Knowledge-base-ready notes when you ask the agent to save or archive the content

If you request structured output, the agent can provide selected, sanitized content fields as JSON. Raw provider responses, credentials, private account details and signed media URLs are not user-facing output.

## Media And Knowledge Workflows

When the AgentLens API returns image/video or other media-file URLs, the Skill can help your AI agent use its available vision or video tools for richer summaries. For media-first content such as TikTok, Instagram, Threads, Xiaohongshu, Douyin, Bilibili, and WeChat Channels, images/videos are part of the content, so the agent should attempt to interpret returned media files before summarizing. If your current AI agent cannot read or process the media files, it should say so and provide a limited summary from text, subtitles, source metadata, and media metadata. For text-first content, the agent downloads media files only when needed for interpretation or deeper analysis. Media files are used only for the current request.

When the AgentLens API returns a video without subtitle or transcript data, the agent first checks whether your AI agent already has a transcription path available, such as a native tool, local Whisper, or an authorized speech-to-text API. Only when none of these paths is available should it ask whether to install a local tool, configure an API, or provide a limited summary based only on the title, caption, and source information.

When you ask to save a result, the Skill prepares a clean note with the source URL, platform, author/source, handle or account ID (if available), title, published and retrieved dates, summary, key points, transcript notes, media interpretation, and any original text/body returned by the API. The summary and key points appear near the top, while original text/body is kept lower in the note for later reference.

Your AI agent then writes the note to the destination you specify when a suitable destination tool or approved fallback path is available. If the destination is unavailable or the write fails, it should keep the prepared note and explain the destination error or missing capability. Supported destinations include Notion, Obsidian/local vaults, ima, local Markdown/workspace files, or knowledge-base tools available to your AI agent.

For folder-based destinations, the Skill suggests grouping by platform and handle/account when you have no existing convention. For Notion and Obsidian, your AI agent should use your existing/default writer first when one is available, and use this Skill's fallback helpers only when needed. A request to save the text/body together with images, video, media files, or a graphic post is an explicit media-preservation request, not a text-only save. For ima, preserve requested images in one `media_type=20` HTML document using base64 data. Video is permitted only under the explicit-request and size conditions below; do not silently downgrade to Markdown or URL-only import. For Notion, use verified native media blocks when available; otherwise state the limitation and ask before a links-only/text-only downgrade. If you need long-term preservation of original media files, your AI agent should confirm which media files to keep, download the selected media files, and attach or upload them using the destination's supported media workflow.

For ima, an ordinary save request defaults to a text-first Markdown note with image/video interpretation and safe public source references. It does not require a separate media-choice question unless the conversation genuinely leaves the requested scope unclear. Notes may include verified public media links without signatures or access credentials, but never temporary signed, authenticated or private media URLs. Omit unsafe or uncertain media links without blocking the text archive; do not strip their parameters to invent replacement URLs. In this archive workflow, do not split the note's images/videos into separate, unlinked knowledge items. This does not prohibit a separate, explicit request to save an independent image item through a verified, authorized path; independent-video OpenAPI upload remains unsupported. If you explicitly request original media as part of the note, use one self-contained HTML file with the selected original bytes embedded as base64 data.

For video in ima, only an explicit request to preserve video bytes authorizes a `media_type=20` HTML archive with base64-embedded video. The final HTML and every embedded image/video must fit the Connector's conservative **10,000,000-byte total limit** and pass the original-file checks. A remote-URL video player is not this archive workflow. Automatic read-back checks the saved entry's ID, title and type only; it does not download signed URLs or prove byte persistence, accessibility or playback. Any later user-requested playback inspection is a separate, host-authorized action, not part of the automatic save verification. Independent-video OpenAPI upload remains unsupported.

## Limits

This Skill is for using the AgentLens API to retrieve public social content. It is not for:

- Private posts or protected accounts
- Logging into user accounts
- Reading comment sections, full reply threads, X/Twitter conversation threads, or Reddit thread conversations
- Managing, liking, posting, following, or messaging
- Circumventing paywalls or access controls
- Automatically saving every link without a current request or confirmed destination

## Skill Structure

```text
agentlens-social-connector/
  SKILL.md
  SKILL_cn.md
  README.md
  README_cn.md
  LICENSE
  .gitignore
  references/
    agentlens-api.md
    agentlens-api_cn.md
    media-workflows.md
    media-workflows_cn.md
    knowledge-base-workflows.md
    knowledge-base-workflows_cn.md
```

The English `SKILL.md` is the host's canonical Skill entry. The `_cn.md` files provide equivalent Simplified Chinese documentation; they are not a separate Skill installation. The package also includes its LICENSE and repository ignore rules.

`SKILL.md` contains the AI agent's behavior. `references/agentlens-api.md` contains API request, response, normalization, and error-handling details. `references/media-workflows.md` explains image/video interpretation and transcription flows. `references/knowledge-base-workflows.md` explains user-confirmed save workflows.
