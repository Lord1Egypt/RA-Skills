# Tails: copy verbatim

A tail is the quality paragraph that closes a prompt. Paste the matching tail at the very end of every image
AND video prompt, word for word. Never abbreviate it, never write "(tail as above)", never retype one from
memory: copy it from this file.

## Permitted edits (the only ones)
- **Bracketed words:** the light source and the clipping element, e.g. "[, the sky clipping a little]" or
  "[the window]" (the big window, the sky, the garden doors, the street through the door ...).
- **Skin in a UGC-realistic shot:** where the hybrid tail (§7) or the UGC part of a combined tail (§10)
  closes a UGC-realistic shot, its skin phrase becomes "Real unretouched skin, natural and matte." (SKILL.md
  rule 23). Every other word stays.
- **No text on medical looks:** "No text, no labels." may close a medical-textbook tail (§6, §7) when the
  frame must carry no text. That phrase goes nowhere else in a prompt.

## 1. UGC tails: the default for every UGC image and video prompt
Every UGC prompt opens with `Style: authentic UGC, TikTok/Reels aesthetic.` and closes, in this order, with:
1. the camera tail, 1a (back camera) or 1b (front camera), in its image or video version;
2. Visual Style + Camera Style (§2), image or video version, in the same paragraph;
3. the Goal line (§2) on its own line.

What the words do: "neutral white balance" keeps a yellow cast out; the skin sentence leaves out "pores"
(over-rendered skin) and "shine". Watch "slightly missed autofocus" in renders: if a frame reads as blurred,
tell the user and propose dropping that phrase for the project.

### 1a. Back camera (filmed by someone, propped, or the holder's own view)

Image prompts:
A still from a casual unposed video taken quickly on an iPhone 13 back camera, wide phone lens with mild edge distortion. Framing slightly off-centre, level, camera not tilted. Slightly uneven exposure, low, natural contrast. Natural, slightly muted colour, neutral white balance. Fine sensor noise, slightly missed autofocus, minor JPEG artefacts. Real unretouched skin, natural and matte. Raw — no filter, no color grade, no staging, no beauty filter, no smoothing, no HDR. Everything sharp and clearly visible, edge to edge.

Video prompts:
Casual unposed video taken quickly on an iPhone 13 back camera, wide phone lens with mild edge distortion. Framing slightly off-centre, level, camera not tilted. Slightly uneven exposure, low, natural contrast. Natural, slightly muted colour, neutral white balance. Fine sensor noise, slightly missed autofocus, minor JPEG artefacts. Real unretouched skin, natural and matte. Raw — no filter, no color grade, no staging, no beauty filter, no smoothing, no HDR. Everything sharp and clearly visible, edge to edge.

### 1b. Front camera (selfie)

Image prompts:
A still from a casual unposed selfie video taken quickly on an iPhone 13 front camera. Framing slightly off-centre, level, camera not tilted. Slightly uneven exposure[, the sky clipping a little], low, natural contrast. Natural, slightly muted colour, neutral white balance. Fine sensor noise, slightly missed autofocus, minor JPEG artefacts. Real unretouched skin, natural and matte. Raw — no filter, no color grade, no staging, no beauty filter, no smoothing, no HDR. Everything sharp and clearly visible, edge to edge.

Video prompts:
Casual unposed selfie video taken quickly on an iPhone 13 front camera. Framing slightly off-centre, level, camera not tilted. Slightly uneven exposure[, the sky clipping a little], low, natural contrast. Natural, slightly muted colour, neutral white balance. Fine sensor noise, slightly missed autofocus, minor JPEG artefacts. Real unretouched skin, natural and matte. Raw — no filter, no color grade, no staging, no beauty filter, no smoothing, no HDR. Everything sharp and clearly visible, edge to edge.

Notes:
- "[, the sky clipping a little]" is only for outdoor selfies with the sky in frame. Indoors, leave it out: a
  clipping window puts a light spot on the face.
- For a selfie photo rather than a video frame, begin with "Casual unposed selfie taken quickly on an iPhone
  13 front camera."

### 1c. Mirror selfie (SKILL.md rule 9)
The back camera films the mirror. Open the tail with this sentence, then continue with tail 1a (image or video
version) word for word:

A real mirror selfie: she holds her phone up at chest height, the phone in a plain case showing in the mirror, her other hand busy.

## 2. Visual Style, Camera Style and the Goal line
Visual Style + Camera Style follow the 1a/1b tail in the same paragraph.

Video prompts:
Visual Style: Ultra-realistic documentary realism. Genuine candid behavior. Natural body language. Unscripted slice-of-life feeling. Strong environmental authenticity. Rich real-world details and believable human motion. Camera Style: iPhone 13 back camera, a family member casually recording everyday moments. Natural handheld shake, imperfect framing, autofocus that hunts for a moment when the camera moves in close, exposure shifting when the camera moves between brighter and darker areas, occasional motion blur in quick swings, subtle rolling shutter, mild compression artefacts, soft contrast, slight sensor noise. No stabilization. No cinematic camera moves. No modern color grading.

Image prompts:
Visual Style: Ultra-realistic documentary realism. Genuine candid behavior. Natural body language. Unscripted slice-of-life feeling. Strong environmental authenticity. Rich real-world details and believable human motion. Camera Style: iPhone 13 back camera, a family member casually recording everyday moments. Imperfect framing, slightly missed autofocus, mild compression artefacts, soft contrast, slight sensor noise. No cinematic framing. No modern color grading.

The Goal line closes the prompt, written for the script:
```
Goal: <authentic life> captured like a casual home video — candid, imperfect, realistic, heartfelt and deeply believable.
```
Example: "Goal: An authentic family weekend morning captured like a casual home video — candid, imperfect,
realistic, heartfelt and deeply believable." Keep "heartfelt"; never "warm" (SKILL.md rule 20).

The Environment field of the same prompt opens with the matching authentic-place sentence
(`prompt-skeletons.md`, skeleton A):
```
Authentic <place> during <time>. <8-12 concrete everyday details>, <atmosphere>.
```
Example: "Authentic small city apartment on a rainy Sunday morning. A narrow open-plan living room, a grey
two-seat sofa with a knitted throw, a low pine coffee table with two mugs and a tangled charger cable, pale painted
floorboards, a tall plant by the window, a drying rack with laundry, a bike leaning in the hall, rain on the
glass, quiet weekend atmosphere."

## 3. Avatar reference sheet (standalone mode; the companion skill builds no sheets)
Casual photo taken on an iPhone back camera by a window, natural daylight only. Fine sensor noise, natural colour, slightly uneven exposure. Everything sharp, edge to edge — no beauty filter, no smoothing, no HDR.

## 4. Environment plate (empty room; standalone mode)
Casual unposed snapshot taken quickly on an iPhone back camera, wide phone lens with mild edge distortion. Framing slightly off-centre, level, camera not tilted. Natural daylight only, from [the window]. Slightly uneven exposure, [the window] clipping a little. Natural, slightly muted colour. Fine sensor noise, minor JPEG artefacts. Everything sharp, edge to edge — no beauty filter, no smoothing, no HDR.

(Evening plates replace the daylight sentence with: "The bedside lamp with a white linen shade is the main
light, the dusk window cool behind.")

## 5. Broadcast studio (morning-TV sets)
Shot on a professional broadcast studio camera — clean high-definition television image, accurate natural colour, soft even broadcast lighting from overhead studio fixtures with gentle falloff, the set's amber practical panels glowing behind, deep focus with the set fully readable, fine natural detail. Real unretouched skin texture with visible pores. The look of a live morning television feed, no cinematic grading.

## 6. 3D medical-textbook
Clean 3D medical-textbook illustration — precise anatomy, smooth matte surfaces, soft even diagram lighting, muted clinical palette, low overall contrast with no deep blacks. The look of a modern medical atlas. Everything sharp, edge to edge.

Variant for a stylised full figure with one highlighted muscle:
Clean 3D medical-textbook illustration — stylised anatomical figure rather than photoreal skin, precise anatomy, smooth matte surfaces, soft even diagram lighting, muted clinical palette with the red muscle as the only strong colour, low overall contrast with no deep blacks. No text, no labels. Everything sharp, edge to edge.

## 7. Hybrid: live footage + medical overlay
Casual unposed snapshot taken quickly on an iPhone back camera, wide phone lens with mild edge distortion. Framing slightly off-centre, level, camera not tilted. Slightly uneven exposure. Natural, slightly muted colour. Fine sensor noise, slightly missed autofocus, minor JPEG artefacts. Real unretouched skin with visible pores, slight shine, uneven tone. The overlay in clean medical-textbook illustration style — matte surfaces, muted clinical palette, soft even shading, low contrast. Everything sharp, edge to edge — no beauty filter, no smoothing, no HDR.

## 8. Clinical record photo (before/after stills)
Use only where the brand rules allow before/after pictures; most paid-social policies do not.

Natural, realistic photograph in soft natural daylight. Natural colour, fine detail, real unretouched skin with visible pores and natural texture. Everything sharp, edge to edge — no beauty filter, no smoothing, no HDR.

## 9. Screen recording
Real phone screen-recording look — natural window light on her face in the camera preview, front-camera softness, motion blur during fast movement, fine noise, faint compression artefacts. No text, no app names, no brand logos and no device frame at any point. Everything sharp, edge to edge otherwise — no beauty filter, no smoothing, no HDR.

## 10. Mixed-style multi-shot clips
End with one combined tail that names which shots get which look, e.g.:

"Shot 1 on a professional broadcast studio camera — clean high-definition television image, soft even broadcast lighting, the amber panels glowing behind, deep focus, real unretouched skin texture. Shot 2 a casual unposed snapshot taken quickly on an iPhone back camera, wide phone lens with mild edge distortion, slightly uneven exposure, natural slightly muted colour, fine sensor noise, minor JPEG artefacts, real unretouched skin with visible pores. Everything sharp, edge to edge throughout — no beauty filter, no smoothing, no HDR."

In a UGC-realistic clip, the UGC part takes the skin edit above ("real unretouched skin, natural and matte").
When every shot of a multi-shot clip is UGC, use the 1a/1b video tail + Visual Style + Camera Style + the Goal
line instead.

## Style opening lines (first line of every prompt)
- `Style: authentic UGC, TikTok/Reels aesthetic.`
- `Style: live morning television broadcast.`
- `Style: clean 3D medical-textbook illustration.`
- `Style: authentic UGC, TikTok/Reels aesthetic, with a medical-textbook anatomical overlay.`
- `Style: natural clinical photography with a medical-textbook anatomical overlay.`
