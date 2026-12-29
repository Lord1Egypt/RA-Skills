# Social formats

Format contracts live in `config/formats.json`. This guide explains how to write them. Platform profiles live in `channels.md` and `config/channels.json`.

## Caption

Hard contract: 20 to 2200 characters, 0 to 3 hashtags, plain text with no Markdown headings.

A caption is the text around an image, carousel, video, or link. It adds what the asset cannot show; it does not describe the picture.

- Open with one concrete event, number, admission, or consequence. The first line must work before "see more".
- Keep one idea. In a professional caption, one short paragraph is often enough. In a personal caption, keep the writer's line breaks and punchlines.
- Put the strongest proof or detail in the caption. If the asset carries the detail, leave one reason to open it.
- Keep a specific seller or organizer promise (`clean and folded`, `bersih dan rapi`, a warm closer) if it is true and supplied.
- Hashtags: 0 to 3, spelled correctly and about the topic. In an edit, keep the author's hashtags unless asked to remove them. Add none the author did not use.
- Ask one question only when a specific reader could answer it. Drop `Setuju?`, `Agree?`, `Thoughts?`, and comment-for-file bait.

Weak: "Excited to share our amazing repair event! What do you think? #Repair #Community #Sustainability #DIY"
Better: "Nine of the 13 items brought to Saturday's repair morning left working. The four that did not needed a part or a tool we did not have. Next session: 4 April, same hall."

## Thread

Hard contract: 2 to 15 parts separated by a line containing only three hyphens; each part 280 characters or fewer.

- Part 1 carries the concrete point, event, or number. Never open with "A thread:" or a table of contents.
- Every part must make sense when shared alone. No part should begin with "This" pointing to a previous part the reader cannot see.
- Use the order of tension: point, evidence, consequence, limit, next step or specific question.
- Each part ends because the next part adds something, not because of a cliffhanger.
- Cut "let that sink in", "a thread", numbered filler, and generic closing questions.
- For channels with longer posts (Threads, LinkedIn), write separate posts instead of reusing X's three-hyphen splits.

## Carousel

Hard contract: 3 to 12 slides separated by a line containing only three hyphens; slide 1 is 200 characters or fewer; every slide is 600 characters or fewer.

- Slide 1 states one finding or hook in plain words. About 12 words is a good target. Do not write "Swipe".
- Slide 2 gives a reason to continue: a tension, consequence, or question created by slide 1.
- One idea per slide. Headings make a claim, not a label.
- Put the source on the slide that uses the number.
- A useful deck order: finding, why it matters, evidence or step, detail, proof, limit, takeaway or invitation.
- Avoid a repeated layout of "title, three bullets, icon" on every slide. Vary the form when visual production follows: full photo, number, chart, document excerpt, quote, comparison, or closing question.
- In the text file, keep only the words that will appear on the slides. Put visual direction in comments or the brief, not in the slide copy.
- The last slide is a takeaway worth saving or one specific invitation. Do not repeat the caption.

## Script

Hard contract: required sections `## Hook`, `## Body`, `## CTA` (Indonesian: `## Pembuka`, `## Isi`, `## Penutup`); 40 to 450 spoken words in total; hook up to 45 words, body 25 to 340, CTA up to 45. Write visual notes in square brackets; they are excluded from spoken word counts.

- Pick the duration from the content. One idea with one proof often fits 30 to 60 seconds. Research with several parts can run 90 to 180 seconds. Do not exceed three minutes unless the user asks.
- Estimate duration from words: English speech is roughly 140 to 150 words per minute; Indonesian roughly 120 to 130. Measure the real audio before claiming a duration.
- Hook (first one to three seconds): an event or number that makes the right viewer stop. Spoken hook and visual hook complement each other; the on-screen text is not a transcript of the voiceover.
- Body: one problem, one mechanism, one proof, one limit. One sentence per breath. Write numbers and abbreviations the way the voice should read them (`two million`, `E-H-R`) while on-screen text keeps digits.
- CTA: a next step or a specific invitation. No "like and subscribe" filler unless the brand genuinely asks for it.
- The piece must still make sense muted (through visuals and captions) and with eyes closed (through the voice).
- Subtitle notes: at most two lines per cue, around 32 to 42 characters per line for vertical video, at most about 17 characters per second, at least one second on screen, never splitting a name or number from its unit. Use `node tools/subtitles.mjs check <file.srt|file.vtt>` for timing, line length, and reading speed; use `not-just-x` only for prose.

## Second pass for social formats

- Caption: does the opening work alone? Is every fact, date, price, link, and condition still there? Is a joke, sign-off, or punchline lost?
- Thread: is every part under the limit and standalone? Is the thread boilerplate gone?
- Carousel: does slide 1 state a finding? Does each slide use the one before it? Is every number sourced on its slide?
- Script: can you read it aloud without stumbling? Does the first second show something? Do spoken and visual tracks add different information?
