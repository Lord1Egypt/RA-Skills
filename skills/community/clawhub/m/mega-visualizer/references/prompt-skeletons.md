# Prompt skeletons: exact field order

Bold the field names (`**Environment:**`). Keep fields in this order. Omit a field only where it is marked
optional. The `Style:` line, the A1 and A3 layout lines and the tail are plain text; A2 is the bold
Frame/camera field. Every prompt ends with the matching tail from `tails.md`, verbatim.

Notation: `<...>` = write this part; `@Tag <<<... ref>>>` = attach that reference here (see
`magnific-pipeline.md` §6); "rule N" = SKILL.md §6, rule N.

## A. IMAGE prompt (live action)
```
Style: authentic UGC, TikTok/Reels aesthetic.

<the layout line: A1, A2 or A3>

**Environment:** the authentic-place sentence, then what is behind / beside / in the foreground from this vantage.
**Avatars:** the woman in @Woman1 <<<avatar ref>>> + what she holds, how she sits or stands.
**Frozen action:** the single instant the still captures.
**Expression:** an emotion plus a low-key temperament, in plain words.
**Wardrobe:** what each person wears.                         (optional if already in Avatars)
**Light on her:** where the light comes from relative to her body; lit side and shaded side; what bounces onto her skin; where her shadow falls.

<image tail, 1a or 1b> <Visual Style + Camera Style, image version>
Goal: <authentic life> captured like a casual home video — candid, imperfect, realistic, heartfelt and deeply believable.
```

### A1. Layout line, with a layout image
Use it when a layout still fixes the camera and the blocking: the companion skill's Blender key image, or any
grey 3D blockout still.
```
Using @<layout ref> <<<image ref>>> as the photo: keep the camera position, the framing and the positions, poses and on-screen sizes of <who> exactly as they are. Change only this: the grey 3D shapes become the real room and the real people. From here: <what the frame shows, left/right, near/far>.
```
- Name the place and the people when it reads better ("the real park and the real man").
- A change the layout cannot show goes after "Change only this:" ("..., and her right hand holds the cup
  described here").
- "From here:" also says how much of the frame each person fills (rule 36).
- The layout sets the shot size, so this prompt has no Frame/camera field.

### A2. Layout line, without a layout image
```
**Frame/camera:** <shot size FIRST: ECU / CU / MCU / MS / MLS / WS>, a vertical 9:16 still from a video: <where the camera is, who holds it (or what it is propped on), at what height and about how far away, in metres>. From here: <what is LEFT, RIGHT and far/behind>.
```

### A3. Layout line, editing a real or approved photo
For product frames built from frame 0 of real footage (rule 27):
```
Using @<real frame> <<<image ref>>> as the photo, keep the product exactly as it is in that photo, every detail unchanged, the same angle and place; it matches @Product <<<product ref>>> (real photo). Change only <what is under and around it | the person into the person in @Woman1 and the room into hers>. The camera angle, distance and framing stay exactly as in the photo.
```
For a small change to an approved image:
```
Using @<approved image> <<<image ref>>> as the photo: keep everything exactly as it is in that photo: <the camera position, the framing, the room, the people and how they sit or stand>. Change only this: <the change>.
```

### Field notes
- **Environment:** open with the authentic-place sentence (tails.md §2):
  `Authentic <place> during <time>. <8-12 concrete everyday details>, <atmosphere>.` With an environment
  reference: `@Kitchen <<<env ref>>>` plus what is visible from this vantage. Lived-in details (rule 22).
- **Avatars:** people only by their tags (rule 37). A problem avatar states the visible problem here, mild
  (rule 31). A product in use is placement only: "her hand holds @Product <<<product ref>>> exactly as in
  @Use-Hand <<<image ref>>>. Take only the product's placement from @Use-Hand." Use the closest real
  reference of the same use and never describe the product (rule 18).
- **Frozen action:** the peak of the moment that opens the clip (the hug at the door, not the walk toward it).
- **Expression:** rules 4 and 34; "n/a" for hands-only or object-only frames and for people seen from behind.
- **Light on her / him / them:** rules 3, 19 and 20.

## B. VIDEO prompt: UGC with native sound (the model's own voices)
```
Style: authentic UGC, TikTok/Reels aesthetic.
No music, natural sound only. <the real sounds of the place>.
Vertical 9:16 video, the camera handheld at chest height, with a little natural handheld sway.
**Start frame:** @Start <<<image ref>>>: the video opens on exactly this picture and carries straight on from it.   (see note)
**Subject:** everyone in frame: a label, an age, one or two details that pick them out.
**Environment:** the authentic-place sentence; what is LEFT / RIGHT / far. Background structure is static.
**Line speak:** the conversation, in order, casual and everyday (rule 35).
**Movement/Action:** one small, purposeful action per person, in order.
**Expression:** each person: an emotion plus a low-key temperament. Nothing dramatic.

<video tail, 1a or 1b> <Visual Style + Camera Style, video version>
Goal: <authentic life> captured like a casual home video — candid, imperfect, realistic, heartfelt and deeply believable.
```
- **Camera line:** "phone" appears only in the tail (rule 38). Name the holder ("handheld by the daughter at
  chest height") only when the holder speaks.
- **Start frame:** write it when the start image rides on `references`, as on Wan 3.0. On a model with a real
  start-frame input, leave the line out: the input already opens on that picture.
- **Subject:** the label is a role (Mom, the son) or a first name that this line defines. People with their
  back to the camera still get a label, an age and a gender: that gives them a voice. Add the camera holder
  only if they speak: "the daughter, who holds the camera, around 25". The details pick people out in the
  start image (reading glasses, an apron, a red sweater); with identity references attached, no face or hair
  (rule 37).
- **Line speak** formats:
  - `<Speaker> asks/answers/tells <addressee> [while <action>]: "line"`
  - an off-screen speaker: `<Label> answers out of camera: "line"`
  - an aside over the top: `While <Label>: "line"`

## B2. VIDEO prompt: single shot (B-roll, or lip-sync to a supplied line)
```
Style: authentic UGC, TikTok/Reels aesthetic.

<Shot size>, <Handheld: natural sway and small drift only | static camera, locked in place | Camera-move exception: ...>.
**Start frame:** ... **Target end frame:** ...                   (optional)
**Motion reference:** <<<TAG YOUR ... REFERENCE VIDEO HERE>>>: what it governs.   (optional)
**Subject:** @tags of who and what is in frame (only people actually in frame).
**Environment:** @Env <<<env ref>>>, or the authentic-place sentence + what is visible.
**Light on her:** ...
**Line speak:** @Woman1: "the script line, verbatim"            (ONLY if on camera and lip-synced)
**Audio:** <<<attach <shot> line audio>>>                       (ONLY with Line speak)
**Movement/Action:** physical, renderable motion. With a line, beat-map it: On "..." she ... On "..." she ...
**Expression:** plain words.

<video tail, 1a or 1b> <Visual Style + Camera Style, video version>
Goal: ...
```
- **Camera:** UGC shots are handheld; the tail's Camera Style assumes a hand on the camera. A static camera
  suits broadcast sets. Any deliberate move is an explicit exception (rule 16).
- **Start frame / Target end frame:** on Wan 3.0 both ride on `references`, each named for its job: "**Start
  frame:** @Start <<<image ref>>>: the video opens on exactly this picture and carries straight on from it.
  **Target end frame:** @End <<<image ref>>>: the picture the shot ends on." Never wire the `first-frame` /
  `last-frame` ports: they block every other reference.
- **Motion reference:** real product footage (skeleton I), or a layout previz clip for the camera path and
  timing. With a video reference, Wan 3.0 does not lip-sync: a lip-synced shot runs without one.
- **Line speak / Audio:** only for a speaker on camera, lip-synced to a supplied recording. B-roll and
  voice-over shots carry no line and no audio slot (SKILL.md §7).

## C. VIDEO prompt (multi-shot, one generation)
```
Style: ...

**N-shot sequence, ~Xs. Hard cuts. <Which shot is lip-synced; which carry voice over picture.>**

**SHOT 1, 0s to 2s. <Framing> on @Env <<<env ref>>>, <camera>.** @Woman1 <<<avatar ref>>>.
**Line speak:** @Woman1: "part 1"     **Audio:** <<<attach ... part 1>>>   (if on camera)
**Movement/Action:** ...

**CUT.**

**SHOT 2, 2s to 4s. ...**
**Line speak (voice over picture):** @Woman1: "part 2"   (no audio slot: edit mapping only)
**Movement/Action:** ...

**Continuity:** the same person, wardrobe and light across shots; what changes and why.
<tail>
```
- Each SHOT says where its light comes from (rule 3), in the SHOT line or in its Movement/Action.
- Tail: all shots UGC → the 1a/1b video tail + Visual Style + Camera Style, then the Goal line. Mixed looks →
  one combined tail naming each shot's look (tails.md §10).

## D. Avatar reference sheet (standalone mode)
```
Style: authentic UGC, TikTok/Reels aesthetic.

Character reference sheet of the same <age>-year-old <woman/man>, <role>, a wide horizontal composition split into two zones, the panels edge to edge on one continuous backdrop, consistent lighting throughout.

**Backdrop in every panel:** a plain off-white painted interior wall with a faint real texture to the paint, with the edge of a large window frame just visible at the left.

The <woman> has these specific features consistently across all panels: <face shape with one small asymmetry, skin + undertone + texture, eyes, brows, nose, lips, resting expression, makeup, build; "an ordinary woman, not a model">.
<The visible problem, if any, mild.>
Her hair is <colour, length, texture, parting>.
LOCKED IDENTITY FEATURES worn in every panel: <jewellery, watch, nails ...>.
She wears the same outfit in every panel: <top; bottoms; shoes>. Plain, solid-colour fabrics throughout.

LEFT ZONE: THREE FULL-BODY STANDING VIEWS: front / strict 90° side profile / back.
RIGHT ZONE: SIX CLOSE-UP PANELS in a 2x3 grid: Panel 1 front neutral · Panel 2 back of head · Panel 3 3/4 · Panel 4 <KEY REGISTER for this script> · Panel 5 <register> · Panel 6 <register>.

**LIGHTING (identical in every panel):** natural daylight from a large window at the left; the left side of her face brighter, the right in soft natural shade; a soft cool bounce off the wall; her shadow falls softly onto the wall to her right. Slightly uneven, brighter near the window.

Framing: left zone tall full-body frames; right zone square shoulders-up frames in a tight 2x3 grid; one wide horizontal sheet. Real reference-photoshoot style, slight natural grain, raw unedited look. **Lock as @Woman1.**
<avatar-sheet tail, tails.md §3>
```
"After" variant: "Using the attached @Woman1 reference sheet, keep the woman exactly as she is and change only
... **Keep identical:** ... **Change to:** ... **Lock as @Woman1-After.**"

## E. Environment plate (standalone mode)
```
Style: authentic UGC, TikTok/Reels aesthetic.

**<WS/MS/CU>.** <Room> seen from <vantage, height>. <LEFT: ...> <RIGHT: ...> <far wall: ...> <floor: ...>. Mundane detail: ... Palette: cool <walls> against honey-toned <floor/wood>, the woods deliberately different. <Window: the view outside readable.> Slight natural grain, raw unedited look. The room is empty and still. **Lock as @Env.**
<environment tail, tails.md §4>
```
Derived angle: "... seen from <new vantage> ... Generate using @Env-A <<<env ref>>> so all fixtures match.
**Lock as @Env-B.**" State what is visible from the new vantage, left/right, near/far.

## F. 3D (medical-textbook)
```
Style: clean 3D medical-textbook illustration.

<With a layout image: Using @<layout ref> <<<image ref>>> as the photo: keep the camera position, the framing, the pose and which muscles are red exactly as they are.>
**Frame/camera:** ...
**Environment:** a plain soft light-grey studio background.
**Object detail:** the structures; muted colours, the parts the line talks about in red; matte and non-luminous; layers attached in their natural position.
<3D tail, tails.md §6>
```
- Show layers with a stepped cutaway, never as floating slabs.
- Labels only when the user asks: short, small dark-grey sans-serif capitals.
- Video: show change through colour and shape (fibres packing or lengthening, a sheet shortening), never
  glow or particles (rule 13).

## G. Hybrid (live action + overlay)
Image: the live-action fields of A, plus **Object detail:** right after Avatars: "composited over the live
footage, a translucent <matte medical-atlas> overlay shows ... locked precisely onto her real <cheek>." Always
give a start frame and a target end frame for any change. Tail: tails.md §7.

## H. Screen recording
"A vertical screen recording of <the camera app in selfie mode | a laptop video call> ..., a flat screen
capture filling the frame." Generic interface only: plain glyphs and round buttons, readable text only where
you specify it; the tail carries the exclusions (no app names, no logos, no device frame). Tail: tails.md §9.

## I. Motion control (product movement)
Describe the person, the place, the light and the subject's own motion only. Put:
```
**Motion reference:** <<<TAG YOUR REAL PRODUCT FOOTAGE HERE>>>: the position, fit and movement of the product follow the reference footage exactly.
```
Then say where the subject's hands are, positively ("Her hands rest on her book throughout."), unless the
reference shows hands on the product. For a face swap: "the face is replaced with @Woman1." The start image is
frame 0 of the same footage, edited with A3 (rule 27). On Wan 3.0 the footage rides on `video-reference`,
which doubles the price per second.
