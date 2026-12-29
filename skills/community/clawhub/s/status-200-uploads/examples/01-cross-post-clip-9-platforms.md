# Example 1: Cross-post a clip to 9 platforms, including Skool

Copy the prompt, replace what is in [square brackets], and send it to your agent.

## Local video file (Claude Code, Cursor, OpenClaw)

```
Use the status-200-uploads skill. Upload the video [path/to/clip.mp4] from my computer and cross-post it to all 9 platforms: TikTok, Instagram, Facebook, YouTube, X, LinkedIn, Pinterest, Threads, and Skool.

Caption: "[your caption]"

TikTok: [public / friends / private, as your account allows]
YouTube: [public / unlisted / private], title "[your YouTube title]"
Pinterest: board "[your board name]"
Skool: group "[your group]", label "[your label]"

First show me the connected networks, the validation result, and the final plan for each platform. Publish only after I say yes.
```

## Video from a Google Drive link

Share the file in Google Drive with "Anyone with the link" first.

```
Use the status-200-uploads skill. Import the video at [your Google Drive link] and cross-post it to TikTok, Instagram, Facebook, YouTube, X, LinkedIn, Pinterest, Threads, and Skool with the caption "[your caption]". TikTok [privacy], YouTube [privacy]. Show me the plan and wait for my yes before publishing.
```

## What the agent should do

1. `status200_list_accounts` to find the profile and confirm all 9 networks are connected.
2. `status200_create_upload_link`, run the uploader, then `status200_finish_upload` (or `status200_upload_media_from_url` for a link), and wait until `status200_get_media_status` says `ready`.
3. `status200_get_posting_options` to read TikTok privacy choices, Pinterest boards, and Skool groups and labels.
4. `status200_validate_post`, then show you the plan.
5. `status200_publish_post` with an `idempotency_key`, only after you confirm.
6. `status200_get_post` for any target still processing, and report each platform's result and link.
