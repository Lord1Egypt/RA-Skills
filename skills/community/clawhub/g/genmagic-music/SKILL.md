---
name: genmagic-music
description: "Make a whole song from an idea or from your own lyrics, sung word for word in any language, or an instrumental, a jingle or background music. Then the cover, and the music video of the full song. Paid per song with no subscription, so also an alternative to Suno for a few songs. The price is said first. Use when someone wants a song, a birthday or wedding song, a rap, a jingle, a beat, their poem sung, or a video for a song they have. 中文：把一个想法、歌词或诗做成完整的歌曲（逐字演唱）、纯音乐或广告歌，还能为整首歌制作音乐视频。"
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
        description: GenMagic API key. Each song is charged to the prepaid balance of its account.
    emoji: "🎵"
    homepage: https://genmagic.co/lyrics-to-song?utm_source=clawhub&utm_medium=skill&utm_campaign=music
---

# Songs, instrumentals and music videos

One request sings one finished song, with a singer, verses and choruses, or plays an instrumental. It takes about half a minute. For clips and pictures use the skill `genmagic-video`; for narrated shorts, `genmagic-shorts`.

GenMagic is a paid service with a prepaid balance. A song has one price, whether it is short or long, and one that fails is free. Always go in this order: **words, price, agreement, then make.**

If `GENMAGIC_API_KEY` is not set, stop and tell the person: "This needs a GenMagic key. New accounts start with a little free credit: https://genmagic.co/get-api-key?utm_source=clawhub&utm_medium=skill&utm_campaign=music". Never print the key or write it into a file. The music video in step 5 needs no key.

**What leaves this computer.** The description of the sound, the lyrics and the title go to genmagic.co, and from there to the maker of the model that sings them. Nothing else is sent: no files, no other conversation. Say so before the first request, and leave out anything private the song does not need. How it is kept: https://genmagic.co/privacy

## 1. Settle the words

- **They have lyrics or a poem.** Keep every word and its order. Only put each part under its name, on a line of its own: `[Verse 1]`, `[Chorus]`, `[Bridge]`.
- **They have an idea.** Ask for two or three things only they know: a name, a habit, a place, a joke. Then write it. "Paint on both her sleeves" says more than "so creative". Two verses, a chorus that comes back and a bridge are a whole song.
- **They want no singing.** Skip this step.

Show the words and wait for a yes. Changing a line now is free.

Then one or two sentences for the sound: the kind of music, the tempo, two or three instruments, who sings. Describe it, and never name a living singer to imitate.

## 2. Say the price

This makes nothing and costs nothing. `per_call_cents` is the price of one song:

```bash
curl -s -X POST https://genmagic.co/api/v1/estimate \
  -H "Authorization: Bearer $GENMAGIC_API_KEY" -H "X-GenMagic-Client: clawhub-music/1.0.0" -H "Content-Type: application/json" \
  -d '{"model":"google/lyria-4"}'
```

Say it in dollars and wait for a yes.

## 3. Make it

**Only after they said yes to that price.** `prompt` holds the sound first, then the sentence about the lyrics, then the lyrics. `max_cost_cents` refuses the request if it would cost more, and the `Idempotency-Key` keeps a retry from being paid twice: a new one for every new song.

```bash
OUT=$(mktemp -d) && curl -s https://genmagic.co/api/v1/audio/music \
  -H "Authorization: Bearer $GENMAGIC_API_KEY" -H "X-GenMagic-Client: clawhub-music/1.0.0" -H "Content-Type: application/json" \
  -H "Idempotency-Key: maria-60-v1" \
  -d @- -o "$OUT/song" -D "$OUT/headers" <<'JSON' && cat "$OUT/headers"
{"model":"google/lyria-4","max_cost_cents":17,"prompt":"Warm indie folk at 92 BPM, fingerpicked guitar and brushed drums, a woman sings close to the microphone. The song is called \"Sixty Candles\". Sing exactly the following lyrics, nothing added and nothing left out:\n\n[Verse 1]\nPaint on both her sleeves again\nCoffee going cold by ten\n\n[Chorus]\nSixty candles, Maria\nAnd you still blow them out in one"}
JSON
```

For an instrumental, leave out the sentence about the lyrics and end with "Instrumental only, no vocals." For a set length up to a minute, say it: "15 seconds long."

`X-Media-Url` in the headers is the address of the song, `content-type` what kind of file it is, and `X-Cost-Cents` what it cost. An answer in JSON is a refusal: read its `error.message`.

## 4. Hand it over

Send the address and the words together. If a name is sung wrong, spell it the way it sounds and sing it again, after saying what that costs. Do not make a second version nobody asked for.

A square cover is one picture: use `genmagic-video`.

## 5. The music video of the whole song

For a song made here or one they already have. This call is free and needs no key. It answers with one link. Opened in a browser, it shows six pictures of their video and the price of all of it before anything is paid. Every scene is then filmed and cut on the beat, as one MP4 as long as the song.

```bash
curl -s https://genmagic.co/api/mcp/music \
  -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" \
  -d @- <<'JSON'
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"make_finished_video","arguments":{"kind":"music_video","words":"A painter in her sunlit studio turns sixty, friends arrive one by one with candles","song_url":"THE ADDRESS FROM X-Media-Url","song_name":"Sixty Candles","aspect_ratio":"16:9"}}}
JSON
```

Leave `song_url` out for a song of their own: they add the file on the page. `aspect_ratio` is `16:9` for YouTube, `9:16` for TikTok and Reels, `1:1` for a feed. Give them `open_this_link` as it is.

## Good to know

- Sing no lyrics that belong to somebody else.
- When something is refused, `error.message` says why in plain words. Pass it on and do not send the same words again.
- When a shop or a platform asks whether a song was made with AI, the answer is yes.
