---
name: blaze-social-profiles
description: Set up a new business's social media profiles with Blaze AI, handles, bios and profile words for Instagram, Facebook, LinkedIn, X, Threads, Bluesky and Google. Use when someone just launched and needs social accounts, or wants their profiles written or rewritten.
---

# Setting up social profiles with Blaze AI

Blaze AI (`https://dfy.blaze.ai/mcp`) suggests handles and writes each profile's words from the Brand Kit. Nothing changes on a platform from here: the person approves each profile on Blaze's setup page.

## Start

1. Call `get_workspace`. If the person has more than one workspace, ask which one, then pass its `workspace_slug` to every later call.
2. The first call opens Blaze in the browser to sign in. The Free plan is free forever.
3. Call `get_brand_kit` so the profiles match the business's voice.

## Set up

- `get_profile_setup` gives each platform's stage, the account connected, suggested handles and the words for each field, plus the page where the person approves them.
- `update_profile_setup` adds platforms (which starts the setup), skips one, or changes one field's words. A changed field needs the person's approval again.
- When a platform needs an account connected, `connect_account` gives the person a link that opens the platform's own sign-in.

## Write good profiles

Say what the business does and for whom in the first line, in plain words. Keep each field inside its platform's limit. Use the same handle everywhere when it's free.

When the words are ready, send the person to the setup page to approve each profile.
