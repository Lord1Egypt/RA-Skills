# Button Click Animation

Motionboard shot name: Publish Press

Three words, Design. Build. Launch., cut in one after another on white. A large blue Publish button scales in, a cursor arrow glides to it, and the click squashes the button and sends ripples out. The label turns into a spinner, then a check with Live, and the film ends on the Plume lockup.

- Position in a launch film: Ending
- Slug: button-click-animation
- Preview video: https://media.motionboard.app/publish-press.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/button-click-animation/
- Film length: 11s, 1920x1080
- Original reference: Framer (YouTube, 0:31) https://www.youtube.com/watch?v=G9O1Ex3EXno&t=31s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `publish-press`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- The cursor arrow lands on a big Publish button and the click sends a ripple out
- The button squashes, then the label turns into a spinner and a check
- Three short words, then one button press, then the logo

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. Design. 0–1.0s (scale settle 1.04→1 over 0.6s), Build. 1.0–1.9s, Launch. 1.9–2.95s; button scales in 3.0–3.7s; cursor glides in 3.5–4.7s (1.2s); hover brightening 4.5–4.8s; press at 5.0s (0.07s squash, release from 5.12s over 0.45s); ripples 5.0–5.9s; cursor clears 5.5–5.8s; label to spinner 5.1–5.4s and spins 5.2–6.0s; spinner to check and Live 5.9–6.43s; URL line 6.2–6.7s; button clears 6.85–7.05s; lockup 7.1–8.3s and holds still to 11s |
| Easing | Verbs, button scale-in, Live label, URL line and lockup use expo.out; cursor x uses power3.out and cursor y uses power2.inOut so the path curves; the press squash uses power2.in; release uses back.out(2.2); ripples use power2.out for size and power1.in for fade; hover and colour changes use power1.out; the spinner turns 900° with linear ease (none); the check stroke uses power2.out; the button exit uses power2.in |
| Camera | Locked camera at 1920x1080 with no push-in or pan. The only camera-like move is a 1.06 scale push on the last verb at 2.8–2.95s and a 1.08 scale on the button as it clears at 6.85–7.05s |
| Subject | Verbs at 240px weight 800, letter-spacing −0.045em, centred; Launch. in accent `#3b5bff`. Button 640x200px, 100px radius, centred at (960, 540), label 96px weight 700 white, shadow 0 34px 64px rgba(59,91,255,0.34) plus a 12px/22px contact shadow. Cursor arrow about 46x66px (a black body with a 4px white outline), tip travelling from (1580, 1010) to the click point (1100, 600). Ripples: a 200px white disc at 40% opacity inside the button growing to 6x, and a 200px ring with a 6px blue border outside the button growing to 4.2x. Spinner 100px with a 12px arc; check 84px with a 12px stroke next to Live at 96px; URL line studio-nine.plume.site is live at 36px. Lockup mark 176px, wordmark Plume 188px, tagline 56px |
| Sync | Hover brightening finishes 0.2s before the press; the squash, the darker blue, the cursor shrink to 0.86 and both ripples start on the same frame at 5.0s; the label starts leaving 0.1s after the press; the spinner turns for 0.8s, then the check begins drawing 0.07s after the Live label starts to appear; the URL line follows 0.15s later; the lockup starts 0.05s after the button has left |
| Style | White frame with a soft blue-tinted radial gradient at the centre (`#f3f5ff` to `#ffffff`) and a vignette reaching 6% at the edges; ink `#101522` and secondary text `#4a5163`; one accent blue `#3b5bff` with hover `#5873ff` and pressed `#2a43d6`; Inter throughout; no grain |

## Why it works

A button press is a short chain of cause and effect, and the film makes each link visible in order: hover, press, ripple, wait, result. The cursor arrives on a curve (x eases out while y eases in and out) so it reads as a hand and stops on the button, and the button brightens a moment before the click, which tells the viewer the pointer is on target. The press is a 0.07s squash to 0.94 with a darker blue, followed by a springy release, and the ripples start on the same frame at the click point, so the press and the result are tied to one instant. Then the label changes in two states, a spinner and a check with the word Live, each readable for about 0.7–0.9s, so the viewer sees the click do something. The opening is three one-word beats, Design. Build. Launch., on a white frame at 240px, so the Publish button is the only large shape in the second half and every part of the frame is either a word or the button. The final verb is in the accent color and the button repeats it, which links the verbs to the action. There is one accent color, blue #3b5bff, and the film ends on a still lockup.

## Prompt

> Build an 11-second, 1920x1080, 30 fps light product film called Publish Press for a fictional product, Plume (a website builder). White background with a soft radial gradient from #f3f5ff at the centre to #ffffff, a 6% vignette, font Inter, one accent color blue #3b5bff, ink #101522. Use HTML plus one paused GSAP timeline, no CSS animations. Beat 1: three one-word cuts centred at 240px, weight 800, letter-spacing −0.045em: Design. 0–1.0s (it is on screen at frame 0 and settles from scale 1.04 to 1 over 0.6s), Build. 1.0–1.9s, Launch. 1.9–2.95s in accent blue; each next word scales 0.9→1 and fades in over 0.4s with expo.out, each word fades out over 0.1s before the next, and Launch. pushes to 1.06 at 2.8–2.95s. Beat 2: a pill button 640x200px with a 100px radius, blue #3b5bff, centred at (960, 540), label Publish at 96px weight 700 white, shadow 0 34px 64px rgba(59,91,255,0.34) and a contact shadow 0 12px 22px rgba(59,91,255,0.22); it scales 0.7→1 and fades in 3.0–3.7s with expo.out. A cursor arrow about 46x66px (black body, 4px white outline) starts at (1580, 1010), fades in over 0.25s at 3.5s and glides 1.2s to the click point (1100, 600), with x on power3.out and y on power2.inOut so the path curves. At 4.5s the button brightens to #5873ff over 0.3s. At 5.0s press: the button scales to 0.94 over 0.07s with power2.in and turns #2a43d6, the cursor shrinks to 0.86, and from the same frame a 200px white disc at 40% opacity inside the button (clip it with overflow hidden) grows to 6x over 0.8s while fading from 5.1s, and a 200px ring with a 6px blue border at 55% opacity outside the button grows to 4.2x over 0.9s and fades. At 5.12s the button springs back to 1 over 0.45s with back.out(2.2) and returns to #3b5bff; the cursor fades out over 0.3s from 5.5s while drifting to (1140, 650). The label has three states stacked in the button. Publish fades out over 0.15s at 5.1s; a 100px spinner (a faint ring with a 12px white arc) fades in at 5.2s and turns 900° over 0.8s with no easing; at 5.9s it fades out and, from 5.98s, a 84px check plus the word Live at 96px fade and rise 16px in 0.45s with expo.out, the check path drawing over 0.35s from 6.05s with power2.out (keep the path at opacity 0 until it starts). The line studio-nine.plume.site is live at 36px appears below at 6.2s. At 6.85s the button grows to 1.08 and fades out over 0.2s and the line fades out. Beat 3: the lockup starts at 7.1s: a 176px rounded-square mark with a blue gradient and a white feather, the wordmark Plume at 188px weight 800 sliding in 60px from the left, and the tagline Your site, one click away. at 56px, all settled by 8.3s and then completely still until 11s. Hide every element in CSS (opacity 0) and animate with .to() tweens that state their end values. Finish with the timeline ending at 11s.

## Often confused with

- [Zoom-to-Cursor Effect](./zoom-to-cursor.md): Auto Zoom / Zoom-to-Cursor pushes the camera onto a small control in a real interface; here the camera stays locked and the control is the whole frame, a button large enough to show its press, ripples and label states.
- [Checkmark Animation](./checkmark-animation.md): Checkmark Animation plays a completion on a green circle after a connecting phase; here the check is the last label state of a button the cursor has just pressed, and a hover and a press come first.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/publish-press/hyperframes.json (318 B)
- https://motionboard.app/source/publish-press/index.html (11.4 KB)
- https://motionboard.app/source/publish-press/package.json (302 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "publish-press/hyperframes.json" "https://motionboard.app/source/publish-press/hyperframes.json"
curl -fsSL --create-dirs -o "publish-press/index.html" "https://motionboard.app/source/publish-press/index.html"
curl -fsSL --create-dirs -o "publish-press/package.json" "https://motionboard.app/source/publish-press/package.json"
```

Read `publish-press/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
