---
name: genmagic-ads
description: "Turn a website, a product photo or two sentences into a finished video ad, product video or launch film. You get one link: open it and the ad is already being written, with every scene, the voice and the full price to see for free, no API key and no account needed. Paid once if you want it filmed. Use when someone wants a commercial, a video ad, a UGC style ad, a promo, a product video for Shopify, Amazon, TikTok, Reels or Meta, or a launch or demo video of an app. 中文：把网址、产品照片或两句话变成完整的视频广告、产品视频或发布视频，先免费看分镜、配音和价格。"
version: 1.0.0
metadata:
  openclaw:
    requires:
      bins:
        - curl
    emoji: "🎬"
    homepage: https://genmagic.co/ai-commercial-generator?utm_source=clawhub&utm_medium=skill&utm_campaign=ads
---

# A finished video ad from a website, a photo or two sentences

One free call answers with one link. The person opens it and GenMagic is already at work on their ad: they read every scene, hear the voice and see the price of the whole ad, without an account. Only when they press and pay is it filmed, and joined with voice, music, captions, their logo and their contact details as one MP4.

No key is needed, and nothing in this skill can spend money.

**What leaves this computer.** What the person said about the ad, the web address and the addresses of any pictures go to genmagic.co. Nothing else is sent: no files, no other conversation. Say so before the first call. How it is kept: https://genmagic.co/privacy

## 1. Ask only for what is missing

In one message:

1. What is sold and to whom, or the web address that says so.
2. Where the ad runs: `9:16` for TikTok, Reels and Shorts, `16:9` for YouTube and a website, `1:1` for a feed.
3. What people should do at the end: visit, call, order, book.

## 2. Pick the kind

| They want | Do this |
| --- | --- |
| An ad for a business, a shop, an app or a service | step 3 with `"kind":"ad"` |
| Videos of one product, with other openings to test | step 3 with `"kind":"product_video"` |
| Their app or website on screen as it really is, for a launch or a demo | step 4 |

## 3. An ad or a product video

`words` is what they told you, in their own language. A finished script is kept line for line. Leave out what they did not give: `website`, `pictures` (up to 6 https addresses), `seconds`, `aspect_ratio`.

```bash
curl -s https://genmagic.co/api/mcp/ads \
  -H "X-GenMagic-Client: clawhub-ads/1.0.0" -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" \
  -d @- <<'JSON'
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"make_finished_video","arguments":{"kind":"ad","words":"Our bakery in Porto delivers sourdough before 7 in the morning. People should order on the site.","website":"https://example.com","seconds":30,"aspect_ratio":"9:16"}}}
JSON
```

The answer holds `open_this_link`, `price` and `what_happens`. Give the person the link as it is, with the price. It works for 30 days on any device. A photo that is only in the chat has no address: leave it out and say they can add it on the page.

## 4. A launch film of an app or a website

It photographs the real pages, so no screen in it is made up. The address must be open to a stranger, not localhost and not behind a sign-in.

```bash
curl -s https://genmagic.co/api/mcp/ads \
  -H "X-GenMagic-Client: clawhub-ads/1.0.0" -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" \
  -d @- <<'JSON'
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"make_launch_film","arguments":{"url":"https://example.com"}}}
JSON
```

## Keep it true

- Write no claim, price, discount, award or review the person did not give you.
- A person made by AI is a presenter, never a customer telling their experience.
- Use pictures of real people only when they agreed to be in the ad.

For single clips, or fifty versions of one shot to test, use the skill `genmagic-video`. For a song and its music video, `genmagic-music`.
