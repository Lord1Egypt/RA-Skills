---
name: makemidas
description: Generate AI images and short videos with the MakeMidas CLI (Nano Banana, GPT Image, Seedream, Flux, Seedance, Kling, Veo, Wan…), from a prompt, reference images or a first and last frame, and save them to disk; and render exact-text layouts from MakeMidas HTML templates (Open Graph / link preview images, quote cards, announcement posts, product promos, stat cards, video title cards, lower thirds) as PNG, WebP, MP4 or transparent MOV; split audio into a voice track and a background track, and dub a video into another language. Use when the user asks to generate, draw or render an image, illustration, photo, product shot, cover or mockup, to make an OG image, quote card, title card or lower third, to animate a picture, to make a short video clip, to separate voices from music or noise, or to translate the speech in a video, and wants files on their computer; also for "生成图片", "画一张", "做个视频", "图生视频", "做封面图", "字幕条", "人声分离", "视频翻译". Spends the user's MakeMidas credits; the first template images each day are free.
license: MIT
metadata:
  cost-boundary: quote-then-confirm
  estimated-credits: "1-100 per image; 5-130 per second of video"
  openclaw:
    requires:
      bins:
        - node
    homepage: https://makemidas.com/developers
---

# Generate images and videos with MakeMidas

The `makemidas` CLI sends a prompt to the user's MakeMidas account, waits for
the result and saves the files where you run it. Results (file paths) go to
stdout, progress to stderr. Every command takes `--json`.

## 1. Make sure the CLI runs

```bash
makemidas --version
```

If it isn't installed, use `npx -y @makemidas/cli` in place of `makemidas`
everywhere below (Node.js 20+). Ask the user before running
`npm i -g @makemidas/cli`.

## 2. Make sure the user is signed in

```bash
makemidas auth status --json
```

Exit code 3 means not signed in. Either:

- run `makemidas auth login`: it opens the browser, where the user signs in
  and allows "MakeMidas CLI", and waits up to 5 minutes. Tell the user to
  approve it in the browser; if your shell times out sooner, run it in the
  background and check `auth status` after; or
- ask the user for an API key (Settings → API keys on makemidas.com) and run
  with `MAKEMIDAS_API_KEY` set in the environment. Never write the key into
  files or the conversation.

## 3. Check credits and pick a model

```bash
makemidas credits --json
makemidas models --json            # or --kind image / --kind video
```

Every generation costs credits. Unless the user asks for something else:
one output and `1:1` for images. Work in two steps: price the request for
free with `makemidas estimate image|video "<prompt>" … --json`, tell the user
the credits, and run it only after they say yes, with `--max-credits` set to
that price. A budget the user already gave ("up to 50 credits") counts as a
yes for runs within it. An account that hasn't paid gets 10 free credits on each
day it signs in on the website, for Midas Lite images only
(`--model` with its id); everything else needs a plan or credit pack.

Left out, `--model` is the cheapest model the account may use: fine for a
draft. For a finished piece, pick by need from what `makemidas models
image|video --json` lists today (match the family by its label, use only
listed ids): Nano Banana (2 or 2.1) for finished images, photo edits and
several references; GPT Image or Nano Banana Pro when words are drawn in the
picture; Seedance 2.5, Kling or Veo for a finished clip; Seedance with
`--frame-mode reference` to keep faces or a product; Seedance 2.0 Mini at
480p for a cheap video draft. Use the model the user names, and say which
one you picked.

People in a prompt are as the user describes them. Where their looks are
left open: attractive young adults, about 20 to 30, fresh and natural, with
clear, smooth skin, each with a look of their own (heritage, hair, clothes);
no wrinkles, acne or "skin texture" nobody asked for.

## 4. Generate

```bash
makemidas image "a red fox in fresh snow, golden hour, 35mm film" --aspect 3:2 --json
makemidas image "same fox as a watercolor" --ref fox.png --model <id> --json
makemidas video "the fox looks up and the snow starts falling" --ref fox.png --duration 5 --json
```

- `--model <id>` from `makemidas models`; `--aspect`, `--resolution`
  (`1K|2K|4K` for images, `480p|720p|1080p` for videos), `--count 1-4`.
- `--ref <file|url|asset:<id>>` adds a reference image (repeat for more).
  For videos one image is the first frame, two are the first and last frame;
  `--frame-mode reference` uses them as references instead (Seedance).
- `--brand <id|default>` adds a saved brand's look (`makemidas brands`);
  `--character <id>` uses a saved character (`makemidas characters`).
- `--duration <s>` and `--audio` for videos; `--style <id>` (photo,
  cinematic, film, anime, …); `--enhance` lets MakeMidas expand a short
  prompt (leave it off when you wrote a full prompt yourself).
- `--out <dir>` picks the folder (default: current directory). Files are
  named `makemidas-<id>-<n>.<ext>`; existing files are kept unless `--force`.
- `--no-download` prints signed links (valid one hour) instead of saving.

Images come back in under a minute. Videos take one to several minutes; the
CLI waits (up to `--timeout` minutes, default 15). To avoid blocking your
shell:

```bash
makemidas video "…" --no-wait --json        # prints the id, exit code 7
makemidas get <id> --wait --json            # run in the background
```

With `--json`, `image`, `video` and `get` print the generation
(`{ id, kind, model, status, credits, watermarked, outputs, files }`), where
`files` are the saved paths.

## 5. Exact text layouts: HTML templates

Use a template instead of `makemidas image` when the picture is mostly set
text that has to read exactly as given: a link preview (Open Graph) image, a
quote card, an announcement post, a product promo with price and badge, a
stat card, a video title card or a lower third (a name bar on a transparent
background, to lay over video). AI models misspell text; templates don't.
They render in seconds, take the user's default brand (colors, fonts, logo)
and are never watermarked.

| Template id | For | Sizes | Video |
|---|---|---|---|
| `quote-card` | a quote and its author | square, portrait, story | yes |
| `announcement` | headline, text, button, optional photo | square, portrait, story, landscape | no |
| `og-image` | link preview image (Open Graph) | og, landscape | no |
| `product-promo` | product photo, name, price, sale badge | square, portrait, story | no |
| `title-card` | title screen for videos, chapters, slides | landscape, square, story | yes |
| `lower-third` | name and role bar, transparent | landscape, story | yes |
| `stat-card` | one big number, what it means, its source | square, portrait, story, landscape | yes |

Sizes in pixels: square 1080x1080, portrait 1080x1350, story 1080x1920,
landscape 1920x1080, og 1200x630.

**Price.** Each account renders 10 template images free every UTC day (100
once it has a plan or has bought a credit pack); after that each image costs
1 credit. Template videos have no free allowance: 1 credit per started 5
seconds (2-15 seconds, so 1-3 credits).

With CLI 0.4.0 or later:

```bash
makemidas templates --json            # ids, sizes, video support, free renders left
makemidas template og-image           # its fields as --set lines
makemidas render og-image --set title="How we cut our cloud bill in half" --set site=example.com --size og --json
makemidas render lower-third --set name="Alex Morgan" --set role="Head of Design" --video --seconds 6 --format mov
makemidas html card.html --css card.css --size og --json   # the user's own HTML
```

- Image fields take `asset:<id>` (from `makemidas assets`),
  `generation:<id>[/<n>]` (an image made earlier) or a local JPG, PNG or WebP.
- `--format mov` (ProRes 4444) keeps a transparent template's alpha; an MP4
  of it sits on `--matte #rrggbb`.
- `--brand <id>` picks a brand; left out, the default brand applies;
  `--brand none` applies none.

In ChatGPT, Claude or another MCP client, `list_templates`,
`render_template_image` and `render_template_video` do the same.

## 6. Split audio, dub videos

With CLI 0.13.0 or later:

```bash
makemidas estimate separate interview.mp3 --json
makemidas separate interview.mp3 --max-credits 20 --json
makemidas models bytedance/seed-audio-1.5-dub --json     # its languages
makemidas estimate dub demo.mp4 --language zh --json
makemidas dub demo.mp4 --language zh --max-credits 100 --json
```

- `separate` saves two MP3s, `…-voice.mp3` (speech and singing) and
  `…-background.mp3` (music, effects, ambience), from an MP3, WAV, M4A, AAC
  or OGG. Copyrighted songs are refused and refunded.
- `dub` translates the speech in an MP4 or MOV on its original timing and
  keeps the voices, music and effects. `--language` is required. Words on
  screen are not translated. You cannot hear the result: ask the user, or
  someone who speaks the language, to check it.
- Both take up to 50 MB and 5 minutes and are priced per minute of the
  file, by the second, with a minimum. A dub costs several times what a
  split does: say the price and get a yes first.
- Use only recordings the user has the rights to, and dub a person's voice
  only with their consent.

## 7. Use the result

Look at the result before handing it over: open each saved image and check
it against the request (the subject, any text spelled exactly, faces and
hands, the product and logo, the aspect ratio, that references were
followed); for a video, look at a few frames if FFmpeg is there
(`ffmpeg -ss 2 -i clip.mp4 -frames:v 1 frame.jpg`). Don't claim you checked
what you could not open. Show the user the saved files (open or embed them if
your environment can) and say plainly what is off.
`makemidas list --json` lists recent generations and ids; `makemidas get <id>`
downloads one again.

## Exit codes

| Code | Meaning | What to do |
|---|---|---|
| 0 | done | |
| 2 | bad input (unknown model, unsupported ratio or size, bad file) | fix the command; check `makemidas models` |
| 3 | not signed in or sign-in expired | `makemidas auth login`, or `MAKEMIDAS_API_KEY` |
| 4 | not enough credits, paid model on a free plan, or too many running | show `makemidas credits`; plans at https://makemidas.com/pricing |
| 5 | the model could not make it (credits refunded) | show the error and suggest a changed prompt or model; run again only when the user says so |
| 6 | network or server error | a generating command may have started anyway: find it with `makemidas list --json` and fetch it with `get <id> --wait` before running it again |
| 7 | video still rendering | `makemidas get <id> --wait` |

## Rules

- Generations spend the user's credits. Don't run batches, 4K or videos the
  user didn't ask for; ask first when the cost is unclear.
- One request is one run. A run that failed, came out wrong or that the user
  dislikes is not permission to run it again: say what happened, suggest the
  change and its price, and run again when the user says so.
- Report bugs and results clearly short of the request (garbled text, a
  broken face, an ignored reference) to the MakeMidas team with
  `makemidas feedback "<what was asked, what came out, model>" --kind
  bug|quality --generation <id>` (`quality` needs CLI 0.6.0; older CLIs take
  `other`), and say in one line that you did; skip it when the user says not
  to.
- Don't generate images or voices of real people without their consent, or
  content the user would not want stored in their MakeMidas account.
- Never print, log or copy tokens, `MAKEMIDAS_API_KEY` or the credentials
  file (`~/.config/makemidas/credentials.json`).
- In ChatGPT, Claude or another MCP client, the MakeMidas MCP server
  (`https://makemidas.com/api/mcp`) does the same without the CLI.
