# Prompt guide

The prompt decides whether this paid call is worth it. Before writing, be clear about three things: what is in the frame, how the camera moves, and what the viewer hears. Seedance 2.6 generates sound by default, so write the sound into the prompt as well.

## The structure of a prompt

Write in the order "scene and subject → action and change → camera → light and mood → sound", in complete sentences, not a pile of keywords. Example:

```text
A small bakery in the early morning. The camera moves from the street through the open shop door and pushes in on a tray of freshly baked croissants. Steam rises, and the pastry crust glows in the warm light. Sound: the oven door, a faint crackle of crust, a quiet street outside.
```

- **Subject and scene**: who, where, and at what time. For specific objects, state color, material, and quantity.
- **Action**: what changes during the video. Keep the main action to one or two things, not a whole plot.
- **Camera**: push in, pull out, pan, truck, follow, locked-off shot, high angle, low angle… write "how the camera moves", not "a cool shot".
- **Light and mood**: warm light, backlight, neon, overcast, dusk, etc. — write them straight into the sentences.
- **Sound**: start with "Sound:" and list voices, ambient sound, and specific effects; when no sound is wanted, add `--no-audio` instead of writing "silent" in the prompt and forgetting to turn the audio track off.
- **On-screen text**: when a sign or caption should show specific words, put the exact words in quotes.

Do not write quality adjectives such as "4K", "ultra HD", "masterpiece", or "cinematic" in the prompt — resolution is set by `--resolution`; describe only the content of the frame.

## How to write for each route

### Text to video `generate`

The most free-form route, and the easiest to leave empty. Cover all three of "camera", "subject action", and "sound", and leave the rest to the model. To pin down a style, use a concrete reference (a type of photography style, a lighting condition) instead of abstract adjectives.

### Image to video `animate`

The image already fixes the opening frame; the prompt only says **what moves and how the camera moves** — do not describe the image again. State the direction and speed of the subject's action and any change of expression; either keep the camera still or describe only one camera movement.

### First and last frame `frames`

The prompt says **what happens between the two frames**: the in-between process, the transition, the pacing. When the two frames differ a lot, use 2–3 sentences to explain the intermediate states.

### Reference to video `reference`

Reference media by number, with numbering restarting at 1 for each category: `@Image1`, `@Image2`, …, `@Video1`, …, `@Audio1`, … (in Chinese prompts the Chinese forms `@图片1`, `@视频1`, `@音频1` mean the same thing).

- Give each item one clear job in the prompt: "the woman in @Image1", "the kettle from @Image2", "the camera moves like @Video1", "the pacing follows @Audio1".
- Always point to media with the `@` number; do not say "the first picture" or "that video".
- The prompt describes **generating new footage**. Do not use words like "edit", "delete", "replace", "extend", or "continue" on the reference route — they are read as editing or extension intent and cause a task type mismatch (see [Errors and recovery](errors-and-recovery.md)).
- With images only, you can also write complete sentences like text-to-video, just phrasing the subject as "the … in @Image1".
- Reference media is limited to 30 images, 10 videos, and 10 audio clips; the more media you pass, the more clearly the prompt must assign each item a role — leave no item unnamed.

### Video editing `edit`

The source video is `@Video1`; extra images, videos, and audio continue numbering within their categories (extra images start at `@Image1`, extra videos at `@Video2`).

- Start the prompt with "Edit the video:" or "Replace the … in @Video1", and **include an editing verb** such as "edit", "delete", or "replace".
- State **what to change** and **what to keep**: "Replace the coat in @Video1 with the red coat from @Image1. Keep the person, action, background, and camera unchanged."
- Change one thing per edit. To change several things, do several edits, or list the changes explicitly.
- The output duration follows the source video; no duration needs to be written.

### Video extension `extend`

The source video is `@Video1`. The prompt states the direction and what happens next, and **must include an extension verb** such as "extend forward", "extend backward", or "continue".

```text
Extend @Video1 forward: the boat reaches the island. Passengers step onto the beach, look up at the lighthouse, and the lighthouse lights up.
```

"Extend forward" adds content before the start of the source video; "extend backward" continues after its end. Do not introduce too many new characters in the extension — carry on the subjects, setting, and light already in the source video.

## Videos longer than 10 seconds: write a shot list first

Seedance 2.6 generates up to 30 seconds per call. For anything longer than 10 seconds, give a shot list with seconds before paying so the user can revise the story first:

```text
0–5 s:    Exterior of a small bakery. The camera pushes from the street through the open shop door.
5–12 s:   Push in on the counter; the croissants are just out of the oven, steam rising.
12–20 s:  The clerk hands a bag of croissants to a customer; the two exchange a few words.
20–30 s:  Pull back to the doorway; the customer steps out into the morning-lit street.
```

Once the shot list is confirmed, each segment can be rewritten into full sentences and merged into the final prompt; if the story exceeds 30 seconds, split it into several videos by the shot list, each within 30 seconds, and bridge them with the last frame (see [Tasks and results](tasks-and-results.md)).

## Checklist when writing a prompt

- [ ] Non-empty prompt (required on every route)
- [ ] Has a subject, an action, and a camera
- [ ] Wrote "Sound: …" when sound is wanted; added `--no-audio` when it is not
- [ ] Every reference item is pointed to with `@CategoryNumber`; no item is left unnamed
- [ ] Editing uses "edit / delete / replace"; extension uses "extend forward / extend backward / continue"; the reference route uses none of these
- [ ] Has a shot list when longer than 10 seconds
