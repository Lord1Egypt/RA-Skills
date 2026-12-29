# Channel profiles

`config/channels.json` is the machine-readable companion to this guide. Prompts inject the active channel profile. Platform limits change; verify them in the platform's current help before scheduling.

| Channel | Default format | Also supports | Main thing to watch |
|---|---|---|---|
| LinkedIn | caption | thread, carousel, article, report, pitch-deck, script | First two lines before "see more"; one idea; 0 or 1 specific hashtag. |
| X | thread | caption | 280 characters per post; every part stands alone; no thread boilerplate. |
| Threads | caption | thread | 500 characters per post; conversational; reply bait is obvious. |
| Instagram | caption | carousel, script | First ~125 characters visible; caption adds what the asset cannot show; alt text. |
| TikTok | script | caption | Visual and spoken hook in the first second; burned captions; short caption. |
| YouTube Shorts | script | caption | Payoff in the first two seconds; title states the payoff; sources in description. |
| Facebook | caption | carousel, script | News in the first two lines; plain "we" and "you"; alt text. |
| Blog / SEO | article | report, one-pager, policy-brief | Direct answer near the top; one H1; descriptive H2s; sources linked to claims. |
| Newsletter | newsletter | article | Subject states content; preview adds detail; one main idea and link. |
| Email | email | one-pager | Request in the first sentence; one ask; date when needed. |
| Business documents | report | pitch-deck, one-pager, proposal, policy-brief, article | Answer on page one; every heading matches its evidence; limits visible. |

## Channel selection

1. Start from where the reader already is. A report and a TikTok script are not interchangeable even on the same topic.
2. Match the format to the job: short opinion or event (caption), sequential argument (thread), visual sequence (carousel), spoken explanation (script), search answer (article), relationship or update (newsletter, email), decision (documents).
3. Use one primary channel and format per workspace. Put secondary pieces in `repurpose/<format>.md`.
4. Do not cross-post identical text. Rewrite for the channel's reading behavior.

## LinkedIn

- Treat `caption` as the default. The first two lines are about 140 to 210 characters depending on device; write them to stand alone.
- One idea, one concrete proof or detail. A caption beside a carousel or video leaves one reason to open the asset.
- 0 or 1 specific hashtag. Tags only for people or pages quoted, directly involved, or asked. Synthesize a tag list for the author; the author tags people manually.
- Links can go in the caption or first comment; do not promise fake reach benefits either way.
- No "comment WORD to get the file", no engagement pods, no automated feed reading or scraping.
- Publishing happens only through an approved tool and after the author approves the exact text, asset, and time. Draft first; schedule only with explicit approval per post.

## X

- Use `thread` for multi-part posts and `caption` for a single post. Each part is 280 characters or fewer, including spaces and links.
- Part 1 states the point. Each later part must be readable alone.
- No "a thread", "let that sink in", or numbered filler unless the author's own format uses them.
- Add alt text for images and captions for video. Keep hashtags to 0 to 2 and only if useful.

## Threads

- Use `caption` or separate posts. Do not paste X's `---` splits into Threads.
- Around 500 characters per post. Conversational, direct, one reader.
- A reply question names something only a specific reader could answer. No "share dong" or "drop your story below".
- No automated follows, replies, or scraping.

## Instagram

- Caption limit 2200 characters. First ~125 characters show before "more".
- Caption adds what the image or video cannot show. Do not narrate the picture.
- 0 to 3 specific hashtags. No hashtag walls.
- Carousel: 3 to 10 slides is a practical range. Slide 1 states a finding, each slide has one idea, sources sit on the slide using them.
- Reels script: visual hook in the first second, burned captions, a reason to keep watching. Write alt text for every image.

## TikTok

- Use `script` for the spoken piece and `caption` for the post text. Keep the caption short, under about 150 characters is a useful target.
- Spoken and visual hooks in the first one to three seconds; the first second shows something happening, not a logo.
- Burned subtitles, readable at a glance, video still makes sense muted.
- No fake urgency, no "doctors hate this", no claims the source cannot support.

## YouTube Shorts

- Title states the payoff, 100 characters or fewer. Hook in the first one to two seconds. A useful target is 15 to 60 seconds; pick length by content.
- No channel intro animation. Show the outcome or tension immediately.
- Put sources and credits in the description when they do not fit on screen. Add captions.

## Facebook

- First two lines carry the news. Plain "we" and "you"; name who did what.
- 0 to 2 hashtags. Alt text for images. Do not cross-post X shorthand or threads with `---`.

## Blog / SEO

- Use `article`. One H1, descriptive H2s, direct answer near the top.
- Title about 60 characters and meta description up to 155 characters are working targets. Put the meta description in QA or publish notes.
- Link sources next to claims with descriptive anchors. Do not stuff keywords or invent search data.
- Use internal links only when the URLs are real and supplied.

## Newsletter

- Subject up to 70 characters; preview up to 140; body 400 to 800 words recommended (hard range 150 to 1500).
- One main idea and one primary link. State who did what. Plain-text version should read well.
- Subject lines that state the content outperform teasers for trust.

## Email

- Subject up to 80 characters, states the content. Request or news in the first sentence.
- One request per email. Add a date, cost, or condition when relevant.
- No "I hope this email finds you well" unless the author's voice truly uses it. Plain sign-off.

## Business documents

- Report, pitch deck, one-pager, proposal, and policy brief follow `formats-business.md`.
- Every page has one dominant idea. The answer is on page one. Sources and limits are part of the document, not an afterthought.
- Visuals stay optional in this phase of the kit; describe what the page needs in text and let a later production step build it.
