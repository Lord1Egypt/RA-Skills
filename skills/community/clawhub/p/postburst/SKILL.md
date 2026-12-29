---
name: postburst
description: Schedule and publish social media posts through Postburst. Use when the user wants to plan, move, check or delete posts on their own accounts, such as X, LinkedIn or Bluesky.
version: 1.0.1
metadata:
  openclaw:
    requires:
      env:
        - POSTBURST_API_KEY
      bins:
        - curl
    primaryEnv: POSTBURST_API_KEY
    envVars:
      - name: POSTBURST_API_KEY
        required: true
        description: The user's own API key, made in Postburst under Settings.
    emoji: "\U0001F407"
    homepage: https://www.postburst.com/docs
---

# Postburst

Postburst publishes the posts a person wrote or approved, at the time they chose, on the accounts they connected at https://www.postburst.com.

## Setup

1. The user makes an API key in Postburst under Settings.
2. Keep it in the environment variable `POSTBURST_API_KEY`. Never show it, and never put it into a post or a file.

Send it with every request: `Authorization: Bearer $POSTBURST_API_KEY`. The address is `https://www.postburst.com/api/v1`.

## Steps for a new post

1. `GET /channels` for the IDs of the accounts, how long a text may be, and the user's time zone.
2. Show the user the final text, the accounts, the time and the link to each photo or video. Say that Postburst gets the text and downloads the files from their links, and that a published post is public. Wait for a yes. Send nothing before it.
3. For a photo or video: `POST /media` with `{"url": "https://…"}`, a link that downloads the file without a login. If the answer says processing, ask `GET /media/{id}` until it says ready.
4. `POST /posts` with `channel_ids`, `text`, `publish_at` such as `2027-01-15T18:00:00+09:00`, and `media_ids` if there are files. `comments` go under the post on X and Bluesky.

If the user changes the text, the time, an account or a file after that, show it again and wait for a new yes.

## Other requests

- `GET /posts?status=upcoming` or `published` or `failed`
- `PATCH /posts/{id}` for another text or time, only before it is out, after a yes
- `DELETE /posts/{id}`, only before it is out, after a yes

## What Postburst keeps

Posts and their files stay in the user's Postburst account. A file that isn't used in a post is deleted after a week. The privacy policy: https://www.postburst.com/privacy-policy

## Rules

- Publish right away (`publish_now`) only when the user asked for it.
- YouTube isn't available here. The user schedules those videos in Postburst.
- All fields and limits: https://www.postburst.com/docs
