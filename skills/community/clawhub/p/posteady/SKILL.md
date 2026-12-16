---
name: posteady
description: >-
  Draft, schedule, and publish social media posts, and review how they perform,
  through Posteady's hosted MCP server. Use when the user asks to write,
  schedule, batch-schedule, save as draft, or publish posts to Threads,
  Instagram, X, LinkedIn, TikTok, YouTube, or Facebook, or asks for engagement
  metrics, top posts, follower growth, or when to post next.
homepage: https://www.posteady.com/docs/en/mcp/others#openclaw
metadata:
  openclaw:
    emoji: "📅"
    homepage: https://www.posteady.com/docs/en/mcp/others#openclaw
---

# Posteady

[Posteady](https://www.posteady.com) is a social media scheduler for agencies and small businesses. This skill works through Posteady's hosted MCP server, `https://www.posteady.com/api/mcp` (Streamable HTTP with OAuth 2.1). It needs no API key and contains no code: you call Posteady's MCP tools.

## Connect Posteady

If Posteady tools such as `list_workspaces` aren't available, ask the user to check the saved server first with `openclaw mcp show posteady` and `openclaw mcp status --verbose`. What to do next depends on the result:

- **No `posteady` server is saved.** Ask the user to save it and sign in:

  ```bash
  openclaw mcp set posteady '{"url":"https://www.posteady.com/api/mcp","transport":"streamable-http","auth":"oauth","requestTimeoutMs":180000}'
  openclaw mcp login posteady
  ```

  `requestTimeoutMs` lets a call wait until Posteady finishes. Publishing with media can take up to 3 minutes, and with the default limit of 60 seconds, the call can end while Posteady is still publishing.
- **The server is saved but not signed in.** Ask the user to run only `openclaw mcp login posteady`. Don't suggest `openclaw mcp set` again: it replaces the whole saved definition, including tool filters and sign-in settings.
- **The server is signed in, but the tools are still missing.** A tool filter or this session's tool access can hide them. Ask the user to check those settings instead of changing the server.

More about the connection:

- `openclaw mcp login` works while the OpenClaw Gateway runs. It prints a sign-in link: the user opens it, signs in to Posteady, and approves access. In a direct chat, the user can also ask you to connect Posteady and use the sign-in button instead.
- After the user signs in, the tools are available from the next message. `openclaw mcp status --verbose` shows whether the sign-in worked.
- Posteady MCP needs a Posteady account on the **Scheduler plan or above**. Analytics, comments, direct messages, mentions, and saved replies need **Creator or above** (X direct messages need **Pro or above**). If a tool returns `PLAN_REQUIRED`, tell the user which plan the feature needs instead of retrying.
- If a call to publish or schedule a post times out, don't call it again right away. Posteady can still finish it, so check `list_scheduled_posts` and `list_posts` first to avoid a duplicate post.
- The user can revoke access anytime under **AI agent connections** in Posteady settings.

## In group chats

Everyone in a group chat sees your replies. Don't create or share links that give access to a Posteady workspace there: anyone with a link from `create_account_connect_link` or `create_client_connect_link` can connect social accounts to the workspace until the link expires. Ask the person who made the request to continue in a direct chat.

## Publish posts

1. **Pick the target workspace first**
   - If the user did not name a Posteady workspace, call `list_workspaces`. When there is more than one, confirm the target workspace before anything else.
   - Call `list_accounts` with that `workspaceId` (and `list_account_groups` if the user mentions a group or brand) to confirm exact `accountId` values and connected platforms.
   - If the user wants to post to a platform that isn't connected in that workspace, ask whether they want to connect it. Only when they do, call `create_account_connect_link` with the same `workspaceId` and share the link so they can connect the account in their browser. Writing copy alone doesn't need a connected account.

2. **Prepare platform-appropriate content**
   - Pass the `workspaceId` from step 1 to `list_personas`, `create_channel_texts`, `check_spelling`, `check_claims`, and `save_draft`. Without it, they run in the connection's default workspace, which can belong to another organization with its own brand rules and credits. `save_draft` without `accountIds` saves the draft and counts the usage there.
   - When the user wants persona-matched copy across multiple channels from one source, check `list_personas` and use `create_channel_texts` (note: uses credits).
   - If the user asks to check spelling or grammar before posting, call `check_spelling` (note: uses credits).
   - If the user asks to check the post for claims that break their ad standards, such as cosmetics or food efficacy claims, call `check_claims` (note: uses credits for text not checked before).
   - If the user wants music on a TikTok video, call `list_tiktok_commercial_music` with the TikTok `accountId` and let the user pick a track (each has a `previewUrl`). Pass its `songClipId`, `title`, `artist`, and `durationSec` as `video.commercialMusic`. It isn't available with `mode: "inbox"`.
   - If the user only wants copy ideas, return the text in the chat. Call `save_draft` only when the user asks to save it in Posteady: it writes to the workspace's Drafts list and counts toward monthly API/MCP usage.

3. **Choose the time (scheduling only)**
   - Skip this step when the user wants to publish now or only save a draft.
   - If the user wants to schedule a post but gave no time, call `get_posting_schedules`. When the account has an active posting schedule, offer its next free slot. Otherwise ask the user for a time.
   - When the user approves a specific date and time, send that exact time as `scheduledAt`. Send `scheduledAt: "next_free_slot"` only when the user agrees to take the slot that is free at the moment of scheduling: Posteady picks the slot again when the post is scheduled, so it can differ from the slot you showed.
   - `get_best_posting_times` needs analytics access (Creator plan or above). Call it only to suggest a time. If it returns `PLAN_REQUIRED`, skip it and ask the user for a time.

4. **Confirm before writing externally**
   - Before calling `publish_post`, `schedule_post`, `schedule_posts`, `create_recurring_series`, or `create_event_reminders`, present a concise summary showing:
     - Target workspace, account(s), and platform(s)
     - Exact post text (and attached media IDs, if any)
     - Publish mode (immediate, or the scheduled date and time with timezone)
   - Ask for confirmation unless the user already approved the exact final copy, target accounts, and schedule.

5. **Execute and report clearly**
   - Use `schedule_posts` (rather than repeated single calls) when scheduling multiple distinct posts in one batch.
   - After calling `publish_post`, check `get_publish_status` if publishing runs asynchronously (such as threads or media jobs) and report the final status or published links.

## Review performance

1. **Identify scope and accounts**
   - Call `list_accounts` (and `list_account_groups` when filtering by brand/group) to confirm the target accounts and platforms.
   - Clarify or state the date window being analyzed (defaulting to the past 7 or 30 days when unspecified).

2. **Read every post in the window**
   - Call `list_posts` with `since` and `until` fixed to the window. It returns the posts published in the window with their metrics so far, reads already-synced metrics (views, likes, comments, reposts/shares), and does not trigger platform refreshes.
   - `since` and `until` cover at most 90 days, in `list_posts` and in `get_account_analytics`. For a longer window, such as this year, split it into consecutive ranges of 90 days or less that don't overlap, read every page of each range, and then combine the results.
   - When the user asks which YouTube videos got the most views during a period, including videos published before it, call `list_posts` with `provider: "youtube"`, `periodStart`, and `periodEnd` (YouTube dates, `YYYY-MM-DD`) instead of `since` and `until`. It lists the videos with views in that period, with that period's metrics.
   - Videos that aren't synced to Posteady come only from each account's top videos by views in the period. When `period.topVideosLimitReached` is true, low-view videos can be missing even after the last page, so don't report the result as every video or as total views, and say what `note` says.
   - The first page holds only the latest posts. While `hasMore` is true, call `list_posts` again with the next `offset` and the same date filters as the first call (`since` and `until`, or `periodStart` and `periodEnd`) until you have every post in the window. Don't switch between the two kinds of filter: they return different metrics, and sending both is an error.
   - Across all workspaces, paging covers only the first 100 posts. If you reach that limit, pass `workspaceId` to read each workspace separately, or state in the report which posts were covered.
   - Call `get_account_analytics` for period follower changes and account-level totals.

3. **Refresh metrics only when needed**
   - If metrics look stale (`metricsRefreshing` is false and recent posts have outdated numbers) and the user asks for fresh live numbers, explain before calling `refresh_post_metrics` (especially if X or personal LinkedIn accounts are included, since refreshing hits external platform APIs).
   - Poll progress with `get_metrics_refresh_status` and then re-read with `list_posts`.

4. **Recommend posting times separately**
   - Call `get_best_posting_times` when recommending future posting slots. It takes no date range: it uses the account's longer posting history and leaves out the newest posts whose metrics are still growing.
   - Present `bestHours` as the recommendation from the account's posting history, separate from the summary of the analyzed window.
   - When `status` is `insufficient`, the account has too few posts and there are no `bestHours`. If `defaultTimes` has hours for the platform, present them as general suggestions and name their `basis` (public industry research, or Posteady's analysis of accounts in Korea), not as this account's results. If neither is available, say there isn't enough data to recommend a time.
   - When the user asks which posts to reuse or remake, call `list_repurpose_suggestions`. It returns posts that got at least 3× their typical views, each with the format to remake it in (`carousel` or `reels`). To compare on another measure, pass `metric` (`engagement`, `likes`, `replies`, `reposts`, `quotes`, or `shares`); to read one account, pass `accountId`; to look further back than the last 60 days, pass `days` (`90` or `180`). Call `update_repurpose_suggestion` only after the user remakes a post or asks to hide a suggestion. If it returns `PLAN_REQUIRED`, skip it.

5. **Present actionable takeaways**
   - Group findings by account/platform with concrete numbers (top performers, engagement trends, follower delta).
   - Pair insights with 2–3 specific next steps (such as topics/formats that outperformed and the recommended posting times).

## Data

The tools send what you pass them (post text, media, target accounts, schedule times) to the user's Posteady account, and Posteady publishes to the social accounts the user connected. Social account tokens stay on Posteady's servers. The [tool list](https://www.posteady.com/docs/en/mcp/capabilities) marks each tool as read, write, or sensitive write. Some tools, such as `create_channel_texts`, `check_spelling`, and `check_claims`, pass the request to another AI model and use credits.
