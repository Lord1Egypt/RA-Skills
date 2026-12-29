# Indonesian editorial reference

The sentence-level anti-slop rules for Indonesian belong to the `not-just-x` skill. Load `skills/not-just-x/SKILL.md`; it names the current Indonesian language reference and register file (the upstream layout may use `references/language/indonesian.md` and `references/language/register.md`, or the older flat files). Read them there. This file covers mechanics, structure, bilingual adaptation, and channel notes specific to the kit.

## Write Indonesian directly

Good Indonesian content is written for Indonesian readers, not translated from an English draft. Keep the idea, evidence, and facts; rebuild the sentences.

- Use the pronoun set the brief chooses: `saya/Anda` or `Bapak/Ibu` for formal, `aku/kamu` for relaxed, `gue/lo` for Jakarta casual when the author uses it. One text uses one set unless the writer mixes on purpose.
- The passive is ordinary Indonesian: "sudah saya cek", "barang dikirim Senin". Do not turn it into `kami` + verb because an English style guide dislikes passives.
- Subjects can disappear in speech and casual writing: "Sudah saya kirim kemarin." In formal text, make sure the actor is clear.
- Keep work words people actually use: meeting, deadline, deploy, invoice, draft. In formal documents use the common Indonesian term when one exists.
- Do not add `sebuah`, `suatu`, `para`, or doubled words mechanically.
- Keep the author's particles (`sih, kok, dong, ya, kak, guys`) if they used them. Do not import slang into formal or professional text to sound natural.

## Mechanical checklist

Use `node tools/spelling.mjs <file>` as a first pass. It catches fixed patterns, not every typo.

| Topic | Rule | Example |
|---|---|---|
| Prepositions | Separate `di`, `ke` for places; join `di-` verbs | `di rumah`, `ke kantor`; `dibuat`, `dikirim` |
| `pun` | Separate when it means "also"; joined in fixed conjunctions | `siapa pun`, `walaupun`, `meskipun` |
| Bound forms | Join `antar-`, `non-`, `pasca-`, `multi-`, `sub-`; hyphen before capitals | `antarnegara`, `nonteknis`, `non-Indonesia` |
| Prefixes | `memengaruhi`, `mengubah`, `menyukseskan` | not `mempengaruhi`, `merubah` |
| Numbers | Comma decimal, dot thousands | `1.250,5`, `Rp35.000`, `15 detik`, `72%` |
| Capitalization | Proper names only, not "important" words | `blockchain` in running text |
| Consistency | One name for one thing from title to caption | Do not switch `rekam medis elektronik` to `e-medical record` |
| Hashtags | Split into words and read | Avoid `#AIProductivy`-style typos |

For spelling doubts, check [KBBI](https://kbbi.kemendikdasmen.go.id) and [EYD Edisi V](https://id.wikisource.org/wiki/Ejaan_Bahasa_Indonesia_yang_Disempurnakan_(2022)). Keep casual spellings (`nggak`, `banget`, `udah`) in casual content when the author uses them.

## Structure

- Lead with the fact, request, or event. Indonesian report style often buries it under "Di era...", "Seiring dengan...", or "Dalam rangka...". Start with the concrete thing instead; use `not-just-x` for the style details.
- Headings state findings or questions. Avoid generic labels such as "Pendahuluan" or "Pembahasan" unless the genre requires them.
- One idea per paragraph. Join facts that share a cause, time, or subject with a small connector only when the relationship is real. Do not turn two adjacent facts into cause and effect.
- For reports and briefs, keep the answer on page one, put risks near the claims they qualify, and list sources with links and dates.
- For newsletters to members, use "kami" and "Anda" or "kita" consistently. Rewrite press-release passives as who did what.

## Bilingual versions

When the user asks for English and Indonesian versions:

- Write two files, `name-en.md` and `name-id.md` (or the workspace equivalents).
- Keep facts, numbers, dates, and scope identical.
- Rewrite the structure and examples for each audience. Do not translate idioms, jokes, or sentence order literally.
- Use English number formatting in English (`1,250.5`, `$1,200`) and Indonesian formatting in Indonesian (`1.250,5`, `Rp35.000`). Convert currency only with a stated rate or keep the original currency.
- Numbers in citations and quotes stay exact. Mark translated quotes as translations.
- Do not let one version drift stronger than the other. If English says "may help", Indonesian says "mungkin membantu", not "terbukti membantu".

## Channel notes

- **LinkedIn Indonesia:** English and Indonesian posts reach different audiences. Rewrite for each. 0 or 1 specific hashtag; no `#AIProductivy`-style errors.
- **Instagram/TikTok Indonesia:** captions can mix casual Indonesian and English work terms if the author does. Subtitles follow reading-speed limits; do not split a number from its unit.
- **Newsletter/email Indonesia:** subject states the content, first sentence carries the request or news. Use the correct greeting for the relationship; keep a warm sign-off if the draft has one.
- **Blog/SEO Indonesia:** use the search phrase readers actually type, once where natural. Write a meta description of 155 characters or fewer in the publish notes. Do not stuff keywords.
- **Dokumen bisnis:** formal Indonesian keeps standard terms, complete sentences, and `Bapak/Ibu/Anda/saya` consistently. Keep the official frame of surat resmi when relevant; cut empty middle padding, not the required greeting or closing. See the formal writing reference named by `skills/not-just-x/SKILL.md` for the style boundary.

## Second pass

- Read the text aloud. If a sentence has to be read twice, rewrite it.
- Check numbers, dates, names, and terms of address against the source and brief.
- Check that no Indonesian guidance was imported from English in a way that harms natural Indonesian.
- Run `node tools/kit.mjs check final.md --format <format> --mode content` and review `not-just-x` findings.
