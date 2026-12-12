# Sound Wave Animation

Motionboard shot name: Voice Note Pill

A round mic button is clicked and widens into a pill with a live waveform, a record dot and a timer, while a transcript appears word by word above it. The pill then collapses into a note card, three audio player cards stack in with a playhead sweeping the first, and the Echo lockup follows.

- Position in a launch film: Features
- Slug: sound-wave-animation
- Preview video: https://media.motionboard.app/voice-wave.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/sound-wave-animation/
- Film length: 11s, 1920x1080
- Original reference: Raycast (YouTube, 0:16) https://www.youtube.com/watch?v=Mi173xGb0ZA&t=16s
- Original reference: ElevenLabs SFX v3 (YouTube, 0:25) https://www.youtube.com/watch?v=O4662zuKj2A&t=25s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `voice-wave`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- A mic button widens into a pill with a live waveform
- The words of the note appear above the pill as it listens
- Audio player cards stack in and a playhead colours the waveform as it plays

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. Cursor click 0.8s; pill opens 0.95–1.7s (0.75s); recording and timer start at 1.6s (0:03 at 4.6s); 11 words revealed 1.89–4.59s; stop click 5.05s; contents and transcript fade 5.15–5.65s; the pill morphs into the note card 5.4–6.2s (0.8s); player cards enter at 6.0s, 6.18s and 6.36s (0.7s each); play pressed 6.65s and the playhead sweeps 6.75–7.95s (1.2s); scene fades 7.95–8.25s; lockup 8.3–8.8s and holds 2.2s |
| Easing | Pill opening `expo.inOut`; card rise and lockup `expo.out`; cursor moves power3.inOut and power2.inOut; pill-to-note morph power3.inOut; button presses power2.out then back.out; word reveal power2.out (0.3s) with a 0.5s colour change; the playhead sweep is linear because playback speed is constant; the speech envelope and bar heights are computed on every frame from time |
| Camera | Locked frame, no camera moves. The pill and transcript sit centred around y=590px, and the note and player cards form one 1200px column from x=360px. Faint grey and warm blobs drift slowly (sine.inOut over the whole 11s) behind the content |
| Subject | Mic button 160px circle with a 76px mic icon and a halo ring pulsing every 1.1s until the click; pill 1100x180px, radius 90px, centred at (960, 590): record dot 22px, timer 48px bold, 62 waveform bars 6px wide with a 5px gap (677px), 10–130px tall, with a left edge fade, and a 104px stop button; transcript 68px, weight 650, two lines on an 84px line height, 60px above the pill; note card 1200x250px, radius 38px, top 154px, with a 44px mark, a 58px title, 32px body text and a 28px chip; three player cards 1200x150px at tops 432px, 604px and 776px, each with a 100px art tile, a 36px title, 28px meta, an 80px play button and 75 bars 4px wide with a 2px gap (450px, 10–80px tall); playhead 3px wide; cursor 44px |
| Sync | Each word appears 0.14s after its swell starts in the waveform; the timer ticks at 2.6s, 3.6s and 4.6s and the glow behind the pill follows the same level; the last word ends at 4.85s and the bars are flat before the cursor reaches the stop button at 5.0s; the play icon turns into pause at 6.7s and the playhead starts at 6.75s |
| Style | Background `#09090b` with faint grey and warm blobs, one accent coral `#ff5b45`; Inter throughout, text `#f4f4f6` and secondary text `#a1a1aa`; cards in dark grey gradients with a 1.5px hairline border and a large soft shadow; played bars coral, unplayed bars white at 30%; static grain at 5% and a vignette reaching 55% black at the edges. Lockup: a 156px coral mark with five white bars, Echo at 176px and Say it once. Keep it. at 34px |

## Why it works

The waveform is the shot, so it is the biggest moving element: 62 white bars up to 130px tall inside a 180px pill. Their heights come from a speech envelope computed from timeline time: each word is a short swell, there is near silence between words, and the bars scroll in from the right edge, so the pill reads as a live microphone. The transcript above it uses the same word start times and each word appears 0.14s after its swell, so the eye links what it hears to what it reads. The timer, the pulsing record dot and a coral glow behind the pill follow the same envelope. A cursor click starts the move and a second click on the stop button ends it, so every change has a cause on screen. The pill then collapses into a note card and three audio players fill the same column; their static waveforms and a coral playhead show the same shape as a saved file. One accent colour, coral #ff5b45, marks everything live: the record dot, the stop button and the played part of each waveform.

## Prompt

> Build an 11-second, 1920x1080, 30 fps dark product film called Voice Note Pill for a fictional product, Echo (a voice notes app). Background #09090b with faint grey and warm radial blobs drifting slowly (sine.inOut over 11s), one accent coral #ff5b45, font Inter, text #f4f4f6, secondary text #a1a1aa. Put all time-driven state in one render(t) function called from a linear proxy tween's onUpdate and from the hf-seek event; use no CSS animations and no random numbers (hash the bar index with a sine instead). Beat 1: a 160px round mic button (dark gradient, 1.5px hairline border, 76px mic icon) sits at (960, 590) with a halo ring pulsing every 1.1s. A 44px cursor arrives from the lower right (0.12–0.77s, power3.inOut) and clicks at 0.8s (button and cursor scale to 0.93 and 0.84, back.out). From 0.95s the button widens in 0.75s (expo.inOut) into a 1100x180px pill with radius 90px; the icon fades out and from 1.3s the contents fade in: a 22px red record dot pulsing once per second, a 48px bold timer, a waveform of 62 white bars (6px wide, 5px gap, 10–130px tall, rounded, faded at the left edge) and a 104px coral stop button with a white square, which pops in with back.out at 1.5s. The pill border turns coral at 40% and a 1500x520px coral glow behind it follows the speech level. The timer starts at 1.6s and reads 0:03 at 4.6s. Speech envelope: 11 words with start times and lengths (Remind 1.75/0.30, me 2.05/0.18, to 2.25/0.20, send 2.5/0.22, the 2.75/0.18, Q3 2.95/0.28, deck 3.25/0.30, to 3.6/0.20, Priya 3.85/0.38, on 4.25/0.18, Friday 4.45/0.40); level = max over words of sin(pi*u)^0.6 times a syllable factor 0.6+0.4*|cos(pi*u*k)| (k=2 for words over 0.25s) times 0.72–1, plus a 0.05 floor from 1.6 to 5.05s. Bar i shows the level sampled at floor(t*15)-(61-i) steps of 1/15s, times 0.58–1.0 from the hash, so the bars scroll left every 2 frames. Above the pill a 68px, weight 650 transcript on two lines (Remind me to send the Q3 deck / to Priya on Friday) is laid out fully with every word at opacity 0; each word fades in over 0.3s (power2.out, 14px rise) 0.14s after its voice start and turns from #8b8b95 to #f4f4f6 over 0.5s. The cursor returns at 4.45–5.0s to the stop button and clicks at 5.05s. Beat 2: contents and transcript fade (5.15–5.65s); the pill morphs with power3.inOut over 0.8s from 5.4s into a 1200x250px card at top 154px (radius 38px) holding a mark, New voice note, a Fri, 9:00 AM chip, the title Send Q3 deck to Priya (58px) and the sentence (32px). Three player cards, 1200x150px at tops 432, 604 and 776, enter at 6.0, 6.18 and 6.36s (expo.out, 0.7s, 64px rise): a 100px art tile, a 36px title (Monday standup, Call with Dana, Onboarding ideas), 28px meta, an 80px play button and 75 static bars (4px wide, 2px gap, 10–80px tall). At 6.65s the first play button turns coral and shows pause; from 6.75 to 7.95s a 3px white playhead moves linearly to 72% and the bars it passes turn coral; the second card rests at 34% played. At 7.95s the scene fades over 0.3s; the lockup at 8.3–8.8s is a 156px coral mark with five white bars, Echo at 176px and Say it once. Keep it. at 34px, still for 2.2s. Add static grain at 5% and a vignette.

## Often confused with

- [Scrolling Text Animation](./scrolling-text-animation.md): Scrolling Text Animation condenses a long dictated input into one short summary; here the dictation is a live waveform with a word-by-word transcript, and the result is a note card with saved audio players.
- [Lyrics Animation](./lyrics-animation.md): Lyrics Animation scrolls dimmed lines and brightens each word as it is sung; here the words appear as they are heard, driven by a live waveform, and the shot ends on audio players with a playhead.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/voice-wave/hyperframes.json (318 B)
- https://motionboard.app/source/voice-wave/index.html (23.3 KB)
- https://motionboard.app/source/voice-wave/package.json (299 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "voice-wave/hyperframes.json" "https://motionboard.app/source/voice-wave/hyperframes.json"
curl -fsSL --create-dirs -o "voice-wave/index.html" "https://motionboard.app/source/voice-wave/index.html"
curl -fsSL --create-dirs -o "voice-wave/package.json" "https://motionboard.app/source/voice-wave/package.json"
```

Read `voice-wave/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
