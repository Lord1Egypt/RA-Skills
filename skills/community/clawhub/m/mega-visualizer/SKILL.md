---
name: mega-visualizer
description: "Turns a video ad script into shots and writes the image and video prompts that make AI footage look like real people filmed it on a phone. Cuts the script, offers visual options per shot, builds the references, and writes every prompt in a fixed field order with verbatim camera tails and realism rules for light, colour, faces, conversation and product shots; the product always comes from real photos tagged @Product, never from a description. Works alone, or with the Mega-AI Ad Automation skill, whose shot map and Blender key images then set the layout. Tuned for GPT Image 2.5 stills and Wan 3.0 video through the Magnific MCP. Use it whenever someone pastes an ad script or hook, asks for 'visual options' or to 'build the prompts', says 'redo this clip', sends a pick list like '1: 2; 3: 1&4; 5: skip', is unhappy with a generated image or video, or wants to generate on Magnific, even if the skill is not named."
license: Proprietary. See LICENSE.txt
metadata:
  version: "1.0.0"
---

# Mega-Visualizer

Mega-Visualizer turns a short 9:16 video ad script into shots and writes the image and video prompts that make
AI footage look like real people filmed it on a phone. It owns the wording: the prompt rules (§6), the field
order of every prompt type, the camera tails copied verbatim, and worked examples.

Read as needed:
- `references/tails.md`: every tail, verbatim. Copy, never retype from memory.
- `references/prompt-skeletons.md`: the exact field order for every prompt type.
- `references/gold-examples.md`: complete example prompts. Match their shape.
- `references/brand-rules.md`: the general product rules, plus one section per brand (a template to fill
  in). Apply a brand section only to that brand.
- `references/magnific-pipeline.md`: models, costs, and generating on Magnific without losing fidelity.

## Before the first project
1. **Brand.** Open `references/brand-rules.md`. If the brand has no section yet, fill one in with the user
   from the template. Before the first prompt for that brand, at least these lines are filled: the tags, the
   real references, the angle, what may never be shown or said, and the claims.
2. **Magnific.** Run the first-session setup in `references/magnific-pipeline.md` §2, once per account.

## 1. Two ways to run

### Standalone
```
Script in
 1. SHOTS ............ split into shots of about 4 s or less, seconds per shot       §2
 2. VISUAL OPTIONS ... 10 per shot, ★ on the strongest → STOP, wait for picks       §3, §4
 3. REFERENCES ....... sheets and plates for what recurs in the picks; lock them     §5
 4. PROMPTS .......... image + video prompt per pick: field order + verbatim tail    §6-§8
 5. GENERATE ......... image → approval → video → approval → log                     magnific-pipeline.md
```
Picks are a hard handoff: never build references or write prompts for options the user has not picked.

### With Mega-AI Ad Automation
When the companion skill Mega-AI Ad Automation is installed and the project has its approved shot map, that
skill runs the order of work, the gates, the folders, the Magnific board and the review loop. It also decides
the layout:
- Its shot map has already chosen one picture and one frame per shot, numbered for life (01, 02 ...;
  hook-only shots B1, C1 ...). Skip §2 and §3, unless the user asks for options on a shot.
- Its Blender key image (`3 blender\images\NN.png`) is the layout of each image prompt: open with the layout
  line (skeleton A1).
- It builds no reference sheets or plates: the first approved image of each person becomes that person's
  identity reference, and the product comes from real photos and clips.
- Its previz clip (`3 blender\videos\NN.mp4`) may ride on `video-reference` for the camera path and timing.

This skill writes the words of every one of those prompts: §6, the skeletons, the tails, the examples and the
brand rules.

### Which one applies
| | Standalone | With the companion skill |
|---|---|---|
| Shots and timing | §2 | its shot map |
| What each shot shows | §3 options, the user picks | its shot map row |
| Layout of an image | Frame/camera field (skeleton A2) | Blender key image, layout line (A1) |
| People's identity | avatar sheets (§5) | the first approved image of each person |
| Recurring places | environment plates (§5) | the Blender set + the Environment field |
| Product | real photos and footage, `@Product` | the same |
| Prompt wording | §6-§8, skeletons, tails | the same |
| Board, review, files | `magnific-pipeline.md` | its step 5 |

If it is unclear which applies, ask the user once.

### In both modes
- A script is ONE body with several hooks. Never build a separate body per hook.
- Free before paid. Prompts and planning cost nothing. Every paid run is announced with model, references,
  duration and cost, then waits for the user's "go" (or "go all" for a batch).
- Nothing reaches the user unchecked (§9).

## 2. Shots and timing (standalone)
- Estimate about 3 words per second of speech, plus 0.3-0.5 s between sentences. Count the words; write the
  estimate beside each shot.
- **No shot longer than about 4 seconds.** Split long lines at natural phrase breaks.
- If the user asks for a long single take (an 18 s walk along a supermarket shelf), build it as one take on a
  second-by-second timeline against one audio file.
- Number shots in playing order: hook A and the body 01, 02, 03 ...; shots that belong to one hook only B1,
  B2 ..., C1 .... An inserted shot takes a letter (12a). The number names the shot in picks, prompts, nodes
  and files for life.

## 3. Visual options (standalone: 10 per shot)
Before options on a new script, restate its spine in a few lines: the recurring people and their arcs, the
callbacks to the hooks, the rhythm of the edit, and the few moments that go direct to camera.

Format, one block per shot:
```
03 · "the script line" (~2 s)
1. [VT] ...
2. [POV] ... ★
...
10. [DTC] ...
```

House style:
- **B-roll carries the script.** Most lines play as voice-over over everyday life: the picture acts the line.
  The speaker is on camera for the hook, the product intro and the honest caveat, rarely elsewhere; talking
  to camera stays at 20-30% of the runtime at most. Mark direct-to-camera options `[DTC]`; they are
  optional, never the default.
- **Vary environments.** Don't park the person in the same few rooms. Give them a whole week: car, office,
  bedroom, brunch, train, gym, hairdresser, park, a friend's dinner.
- **Real-life POV over staged coverage.** The front camera from below, the camera's own view, screen
  recordings, video-call thumbnails, first-person hands, eyelids closing, people filmed unaware by a friend or
  colleague.
- **Physical metaphor over diagram.** Hard cold butter against soft butter, dough being kneaded, a sagging
  shelf against its bracket, a stool with one short leg, a fitted sheet slipping, an elastic band. The
  metaphor must be literally true.
- **3D only when anatomy needs it**, in a matte medical-atlas style, and hybrid overlays when anatomy must sit
  on a real body.
- **Recurring people with arcs** (upset → fine), **callbacks** to the hooks, **matched framing** for every
  before/after or paired beat.
- Strangers going about their day in the backgrounds. Restraint in gestures.
- Labels: `[DTC]` `[VT]` (B-roll) `[POV]` `[SCREEN]` `[3D]` `[HYBRID]` `[MOTION CONTROL]`, plus
  environment-reference labels for studio sets (e.g. `[H-CU]`, `[WIDE]`).
- Close with 2-3 short notes: which picks are strongest and why, and the rhymes to protect.

## 4. Reading picks
- `3: 2` → shot 03, option 2.
- `3: 1&4` → ONE combined clip containing options 1 and 4 (multi-shot, one generation: skeleton C).
- `3: 1 and 4` / `3: 1, 4, I'll try both` → separate clips or alternate versions.
- `3: skip` / `my own clip` → no prompt.
- A pick may carry edits ("1, but make it ECU"): the edit overrides the option text.
- An instruction in a pick list that sounds permanent ("from now on ...") is a standing rule for the rest of
  the project; offer to add it to the brand rules (§9).

## 5. References (standalone)
Build a reference only for what recurs across the picked shots and must stay identical. Lock each one
(`Lock as @Tag`) before any prompt uses it and record it in the registry (`magnific-pipeline.md` §3).
- **Avatar sheets: the natural-daylight pattern** (skeleton D, gold example 1). A plain off-white painted wall
  with faint texture, the edge of a large window frame at the left, daylight from the left, one side of the
  face brighter, a soft cool bounce, the shadow on the wall to the right. Two zones: 3 full-body views
  (front / strict 90° profile / back) and a 2×3 close-up grid with a key-register panel for the script. Lock
  identity features (jewellery, watch, nails) and one outfit. Tail: tails.md §3.
- **"After" states are edits of the sheet**: "Using the attached @Woman1 reference sheet, keep the woman
  exactly as she is and change only ...". Same panel layout, light and camera distance. Use them only where
  the brand rules allow a visible change.
- **Problem avatars state the problem** in the sheet and in the Avatars field, mild and age-appropriate
  (rule 31): for a sleep product, soft shadows under the eyes and slightly heavy lids. "After" states state
  the reverse, just as mildly.
- **Environment plates** (skeleton E): empty, lived-in, fully described. A cool against wood-tone palette
  split (cool walls against honey-toned wood floors, never both wood-toned or both cool); deliberately
  mismatched woods; mundane clutter (cables, bins, receipts); windows readable. Generate the master first,
  then derive angles FROM the master, stating what is visible from each vantage, left/right, near/far.
- **Studio or broadcast sets** use the broadcast tail, with the studio's own cameras and rigs kept out of
  frame. Cover each seat at MS / CU / ECU from genuinely different angles (cross-shot).
- **Prop sheets** for any object that recurs across hooks (a set of bathroom props, a lunchbox). Never for
  the product: the product is real photos only.
- **One-off scenes are described inline**, never through environment references: two separately lit
  references stitch into a pasted-on look. Environment references are for recurring locations only.
- **Text in images:** short labels and digits only. Long text (an email, a receipt with many lines) → recommend
  a real screenshot. Other brands' trademarks stay off props.

With the companion skill, build none of these (§1).

**Reference hygiene (both modes).** Attach only what the frame needs: the layout or environment reference,
the identity reference of each person IN the frame, and the product if it is in the frame. An extra plate or
look image drags the framing wider or pastes a look on.

## 6. Always-on prompt rules (both modes)

### Wording and framing
1. **Describe presence, not absence.** Never write "nothing comes out of the base" or "his face is not
   visible": name what IS in frame. Negation plants the thing.
2. **No negative prompts.** The image models have no negative field: fold every exclusion into a positive
   description. "No ...", "without ..." and "remove ..." appear only in fixed wording: the verbatim tails
   and skeleton B's sound line ("No music, natural sound only.").
3. **A "Light on her / him / them" line in every live-action prompt**: where the light comes from relative to
   the BODY, which side is lit, what bounces onto the skin, where the shadow falls. This is what stops the
   composited, pasted-on look.
4. **Plain expression words**: "eyebrows frown together", "mouth corners down", "a small closed-mouth
   smile". No anatomical constructions.
5. **Restraint**: small, natural movement. No over-performing, no hair-flicking for the camera.
6. **Phone-like focus, set by the tail.** Real phone video has deep focus. Never write bokeh, blur, blurred
   background, shallow depth of field, macro or out-of-focus, in any shot, close-ups included. The tail
   carries the sharpness wording; add no "crisp", "ultra-detailed" or "sharp focus" to the body: extra
   sharpness words push frames past real phone video, an AI tell.
7. **One tag per product: `@Product`.** Add `@ProductUse` only if the brand needs a separate in-use
   reference; no other variants. Real photos of the product in use, attached for placement, are tagged by
   what they show (`@Use-Side`, `@Use-Hand`).
8. **Product movement is never described.** It comes from real footage on the video model's motion input
   (motion control). Leave the slot `<<<TAG YOUR REAL PRODUCT FOOTAGE HERE>>>` and write only what the person
   does. The subject's hands stay where the reference shows them; write where they are ("her hands rest on
   her book").
9. **Mirrors are real mirror selfies**: "she holds her phone up at chest height, the phone in a plain case
   showing in the mirror, her other hand busy" (on her cheek, a hairbrush, a toothbrush). A visible phone is
   the strongest sign of real UGC; real UGC uses lifts, bathrooms and gym lockers. Tail: tails.md §1c.
10. **Selfie / held-low view**: "the camera is held low in her hands, looking up at her face." Never name
    the phone or its screen (rule 38).
11. **First-person POV**: "the camera is her own eyeline, the picture is what her eyes see"; only her own
    hands come into the frame, from her own side, low, near the lens, within reach.
12. **Framing as a boundary, never a state of dress**, for showers and similar: "framed so the frame's lower
    border sits at the top of her shoulders." Words like "topless" or "naked" block image generation.
13. **3D = a clean medical-textbook illustration**: matte, non-luminous, a muted clinical palette (a grey
    anatomical model, only the parts the line talks about in red); change shown by colour and shape, never
    by glow, light or particles. A stylised figure, never photoreal skin. Never invent a product shape inside
    3D. Words: no "knot", "dot" or "spot" (they render as balls); tight = fibres pulled straight and thin like
    ropes; loose = slack, fuller, softly wavy. "Medical textbook" and "atlas" pull in labels and captions:
    "No text, no labels." goes only inside the tail. Labels only when the user asks, and short.
14. **Hybrid overlays**: "composited over the live footage ... a matte medical-atlas overlay locked
    precisely to her real cheek". Give a start frame and a target end frame for any change.
15. **Transformations and long camera moves**: give a START frame and a TARGET END frame image so the model
    lands on a known picture (skeleton B2 shows how on Wan 3.0).
16. **Camera moves: none by default.** A handheld camera keeps natural sway and small drift only. Any
    deliberate move is an explicit exception ("Camera-move exception: one slow, smooth zoom in ...").
17. **Multi-shot clips**: "N-shot sequence, ~Xs. Hard cuts." then SHOT n with its time range, framing,
    camera, environment and action, then a Continuity line (skeleton C).
18. **Products are shown by reference, never described.** Live-action prompts have no "Object detail" field
    and no words about the product's look (shape, colour, material, parts, buttons, size words): a described
    product gets drawn wrong. Find the closest real footage or photo of the same use (seated, lying down,
    held, on a counter ...), crop out real faces and jewellery, attach it as an image reference and write
    placement only: "she lies on her back, @Product <<<product ref>>> over her eyes exactly as in @Use-Lying
    <<<image ref>>>. Take only the product's placement from @Use-Lying." The same in video prompts.

### Light, colour, camera, sets, skin, action
19. **Light recipe**: "bright, soft [late-morning] daylight from one big window [behind her / to her left];
    the window clips a little and the room is airy and high-key; soft fill bounces onto her face from the
    [white wall]; soft real shadows under her chin". Blue sky through the windows when it fits. Night scenes:
    one practical lamp, plus the glow of a screen on her face if she holds one, nothing more. An indoor
    selfie leaves out the clipping clause: a clipping window puts a light spot on the face.
20. **Colour**: name the light source and its direction, then a calm palette (whites, greys, sage,
    honey-toned wood, green plants) with strong colour kept to one small accent; the tail sets the white
    balance. **Never write "warm"** for light, colour, palette, skin tone or mood, in live action or
    animation: it reads as a yellow filter. Name a lamp by its shade and bulb ("a bedside lamp with a white
    linen shade"). Heat on a body shows through the body (a slow breath out, shoulders dropping); in 3D it is
    a soft amber colour on the muscle only.
21. **Camera vantage, never the filming phone.** Describe where the camera is: "the camera is handheld at
    her chest height by a friend at the other end of the sofa, framing her from the knees up, a little
    off-centre; along the bottom of the frame runs the near edge of the coffee table with a half-full mug on
    it". Never write "her phone is propped ...": that draws the phone and its stand into the frame. Prefer
    knees-up or waist-up framing with room around her over centred, tight presenter shots.
22. **Lived-in sets**: name 3-4 bits of everyday mess (a bunched throw, a mug, a hair clip, a charger cable
    trailing off the counter, half a slice of toast). No showroom sets.
23. **Natural skin**: "natural, not model-perfect: light freckles, faint shadows under her eyes, a few
    flyaway hairs, minimal makeup" (freckles only if the person has them). Never "visible pores", "uneven
    tone" or "shine": they over-render skin. The tail sets the finish: "natural and matte".
24. **Constant small business in talking shots.** Give 2-3 natural actions timed to words: touches her cheek
    on "my skin", glances down and back between phrases, raises her eyebrows, shrugs with an open hand, tucks
    her hair, shifts on the sofa, points at a prop. Never a frozen presenter holding the product up to the
    lens.
25. **B-roll people never look at the lens.** They are mid-task (scrolling, typing, rubbing their eyes),
    filmed by a partner or friend from a doorway or across the room.
26. **Editing reality**: plan to use only the best 2-3 s of each generated take, and jump-cut the talking
    head every 2-3 s on speech beats, the way real UGC does. Long takes drift.
27. **Product shots: real footage first.**
    - Zero appearance words (rule 18). The only product wording: "the product exactly as in @Product", "keep
      the product exactly as it is in that photo, every detail unchanged".
    - When the product is shown working, build the frame by editing frame 0 of the real footage of that use:
      keep the product and the camera, change only the surroundings or the person, and keep the framing
      identical to the footage (skeleton A3).
    - Every clip of the product working uses motion control: that same real footage on the video model's
      `video-reference` input (skeleton I).
    - Show it from the angle where it reads unmistakably (brand-rules.md §1).

### Camera logic and literal readings
28. **Every shot has an operator.** Decide whose camera it is and where it is before writing the frame: her
    own selfie, a partner across the room, a friend walking ahead, her own first-person view; propped on
    something in the room (a shelf, a counter, a baby or sleep camera) only when a real person would film
    that way; never on a stand. Facing the person who films themselves → front camera; filmed by someone
    else, from across the room, or in a mirror → back camera. A selfie never shows the camera: "this image is
    the camera's own view".
29. **The view is physically possible and shows only what the lens can see.** No camera floating over a bed
    or inside a wall. A first-person shot shows her own hands, never her own face. An effect the lens cannot
    see (heat under a blanket, a scent, a sound in the next room) shows through the body: a slow breath out,
    shoulders dropping, a glance toward the door. Light stays fixed within one clip; between moments it may
    change.
30. **Models take every word literally.** Before writing a word, ask what the model will draw: warm → a
    yellow filter; worn → broken; pressed → pushed into the face (write "held a few inches from her face");
    squinting → one eye closed (write "both eyes open"); the product's category word → the model's own idea
    of that category (use real photos and exact placement, rule 27).
31. **Faces and ordinary people.** An age number alone is ignored (models skew younger): describe what that
    age looks like. Add a small deliberate asymmetry. Write "an ordinary woman, not a model". A visible
    problem (puffiness, tired eyes, dry skin) is shown mild and age-appropriate, never exaggerated: a little
    puffiness never reads as weight gain. Once a person has an identity reference, the reference carries the
    face and hair (rule 37).
32. **Format: would a real person post this?** Borrow a format real creators use and keep its imperfections
    (a shaky hand, jump cuts, small pauses). Script only the gestures the line needs and let the rest be
    "natural gestures that follow the audio". People are never statue-still between lines.

### The standard
33. **Three checks.** Every prompt line serves one, and every frame and clip passes all three before the
    user sees it:
    1. **Visual:** colour, light, contrast, exposure and sharpness look like a phone recording.
    2. **Subject:** spatial logic, background items, the people's appearance and the product (shape, size,
       placement) all look real.
    3. **Movement and interaction:** the conversation, what the people and the product do, and no
       exaggerated expression.
34. **Everyday temperament.** Every Expression pairs an emotion with a low-key temperament (calm, relaxed,
    chill, nice). Nobody wears a dramatic expression in everyday life: glassy eyes and a pause, not tears; a
    chuckle, not a big laugh.
35. **Several people in a clip = a casual, organic conversation** (gold example 6):
    - It runs in order. Each line names the speaker, who they are talking to, and what they are doing ("Mom
      asks her son while pulling out a chair: ...").
    - Every question gets an answer and every greeting gets a greeting.
    - The lines are short small talk that fits the moment (someone back from a trip is asked about the
      trip). Nobody explains things for the audience.
    - The main speaker's attention moves between people. Everyone else gets one small, purposeful action,
      and an aside can come in over the top ("While Dad: ...").
    - Allow about 3 words a second, so 7 s holds 4-5 short turns.
36. **Shot size on every image prompt.** The Frame/camera field starts with ECU / CU / MCU / MS / MLS / WS.
    With a layout image, the image sets the shot size and "From here:" says how much of the frame each person
    fills. Never "tiny" in a medium shot or close-up: say how much of the frame the figure fills. People out
    of frame stay out of the prompt and out of the references.
37. **Tags, not words.** The product is its tag, `@Product`; where a sentence needs a noun, "the product",
    tied to the tag or the photo. Never its category word or any description: the model draws its own idea
    of it. People in image prompts are only their reference tags ("the woman in @Woman1"), never a first
    name: the model doesn't know who a name belongs to. With an identity reference attached, describe no face
    and no hair: the reference carries them (wardrobe, pose and expression are still written). In video
    prompts each person also gets a label that the Subject line defines (a role such as Mom, or a first
    name), and the lines use it.
38. **"Phone" only in the tail; never name what you don't want.** What films the shot is "the camera" ("the
    camera handheld at her eye level by a friend across the table", "he props the camera on the shelf"),
    never "phone", "front camera of the phone" or "phone screen". The word "phone" appears only in the tail
    ("iPhone 13 back camera"). No removal or negative wording outside the fixed wording (rule 2), edits
    included ("remove the phone", "no phone", "without X"): a named thing gets drawn. The same logic bans
    "warm" (a fake yellow colour). Exception: a phone that should be seen in the shot (rule 9's mirror
    selfie) may be named.

## 7. Spoken lines and audio
Two ways to voice a clip:
- **Native sound (skeleton B):** the model speaks the lines and makes the room's sound. Use it for people
  talking to each other in the scene.
- **A supplied recorded line, lip-synced (skeleton B2):** when the user supplies the audio, usually the main
  speaker's scripted lines, which must match the voice-over in the rest of the ad. On Wan 3.0 the line goes
  on the `audio` input; a clip with a `video-reference` does not lip-sync, so a talking shot runs without one
  (approved image + audio).

**Native sound:**
- No audio slot. Write the lines as a conversation (rule 35):
  `<Speaker> asks/answers/tells <addressee> [while <action>]: "line"`.
- A speaker outside the frame (usually the camera holder) is cast in Subject and tagged "answers out of
  camera". An untagged off-screen line gets lip-synced onto someone in frame.
- A camera holder who doesn't speak is not mentioned at all.

**Lip-sync to a supplied line:**
- Format: `**Line speak:** @Woman1: "the script line, verbatim"`, then `**Audio:** <<<attach <shot> line
  audio>>>`.
- Only when the speaker is ON CAMERA and lip-synced. B-roll and voice-over shots get no line and no audio
  slot (the line sits in the section header for edit mapping).
- No voice, tone or delivery description: the audio carries it.
- Beat-map movement to quoted words: `On "..." she ...`.
- When a line spans shots, split it at the cut, one audio slot per on-camera part, and mark each shot
  "lip-synced" or "voice over picture".
- Tag a person only if they are physically in the frame.

## 8. Delivering prompts
- Every clip gets an IMAGE prompt and a VIDEO prompt. Multi-shot clips get one image per shot.
- The full tail, verbatim, closes every image and video prompt (tails.md). Mixed-style clips end with one
  combined tail naming which shots get which look.
- Keep shared parts (environment, wardrobe, light, tail) word-for-word identical across shots: write them
  once and paste, or build the prompts from shared blocks with a small script kept next to the prompts file.
- Open each batch with at most 3 short notes (what changed, what to watch in the render).
- End with one or two practical notes: the riskiest element and the fallback.
- Models and costs: `magnific-pipeline.md` §1 (images GPT Image 2.5 low, video Wan 3.0 by default). What the
  user approved is what gets sent, byte for byte (`magnific-pipeline.md` §5).

## 9. Review and the learning loop
**Check before the user sees anything.** Every frame and clip passes the three checks (rule 33). Look at each
output at full size next to what it must match:
- **With the companion skill:** make the side-by-side with the companion's `scripts/review_pair.py`
  (generated LEFT, Blender key image or previz RIGHT) in `<project>\5 magnific\review\images\NN.jpg` or
  `review\videos\NN.mp4`, as each render lands and before reporting it. The script belongs to the companion
  skill; its `references/step5-magnific.md` §5 has the commands.
- **Standalone:** run the same check without the script. Put the output beside its sources (the layout or
  start image, the identity reference, the real product photo) and compare layout, people and product before
  reporting. Save the pair in the project's `review\` folder when the user wants review files.

A failed check is redone before the user sees it: the user's "go" for the batch covers the redo, and the
two-strikes rule applies (`magnific-pipeline.md` §7).

**Learning loop.** When the user rejects a render, name the cause in one line (lighting mismatch, a negation,
stitched references, wrong posture logic, sci-fi 3D, a word read literally ...), fix the prompt or the inputs,
and propose a one-line rule. Once the user accepts it, add it to `references/brand-rules.md` (the brand's
section, or §4 for rules that hold for every brand) so it never recurs.
