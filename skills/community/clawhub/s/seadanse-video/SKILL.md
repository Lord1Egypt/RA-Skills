---
name: seadanse-video
description: Create AI videos with the user's Seadanse account through the Seadanse MCP server. Use when the user asks to generate a video with Seadanse, turn a photo into a video with Seadanse, find a Seadanse trend effect, price a Seadanse video, check Seadanse credits, or collect a Seadanse video that is still rendering.
license: MIT
---

# Seadanse video

Seadanse (https://seadanse.com) is a web service that makes videos from text and images. It runs the Seedance 2.5 and Seedance 2.0 Mini models. Each video spends credits from the user's own Seadanse account, so agree on the cost before you submit.

## Check the connection

Look for the Seadanse tools, such as `get_account` and `generate_video`. Your app may show them with a prefix.

If they are missing, read [references/connect.md](references/connect.md) and give the user the steps for their app. If they exist but report that sign-in is needed, ask the user to sign in through the app's own connection screen. Never ask for a Seadanse password or an API key in the chat.

## Make a video

1. **Settle the brief.** You need a subject, an action and a format. Fill ordinary gaps yourself and say what you assumed. Ask only when the answer changes the result, for example which photo to use.
2. **Choose settings.** Call `list_models` for the current resolutions and lengths; do not rely on remembered limits. Without other instructions, use the user's stated platform for the shape: 9:16 for TikTok, Reels and Shorts, 16:9 for YouTube and presentations.
   - `seedance-2.0-mini` is the lower-cost choice for drafts and short clips.
   - `seedance-2.5` is the choice for 1080p and for clips longer than Mini allows.
3. **Add a starting image, if there is one.** The image becomes the start of the video.
   - Image on the public web: `import_image_from_url`.
   - Local file, and you can run commands: `create_image_upload`, then send the file as described in [references/upload.md](references/upload.md).
   - Keep the asset ID. It can start new videos for 24 hours, so do not upload the same file twice.
   - Use photos of real people only when the user says they have permission.
4. **Write the prompt.** Follow [references/prompts.md](references/prompts.md).
5. **Price it and get a yes.** Call `estimate_cost`, and `get_account` for the balance. Show the prompt, the settings, the price and the balance in a few lines, then wait for the user to agree. If they already approved a budget that covers this video, continue without asking again.
6. **Submit once.** Call `generate_video` with `max_credits` set to the approved price and a new `request_id` of your own, such as `cat-window-20260114-1`. Tell the user the run ID.
7. **Collect it.** Call `get_video` with the run ID about every 30 seconds. Rendering takes minutes. If you cannot wait, give the user the run ID and say you can check it later.
8. **Deliver.** Give the user the download link and say that it works for 15 minutes. If you can run commands, save the MP4 to the project folder. Call `get_video` again for a fresh link; a new link costs nothing.

## Do not pay twice

- After a timeout or a lost answer, call `generate_video` again with the **same** `request_id` and exactly the same parameters. The original run comes back and no second one starts.
- A slow run is not a failed run. Keep checking the same run ID.
- After a clear rejection, or for a new version of the video, use a new `request_id`.
- Several videos need one approval that states the total price. Submit them one at a time and stop at the first refusal.

## Trend effects

When the user names a trend, a dance or a meme, call `search_effects`. Share the page link of a match: the effect runs on that page, with its own reference clip and settings. `generate_video` makes a new video from a prompt and does not run an effect page, so say which of the two you are doing.

## When a call is refused

| Reason | What to do |
| --- | --- |
| Sign-in needed or expired | Ask the user to reconnect Seadanse in their app |
| Account is not eligible, or credits are short | Say what is needed and what the account has. Offer shorter, lower-resolution or Mini settings with a new estimate |
| Price is above `max_credits` | Call `estimate_cost` again and ask before raising the limit |
| Content was refused | Tell the user which part probably caused it and suggest a change. Do not disguise the same request |
| Another video is still rendering | Wait for it with `get_video`, then submit with a new `request_id` |
| Too many requests | Wait a minute and repeat the same call |
| Generation failed | The held credits are released. Ask before you submit again |
