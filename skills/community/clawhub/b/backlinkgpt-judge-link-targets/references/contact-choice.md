# Contact choice

Which person at a publisher gets the pitch. From BacklinkGPT's outreach data (engagements started June to September 2026; reply rate = share of contacted engagements that got a human reply).

## Route first

| Route | Emailed | Bounced | Replied |
| --- | --- | --- | --- |
| Byline author of the page, with an email | 142 | 2% | 27% |
| Address the publisher lists itself, a role inbox, or a verified address | 297 | 0% | 14% |
| Named person from a lead database, not verified | 341 | 21% | 6% |
| LinkedIn only (no email) | 78 touched | | 12% |

Two lessons:

1. The free hunt on the publisher's own site beats the paid lookup. On a sample of 80 pages that had a paid lookup, the site's own pages had a usable address on 67 of them. Look on the site first; pay for `find_contacts` only when it comes up empty.
2. An unverified named address bounces one time in five. Verify it before using it (`verify_emails`, or the user's own verifier). Bounces hurt the sender's reputation for every later message.

## Role second

Inside a route, best first:

1. Byline author of the page
2. Editorial: editor, writer, author, journalist, content, blogger, press (German: Redakteur, Redaktion, Autor, Herausgeber)
3. Marketing, SEO, growth, communication, PR, partnerships, outreach, brand
4. Founder, co-founder, owner (German: Gründer, Inhaber, Geschäftsführer). At a small publisher this is the editor.
5. Other executives: chief, CEO, CTO, COO, CFO, CMO, president, VP, director, head of
6. Everyone else

A contact who probably left (their profile shows a current role elsewhere) sorts below everyone reachable. A contact who left is never picked.

## Where to look for free

- The byline and author bio on the page itself
- The site's contact, about, team, impressum (German sites must have one), and "write for us" or "contribute" pages
- The author's own profile page on the site

## Role inboxes

Shared inboxes a publisher lists for this kind of mail are trusted routes. Recognize them by the local part: info, contact, hello, hi, mail, office, team, editor, editors, editorial, newsroom, news, press, presse, pr, media, content, blog, tips, submissions, writeforus, guestpost, marketing, partner, partnerships, collab, sponsor, sponsorship, ads, advertising, business, redaktion, kontakt, verlag. Ranked by what the name says: editor@ is editorial, marketing@ is marketing, info@ is anyone.

`hi.jane@` is a person, not a role inbox.

## Names

- A role word in the first-name field ("Redaktion", "Team", "Editor", "Support", "Info", "Kontakt", "Office", "Webmaster") is not a name. Greet the site or team by name: "Hi Freelance Weekly team". Never a bare "Hi Team", never "Hi Redaktion" in an English email.
- Say "your article" only when the contact's first and last name appear in order inside one byline name (a middle name between them is fine). Two-author bylines are common; a bag-of-words match credits the wrong person. Otherwise refer to "the guide on <site>" or "your team's article".

## Never

- Do-not-contact, opted out, or on a suppression list
- An address that bounced or failed verification
- Someone who left the company
- A second live thread with the same person
- A new sequence to someone who replied to an earlier thread in the last 90 days, or got a full sequence in the last 180 days: `create_engagement` refuses it, even when the user asks. When the user approves writing to someone whose sequence ended without a reply, the route is one reopen of that stopped engagement (`queue_touch` with `reopenStopped: true`, at least 60 days after its last touch, once per engagement), sent in the same thread, and the message must acknowledge the earlier exchange. Someone who replied gets an answer in their conversation instead.

## Contactability grades

Write the grade next to every address you pick, so the report can say how sure it is:

- **A**: a direct professional address on the person's or the publisher's own page.
- **B**: a current desk or role inbox that fits the topic (editor@, redaktion@, the desk the page names).
- **C**: a central catch-all inbox (info@): use only when nothing better exists, and name the editor in the first line.
- **N/A**: no reliable public address. Never derive one from a naming pattern without `verify_emails`, and never use addresses found only in leaked data or page source the publisher did not show. A draft without a usable address is not sendable: leave the recipient empty and mark it blocked.

On a one-person site, the imprint address counts when the imprint names the same person as owner and editor. When the email went to a team inbox or an unverified address, a LinkedIn invite to the named editor the day after is a fair second route (`write-link-pitch`, LinkedIn).

## Journalists and press pages

For news and magazine pages (usually a data-only pitch, see `write-link-pitch`):

1. Prefer the author of a recent article on the exact topic over a famous editor with broad relevance. A reachable writer who covered the topic last month beats a wire service.
2. Read the byline from the page's metadata (`author` meta tags, the article's structured data, the author page), not from search snippets, which misattribute.
3. Check the current role on the author page or masthead; old titles go stale.
4. One person per newsroom per wave; colleagues wait for a second wave. A co-written story gets one joint email, not near-identical copies.
5. Never write to someone already in a conversation with the user on another channel.

## Second contact on a good page gone quiet

After a full sequence to a team inbox with no answer, a page worth it may get one more try with the decision owner (the author, a credited editor or reviewer, the founder), found by hand. Verify the address, `create_contact` with the prospect URL (adding sends nothing), and never write to them the same day the first contact got a follow-up. A second contact on a page with a live engagement is always the user's call.

## Saying who you checked

Write dedupe results in bounded words: "not in our tracked threads", "no live engagement". Never "never contacted": mail sent from someone's own mailbox is invisible until logged.
