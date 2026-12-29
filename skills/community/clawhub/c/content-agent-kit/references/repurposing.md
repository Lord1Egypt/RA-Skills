# Repurposing reference

Repurposing turns one approved asset into several standalone pieces. It is not cutting a long text into chunks or pasting it into other formats.

## Rules

1. Start from the approved `final.md`, `sources.json`, and `qa.md`. If the source is not PASS, do not repurpose it yet.
2. Choose one finding, moment, or useful point per target format. A repurposed piece that tries to carry everything carries nothing.
3. Each piece stands alone. A reader who sees only the caption, thread, or email must understand it without the original.
4. Add no facts. Numbers, dates, names, quotes, qualifiers, and attribution stay identical. If a detail does not fit, leave it out.
5. Adapt the structure to the format. Do not translate between formats or languages sentence by sentence.
6. Hold the author's register and pronouns. Do not add slang, emoji, hashtags, or opinions absent from the source.
7. Put each output in `repurpose/<format>.md`. Run `node tools/kit.mjs check repurpose/<format>.md --format <format> --mode content`. Fix hard errors, blockers, gaps, and new anti-slop patterns.
8. If a piece needs a fact the source does not contain, cut the sentence or write `[fill in: ...]` or `[isi: ...]`. Never fill it from memory.

## Selection matrix

| Target | Best source material | What to keep | What to leave out |
|---|---|---|---|
| Caption | One event, number, admission, or consequence | The hook and one proof or reason to open the asset | The full argument; unnecessary hashtags; "link in bio" unless true |
| Thread | An argument with several steps or an unfolding event | One point per part; evidence; a specific closing question if earned | Thread boilerplate; parts that depend on the previous part to make sense |
| Carousel | A sequence of steps, findings, or a visual argument | One idea per slide; source beside each number; slide 1 finding | Paragraph-length slides; repeated layout filler |
| Newsletter | A news item, update, or member-relevant idea | "We" and "you"; who did what; one primary link; one main idea | Press-release passives; summaries of summaries |
| Email | A request, update, or decision for one reader or group | The request in the first sentence; date; one ask | Multiple asks; marketing padding; generic "value your feedback" |
| Script | A story, demonstration, or explanation with visual evidence | Spoken hook and visual hook; one proof; one limit; spoken CTA | Long lists; sentences that need a diagram to parse |
| Article | A full argument with multiple sources and sections | Direct answer near top; descriptive H2s; sources next to claims | Keyword stuffing; unrelated conclusions |
| Report, one-pager, proposal, policy brief | A decision with evidence, options, and limits | Answer on page one; same criteria across options; risks and sources | Decorative sections; unsupported claims; hidden costs |
| LinkedIn post from an article | The finding most likely to start a useful discussion | First two lines; one proof; one limitation; one specific invitation | The whole article; generic "what do you think?" |

## Adapting by channel

- **LinkedIn:** use `channels.md`; first two lines stand alone; 0 or 1 hashtag; tag list suggested to the author, never auto-tagged.
- **X:** thread parts 280 characters or fewer; each part standalone; no "a thread".
- **Threads:** separate posts, not X `---` splits; conversational; 500 characters per post.
- **Instagram:** caption adds information; carousel 3 to 10 slides; alt text noted.
- **TikTok and YouTube Shorts:** script hook in the first one to three seconds; burned captions; sources in caption or description.
- **Blog/SEO:** article with H1, descriptive H2s, meta description, source links.
- **Newsletter and email:** subject states content; one main idea or request; plain language.

## Repurpose pack checklist

- [ ] Source `qa.md` decision is PASS.
- [ ] Each target file exists under `repurpose/<format>.md` and passes `node tools/kit.mjs lint`.
- [ ] No new numbers, names, quotes, dates, or claims absent from `final.md` and `sources.json`.
- [ ] Each piece stands alone and has one reason to exist.
- [ ] Format limits pass: thread parts, caption chars, newsletter subject and preview, script sections, carousel first slide, document sections.
- [ ] No stray gaps in a finished piece; any needed gap is listed for the author.
- [ ] No engagement bait, invented social proof, or fake urgency.
- [ ] `node tools/kit.mjs validate <workspace>` passes.
