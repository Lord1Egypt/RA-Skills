# Aniwaffle TTS Script & Voice Tagging Reference

Use this guide when writing new scripts for Aniwaffle Text to Speech or adding inline performance tags to existing lines (Playground, HTTP `POST /v1/tts`, WebSocket `/v1/tts/stream`, jobs `/v1/tts/jobs`, or `aniwaffle tts generate`).

## Models

| Model ID | Name | Channels | Output formats | Supported tags |
| --- | --- | --- | --- | --- |
| `waffle:0.1-preview` | Waffle Mono 0.1 Preview (default) | 1 | `pcm_24000`, `pcm_44100`, `pcm_48000`, `aac_44100_128` | Emotion, delivery, human sounds |
| `waffle:0.1-flash-preview` | Waffle Mono 0.1 Flash Preview | 1 | `pcm_24000`, `pcm_44100`, `pcm_48000`, `aac_44100_128` | Emotion, delivery, human sounds (more restrained emotion) |
| `waffle:0.1-stereo-preview` | Waffle Stereo 0.1 Preview | 2 | `pcm_24000`, `pcm_44100`, `pcm_48000` | Position, emotion, delivery, human sounds |

---

## Allowed Tags (Closed Vocabulary)

Use **only** the lowercase tags listed below. Any unknown tag is rejected (`400 invalid_request`).

### 1. Position spans — `<tag>…</tag>` (Waffle Stereo only)

Rejected on Mono models.

| Tag | Placement |
| --- | --- |
| `<center>…</center>` | In front of the listener, balanced between both channels. |
| `<left:near>…</left:near>` | Close to the listener's left ear. |
| `<left:far>…</left:far>` | At a distance on the left. |
| `<right:near>…</right:near>` | Close to the listener's right ear. |
| `<right:far>…</right:far>` | At a distance on the right. |

### 2. Emotion spans — `<tag>…</tag>`

Wrap whole sentences or clauses spoken with that feeling. Unwrapped words are spoken neutrally.

| Tag | Meaning & nuance |
| --- | --- |
| `<happy>…</happy>` | Audible joy, delight, or excitement (not merely a polite or friendly tone). |
| `<sad>…</sad>` | Sorrow, disappointment, or low spirits. |
| `<angry>…</angry>` | Anger, from irritation to rage. |
| `<afraid>…</afraid>` | Fear, worry, or nervousness. |
| `<disgusted>…</disgusted>` | Revulsion or distaste. |
| `<surprised>…</surprised>` | Astonishment, like "Oh!" or "Wow!" / 「えっ！」「わあ！」. |
| `<embarrassed>…</embarrassed>` | Flustered, shy, or self-conscious. |
| `<aroused>…</aroused>`* | Sexual arousal or openly seductive enticement (**adult access only**). |

### 3. Delivery spans — `<tag>…</tag>`

Wrap only the specific words spoken quietly or loudly.

| Tag | Meaning |
| --- | --- |
| `<whispering>…</whispering>` | Very soft and breathy, with almost no voice. |
| `<shouting>…</shouting>` | Loud and forceful, like calling out or screaming. |

### 4. Human sounds — `[tag]` (single cue, never paired)

Inserted at the point where the sound is heard. Never close them.

| Tag | Meaning |
| --- | --- |
| `[sighing]` | A long, audible breath out. |
| `[gasping]` | A sudden, sharp breath in. |
| `[sniffing]` | A short sniff or sniffle. |
| `[laughing]` | Real laughter: a chuckle, giggle, or laugh. |
| `[groaning]` | A wordless groan, moan, or grunt. |
| `[crying]` | Sobbing or whimpering. |
| `[coughing]` | A cough or clearing the throat. |
| `[panting]`* | Quick, rhythmic breathing, as if out of breath (**adult access only**). |
| `[licking]`* | Wet mouth sounds: a kiss, lick, or suck (**adult access only**). |

> **\* Adult tags (`<aroused>`, `[panting]`, `[licking]`):** Do **not** use these unless the user explicitly requests adult audio and has adult audio enabled on their workspace. Otherwise Playground and the API reject the script.

---

## Hard Syntax & Runtime Rules

1. **Paired vs. bracket syntax is strict:**
   - Position, emotion, and delivery are **always paired** `<tag>…</tag>`. Writing `[happy] Hi` or `[left:near]` is rejected.
   - Human sounds are **always single brackets** `[sound]`. Writing `<laughing>…</laughing>` is rejected.
2. **Nest in one fixed order (outside → inside):**
   `position` → `emotion` → `delivery` → spoken words / `[sound]`
   - Valid: `<left:near><happy><whispering>内緒だよ。</whispering></happy></left:near>`
   - Invalid: `<whispering><happy>…</happy></whispering>` (wrong order — rejected).
3. **One span per layer, never crossing:**
   - Close an emotion before opening another emotion. Never nest two tags from the same group (e.g., `<happy><surprised>…</surprised></happy>` is rejected).
   - Never cross spans (`<sad><whispering>…</sad></whispering>` is rejected).
4. **Never float a `[sound]` between two closed spans:**
   - A `[sound]` sitting alone between `</…>` and `<…>` with no words next to it can render **silent**.
   - Put `[sound]` **inside** an active span next to spoken words (or next to untagged spoken words).
   - Bad: `<sad>もう無理…</sad> [sighing] <sad>少し休もう。</sad>`
   - Good: `<sad>もう無理… [sighing] 少し休もう。</sad>`
5. **Do not double up on written vocalizations:**
   - If the line already spells out a laugh, breath, or vocal sound in text (e.g., `はぁ`, `ふふ`, `くすっ`, `えへへ`, `哈哈`, `haha`, `mmh`), the model voices it directly from the text. Leave it as written and **do not** add a redundant `[laughing]` / `[sighing]` for the same sound.
   - Insert `[sound]` only where no sound word is written.
6. **Escape literal control characters:**
   - Escape literal `[`, `<`, or `\` with a backslash (`\[`, `\<`, `\\`). In JSON strings, escape the backslash too: `"Press \\[Enter\\]"`.
7. **Streaming & length limits:**
   - On `/v1/tts/stream`, close every open paired span before sending `flush` or `stop`.
   - Total request length is up to **500 characters** before a workspace's first top-up, and up to **20,000 characters** after. Split longer scripts into natural scene or paragraph chunks.

---

## Directing Craft (How to Make Scripts Sound Acted, Not Read)

- **Preserve text when asked to tag an existing script:** If the user supplies finished dialogue and asks you to add tags, insert tags only — do not rewrite, translate, reorder, or drop their words or punctuation unless they ask for script edits.
- **Pair tags with expressive wording and punctuation:** Waffle models read the words and punctuation (`!`, `?`, `?!`, `...` / `！`, `？`, `！？`, `…`), not only the tags.
  - `勝った。` → `<happy>勝った！！</happy>`
  - `本当。` → `<surprised>本当？！</surprised>`
  - `大丈夫。` → `<sad>大丈夫…</sad>`
- **Use restraint:** Leave neutral narration or matter-of-fact lines untagged. Tag changes in feeling, delivery, or position rather than forcing a tag on every clause.
- **Place human sounds at natural beats:** Put `[laughing]`, `[sighing]`, or `[gasping]` at sentence or clause boundaries — never in the middle of a word.
- **For Waffle Stereo scripts:**
  - Wrap the whole script in position spans so every line has an explicit place in the stereo field.
  - Use `far` as well as `near` to create depth on headphones (e.g., calling from `<left:far>`, stepping closer to `<left:near>`, moving around to `<right:near>`).
  - Move the speaker when the scene gives a reason, not on every sentence. Prefer left/right over `<center>` unless the speaker is squarely in front of the listener.
- **Voice sensitivity:** Tag intensity varies by voice. Remind the user to audition the script with their target voice and adjust punctuation or tag density if an effect feels too subtle or too strong.

---

## Examples

### Japanese (Mono)

```text
<happy>来てくれて本当にうれしい！</happy> [laughing] こっちに来て。<whispering>秘密を教えてあげるね。</whispering>
```

```text
<afraid><whispering>……今の音、聞こえた？</whispering></afraid> <surprised>[gasping] 誰かそこにいるの？！</surprised>
```

### Japanese (Stereo)

```text
<left:far>おーい、ここにいるの？</left:far> <left:near><happy><whispering>見つけた。[laughing] 驚いた？</whispering></happy></left:near> <right:near><embarrassed>……ちょっと、近すぎたかな。</embarrassed></right:near>
```

### English (Mono & Stereo)

```text
<sad>I waited all day for you to call.</sad> <surprised>And then you just showed up at my door!</surprised>
```

```text
<right:far>Hey, don't move—stay right where you are.</right:far> <right:near><afraid><whispering>[gasping] Did you hear that?</whispering></afraid></right:near>
```

### Common Mistakes to Avoid

| Mistake | Why it fails | Fix |
| --- | --- | --- |
| `[happy] やった！` | Emotions must be paired `<tag>…</tag>`. | `<happy>やった！</happy>` |
| `<whispering><afraid>静かにして…</afraid></whispering>` | Wrong nesting order (delivery outside emotion). | `<afraid><whispering>静かにして…</whispering></afraid>` |
| `<happy><surprised>すごい！</surprised></happy>` | Two emotions nested together. | `<surprised>すごい！</surprised>` |
| `<sad>疲れた。</sad> [sighing] <sad>寝よう。</sad>` | Floating `[sound]` between two closed spans can render silent. | `<sad>疲れた。[sighing] 寝よう。</sad>` |
| `[sighing] はぁ、疲れた。` | Redundant `[sighing]` when `はぁ` is already written. | `<sad>はぁ、疲れた。</sad>` or `<sad>[sighing] 疲れた。</sad>` |
| `<left:near>Hi</left:near>` on Waffle Mono | Position tags require `waffle:0.1-stereo-preview`. | Remove position tags or switch model to Waffle Stereo. |

---

## Pre-Output Checklist

Before returning a tagged script to the user, verify:

- [ ] Every tag is in the closed vocabulary above (exact lowercase spelling).
- [ ] Every position, emotion, and delivery tag is properly opened and closed (`<tag>…</tag>`), with no crossing spans.
- [ ] Nesting order is strictly `position` → `emotion` → `delivery`, at most one per layer.
- [ ] Every human sound uses `[sound]` (never `<sound>…</sound>`), never sits floating between two closed spans, and does not duplicate a written sound word (`はぁ`, `哈哈`, etc.).
- [ ] Position tags appear **only** if the user asked for Waffle Stereo.
- [ ] Adult tags (`<aroused>`, `[panting]`, `[licking]`) appear **only** if explicitly requested by the user.
- [ ] If tagging user-supplied text, no spoken words were altered or dropped.
