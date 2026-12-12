# Lyrics Animation

Motionboard shot name: Live Lyrics Scroll

Lyrics fill the right of the frame next to a Slow Tide album panel. One line is white while the lines around it are smaller, dim and slightly blurred; the stack scrolls up a line every 1.2 seconds and each word brightens as it is sung. Near the end a reaction button sends hearts up the right edge, then the screen clears for the Cadence lockup.

- Position in a launch film: Features
- Slug: lyrics-animation
- Preview video: https://media.motionboard.app/lyrics-focus.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/lyrics-animation/
- Film length: 11s, 1920x1080
- Original reference: Apple TV 4K (YouTube, 0:41) https://www.youtube.com/watch?v=bNdmGYamiWM&t=41s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `lyrics-focus`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- Song lyrics scrolling line by line with the current line bright and the rest dim
- The words of the current line light up one at a time as they are sung
- Hearts float up from a reaction button over a lyrics screen

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. Player column, LIVE LYRICS pill and lyric pane fade in 0.05–0.85s; the first active line, Rain taps on the glass, fills word by word 0.75–1.6s; five scroll steps start at 1.6, 2.8, 4.0, 5.2 and 6.4s (1.2s apart), each 0.5s; the newly active line starts filling 0.34s after each step starts and takes about 0.9s; the reaction button is pressed at 5.05s, 18 hearts start 5.1–6.0s and each lives 1.3–1.5s; lyrics, player and hearts fade out 7.5–7.85s; lockup mark 7.9s, wordmark 8.0s, tagline 8.2s, settled at 8.8s and held to 11s |
| Easing | Line scroll, line scale, opacity and blur use power3.inOut over 0.5s; word fill uses power1.out over 0.22s; panel and lockup entrances use expo.out; hearts rise with power1.out, sway and rotate with sine.inOut, pop in with back.out(1.8) and fade with power1.in; button press uses power2.out down and back.out(2.2) up; glow pulse uses sine.inOut; exits use power2.in; the progress bar and time label are linear |
| Camera | Locked camera, no zoom or pan. The active line holds one spot at y 540px while the stack of lines moves 150px per step past it. The ambient glow box (2320x1480px, larger than the frame) drifts 70px left and 40px down over the whole film, with sine.inOut |
| Subject | Lyric pane 1100x840px at (720, 120) with a top and bottom fade mask (16%); 10 original lines in Inter 700 at 82px, letter-spacing −0.025em, one line per 150px, left aligned, at most 23 characters. Active line scale 1 and white; other lines scale 0.88 from the left edge; opacity 35% at distance 1, then 22%, 12%, 7%, 4%; blur 0px up to distance 1, then 1.6px, 4px, 6px. Unsung words 45% opacity, sung words 100%. Player column: album art 420x420px at (140, 190) with 26px corners, title Slow Tide at 52px, artist Marlowe Reyes at 32px, a 420x6px progress bar and 26px times starting at 1:12 of 3:41. LIVE LYRICS pill at 26px with four moving bars. Reaction button 100px at (1650, 850) with a 26px count starting at 2,418 and gaining 3 per heart; hearts 36–66px in four tints of coral |
| Sync | Each scroll step lands on the 1.2s beat and the glow pulses (0.8→1 opacity over 0.3s and back) on the same beat; word fills start when the move is almost done, 0.34s after the step starts, so the line is in place before it lights up; the last line is fully sung at about 7.5s, the same moment the fade-out starts; the heart count rises as each heart spawns, 5.1–6.0s, right after the button press at 5.05s |
| Style | Background `#09090b`, one accent coral `#ff5b79`, text `#f4f4f6`; Inter throughout, weights 500–700; soft coral glow behind the album art; grain at 7% opacity and a vignette reaching 55% at the edges; lockup is a coral rounded-square mark with four dark bars, Cadence at 156px and a 42px tagline |

## Why it works

Only one line is bright at a time and it stays at one spot on the frame, so the eye never has to search for the place to read. The other lines sit at 88% scale and 35% opacity, and the lines further away fade to 22%, 12%, 7% and 4% and pick up a light blur, so the stack reads as depth around the sung line. Each step moves the whole stack up by one line pitch with one eased move, so the line coming up and the line leaving travel together and the active line arrives at the same spot every time. Inside the active line the words start at 45% and brighten one by one, spaced by word length, so the viewer sees the song position inside the sentence as well as which line is current. The steps land on a steady 1.2s beat and the ambient glow pulses on the same beat, which gives the screen a pulse without any extra motion. The reaction button, the count and the hearts come late and stay at the right edge, away from the lyric text, and they fade completely before the lockup so the last frame is only the mark, the name and the tagline. The film has one accent colour, coral #ff5b79, used for the live pill, the hearts, the album art and the glow.

## Prompt

> Build an 11-second, 1920x1080, 30 fps dark product film called Lyrics Animation for a fictional product, Cadence (a music app with live lyrics). Background #09090b, text #f4f4f6, one accent color coral #ff5b79, font Inter. Left column: album art 420x420px with 26px corners at (140, 190), the title Slow Tide at 52px, the artist Marlowe Reyes at 32px, a 420x6px progress bar and 26px times that run from 1:12 of 3:41 (compute them from timeline time). Above the lyrics at (720, 78) a LIVE LYRICS pill, 26px, weight 700, coral, with four small bars whose heights move with a sine of time. The lyric pane is 1100x840px at (720, 120) with a mask that fades the top and bottom 16%. Write 10 original lines of at most 23 characters, never real song lyrics, set in Inter 700 at 82px, letter-spacing −0.025em, left aligned, one line per 150px, each line wrapped word by word in spans. The active line is the third one (index 2) and sits at y 540px. State by distance d from the active line: the active line is scale 1, opacity 1; every other line is scale 0.88 with transform-origin left, opacity 35% at distance 1, then 22%, 12%, 7%, 4%, and blur 0px up to distance 1, then 1.6px, 4px, 6px. Unsung words sit at 45% opacity, sung words at 100%. Fill the first line word by word over 0.75–1.6s: each word goes to 100% over 0.22s with power1.out, started at a time weighted by word length plus one. Then run five scroll steps at 1.6, 2.8, 4.0, 5.2 and 6.4s, each 0.5s with power3.inOut: move the whole stack up 150px and tween every line to its new distance state in the same step; the new active line fills 0.34s after the step starts, spread over 0.66s. Pulse the soft coral background glow (a radial-gradient box larger than the frame, 2320x1480px, drifting 70px left and 40px down over the film with sine.inOut) from opacity 0.8 to 1 and back over 0.6s on every step. At 5.05s press a 100px reaction button at (1650, 850): scale 0.86 over 0.12s, back to 1 with back.out(2.2), a coral ring that grows to 2.1x and fades. Launch 18 coral heart SVGs, 36–66px, spawned at 5.1–6.0s from the button with a seeded random generator, each living 1.3–1.5s: pop in with back.out(1.8), rise 380–800px with power1.out, drift between −80px and +170px sideways and rotate up to 26 degrees with sine.inOut, fade over the last 0.6s. A count under the button starts at 2,418 and gains 3 per heart. At 7.5s fade the lyrics, player, pill, button and hearts out over 0.35s so nothing remains. Then the lockup: 108px coral rounded-square mark with four dark bars at 7.9s, Cadence at 156px weight 700 at 8.0s and the tagline Every word, right on the beat. at 42px at 8.2s, each rising with expo.out, settled by 8.8s and held to 11s. Finish with 7% grain and a vignette. Drive everything from one paused GSAP timeline; no CSS animations, no Date, no Math.random.

## Often confused with

- [Word-by-Word Text Highlight](./word-by-word-text-highlight.md): Word-by-Word Text Highlight brightens the words of one still paragraph; in Lyrics Animation the lines also scroll up one step at a time and the unsung lines around the active one are scaled down, dimmed and blurred.
- [Scrolling Text Animation](./scrolling-text-animation.md): Scrolling Text Animation moves one line sideways at changing speeds; in Lyrics Animation a stack of lines moves up in equal 150px steps on a steady 1.2s beat and the sung line stays at one spot.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/lyrics-focus/hyperframes.json (318 B)
- https://motionboard.app/source/lyrics-focus/index.html (19.4 KB)
- https://motionboard.app/source/lyrics-focus/package.json (301 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "lyrics-focus/hyperframes.json" "https://motionboard.app/source/lyrics-focus/hyperframes.json"
curl -fsSL --create-dirs -o "lyrics-focus/index.html" "https://motionboard.app/source/lyrics-focus/index.html"
curl -fsSL --create-dirs -o "lyrics-focus/package.json" "https://motionboard.app/source/lyrics-focus/package.json"
```

Read `lyrics-focus/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
