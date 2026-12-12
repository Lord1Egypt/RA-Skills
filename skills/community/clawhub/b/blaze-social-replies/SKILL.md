---
name: blaze-social-replies
description: Answer comments and replies on a business's social posts with Blaze AI. Use when someone wants to see who replied to their posts on Instagram, Facebook, LinkedIn, X, Threads or Bluesky, or wants answers written for those replies.
---

# Answering replies with Blaze AI

Blaze AI (`https://dfy.blaze.ai/mcp`) reads replies on a business's own posts and suggests an answer for each. Answers are never sent from here: the owner reads each one and presses Post in Blaze.

## Start

1. Call `get_workspace`. If the person has more than one workspace, ask which one, then pass its `workspace_slug` to every later call.
2. The first call opens Blaze in the browser to sign in. The Free plan is free forever.
3. Call `get_brand_kit` and write every answer in its voice.

## Read the replies

`list_replies` gives up to 25 replies, open ones first, each with Blaze's suggested answer and the post it answers. Group them for the person: questions, praise, complaints.

## Write the answers

- Keep Blaze's suggestion when it's right. Otherwise write a better one with `draft_reply`, which puts it in the reply's box in Blaze in place of the suggestion.
- Answer the question asked, in a sentence or two. Thank people by name when it fits.
- A complaint gets an apology and a way to sort it out away from the post. Never argue, and never promise a refund or result the Brand Kit doesn't offer.
- `draft_reply` returns any AI tells it finds in the answer. Fix them before moving on.

Tell the person their answers are waiting in Social > Replies, ready for them to post.
