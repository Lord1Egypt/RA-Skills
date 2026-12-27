---
name: 3deck
description: A guided wizard that turns an existing slide deck into a 3D presentation. Every word stays as written; a three.js world sits behind the slides, each chapter gets its own place in that world, and the camera travels there as you advance. The result is one self-contained HTML file that plays offline. Use this skill whenever the user wants a 3D, cinematic, animated or "scene" version of a presentation, slide deck, PPT/PPTX or HTML slides (e.g. "make this deck 3D", "turn my slides into a fly-through", "three.js presentation", 「把这份幻灯片做成 3D 的」「做个动效版」「演示加个 3D 场景」), or wants to restyle, reorder or fix an existing 3deck build — even if they never say "3deck".
---

# 3deck: a guided 3D presentation

Put a finished slide deck inside a 3D world:
- The words, the slide order and the build steps stay exactly as they are.
- Each chapter gets a place in the world: a station on a tower, a body along a space route, a landmark on a path.
- The camera travels between those places as the presenter advances.

The output is one HTML file that plays offline and falls back to the flat deck when WebGL is unavailable.

**This is a wizard.** At every step, show the user something concrete (a table, candidates, screenshots) and move on only once they agree. They know their content and their audience. The wizard's job is to let them see and choose at every fork, not to run start to finish and hand over a surprise.

Talk to the user in their language throughout (Chinese to a Chinese speaker, and so on).

## Wizard state

Every answer goes into `3deck.json` next to the deck (format: `references/config.md`). `wizard.step` records the current step. Paths such as `scripts/...` and `assets/...` are relative to this skill's folder.

- Before starting, look for `3deck.json`. If one exists, tell the user where things stand ("last time we finished step N: …") and ask whether to continue or redo a step.
- After each step is confirmed, write the result back to `3deck.json` before moving on.
- The user can say "go back to step 2" or "try another scene" at any time. Redo from that step onward, keeping earlier answers for reference.

## How to ask

- Use `AskUserQuestion` when available. Ask only what the current step decides, at most 2–3 questions at a time. Put the recommended option first and mark it as recommended.
- Show, don't describe:
  - For scene candidates, put an ASCII sketch in each option's preview.
  - For samples, show screenshots: on macOS run `open <png>` for the user, and look at the image yourself with Read before describing it.
- If nobody can answer (a batch run, or the user said "just do it"), take the recommended option at every fork, write each choice and its reason in `wizard.notes`, and list them for the user at the end so they can change any of them. Where a step offers candidates, note the ones not taken too. Where a step asks the user to look or click (steps 4 and 5), look at the screenshots yourself, and say in the report that nobody has clicked through the deck yet. With no path agreed, deliver next to the flat deck as `<flat name>-3d.html` (set the variant's `out`).
- When an answer changes scope, record the user's words in `wizard.notes` and follow them in later steps. Examples: "only the 3D version", "change the flat deck too".

## Step 0: get the material

Work out what the user has, then prepare the **flat deck**: an HTML file following `references/deck-format.md`. The 3D version is built from it.

| The user has | Do this |
| --- | --- |
| An HTML deck in the 3deck format | Use it as is |
| Another HTML deck (reveal.js, hand-written, …) | Import it. Change only the structure: wrap it in `#stage`, one `section.slide` per slide, add `data-chapter`. Never change the words. Then run `node scripts/outline.mjs original.html --diff flat.html`; it must print `same text`. Remove the deck's own navigation script, or the two runtimes will fight over the keys |
| A PPTX | Read each slide's text and images with a PPTX reader if you have one. Without one: a .pptx file is a zip, so unzip it into a scratch folder. Take the slides in the order of `<p:sldIdLst>` in `ppt/presentation.xml` (its ids lead to the slide files through `ppt/_rels/presentation.xml.rels`; file numbers are not always the order). A slide's text is the `<a:t>` runs of `ppt/slides/slideN.xml` in order, one paragraph per `<a:p>`; its pictures are the `ppt/media/` files that `ppt/slides/_rels/slideN.xml.rels` points to. Rebuild them one slide each in the style of `assets/deck-starter.html`, copying the text verbatim. Show the user a few screenshots to check |
| An outline, a document, or just an idea | Write the flat deck from `assets/deck-starter.html` first and have the user settle the words. From step 1 on, the text is frozen |

When you write words yourself (the last row), state only facts you are sure of:
- Prefer dated past events to present-tense claims about things that may have changed.
- List anything you could not verify and ask the user to confirm it.

Also ask:
- Where the result should go and, if a file is already there, what to do with it. By default, back it up.
- Whether the user has material of their own: images, a logo, or short video clips for the slides. Put them next to the flat deck. `build.mjs` embeds them, because the result stays one file. Warn when they add more than a few MB.

## Step 1: chapter table

```bash
node scripts/outline.mjs <flat.html> --init 3deck.json
```

Show the table: each slide's kind (cover, page, end), chapter, build steps and character count.

- If pages lack `data-chapter`, or a chapter is split into separate runs, propose a grouping from the titles and footers.
- Ask: "Are the chapters right?" Options: yes / merge some / split one.
- Once confirmed:
  - In this step change only `data-chapter` attributes. Attributes are not words. (Step 4 adds `data-on` wrappers and `data-at` attributes the same way: structure, never words.)
  - Update `zones` in `3deck.json`.
  - Set `wizard.step = 2`.

## Step 2: choose the scene

If the user named a scene or a metaphor, start from it. Otherwise, **work the scene out from the content**: where would this talk happen in the real world? Pick the place where its subject is actually handled:

- **One place, indoors or out**, for example:
  - a retrospective in a meeting room, a design review in a studio, onboarding in an office
  - a production line, a plant tour, warehousing and shipping in a factory hall
  - triage and patient care in a clinic, a data-centre inspection in a machine room
  - a community garden on a garden plot, a walk in a park, a local shop campaign on a street front
  
  Build it from a description: `"scene": "space"` (`references/space.md`). Recommend this first. The description is a few lines of JSON. The engine places every item, lights the place and frames every page. The build checks every name the deck uses. Nothing in it is hand-written scene code, so it is the most reliable path.
- **A journey, weather or a world of its own**, for example:
  - a flood on a rainy street
  - a roadmap through space
  - a brand story on a meadow
  
  Use the ready-made scene that matches (`references/metaphors.md`).
- **Nothing real fits**, for example an abstract architecture or a strategy: use a metaphor with a direction, such as the tower.

Offer three candidates, the one worked out from the content first. A new metaphor is fine too; say it takes longer.

For each candidate give:
- one line on its mood
- where the chapters go, as an ASCII sketch in the option preview
- why it fits, and why it might not

For example:

```
Tower (bottom-up)
        ◇  Outlook       ← top: where we are heading
   ═══ Solution ═══
   ═══ Approach ═══
   ═══ Basics ═══        ← bottom: shared foundations
  ▁▁▁▁▁▁▁▁▁▁▁▁▁   ground station = cover
```

```
Meeting room at night (from the content)
 ┌─ back wall ─────────────────────────────────────────┐
 │ [screen]   [board][board]  [sticky notes]  [kanban ◷ poster] │
 │  ║table║                                                │
 │ 0 Prepare  1 Facts first   2 Causes        4 Follow up │
 └── window wall                      glass to corridor ──┘
```

```
Community garden by day (from the content)
  ~~ hedge and trees ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
  |[notice]|  [chalkboard] compost  ‖tree‖  [notice] tap [notice]|  ← fence
    picnic      ▭▭ beds             ▭ ▭ ▭ beds          bench
  ════════════════ gravel path (the camera walks here) ═══════
  0 Find a place  1 Build it        2 What to grow  3 Look after it
```

Also ask about the style (`references/look.md`).
- For a space, the style is the place and its light: `meeting`, `studio`, `office`, `factory`, `clinic`, `machine`, `garden`, `park` or `street`; `night`, `dusk` or `day`.
- For a ready-made scene: engineering glow, natural, weather, cartoon, or the user's brand colours. Default to engineering glow for technical and business talks.

**Prefer a space for one place (a room, a factory hall, a clinic, a machine room, a garden, a park, a street front) and a ready-made scene for the rest.** Both are configured, not coded, and give a good result reliably. Writing a new scene is the advanced path: it takes longer, and it is where most visual faults come from (`references/pitfalls.md`). Offer it when nothing else fits the content, and say so.

Then ask where the text lives. This changes how the scene is built, so ask it now, with a one-line sample of each:

- **In the scene** (`"text": "world"`): each page's words sit on the thing the page is about, and the camera looks at that thing. A page about drains puts its words on the drain grate; a page about storm alerts shows them on the public screen above the bus stop. Words go on a real carrier (`data-on`: a billboard, a station display, a notice board, a book) when that object would really show them; the carrier is shot as a thing in the scene, with its surroundings around it, and things in front of it (rain, people, glass) pass over the words. Or they go on a callout pinned to the object with a thin leader line (`data-at`) when they describe it. Only the cover, the end and pages with no fitting object stay off the things: they lean back over the scene (`data-lean`, the usual choice for the cover and the end) or keep a floating panel. Recommend this when the talk is about things the scene can show.
- **Floating** (`"text": "float"`): the words stay on glass panels on the left, and the scene is the stage behind them, with the subject on the right. Recommend this for dense text, abstract topics, or a talk that must read like the original slides.

Write the chosen scene, `look` and `text` into `3deck.json`, then set `wizard.step = 3`.

## Step 3: layers and order

Once the scene has a direction (up, outward, inward, along a path), each chapter's position carries meaning. This step is the easiest to skip and the easiest to get wrong: copy the table of contents and the "shared foundations" end up in mid-air.

1. Show the mapping: zones from the bottom (or nearest) up, and which chapters go in each.
2. Explain the reasoning. A common order:
   - the conclusion at the entrance
   - shared foundations at the bottom
   - differences and approaches in the middle
   - goals, vision and work in progress at the top or far end
3. Ask two things:
   - "Which chapters are foundations and belong at the bottom?"
   - "If the order changes, should it change in the 3D version only, or in the flat deck too?"
4. If the order changes and the text contains chapter numbers (e.g. "02 Principles"), those numbers must follow. This is the only text change allowed. List each change in `renumber` as `[old, new]`; `old` must appear exactly once in the flat deck. For a footer shared by several pages of a chapter, use `[old, new, count]`. Show the list to the user.

With `"text": "world"`, also show a placement table: one row per content page, with the object the page talks about and its carrier. For a space, also show the stations: which items stand in each zone, and their names (`node scripts/build.mjs 3deck.json --names` lists them once `space` is written).

| Page | Talks about | Carrier |
| --- | --- | --- |
| 3 Rainwater's route | downpipe, kerb inlet, drain grate, pipe | callouts on each, one per build step |
| 8 Alerts buy time | the alert itself | the public screen on the facade above the bus stop (`data-on`, billboard) |
| 9 What residents can do | a public notice | the shelter's notice (`data-on`, paper) |
| 10 Where to go | the way to the shelter | printed on the pavement where people stand (`data-on`, floor) |
| 11 End | nothing in particular | the closing words lean back over the street (`data-lean`) |

- The carrier must make sense in the world. A menu board shows a menu, not drainage advice; if nothing would really show the words, use callouts on the objects they describe.
- A page of words needs a carrier that is big in the world: a billboard, a screen on a facade, a station display, a large notice board, an exhibition panel, a whiteboard, a book spread. The engine shoots a carrier in its surroundings (about half the frame, the scene around it), so a small carrier (a phone, a nameplate) only holds a few words. The other way round, a short page (a title and two lines) on a big whiteboard leaves the board bare: match the carrier to the page. Put a scene's best carriers on its pages of words, and say so in the table.
- Not every page belongs on an upright board. Words can also:
  - lie on the floor or the ground (a space's `floor`): the way to go, the steps to follow in this spot, "you are here", a short rule for the place. It is read standing at its foot, at an angle, like a floor marking, so keep it to a title and a few short lines;
  - be written across the sky, outdoors (a space's `sky`): a vision, a promise, one big statement;
  - lean back and run away from the eye, like an opening crawl (`data-lean`, any slide without a carrier): an opening, a story, the background, the closing words.
  
  Mix them with the boards and screens. A talk whose pages all sit on one kind of thing looks like one slide repeated.
- A page that talks about nothing visible keeps a floating panel, or leans back (`data-lean`); say why in the table.
- Look for pages that a still slide cannot do as well, and note them in the Carrier column:
  - numbers over time or across a few categories → a chart that grows with the steps (`table[data-chart]`: bar, line, share);
  - words about something the scene can show changing → a cue (`data-cue`): the rain gets heavier with the 20:00 bar, the water's route lights up stop by stop, current runs along a cable (each scene lists its cues in its file header);
  - a chart row or a list item about one object → that object's point as the cue: a beacon lights on it and the camera keeps it in view.

  A chart page that is not in the flat deck yet is new content: propose it with the user's own numbers (or say plainly that the numbers are an example) and write it into the flat deck only once the user agrees.
- Ask: "Does each page sit on the right thing?"

Write `zones`, `order` and `renumber`, then set `wizard.step = 4`.

## Step 4: samples

1. Prepare the scene.
   - **Space:** write `space` into `3deck.json` by `references/space.md`: one station per zone, items for the things the pages talk about, each named after what it holds. A piece of equipment the catalog lacks is a `thing` put together from parts (`references/compose.md`). Nothing else: the engine frames every page.
   - **Ready-made:**
     - Set `scene` to `builtin:<name>` and tune `look` (colours, `frame`, fog).
     - Give each zone a `mark` so that each landmark matches its chapter's topic. Every scene documents its marks at the top of its file.
   - **New metaphor:** read `references/pitfalls.md` and `references/scene-contract.md` first. Then:
     - Start from `assets/scenes/_template.js`.
     - Build the landmarks from kit elements (`api.kit`: lamps, windows, screens, solar arrays, trees, signs, people, …) instead of loose boxes; a piece of equipment the kit lacks is `api.kit.compose` (`references/compose.md`).
     - Move things only through `api.motion`.
     - Draw halos with `api.glow` or `api.radialTex`.
     - Return a `subject` from `view(at)`.
     - Give enclosed scenes (streets, rooms) a `travel` that stays in free space.
     - Keep the new scene file in the user's project, not in this skill's folder. `build.mjs` runs `scripts/lint.mjs` on it.
2. Put content into the world. Show one sample of each kind you use.
   - **With `"text": "world"`:** follow the placement table from step 3. Mark the flat deck with `data-on="<surface>"` (words on a carrier) and `data-at="<point>"` (a callout pinned to an object). Both are structure, not words (`references/deck-format.md`). A space offers the names of its items: write `space` into `3deck.json` first, then `node scripts/build.mjs 3deck.json --names` lists them. A scene registers the surfaces (`api.surface`) and points (`api.point`) the table needs. The two shapes:

     ```html
     <section class="slide" data-chapter="2">
       <div data-on="rota">            <!-- the title and the content go on the carrier; nothing else changes -->
         <h2>…</h2> <div class="cols">…</div>
       </div>
       <div class="foot">…</div>       <!-- the footer stays outside -->
     </section>
     <section class="slide cover" data-lean>   <!-- no carrier: the words lie back and recede; the engine picks the tilt -->
       <h1>…</h1> <p class="lead">…</p>
     </section>
     <section class="slide" data-chapter="1">
       <h2>…</h2>
       <div class="cols c3">           <!-- a row of cards keeps its flat layout; in 3D each card is pinned to its thing -->
         <div class="card" data-at="sun">…</div> <div class="card" data-at="water">…</div> <div class="card" data-at="plan">…</div>
       </div>
     </section>
     ```
   - **Charts and cues** (both modes): mark the table with `data-chart` and the elements with `data-cue`; structure, not words (`references/deck-format.md`). A new metaphor registers its cues with `api.cue` (`references/scene-contract.md`). In the samples, step through a chart page and a cue page and look at each step, then point at the linked rows and objects: each answers the pointer (hover, click to pin).
   - **With `"text": "float"`:** offer anchors on a few pages where they read naturally. Good candidates:
     - a quote or a principle → a book or a painting
     - a plan or a list → a whiteboard
     - numbers or a spec → a screen or a nameplate
   - **People:** a few stylized figures give scale and life. Examples: people round the table in a room, a walker on a path, pedestrians with umbrellas, an astronaut. Keep them in the background and few. They never cover text.
3. Build and take screenshots:

```bash
node scripts/build.mjs 3deck.json
node scripts/verify.mjs build/<variant>.html --source <flat.html> --out 3deck-verify --shots-only --all
```

   `build.mjs` writes each variant to its `out` (default `build/<name>.html`, next to `3deck.json`). `--all` shoots every slide; without it, only the first page of each zone. Build steps show as they are at the start of the slide, so a list with `data-step` shows its first item only.

4. Look at `3deck-verify/sheet.png` yourself first. The sheet is a third of full size, so words there always look small: judge their size on a full-size `slide-NN.png`, or by the `read` check (every word at least 14 px). Look at it against the checklist in `references/look.md` and the list in `references/pitfalls.md`. Fix the obvious problems before showing the user:
   - text over bright areas
   - a subject out of frame or behind a card
   - a landmark that doesn't read as its topic
   - empty or cluttered frames
5. Open the screenshots for the user and ask: "Is this the right direction?" Options:
   - yes, build the whole deck
   - too busy, tone it down
   - too plain, add detail to the landmarks
   - change colours or light
   
   Also ask: "Does each zone's landmark read as what its chapter is about?" No check can judge this.

   And ask about the camera's pace (`look.camera`), after the user has clicked through a few moves:
   - **Gentle** (default): slower turns, and long hops fade out and in instead of flying. Kinder to people prone to motion sickness, and the camera never pulls the eye away from the words.
   - **Lively**: faster moves, more of them fly. For a small audience that enjoys the travel.
6. Iterate until the user is happy, then set `wizard.step = 5`.

## Step 5: the whole deck, verified

1. Check the camera on every page. The text sits differently on each page, and the subject must stay clear of it. In a scene, adjust per page in the scene's `view(at)` using `at.index` when needed. In a space the engine places the camera: change the items (another carrier, a wider board), not the camera. `verify.mjs --all` screenshots every slide.
2. Run the full verification:

```bash
node scripts/verify.mjs build/<variant>.html --source <flat.html> --out 3deck-verify --all
```

   Every check must PASS; `references/qa.md` explains each one:
   - `text`, `walk`, `settle`, `rapid`, `fallback`, `single`: the deck plays correctly
   - `calm`: ambient motion small
   - `clear`: the subject stays clear of the text
   - `frame`: every slide shows a world, not a thin strip of small things across an empty frame
   - `contrast`: words with no card (cover, end, a callout page's title, words on the ground or in the sky) stand clear of the scene behind them
   - `place`, `read`, `carrier`: words in the world sit on registered things, readable, filling their board, with nothing in front
   - `path`, `comfort`: transitions stay continuous and gentle, and most page turns fly rather than fade
   - `fps`

   A failure message says where to look. Fix the cause the way `references/pitfalls.md` describes, usually through the engine (`api.motion`, `subject`, `travel`, kit elements) rather than by tuning numbers until the check goes quiet. Never deliver with a failing check.

   `verify.mjs` finds Chrome, Edge, Chromium or Brave by itself (on Windows, Edge is always there). If it says no browser was found or none started:
   - Set `CHROME` to any Chromium browser's executable and run it again.
   - If the machine has none, verify cannot run here. Do not copy, patch or rewrite the skill's scripts to get round it. Go on to step 6 and deliver the built file. The report says that verify did not run and why, lists the checks that stayed open, and gives the command to run on a machine with Chrome or Edge.
3. Look at the filmstrip in the sheet. Watch for a subject sliding out of frame, the camera passing through walls, or a blank frame.
4. Run once on a real GPU at Retina density, because some faults (coloured specks, shimmer) show only there. It needs a screen that is awake: on a machine without one (a server, a sandbox, a batch run) it stops after 90 s with a message. Then skip it and say so in the report:

```bash
node scripts/verify.mjs build/<variant>.html --source <flat.html> --out 3deck-verify-gpu --headed --dpr 2 --shots-only
```

5. Open the result with `open build/<variant>.html` and ask the user to click through it. Ask them to try `M` (motion on/off) and `G` (contents) on the machine they will present from.
6. Ask: "Ready to deliver?" If yes, set `wizard.step = 6`.

## Step 6: deliver

- Copy the result to the agreed path. If a file is already there, back it up first as `<name>.bak-<date-time>.html`.
- Report:
  - the path and size
  - the verification results, noting whether fps was measured headless
  - the keys: ← → navigate (PageUp/PageDown for clickers), Shift skips a slide, G contents, F full screen, M motion, B or . black screen
  - known limitations
- For later changes, go back to the matching step, rebuild and re-verify. Put corrections straight into the result. Do not add "change log" sections to the deck; describe the changes in the conversation.

## Always

- **Not one word changes.** The 3D version gives the same content a new stage. Change the words and the flat and 3D versions disagree, and the user can no longer trust the build. The only exception is `renumber`, and the user sees the list. The `text` check enforces this.
- **Detail in the landmarks, restraint everywhere else.** One landmark per zone, with the detail built into it. Do not scatter props. No game feel: no bouncing, flashing or confetti.
- **The text always reads.** Keep the subject right of centre (`fx` ≈ 0.72) and the area behind the text quiet. Bright scenes need translucent panels behind the text.
- **One HTML file, always.** The delivery is a single self-contained `.html`: no folder beside it, no external models, textures, fonts or network resources. Each language or variant is its own complete file. `build.mjs` refuses network and missing references, and the `single` check fails if the file requests anything while it plays. If the user's deck pulls a web font or a CDN script, ask whether to embed a local copy or drop it.
- **Use the engine before writing your own.**
  - Kit elements, `api.motion`, `api.glow` and `api.radialTex` already get proportions, light and motion right. Hand-made versions of them are where shaking, speckles and unrecognisable objects came from.
  - When something looks wrong, look it up in `references/pitfalls.md` before inventing a fix.
- **Write the code; don't copy third-party code.** Borrow ideas, not code.
- **No delivery without looking.** Even when every check passes, look at the sheet: frame-rate and visual problems only show up when you look.

## Files

Every script runs on Node.js 22+ and needs no packages; `verify.mjs` also needs a Chromium browser: Chrome, Edge (every Windows 10/11 has it), Chromium or Brave.

| Path | Purpose |
| --- | --- |
| `scripts/outline.mjs` | chapter table, draft `3deck.json`, compare two decks' text |
| `scripts/build.mjs` | flat deck + engine + scene → one HTML file (runs `lint.mjs` on the scene) |
| `scripts/lint.mjs` | static checks on scene code for known pitfalls |
| `scripts/verify.mjs` | verify in Chrome or Edge and take screenshots; writes `sheet.png` and `report.json` |
| `assets/engine/` | slide runtime and text motion (`runtime.*`), charts drawn from tables (`chart.*`), 3D stage and cues (`stage.*`), element kit and bounded motion (`kit.js`; factory elements in `kit-industry.js` and things put together from parts in `kit-compose.js`, each bundled only into decks that use them), content on scene objects (`anchor.*`), rooms built from a description (`space.js`, its catalog `space.json`; the factory hall in `space-factory.js`, the clinic in `space-care.js`, the machine room in `space-tech.js`, the `thing` item in `space-thing.js`) |
| `assets/scenes/` | ready-made scenes: `tower`, `deepspace`, `meadow`, `rain`, `toon` (and the older studio `interior`; prefer a space for rooms); `_template.js` starts a new one |
| `assets/deck-starter.html` | starting style for a flat deck |
| `references/deck-format.md` | the flat deck format and how to import |
| `references/config.md` | `3deck.json` fields |
| `references/space.md` | a room from a description: the items, the names they offer, and how to choose them from the content |
| `references/compose.md` | a thing the catalog and the kit lack, put together from a body and parts: bodies, part types, where they go, examples |
| `references/metaphors.md` | scene metaphors: what each suits, where chapters go |
| `references/look.md` | visual rules per style and the screenshot checklist |
| `references/scene-contract.md` | the interface a scene implements, and the kit |
| `references/pitfalls.md` | faults real builds hit, and what prevents each |
| `references/qa.md` | what each check means and what to check by hand |
