---
name: blaze-brand-kit
description: Set up or change a business's Brand Kit in Blaze AI, the voice, colors, fonts, logos, offers, photos and rules every post is written from. Use when someone wants Blaze to sound like them, add a product or offer, add photos or a logo, or set a rule such as words to avoid.
---

# The Brand Kit in Blaze AI

Blaze AI (`https://dfy.blaze.ai/mcp`) writes every post from the business's Brand Kit. A good Brand Kit is the quickest way to better posts.

## Start

1. Call `get_workspace`. If the person has more than one workspace, ask which one, then pass its `workspace_slug` to every later call.
2. The first call opens Blaze in the browser to sign in. The Free plan is free forever.

## Read it first

`get_brand_kit` gives the voice, style (colors, fonts, logos), preferences, approval policy, rules, and the first page of offers and photos, each with its id. Pass `section` with a cursor for a later page, or `offer_id` for one offer in full.

## Change it

- `update_brand_kit` changes any of `voice`, `style`, `preferences`, offers (`add_offer`, `update_offer`, `remove_offer_id`), rules (`add_rule`, `update_rules`) and `remove_media_id`. All of it applies or none does.
- `add_offer` adds a new offer every time it's called, even on a retry, so check the offers before calling it again.
- Show the person the new voice or offer in their words before saving it.

## Photos and logos

- `add_media` adds a photo or logo from a public https link.
- `find_photos` finds the business's own photos by what they show.
- `edit_photo` makes a cleaner version of one of their photos; the original stays.

## Good voice notes

Describe how the business talks to its customers, with two or three of its real sentences as examples. A rule names what to avoid plainly, such as "never mention competitors by name".
