# Shimmer Text Effect

Motionboard shot name: Shimmer Thinking

A user sends the prompt Build a habit tracker with streaks, and a grey Thinking… line appears in the middle of the chat with a white light band sweeping through its letters. The label changes to Planning screens… and Writing components… with the same shimmer, then the answer and a small preview card of the app replace it before the Quill lockup.

- Position in a launch film: Features
- Slug: shimmer-text-effect
- Preview video: https://media.motionboard.app/shimmer-thinking.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/shimmer-text-effect/
- Film length: 11s, 1920x1080
- Original reference: Lovable (YouTube, 0:11) https://www.youtube.com/watch?v=EOxxULOG8SI&t=11s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `shimmer-thinking`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- A white light band sweeps through the grey Thinking… line of an AI chat
- The loading text shimmers and changes from Thinking to Planning to Writing without a break
- The AI finishes thinking and the answer and a small app preview take its place

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. Panel rises 0–0.9s; typing 0.3–1.05s; send pressed at 1.1s; prompt bubble springs up 1.2–2.0s; Thinking… in at 1.65s and out at 3.75s; Planning screens… 3.75–5.05s; Writing components… 5.05–6.25s; shimmer sweeps run 1.65–7.15s, one every 1.1s; chips arrive 0.3s after their label (4.05s and 5.35s, 0.1s apart); reply streams from 6.3s at 0.045s per word; preview card rises 6.55–7.25s; three checks at 7.0, 7.2 and 7.4s; streak 20→21 at 7.5–8.1s; panel fades 7.8–8.1s; lockup 8.15–8.9s and held to the end |
| Easing | Shimmer sweep none (constant speed, a drift); label fade-in expo.out over 0.4s, fade-out power2.in over 0.3s; prompt bubble back.out(1.15); send press power2.in then back.out(2.4); reply words power2.out; chips, preview card and lockup expo.out; check marks back.out(2.6); camera power1.inOut; background glows sine.inOut |
| Camera | Locked frame with one slow push: scale 1→1.05 over 0.4–7.8s (power1.inOut) around the point (800, 500), so the push leans toward the shimmer line. No cuts |
| Subject | Chat panel 1500x880px at (210, 100), 36px corners, `#121216`; 96px header; thread 640px tall; composer 1436x96px with 34px text. Prompt bubble 38px, right-aligned. Shimmer labels 92px, weight 600, at x 144 in the middle of the thread (110px line at y 330); the band is a 100° linear-gradient on a background 300% wide, base `#5b5b66`, white core, `#c4b9ff` edges, about 30% of the text wide. Spark avatar 56px at the left. Chips 28px (file names 27px mono). Reply 36px. Preview card 1000x356px: browser bar, three habit rows at 32px, a 124px streak number in a 292px box |
| Sync | One sweep value drives all three labels, so the band continues through every cross-fade; chips arrive 0.3s after their label; the avatar moves up at 6.2s while the last label leaves (6.25s) and the first reply word shows at 6.3s; the three checks land one by one and the streak number changes 0.1s after the last one |
| Style | Background `#09090b` with violet, magenta and blue glows drifting for 11s; one accent violet `#8b7bff`; panel with a 1px hairline border and a deep shadow; Inter throughout, labels at weight 600; grain at 14% overlay and a vignette reaching 50% at the edges |

## Why it works

Light moving through grey letters reads as work in progress because the motion never stops and the words stay put while it runs. The shimmer is a gradient clipped to the text: a background 300% of the text width with a white core and violet edges in the middle, and one timeline value (background-position from 100% to 0%) carries it left to right every 1.1s. The three labels share that one value, so when Thinking… gives way to Planning screens… and Writing components…, the band keeps travelling and never restarts. Contrast carries the effect: base grey #5b5b66 against pure white at 92px, which still reads on a phone. The label sits in the middle of the empty thread, and everything around it stays quiet: the prompt bubble above, small chips with the plan and the file names arriving under it, a slow camera push toward the line. The answer replaces the shimmer in the same place. The avatar moves up to the reply line, the sentence streams in word by word and a preview card rises, so the wait ends with something to look at. There is one accent colour, violet #8b7bff.

## Prompt

> Build an 11-second, 1920x1080, 30 fps dark product film called Shimmer Text Effect for a fictional product, Quill (an AI app builder chat). Background #09090b with three soft glows (violet, magenta, blue) drifting slowly for the whole film, one accent colour violet #8b7bff, font Inter. Use GSAP 3.14.2 with one paused timeline, no CSS animations. Centre a chat panel of 1500x880px at (210, 100), 36px corners, fill #121216, 1px hairline border: a 96px header (small violet mark, Habit tracker), a 640px thread and a composer of 1436x96px at the bottom with the placeholder Ask Quill…, 34px text and a round send button. The panel rises 0–0.9s with expo.out. Type Build a habit tracker with streaks into the composer over 0.3–1.05s, press send at 1.1s (scale 0.84 then back.out(2.4), one ring pulse), clear the composer and spring the prompt bubble (38px text, right-aligned, violet-tinted fill) up from the composer into the thread over 1.2–2.0s with back.out(1.15). The shimmer is the centre of the film. Stack three labels in the middle of the thread at x 144, 92px, weight 600, 110px line: Thinking…, Planning screens…, Writing components…. Fill each with linear-gradient(100deg, #5b5b66 0%, #5b5b66 40%, #c4b9ff 44%, #fff 48%, #fff 52%, #c4b9ff 56%, #5b5b66 60%, #5b5b66 100%) at background-size 300% 100%, clip it to the text (background-clip: text, transparent fill) and set background-position from one shared proxy value that runs 100%→0% in 1.1s with ease none, repeated 5 times from 1.65s, so the white band sweeps left to right through the letters and keeps moving across label changes. Put a 56px violet spark avatar at the left that turns slowly. Thinking… shows 1.65–3.75s, Planning screens… 3.75–5.05s, Writing components… 5.05–6.25s; each fades in over 0.4s with expo.out (from 14px low) and out over 0.3s with power2.in (14px up). 0.3s after each of the last two labels appears, fade in three chips under it, 28px, 0.1s apart: Today view, Streak counter, Weekly calendar, then HabitList.tsx, StreakBadge.tsx, WeekDots.tsx in a monospace face. Push the camera slowly from scale 1 to 1.05 over 0.4–7.8s around (800, 500), power1.inOut. The answer replaces the shimmer: at 6.2s move the avatar up 206px and scale it to 0.8 with expo.out, and stream the 36px reply Your habit tracker is ready with daily check-ins, streak counters and a weekly view. word by word from 6.3s, 0.045s per word. At 6.55s raise a 1000x356px preview card at x 144 (expo.out, 0.7s): browser bar with habits.quill.app, a Today list of three habit rows at 32px (Read 20 minutes 12, Morning run 8, Write 500 words 21, each with a flame and a streak count), and a 292px box with a 124px streak number 20, the label day streak and seven dots. Check the three rows at 7.0, 7.2 and 7.4s (violet fill, back.out(2.6)), then change the number to 21 at 7.5s and light today's dot. Fade the panel out 7.8–8.1s, then show the lockup: a 156px violet rounded mark with a white four-point spark, the word Quill at 176px weight 700, and the tagline Chat your idea into an app. at 40px, rising 8.15–8.9s and held still to 11s. Finish with grain at 14% overlay and a vignette.

## Often confused with

- [Skeleton Loading Animation](./skeleton-loading-animation.md): Skeleton Loading Animation turns data blocks into grey placeholders with a moving shimmer on a dashboard; here the shimmer runs through the letters of a status label in a chat while the AI works.
- [Chat Animation](./chat-animation.md): Chat Animation shows a prompt, tool steps ticking off and an app building beside the chat with the camera tight on the thread; here one large shimmering label carries the whole wait and the answer replaces it.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/shimmer-thinking/hyperframes.json (318 B)
- https://motionboard.app/source/shimmer-thinking/index.html (21.7 KB)
- https://motionboard.app/source/shimmer-thinking/package.json (305 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "shimmer-thinking/hyperframes.json" "https://motionboard.app/source/shimmer-thinking/hyperframes.json"
curl -fsSL --create-dirs -o "shimmer-thinking/index.html" "https://motionboard.app/source/shimmer-thinking/index.html"
curl -fsSL --create-dirs -o "shimmer-thinking/package.json" "https://motionboard.app/source/shimmer-thinking/package.json"
```

Read `shimmer-thinking/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
