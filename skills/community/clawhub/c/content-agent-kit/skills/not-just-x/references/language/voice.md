# Matching a person's voice

A voice is what someone does without noticing. Copy the habits that carry across topics, not the topic, the jokes or the anecdotes of the samples.

## 1. Get samples

Ask for two or three texts the person wrote without help, of the same kind as the new one. An email needs emails, a post needs posts. 300 words is a
usable minimum, 1,000 is good. Messages to friends show the voice best, but not the register for a letter to a client. If they have only one short
sample, use it, and say that the match rests on little.

If a sample looks machine-written, ask before you copy it. A voice borrowed from a model sounds like a model.

**No sample at all?** The draft is not one, if a model wrote it. Do not guess at a personality and do not leave the draft as it is. Tell it again in the
plainest words that fit the place, and say in one line that two texts of their own would bring it closer to them.

## 2. Read, then measure

Read the samples aloud in your head and note: How do they start? How do they stop? Do they explain or assume? Where are they blunt, where careful? What do
they do with a number, a mistake, a joke? Which words keep coming back, and which common words never appear?

Then let the script count what the ear misses:

```
node "${CLAUDE_SKILL_DIR}/scripts/voice.mjs" sample1.md sample2.md
node "${CLAUDE_SKILL_DIR}/scripts/voice.mjs" sample1.md sample2.md --draft edited.md
```

The first call prints sentence length and spread, paragraph length, pronouns, contractions, casual words, punctuation and openings. The second
compares your draft with it. Follow the large differences. Small ones are chance.

## 3. Write

- **Habits outrank our lists.** If the person loves dashes, one-word sentences or "honestly", those stay, at the rate they use them. The
  findings of `slop.mjs` do not apply to a habit the samples prove.
- **Do not overdo it.** Using a favourite word in every paragraph is a parody. Match the rate.
- **Keep the level.** If they write "Kemaren server mati jam 2 pagi", the new text does not say "terjadi gangguan pada sistem". It does not say
  "anjir servernya modar" either.
- **Keep their mistakes out** of texts that others will judge, such as an application, and leave spoken spellings in casual ones.
- **Borrow no facts.** The boss who called at 7 stays in the sample.
- **Keep the sample's temperature.** If the samples are dry, blunt and short ("Bus was late again. Fine."), cut apology formulas and officialese instead of replacing them with another formal line: "We sincerely apologise for any inconvenience and appreciate your patience" becomes "The lift is out Thursday, 9 to noon. Sorry for the hassle", not "Scheduled maintenance, all residents take note". Match the sample's bluntness, not just its sentence length.
- **Another person's voice** is fine for a ghostwriter with that person's consent. Do not write as a real person to make others believe they said it.

## 4. Show the match

Give the text, then one line on what you followed, in words the person can correct: "Kalimat pendek, mulai dari kejadian, pakai *gue*, tanpa
penutup." Their correction is the best sample you will get.

## Example

**Sample**

> Kemaren server mati jam 2 pagi. Gue baru sadar jam 7, itu juga gara-gara ditelpon bos. Ya salah gue sih, notifnya gue mute.

**Draft to change**

> Kegagalan sistem merupakan momentum berharga untuk melakukan evaluasi secara menyeluruh terhadap infrastruktur yang kita miliki.

**Result**

> Kalo sistemnya mati, ya sekalian aja kita cek semua infrastrukturnya.

What carried over is the start from what happened, spoken words, "ya" before the plain conclusion, no big nouns. The 2 a.m. crash, the boss and the
muted phone stayed in the sample. "Sekalian aja" says what "momentum berharga" was after, that this is a good time to do it.
