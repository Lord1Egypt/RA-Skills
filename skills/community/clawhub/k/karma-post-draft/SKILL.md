---
name: karma-post-draft
description: "Write a social media post for the user's business and save it as a draft in KARMA Posting, for Instagram, Facebook, TikTok, LinkedIn, YouTube, Threads, Google Business Profile or Pinterest. Use when the user asks to write, prepare or save a post in KARMA. The owner approves every draft in KARMA; nothing is published from here."
version: 1.0.0
metadata:
  openclaw:
    homepage: https://karmaposting.com
---

# Write a post and save it to KARMA as a draft

The user gives a topic. You write the post, show it, and save it in KARMA, where the owner approves it.

## Connect KARMA first

The skill works through the KARMA Posting remote MCP server. If its tools (`get_brand`, `list_posts`, `get_post`, `create_draft`) are not available, ask the user to add this server in their AI app:

- URL: `https://app.karmaposting.com/api/mcp` (Streamable HTTP, sign-in with OAuth, no API key)
- Claude Code: `claude mcp add --transport http karma-posting https://app.karmaposting.com/api/mcp`

The browser opens KARMA. The user signs in, chooses the brand and presses **Allow**. KARMA Posting is a paid service with a 7-day free trial that needs no card: https://karmaposting.com. The user needs an account with at least one brand.

Do not ask for a KARMA password or for any key, and do not try to reach KARMA another way.

## Steps

1. Call `get_brand`. It returns the brand's name, time zone and `connectedPlatforms`. A draft can be saved only for those networks. If the user wants another one, say it has to be connected in KARMA first.
2. Find the brand's tone. Call `list_posts` for the last 30 days with `status: "published"`. Read a few texts for language, length and use of emoji and hashtags. If there are none, ask the user which language and tone to use.
3. Write the text for the chosen network.
   - Use only what the user or the brand's own posts say. Never make up prices, discounts, dates, addresses, results or customer quotes. If the post needs one, ask.
   - The first line has to make sense alone, because networks cut the rest behind "more".
   - Give one next step at the end: write, call, book or visit.
   - Keep the text within 5000 characters and within the limit of the network.
4. Check the photo. Instagram, TikTok and Pinterest drafts need one. Ask for a direct link that opens the image file itself (JPG, PNG or WebP) without signing in, and pass it as `image_url`. Do not use a picture the user did not give or approve.
5. Show the final text and the networks. Save after the user agrees, or at once if they already asked you to save it.
6. Call `create_draft` with `text`, `platforms` and, when needed, `image_url`. The text is stored exactly as you send it.
7. Give the user the returned `url`. Say plainly that the post is a draft and goes out only after approval in KARMA.

If the networks need different texts, save a separate draft for each one. Do not call `create_draft` again after a success: every call makes a new draft.

## Network names for `platforms`

`instagram`, `facebook`, `tiktok`, `linkedin`, `youtube`, `threads`, `google_business`, `pinterest`

## When KARMA refuses

- "This connection may only read": the user has to connect KARMA again and allow drafts.
- The photo could not be downloaded: ask for a direct link to the file, not to a page or a shared folder.
- Too many drafts in an hour: stop and tell the user to try later.

## Example

User: "Write a LinkedIn post that we are open on Friday until 8 pm and save it to KARMA."

Read the brand, read recent posts, write a short text with the hours the user gave, save it with `platforms: ["linkedin"]`, and return the link to the draft.
