# Slide decks

Use when: slide decks, pitch decks, talk slides, title and closing slides, and speaker notes.

A slide is read from across a room or on a small screen while someone talks. Put one point where the eye lands first, then only the words the speaker cannot say faster than the audience can read.

## Specific checks
- One idea per slide. Make the title state the point ("Revenue rose from Rp3.4bn to Rp4.0bn in Q3"), not a topic label ("Q3 update"). If a slide carries two ideas, split it.
- Keep the slide short: three to five lines at most, one line per item, each line a phrase the eye can catch. A single number or sentence is a fine slide. Move the explanation, caveats and transitions into speaker notes.
- Keep every number, date, name, price, unit, quote and source from the notes exact. Do not invent a metric, customer, logo, case study, quote or cause; if a figure is missing, use `[fill in: Q3 margin]` or cut the claim.
- Order the deck for the room: what the audience must decide or learn, the situation, the evidence, the implication, then the ask or next step. Keep an agenda slide only if it helps a long deck; short talks do not need one.
- Put the ask on its own slide with the owner and the date ("Decision: approve the Q4 stock budget on 14 October"). Do not hide the request in the appendix or the last bullet of a dense slide.
- Speaker notes are for the speaker: full sentences, what to stress, the bridge to the next slide and the source. Do not paste the slide's lines into the notes; do not make the speaker read the slide aloud.
- Mark visual and demo slots in square brackets, for example `[chart: quarterly revenue, Q2 and Q3]` or `[demo: checkout at 3G speed]`. Never invent the chart's data inside the placeholder. Write alt text for a finished image or chart with [alt-text.md](../ux/alt-text.md).
- Titles and lines stay in sentence case. Cut all-caps paragraphs, an emoji on every bullet and stacked buzzwords ("synergy", "best-in-class", "game-changing", "leveraging"). A decimal or a currency does not become a flourish.
- End on the decision, the next step or a real contact. "Thank you!" or "Any questions?" alone is not a closing slide; if the deck needs a contact slide, put a person and a working address or number from the notes.
- For spoken delivery, cadence and stage cues, see [speech.md](speech.md); for on-slide type sizes and spacing, see [formatting.md](../../formatting.md).
- With Node, `node scripts/slides.mjs deck.md` checks a Markdown deck separated by `---` lines: a first heading is the slide title, a `Notes:` or `Catatan:` paragraph is ignored as speaker notes, and a fenced code block counts as one line. It flags slides over five lines, titles over about 80 characters, lines over about 20 words, stacked buzzwords, all-caps lines, emoji on every bullet, stock closers such as "Thank you!" and placeholder or unsourced claims, with `--json`, `--redact` and `--fail`. It checks slide text from the Markdown alone; it does not render slides or judge whether the facts are true.

## Avoid
- A paragraph pasted onto a slide, 20-word bullets, or six bullets that each hide a second sentence.
- The same generic deck skeleton on every talk ("Introduction, Background, Methodology, Results, Discussion, Conclusion") when the story is simpler.
- "Thank you!", "Questions?", "Let's dive in", "In today's fast-paced world", "Our journey" as headings or closers.
- Placeholder people, logos, testimonials, statistics or case studies ("John Doe", "$X million", "studies show") presented as real.
- Reading the slide aloud in speaker notes instead of saying what the numbers mean and what happens next.

## Examples

**Decision slide, English**

> Before: "Q3 Performance Update — Our Journey" with bullets "We leveraged cross-team synergies and best-in-class processes to drive significant growth", "Revenue was Rp3.4 miliar in Q2 and Rp4.0 miliar in Q3", "Next step: approve the Q4 stock budget on 14 October", "Thank you!"
>
> After title: "Revenue rose from Rp3.4bn to Rp4.0bn in Q3" with lines "[chart: quarterly revenue, Q2 and Q3]" and "Decision: approve the Q4 stock budget on 14 October". Notes: "Q2 was Rp3.4bn and Q3 was Rp4.0bn. Ask the room to approve the Q4 stock budget today, 14 October; no cause is claimed because the notes give none."

**Slide and notes, Indonesian**

> Before: "Strategi Pemasaran 2026 — Sinergi dan Inovasi" with bullets "Kami telah melakukan berbagai upaya strategis untuk meningkatkan penetrasi pasar secara signifikan", "Pendaftaran peserta pelatihan naik dari 120 menjadi 168 orang pada kuartal kedua", "Terima kasih!"
>
> After title: "Peserta pelatihan naik dari 120 menjadi 168 orang" with lines "Kuartal kedua: 120 -> 168 peserta" and "[grafik: peserta pelatihan per kuartal]". Catatan pembicara: "Sebutkan angka kuartal kedua saja; penyebab kenaikan belum ada di catatan, jadi jangan diklaim."

## Second pass for this medium
- Does each slide make one point, with a title that states it rather than naming a topic?
- Can the slide be read in a breath, with the detail moved to speaker notes?
- Are all names, numbers, dates, units, quotes and sources from the notes exact, with nothing invented?
- Does the deck end on the decision, next step or real contact instead of "Thank you!"?
- Are visual slots marked with square brackets, and is alt text or a chart description planned for finished visuals?
- Did buzzwords, emoji decoration and a generic agenda come out?
