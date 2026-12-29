# Long-form and direct formats

Format contracts live in `config/formats.json`. This guide covers newsletter, article, and email, including SEO notes.

## Newsletter

Hard contract: `## Subject` (5 to 70 characters), `## Preview` (10 to 140 characters), and `## Body` (150 to 1500 words). Indonesian headings: `## Subjek`, `## Pratinjau`, `## Isi`.

- Subject states the content, not a tease. Preview adds one useful detail.
- One main idea and one primary link. If there are secondary links, put them after the main point and label what they are.
- Write to members as "we" and "you". A club, shop, or team that writes to its own people uses "we" and "you" from the first line and thanks people directly.
- Rewrite press-release passives as who did what. "The tank was installed on 12 September" becomes "We installed the tank on 12 September" or "A council grant paid the whole £1,850". Keep the fact verb (`installed`) and the exact amount.
- Cut the introduction until it hurts. The first paragraph carries the news or idea.
- Sources sit next to claims. Events include date, place, time, price, and how to join or order.
- Plain text or simple formatting travels better than decorated templates. Add no emoji the author does not use.
- Length target for a personal newsletter is usually 400 to 800 words; hard bounds are wider. Stop when the point is made.

## Article and blog/SEO

Hard contract: one H1, 400 to 4000 words, at least two H2 sections, title 120 characters or fewer.

- Title and H1 state the finding or answer the query. Do not promise what the piece does not deliver.
- Direct answer near the top, then evidence, method or detail, counterpoints, limits, and next step.
- Every H2 names the question it answers or the claim it supports. "Overview" and "Introduction" waste a heading.
- One idea per paragraph. Keep the writer's rhythm; do not turn the article into a list of one-sentence paragraphs.
- Put each citation next to the claim it supports. Link sources with descriptive anchor text, not "click here".
- For SEO, prepare a meta description of 155 characters or fewer in the publish notes. It summarizes the page plainly; it is not a teaser. Title around 60 characters is a useful working target, not a hard rule.
- Use the words readers use, including the problem's common name, once each where natural. Do not repeat keywords or write for a search engine at the expense of the reader.
- Do not invent search volume, ranking claims, or "studies show" without a named source.
- Internal links: if the workspace includes related pages, link with descriptive anchors. Do not invent URLs.
- A heading must be supported by the section under it. If the data shows a mixed result, the heading says so.
- Stop after the last real point. A source list belongs at the end; a summary that repeats the piece does not.

### SEO publish notes

Add these to `qa.md` or a publish note when the channel is `blog`:

- H1 and meta description.
- One-sentence answer for the query.
- Source links used and their anchors.
- Related pages or next step (only real URLs).
- What changed from the previous version, if updating old content.

## Email

Hard contract: first non-empty line is `Subject:` or `Subjek:` with 5 to 80 characters; body 30 to 350 words; no Markdown headings.

- Subject says what the email is about. "Order 2281 is four days late" beats "Quick update".
- First sentence delivers the news or request. One request per email.
- Say who does what, by when, and where to ask questions. If a deadline or condition exists, put it next to the request.
- Difficult email: what happened, what happens now, what the reader can expect. Apologize once. Do not promise dates, refunds, causes, or compensation the notes do not give. Where the cause is known and relevant, state it without excuses.
- Support reply: answer first, then what happened, what you do now, what the customer does next. Address people as they address you (name, Bapak/Ibu, Kak).
- Warmth stays if the draft had it. A plain sign-off the writer would use beats "We value your feedback" or "Do not hesitate to reach out".
- Cold or first-contact email: say why you are writing to this person, what you want, and how little of their time it takes. No fake familiarity.
- No Markdown headings. Plain paragraphs, short lists only when the reader must look items up.

## Second pass for long-form and direct formats

- Newsletter: does the first paragraph carry the news? Is it written as "we" and "you"? Is every date, amount, link, and deadline intact?
- Article: does the first screen answer the question? Does every H2 match its section? Is every number sourced? Is there keyword stuffing or an empty summary?
- Email: is the request in the first sentence? Is there exactly one ask, with a date when needed? Did any promise get added?
