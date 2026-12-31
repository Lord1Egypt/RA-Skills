---
name: genmagic-shorts
description: "Turn an idea, a script or the link of an article into one finished vertical video for TikTok, Reels and YouTube Shorts: scenes filmed by AI, a narrator, captions, music and the edit, in any language. Can film every new post of a blog, or one short a day. The price is said first. Use when someone wants a faceless video, a short, a reel, or their writing as video. 中文：一句话、一段脚本或一篇文章链接，做成带配音、字幕和音乐的竖屏短视频。"
version: 1.0.0
metadata:
  openclaw:
    requires:
      env:
        - GENMAGIC_API_KEY
      bins:
        - curl
    primaryEnv: GENMAGIC_API_KEY
    envVars:
      - name: GENMAGIC_API_KEY
        required: true
        description: GenMagic API key. Each short is charged to the prepaid balance of its account.
    emoji: "📱"
    homepage: https://genmagic.co/shorts-api?utm_source=clawhub&utm_medium=skill&utm_campaign=shorts
---

# Finished shorts from an idea, a script or an article

One request makes one finished video of 10 to 90 seconds: the script is written, read aloud, filmed scene by scene, captioned, set to music and cut together. For single clips, pictures or songs, use the skill `genmagic-video`.

GenMagic is a paid service with a prepaid balance. Every scene is charged when it is filmed, and one that fails is free. Always go in this order: **words, price, agreement, then make.**

If `GENMAGIC_API_KEY` is not set, stop and tell the person: "This needs a GenMagic key. New accounts start with a little free credit: https://genmagic.co/get-api-key?utm_source=clawhub&utm_medium=skill&utm_campaign=shorts". Never print the key or write it into a file.

**What leaves this computer.** The idea, the script or the link, and the addresses of any pictures, go to genmagic.co, also when you only ask for a price, and from there to the makers of the models that write, read and film it. Nothing else is sent: no files, no other conversation. Say so before the first request, and leave out anything private the video does not need. How it is kept: https://genmagic.co/privacy

## 1. Settle the words

Send exactly one of these:

| Field | When | What happens |
| --- | --- | --- |
| `idea` | They have a subject, or the link of an article | A new narration is written from it. A link is read first. |
| `script` | They have the words | Read word for word. About 70 words is 30 seconds. |

If they would rather see the words before they pay, write the script with them and send it as `script`. The first sentence says the surprising part, without a greeting. Take facts, names and numbers only from what they gave you.

## 2. Say the price

This starts nothing and costs nothing:

```bash
curl -s -X POST https://genmagic.co/api/v1/shorts \
  -H "Authorization: Bearer $GENMAGIC_API_KEY" -H "X-GenMagic-Client: clawhub-shorts/1.0.0" -H "Content-Type: application/json" \
  -d '{"idea":"Why octopuses have three hearts","duration":30,"estimate_only":true}'
```

`estimated_cost_cents` is the price of the whole short. Say it in dollars and wait for a yes.

What else it takes, all optional:

- `duration`: 10 to 90 seconds, 30 if left out. Only for `idea`: a script lasts as long as it takes to read.
- `aspect_ratio`: `9:16` (the usual), `1:1` or `16:9`.
- `language`: the language of the narration and the captions, such as `Spanish`, `Japanese` or `Traditional Chinese`. Left out, it follows their words.
- `voice`: `deep`, `announcer`, `storyteller`, `neighbour`, `lively`, `clear`, `sure`, `playful` or `velvety`. Left out, one that suits the story is chosen.
- `music`: `none`, `archive`, `lantern`, `undertow`, `bright`, `forward`, `velvet`, `street`, `horizon`, `kitchen` or `winter`.
- `captions`: `false` leaves them out.
- `images`: up to 4 https addresses of pictures of a person, product or place that must be recognised.
- `resolution`: `480p` is cheaper than the usual `720p`.

## 3. Make it

**Only after the person said yes to the price from step 2.** No yes, no request. The same body without `estimate_only`, with a ceiling a fifth above that price, since the new words can come out a little longer (say so when you ask), and a key of its own so that a retry is never paid twice:

```bash
curl -s -X POST https://genmagic.co/api/v1/shorts \
  -H "Authorization: Bearer $GENMAGIC_API_KEY" -H "X-GenMagic-Client: clawhub-shorts/1.0.0" -H "Content-Type: application/json" \
  -H "Idempotency-Key: octopus-2026-12-29" \
  -d '{"idea":"Why octopuses have three hearts","duration":30,"max_cost_cents":170}'
```

Then read it every 20 seconds until `status` is `completed` or `failed`. It usually takes one to five minutes:

```bash
curl -s https://genmagic.co/api/v1/shorts/SHORT_ID -H "Authorization: Bearer $GENMAGIC_API_KEY" -H "X-GenMagic-Client: clawhub-shorts/1.0.0"
```

A finished one has the `url` of the video, its `title`, its `script` and its `cost_cents`. Send the person the link with a caption written from the script.

`waiting_for_credit` means the balance ran out. The answer has a `balance_notice` with the link to add credit, and the short goes on by itself afterwards. Do not start it again.

## 4. Every new post of a blog

Every blog with an RSS or Atom feed can have its new posts filmed without an agent: the person pastes the feed's address at https://genmagic.co/blog-to-video?utm_source=clawhub&utm_medium=skill&utm_campaign=shorts and sets the most it may spend.

To do it here instead, so that they see each script first: read the feed on a schedule, compare it with the last post you filmed, and for a new one go through steps 1 to 3.

## 5. One a day

1. Agree on the subject, the language, the length and the hour.
2. Price one as in step 2 and say what a month costs: times 30 for every day, times 22 for weekdays.
3. Make the first one now and show it, so they know what they will get.
4. Every later run spends money without asking again. Say that in these words, and save the automation only after a clear yes to the price of each run and of the month. Tell them how to stop it.

```bash
openclaw automations create "0 8 * * *" \
  "Use the genmagic-shorts skill. Make one 30-second short in English about a sea animal you have not used before. I agreed to at most 170 cents a run, so set max_cost_cents to 170 and do not ask again. Use the Idempotency-Key sea-animals- followed by today's date. If the balance is too low, make nothing and tell me. Send me the finished short." \
  --name "Daily sea animal short" --tz "America/New_York" --session isolated --announce
```

## Good to know

- When something is refused, `error.message` says why in plain words. Pass it on and do not send the same words again.
- A new subject for every run of a schedule. The same idea makes much the same short.
- Do not post a short anywhere before the person has seen it, unless they told you to.
