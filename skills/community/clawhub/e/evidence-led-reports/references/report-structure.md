# Report structure

## Section order

Issues and decisions first, provenance and method last.

1. Headline. The three or four findings that change a decision, each with its figure. One line on what the reader must decide.
2. What happened. The evidence, in a table where possible, first-party sources first.
3. Issues by severity. What it is, why it matters, the verbatim source or policy text where one governs, and what it costs.
4. Where the risk sits. Especially where it is counter-intuitive or falls on someone other than the obvious party.
5. Decisions needed. Numbered, each saying what it changes and who has to make it. Only real open decisions, never an invented approval gate for work already authorised.
6. Action map. Per item, prioritised, with the action and the evidence for each. Ship row-level data as a sheet or CSV with a verdict and a reason column.
7. Sequence. Realistic order and timing, decision points and the condition that would stop the plan.
8. Don't do these. The plausible but wrong moves, each with the reason.
9. Not done. What wasn't checked, reached or included, and why.
10. Cross-validation and confidence ledger.

A short status answer follows the same order in miniature. Answer first in one sentence, the figure, what changed since last time, what is open and who it's waiting on.

## Confidence ledger

End every analytical deliverable with one. Name the biggest remaining gap explicitly.

| Claim | Confidence | Basis | How it is known |
|---|---|---|---|
| Checkout errors started on the day of the plugin update | High | Error log first entry matches update time to the minute | Observed |
| The update caused the errors | Medium | Rollback on a staging copy stopped them, not yet tested live | Inferred |
| No orders were lost | Low | Payment provider export not yet pulled | Assumed |

Biggest gap: payment provider data for the error window.

## Not done

Write it as its own short section, one line per item.

- Payment provider export not pulled (no API access yet, request sent to the owner).
- Mobile checkout not tested (out of scope for this audit).
- Two of fourteen supplier emails only searched, not read in full (attachments failed to open).

A reader who sees nothing here assumes everything was checked.

## Figures in client-facing documents

Accuracy alone isn't enough. Each figure must be true, verifiable and read the right way by someone skimming.

- Headline the whole total with its parts inside it. "412 orders, including 57 by phone." Sweep summary tiles, quick stats and lead sentences for "plus N" or "a further N".
- Fewer numbers beat more. One verifiable figure per idea, rounded where precision adds nothing ("more than 600", "about one in six").
- No internal counting units. "50 tasks across 40 accounts" can read as impossible to a client. Pick the unit the reader uses.
- Read the summary as the client would and cut any figure that prompts "where are the others?".
- Internal tooling is not the client's service. A new form for something always done is not a new feature for them. Describe real new capability as an outcome they see.
- Benefit claims need a like-for-like comparison (same source, search, window and definition). If the data contradicts the claim, leave it out and show the owner the figures.

## Cut the fluff

- One job per document. Once the reader has the findings, the proposal is just the offer.
- Logical page order. What it is, then the thing they're deciding, then the options, then what happens later.
- Short lines over paragraphs, and tables over prose for anything compared.
- No framing that tells the reader how to feel or what they asked for.
- No internal reasoning on client pages (hours, maths behind a discount, tool names).
- Don't send an amended version of a document the client already holds without the owner's say.
- A covering email is three or four lines, with the headline figure and what's attached or linked.
- Count words. A short pricing deck that works is often a few hundred words.

## Counts asked for by an outside party

When a client or partner asks for counts, put them where they already look (the shared tab or the in-app report) and keep them live. An email body goes stale the day it is sent.

- Count in the source system's own unit, one per record exactly as the app lists them, so your total equals what they see.
- Each record counts once, in its current status, with a stated precedence for records carrying several labels. Read status from the system of record, not a sheet column a sync never updates.
- One status table whose rows sum exactly to a single total, and any split columns sum to it too.
- Underneath, the full item list so any figure can be checked line by line.
- Plain formatting with bold header and total rows. No title rows, taglines or explanatory note rows inside the table.
- Before calling it done, compare the total with the record count in the app itself.

## Cross-validation of other reports

When the owner supplies someone else's analysis, verify each load-bearing claim against live sources and record the outcome.

| Their claim | Our check | Outcome |
|---|---|---|
| Traffic fell 60% after the redesign | Analytics, same pages, same 28-day window | Corrected. Fell 22%, the rest is a tracking gap |
| Competitor ranks for the main term | Live search, logged out, three locations | Adopted |

Credit findings you missed. Never drop a claim silently, because the owner may have read it and will wonder where it went.

## Raw evidence alongside the verdict

The reader often wants to judge the primary outputs themselves and read your conclusion as a second opinion. Send both together.

- One self-contained comparison page with each item side by side, images embedded so it opens anywhere.
- Every output included verbatim and unedited, and say so. Excerpting is you making the judgement again.
- The original files too, so the real thing can be opened.
- Then the verdict separately, saying what won, on which measure, with the figure.
- Many file-storage services won't preview an HTML file inline, so tell the reader to download it.
