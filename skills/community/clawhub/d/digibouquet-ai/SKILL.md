---
name: send-digital-bouquet
description: Create a free openable-envelope bouquet card or a custom 3 to 8 flower arrangement and return the gift link.
---

# Send a digital bouquet

Use this skill when someone wants to send flowers, a greeting card, or an envelope gift. DigiBouquet AI is free. Do not bill anyone and do not ask them to sign in.

## Template envelope card

Call `create_bouquet_gift_card` after you know:

- `recipient`: who it is for, 1 to 80 characters
- `sender`: who it is from, 1 to 80 characters
- `message`: the note, 1 to 160 characters

Optional:

- `occasion`: `love`, `birthday`, `thanks`, `congrats`, `comfort`, `friendship`, or `everyday` (default `everyday`)
- `template_id`: one id from `list_bouquet_catalog`. Omit it to match the occasion.
- `style_preference`: `watercolor`, `realistic`, `cute-3d`, or `vintage-botanical` when they did not pick a template
- `bgm_id`: `birthday-classic`, `birthday-piano`, `quiet-love`, `celebration-joy`, `golden-hour`, `healing-breeze`, `soft-blush`, `spring-light`, or `none`. Omit it to match the occasion.
- `passcode`: 4 to 64 characters, only when they want a private envelope
- `locale`: `en`, `zh`, or `ja` (default `en`)

The tool returns `unwrap_url` (for example `https://digibouquetai.com/c/{slug}`, or `/zh/c/{slug}` and `/ja/c/{slug}`), the blank artwork URL, and the card box so the preview can place the note. Show the card, then give them the unseal link.

If the note is longer than 160 characters, ask them to shorten it. Do not drop the ending.

## Custom flower arrangement

Call `build_custom_flower_bouquet` with `flowers`: 3 to 8 ids from this list:

`rose`, `peony`, `tulip`, `daisy`, `lily`, `orchid`, `camellia`, `lotus`, `sunflower`, `lavender`, `carnation`, `hydrangea`, `cherry-blossom`, `babys-breath`, `ranunculus`, `magnolia`.

Optional `greenery` is `greenery1` (leafy), `greenery2` (fern), `greenery3` (eucalyptus), or `greenery4` (willow).

Optional `card_style`: `classic`, `torn-vintage`, `burnt-edge`, `rose-gold`, `watercolor`, `midnight`, `kraft-paper`, `garden-party`.

Optional `background`: `soft-blush`, `midnight-garden`, `golden-hour`, `lavender-dream`, `spring-meadow`, `starlit`, `rose-mist`, `ocean-breeze`, `sunset-glow`, `cherry-blossom`.

`recipient` and `sender` stay within 30 characters. `message` stays within 200 characters. `bgm_id` and `locale` use the same choices as a template card.

Return the `/create-bouquet?b=...` link unchanged. That link opens the arrangement without sign-in.

## Refuse these

- Payment, checkout, or charging a card. Say the gift is free and offer to make it.
- A template card with no recipient and no note. Ask for both.
- More than 8 flowers, or a passcode outside 4 to 64 characters. Explain the limit and ask for a correction.

## Site

- Studio: `https://digibouquetai.com/generate-bouquet`
- Privacy: `https://digibouquetai.com/privacy`
- Terms: `https://digibouquetai.com/terms`
- Contact: `https://digibouquetai.com/contact`
