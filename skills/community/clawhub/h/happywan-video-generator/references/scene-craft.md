# Scene craft

## Writing a prompt

Write in plain sentences, in this order, in the same language the user is using:

1. **Place and time** — where, when, and what the light is like.
2. **Who or what** — one subject, plus two or three details that must be right.
3. **What happens** — one action every few seconds, with a start and an end.
4. **Camera** — one movement: push in, pull out, follow, orbit, rise, or stay still.
5. **Sound** — what is heard, and when.

Describe what should be seen. "A quiet street" works; "no cars, no people" often brings cars and people in instead.

A five-second example:

```text
A noodle shop on a rainy night corner. The cook in a white apron lifts noodles from a steaming pot, and the steam glows under red lanterns. The camera pushes in slowly from the street toward the bowl. Sound: rain on the awning, a gentle bubbling from the pot, and the soft clink of the bowl set down on the counter.
```

## Match the story to the length

| Length | What fits |
|---|---|
| 2–5 seconds | One action, one camera move |
| 6–10 seconds | One setup and one payoff |
| 11–20 seconds | Three beats, two or three shots |
| 21–45 seconds | A small story in four to seven shots |

For anything longer than 10 seconds, first write a shot list for the user:

```text
0–6 s    Wide shot. Dawn over a tea hill, mist drifting between the rows of tea bushes.
6–14 s   Close shot. Two hands pick one bud and two leaves; the bamboo basket slowly fills.
14–24 s  Indoors. Tea leaves turn in a hot wok; the tea maker lifts one leaf to inspect it.
24–36 s  Tea table. Hot water is poured, the leaves unfurl, steam rises.
36–45 s  Wide shot. A guest drinks tea by the window, the tea hill behind them.
Sound    Birdsong first, then the wok and firewood, then pouring water; a string melody throughout.
```

Then write the shot list into the prompt with numbered shots and seconds. Every time the same person or product appears, repeat the same short description ("the young woman in the yellow raincoat") so it stays consistent. Leave the last two or three seconds for a held final image, for a clean ending that is easy to extend.

## Sound and speech

- Name two or three sounds, with one tied to an action: "a bell rings as the door opens".
- For music, describe the mood, tempo, and lead instrument — not song titles or artist names.
- For dialogue, write the exact line, who says it, and how: `The chef says quietly: "Give it ten more minutes."` Allow about two or three words per second in English (or about two or three characters per second in Chinese), and have only one person speak per shot.
- Long narration, or lip-sync strictly matched to a recording, is outside this skill (HappyWan does not accept lip-sync driving audio).

## Directing reference media

Number the media by type and order, and give each one a clear job:

```text
Image 1 is the product bottle: keep its shape, label, and amber color.
Image 2 sets the light and color tone of the room.
Video 1 provides only the camera movement.
Audio 1 sets the pacing of the edit.
```

Media without a job makes the result messy — leave it out. A few good pieces of media beat a pile of similar ones.

Do not use someone else's face, voice, or brand without the user's authorization. When reference media contains a recognizable person, ask whether the user has their consent.

## Directing edits

Change one thing at a time, then say what to keep:

```text
Change the overcast sky to a clear sunset. Keep the person, action, buildings, and camera exactly as they are.
```

Good for editing: clothes, colors, weather, time of day, background, adding or removing an object, art style, or film look. To change the action itself, generate a new video instead.

## Directing extensions

Start from the last thing seen at the end of the source video, and describe only what belongs to the new part; keep the same light and place, and let the action continue in the same direction.

## Choosing the aspect ratio

`9:16` for mobile feeds, `16:9` for web and TV, `1:1` for square posts, `3:4` and `4:3` for product and editorial-style frames, `21:9` for cinematic widescreen.

For text that must appear in the frame, put the exact words in quotes and keep it short; check the result word by word. Prices, logos, and long captions are safer to add later in the user's editor — leave room for them in the prompt.
