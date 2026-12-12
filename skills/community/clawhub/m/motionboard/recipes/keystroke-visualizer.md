# Keystroke Visualizer

Motionboard shot name: Keycap Chips

Keycap chips pop in at the bottom left as each shortcut runs. ⌘ K opens a command bar, two ↓ presses move the highlight down two rows, and ↵ runs Start Timer with a toast, then the Strata lockup.

- Position in a launch film: Features
- Slug: keystroke-visualizer
- Preview video: https://media.motionboard.app/keycap-chips.mp4
- Recipe page (preview film and original side by side): https://motionboard.app/recipes/keystroke-visualizer/
- Film length: 11s, 1920x1080
- Original reference: Raycast (YouTube, 0:23) https://www.youtube.com/watch?v=yjZBteRD4vs&t=23s

## How to use this recipe

You are a coding agent. The user wants this shot for their own product. Follow these steps.

1. **Know the product.** If the product is clear from the user's repo or conversation, ask nothing and start. Otherwise ask once for: product name, logo file, brand colors.
2. **Pick the output.** If the user's message says a video or their website, do that. Otherwise ask once which one they want.
   - **Video (HyperFrames).** Create a folder named `keycap-chips`. Download every file under "Source files" below with the curl commands, keeping relative paths. Adapt `index.html` (see "What to adapt"). Run `npx --yes hyperframes@0.8.209 check` on the untouched copy first and note its result. Preview with `npx --yes hyperframes@0.8.209 preview`, render an MP4 with `npx --yes hyperframes@0.8.209 render` (into `renders/`, named with a timestamp). The same commands are in `package.json` as `dev`, `check`, `render`; pass flags after `--`, as in `npm run render -- --quality draft`. Rendering needs network access for web fonts and GSAP.
   - **Website motion.** Port the GSAP timeline in `index.html` into the user's site, using their stack (React, Vue, Svelte, plain HTML). Build the same DOM structure, keep the timeline's durations, delays and easings exactly, and start it when the element scrolls into view (IntersectionObserver or ScrollTrigger). Respect `prefers-reduced-motion: reduce`: show the final frame as a static state and skip the movement.
3. **What to adapt.**
   - **Brand layer** (product name, logo, colors, fonts, copy): replace directly with the user's.
   - **UI layer** (the product screens, cards, windows, controls shown in the shot): rebuild the user's real UI as clean DOM, from their codebase (components, design tokens) or from a screenshot used as reference only. Never paste a screenshot into the shot.
   - **Motion** (timing, easing, camera moves, layering, stagger, order of events): keep exactly as in the source. This is what the recipe is.
   - The timeline targets UI elements by id and class, and camera moves land on fixed coordinates. Keep the ids the timeline uses, keep row counts and text lengths close to the source, and when the layout moves, update the target coordinates without changing the times.
4. **Fonts.** HyperFrames fetches Google Fonts such as Inter on its own. Some sources use macOS local fonts (PingFang, Songti via `local()`). Use the user's brand font when it can be bundled; for a system font such as SF Pro, use Inter. Check that text still fits its boxes.
5. **Verify.** Compare the render with the preview film on the recipe page at the beat times in the Timing row. The beats, timing and camera should match; only brand and UI content differ.

## Matches requests like

- Keyboard keys pop up in the corner as the command bar responds
- Each shortcut shows on screen as a keycap that presses down
- The highlight moves one row for each arrow-key press

## Spec

| Item | Value |
| --- | --- |
| Timing | Film 11s. ⌘ and K pop in at 0.35 and 0.42s, label Open Strata at 0.65s; ⌘ pressed 0.85s, K pressed 1.0s while the window opens 1.0–1.6s, keys release 1.2s; rows stagger in from 1.1s, highlight appears on row 1 at 1.35s; combo clears 2.4–2.65s; ↓ ↓ pop in at 2.75 and 2.83s, label Move down at 3.0s; first ↓ pressed 3.3s (highlight to row 2 over 0.24s), second ↓ pressed 4.1s (highlight to Start Timer); combo clears 5.0–5.25s; ↵ pops in at 5.4s, label Run at 5.62s; ↵ pressed 6.0s, row flashes and the toast rises 6.05–6.45s; window closes 7.1–7.45s; toast leaves 7.5–7.75s; lockup 7.85–8.65s and holds still to the end |
| Easing | Chip pop is two 0.16s tweens, power2.out up to scale 1.08 then power2.inOut back to 1; press 0.07s power2.out, release 0.2s power2.out; highlight move 0.24s power3.out; window open, row stagger, labels, toast in and lockup use expo.out; chip, label, window and toast exits use power2.in; the push-in is linear (none) |
| Camera | Locked camera with no cuts. The whole scene scales from 1 to 1.025 linearly over 0–7.7s as a slow push-in; the lockup sits outside that wrapper and stays still |
| Subject | Keycaps 120x120px with 28px corners, a gradient face from #484853 to #27272f, an inset top plate and an 8px base shadow; glyphs are 58px SVG icons (⌘, ↓, ↵) and K at 68px weight 600; chips sit at top 890px, left 80px and 220px; label 36px weight 500 with a 12px accent dot, starting 28px after the last chip (368px for two chips, 228px for one). Window 1300x700px with 30px corners, scaled 1.08 to about 1404x756px, spanning about y 79–835px; 104px search field with a 38px placeholder; six rows 84px high with a 52px icon tile, 34px title and 26px subtitle (Search Files, Clipboard History, Start Timer, Toggle Dark Mode, Open Calendar, New Message); highlight bar 1276x84px. Toast 780x112px with a 68px icon and 44px text at (570, 747). Lockup mark 176px, Strata at 184px weight 700, tagline at 46px |
| Sync | Every key press and its interface change start on the same frame: K down and window open at 1.0s, each ↓ and the highlight move at 3.3s and 4.1s (tile and title colors cross-fade over 0.2s), ↵ at 6.0s with the row flash and the toast 0.05s later; ⌘ stays down 0.85–1.2s while K is pressed; a combo clears 0.1–0.15s before the next one pops in |
| Style | Background `#09090b` with a violet glow at the top centre, a 48px dot grid at 7% white and a vignette reaching 50% at the edges; one accent violet `#8a7bff`; Inter throughout; dark glass window with a 1px light ring, keycaps with a top highlight and a dark base; caret in the search field toggles every 0.5s |

## Why it works

Each chip is a keycap with a real press: the cap travels 4px down while its base shadow shrinks from 8px to 4px and an accent overlay brightens it, so the viewer reads a physical key even at 120px. The press and the interface change start on the same frame, so the keys explain the screen: K goes down at 1.0s as the window opens, each ↓ moves the highlight at 3.3s and 4.1s, and ↵ at 6.0s flashes the row and raises the toast. One combo shows at a time, never more than two chips, and each set clears about 0.1–0.15s before the next one pops in, so the corner always shows the key being pressed now. Each label (Open Strata, Move down, Run) starts about 0.25s after its chip pops and sits 28px after the last chip, so chips and words read as one caption. The window stays centred and still while the chips live at the bottom left, so the eye can follow the highlight and the keys together. The result of ↵ arrives as a toast over the window footer, where the viewer is already looking. There is one accent color, violet #8a7bff.

## Prompt

> Build an 11-second, 1920x1080, 30 fps dark film called Keycap Chips for a fictional product, Strata (a command bar for the Mac). Background #09090b with a violet radial glow rgba(92,72,210,0.24) at the top centre, a 48px dot grid at 7% white masked toward the edges, a vignette reaching 50% black at the edges, one accent color #8a7bff, font Inter. One GSAP timeline, no CSS animations. Put the scene in a wrapper that scales 1 to 1.025 linearly over 0–7.7s. Hide every element in CSS (opacity 0) and tween to explicit end values.
>
> Window: a 1300x700px panel at left 310, top 110, 30px corners, a dark gradient from #222229 to #14141b, a 1px white ring at 10% and a violet glow, scaled 1.08 (about 1404x756px). Inside: a 104px search field (search icon, placeholder Type a command… at 38px, a caret toggling every 0.5s from 1.5s), then six rows 84px high, each with a 52px icon tile, a 34px title and a 26px grey subtitle: Search Files, Clipboard History, Start Timer, Toggle Dark Mode, Open Calendar, New Message. A 1276x84px highlight bar (accent at 17% with a 1.5px ring) sits behind the selected row; the selected tile fills with the accent and its title turns white. A footer shows Run Enter and Actions Tab at 20–23px.
>
> Keycap chips: 120x120px, 28px corners, face gradient #484853 to #27272f, an inset top plate, an 8px dark base shadow, glyph 58px (SVG ⌘ and arrows) or K at 68px. Place them at top 890px, left 80px and 220px. A label at 36px weight 500 with a 12px accent dot starts 28px after the last chip (368px after two chips, 228px after one). A chip pops with opacity 1 and scale 0 to 1.08 over 0.16s power2.out, then 1.08 to 1 over 0.16s power2.inOut, with the second chip of a combo 0.07s later. A press moves the cap down 4px in 0.07s (base shadow 8px to 4px) and fades an accent overlay in; release takes 0.2s. Chips leave in 0.25s power2.in (scale 0.85, y +10px).
>
> Timeline: ⌘ and K pop at 0.35 and 0.42s, label Open Strata at 0.65s. ⌘ pressed 0.85s, K pressed 1.0s, and on that frame the window opens (scale 1.0368 to 1.08, y 14 to 0, expo.out, 0.6s). Rows stagger in from 1.1s, 0.05s apart; keys release 1.2s; the highlight fades onto row 1 at 1.35s; the combo clears 2.4s. ↓ and ↓ pop at 2.75 and 2.83s, label Move down at 3.0s. First press 3.3s moves the highlight down 84px in 0.24s power3.out (tile and title colors cross-fade 0.2s); second press 4.1s moves it to Start Timer; combo clears 5.0s. ↵ pops at 5.4s, label Run at 5.62s. At 6.0s ↵ is pressed, the highlight flashes (rgba(160,148,255,0.6), 0.06s in, 0.5s out), the footer fades and a 780x112px toast (68px accent icon, Timer started · 25:00 at 44px) rises in at 6.05s at left 570, top 747, expo.out 0.4s. The window closes 7.1–7.45s (scale 1.0476), the toast leaves at 7.5s. Lockup: a 176px violet mark with three stacked white bars, Strata at 184px weight 700, the tagline Every command, two keys away. at 46px in #9d9dae, entering at 7.85, 7.95 and 8.15s with expo.out; settled by 8.65s and still to 11s.

## Often confused with

- [Typing Animation (Typewriter Effect)](./typing-animation.md): Typing Animation types a line of text into a field one character at a time; Keystroke Visualizer shows the shortcut itself as keycap chips that press down on the same frame as the interface change.
- [Zoom-to-Cursor Effect](./zoom-to-cursor.md): Zoom to Cursor pushes the camera to a pointer working through one app; here the camera stays locked, there is no cursor, and the keys in the corner are the guide to what the window does.

## Source files

Runnable HyperFrames project, 3 files.

- https://motionboard.app/source/keycap-chips/hyperframes.json (318 B)
- https://motionboard.app/source/keycap-chips/index.html (20.1 KB)
- https://motionboard.app/source/keycap-chips/package.json (301 B)

Download all of them:

```sh
curl -fsSL --create-dirs -o "keycap-chips/hyperframes.json" "https://motionboard.app/source/keycap-chips/hyperframes.json"
curl -fsSL --create-dirs -o "keycap-chips/index.html" "https://motionboard.app/source/keycap-chips/index.html"
curl -fsSL --create-dirs -o "keycap-chips/package.json" "https://motionboard.app/source/keycap-chips/package.json"
```

Read `keycap-chips/index.html` in full after downloading it, before adapting it: it holds the whole composition and its GSAP timeline.
