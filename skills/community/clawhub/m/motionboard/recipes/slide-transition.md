# Slide Transition

Motionboard shot name: Panel Push

A headline and six app icons shrink toward it, then a coral panel pushes in from the right carrying a Folio doc window while the first scene is shoved out left. A second, indigo panel brings an answer card, and a third pushes in the Folio lockup.

- Position in a launch film: Transitions
- Slug: slide-transition
- Preview video: https://media.motionboard.app/slide-push.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/slide-transition/
- Film length: 11s, 1920x1080
- Original reference: Notion AI (YouTube, 0:09) https://www.youtube.com/watch?v=S92KX8-Hmlc&t=9s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `slide-push`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- The next scene pushes the old one off to the left
- A coloured panel slides in from the right with the next screen on it
- Each screen lands, shows one detail, then the next one pushes in

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. Headline words rise 0.1–1.12s (0.09s stagger); six icons rise 0.5–1.75s; icon row shrinks 1.4–2.1s; push 1 2.4–3.0s; checklist items rise 3.05–3.96s; item ticks at 3.4s and 3.6s; Priya cursor appears 3.3s and moves 3.65–4.15s; push 2 4.3–4.9s; query types 4.95–5.45s; answer lines rise 5.55–6.5s; source chips rise 6.0–6.69s; push 3 7.8–8.4s; lockup 8.0–8.8s, then still to the end (2.2s) |
| Easing | Pushes use power3.inOut over 0.6s; outgoing content uses power2.in (0.6s); incoming content catches up with expo.out over 0.95s; headline, icons, checklist rows, answer lines and chips rise with expo.out; icon row shrink power3.inOut over 0.7s; ticks use back.out(2.2); the query types linearly; the cursor moves with power3.inOut |
| Camera | Locked camera. One 7680px-wide rail holds four 1920px scenes and moves left by 1920px per push: x 0 → −1920 (2.4–3.0s), → −3840 (4.3–4.9s), → −5760 (7.8–8.4s). Content inside the outgoing scene shifts a further 260px left; content inside the incoming scene starts 200px right and settles at 0, starting 0.1s after the push |
| Subject | Scene 1: headline Everything your team writes. at 104px, weight 700, on one line; six 150px rounded tiles (radius 36px, 44px gaps, 1120px row) for docs #3b82f6, chat #22a97a, calendar #f2a33a, tasks #8b5cf6, mail #ec5b7d, drive #17a2b8, shrinking to 70% (about 105px). Scene 2 on coral: a 1480x800px Folio doc window at (220, 140) with a 360px sidebar (27px items), title Q3 launch plan at 84px and four 38px checklist items. Scene 3 on indigo: a 1480x780px answer card at (220, 150) with a 44px query, three 46px answer lines and three 30px source chips. Scene 4: 164px coral mark, Folio at 150px, tagline at 46px |
| Sync | Each scene's first detail starts as the push ends (checklist 3.05s, query 4.95s, mark 8.0s); the checklist items finish rising at 3.96s, 0.56s after the first tick; the answer chips finish at 6.69s and the scene holds 1.1s before push 3; the lockup elements start while the last push is still settling (8.0s) and are still by 8.8s |
| Style | Paper `#f1f2f5`, ink `#14161c`, accent coral `#f0674a` with indigo `#4351e0` as the second panel; Inter throughout, headline and wordmark weights 700–800; white windows with 22–30px corners and large soft shadows; each coloured panel casts an 80px shadow onto the scene beside it; static grain at 7% and a vignette reaching 12% at the edges |

## Why it works

All scenes sit side by side on one wide rail and the rail moves, so the old scene and the new one travel at exactly the same speed. That is what makes it a push: the viewer sees the outgoing scene being shoved out, and the coloured panel arrives already carrying its content. The panel colour changes at each push (paper, coral, indigo, paper), so the cut between scenes is visible even at thumbnail size, and the next scene always has a different background. Content inside each scene moves a little faster than the rail (260px extra on the way out, 200px of catch-up on the way in), which adds depth without a camera. Each scene lands still and then builds one detail at a time: the six icons shrink toward the headline, two checklist items tick off, the query is typed and the answer arrives line by line, so there is something to read the moment a scene stops. The pushes are short (0.6s, power3.inOut) and the stills are long (1 to 2s), so the move reads as a transition and the scenes read as content. The accent is coral #f0674a, with indigo #4351e0 as the second panel; the lockup returns to paper.

## Prompt

> Build an 11-second, 1920x1080, 30 fps light product film called Panel Push for a fictional product, Folio (a docs and wiki app). Paper background #f1f2f5, ink #14161c, accent coral #f0674a, second panel colour indigo #4351e0, font Inter. Put four 1920x1080 scenes side by side on one 7680px-wide rail and move the rail left with GSAP: x 0 → −1920 at 2.4–3.0s, → −3840 at 4.3–4.9s, → −5760 at 7.8–8.4s, each 0.6s with power3.inOut, so the old scene is pushed out at the same speed the new one arrives. Give scenes 2 and 3 a coral and an indigo background and an 80px soft shadow on their left edge. Wrap each scene's content in a div: on the way out tween it 260px left over 0.6s (power2.in); on the way in start it 200px right and settle it at 0 with expo.out over 0.95s, starting 0.1s after the push. Scene 1: the headline Everything your team writes. at 104px, weight 700, letter-spacing −0.035em, on one line; the four words rise 46px with expo.out (0.75s, 0.09s stagger) from 0.1s. Below it a 1120px row of six 150px tiles with 36px corners (docs #3b82f6, chat #22a97a, calendar #f2a33a, tasks #8b5cf6, mail #ec5b7d, drive #17a2b8, white line glyphs) rising from 70px below at scale 0.6 with expo.out (0.8s, 0.09s stagger) from 0.5s. At 1.4s the row shrinks to scale 0.7 and moves 82px up over 0.7s (power3.inOut). Scene 2: a 1480x800px white window at (220, 140) with 22px corners and a large shadow: a 360px sidebar (workspace Northwind, Search, Launch plan selected, Roadmap, Meeting notes, Onboarding, Brand kit, 27px) and a doc with the title Q3 launch plan at 84px, a meta line (Maya Chen, Edited 2 min ago, an On track chip) and four 38px checklist items (Finalize pricing page, Record the demo film, Brief the support team, Send press embargo notice). The items rise with expo.out from 3.05s (0.12s stagger); items 1 and 2 get a coral tick at 3.4s and 3.6s (back.out(2.2)) and their text turns grey; a violet Priya cursor appears at 3.3s and moves down one row at 3.65–4.15s. Scene 3: a 1480x780px white answer card at (220, 150): a search bar whose query Who owns the Q3 launch checklist? is typed linearly at 44px over 4.95–5.45s, a Folio AI label at 5.45s, three 46px answer lines (Maya Chen owns the Q3 launch checklist. / Two of four items are done. The rest are due Friday. / Next up: brief the support team.) rising with expo.out from 5.55s (0.2s stagger), then three 30px source chips from 6.0s (0.12s stagger). Scene 4 on paper: the lockup, a 164px coral rounded mark, Folio at 150px and Every page, in one place. at 46px, appearing at 8.0, 8.1 and 8.2s with expo.out and still from 8.8s to the end. Hide every element in CSS and reveal it with tweens that have explicit end values. Finish with static grain at 7% and a vignette reaching 12%. Drive everything from one paused GSAP timeline, with no CSS animations.

## Often confused with

- [Whip Pan Transition](./whip-pan-transition.md): Whip Pan Transition smears the frame sideways with a motion blur while a different device swings in; in Slide Transition there is no blur, scenes sit on one rail and a flat coloured panel pushes the old scene out at the same speed.
- [Foreground Wipe and Flash Transition](./wipe-flash-transition.md): Wipe and Flash covers the frame with a big object or a white glow and swaps the scene underneath; in Slide Transition nothing hides the cut, the old scene visibly travels out as the new panel travels in.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/slide-push/hyperframes.json (318 B)
- https://motionboard.app/source/slide-push/index.html (20.8 KB)
- https://motionboard.app/source/slide-push/package.json (299 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "slide-push/hyperframes.json" "https://motionboard.app/source/slide-push/hyperframes.json"
curl -fsSL --create-dirs -o "slide-push/index.html" "https://motionboard.app/source/slide-push/index.html"
curl -fsSL --create-dirs -o "slide-push/package.json" "https://motionboard.app/source/slide-push/package.json"
```

Read `slide-push/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
