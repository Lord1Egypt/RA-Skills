# Business formats

Format contracts live in `config/formats.json`. These formats support a decision. Put the answer first, tie every claim to evidence, and keep limits next to the claims they qualify.

| Format | Reader's decision | Length | Required sections |
|---|---|---|---|
| Report | What is true and what should we do? | 300 to 4000 words | Executive summary, Findings, Risks and limits, Sources |
| Pitch deck | Should we take the next step? | 8 to 15 slides, up to 80 words each | Slide headings with a claim on every slide |
| One-pager | Should we approve this? | 150 to 700 words | Problem, Proposal, Evidence, Next step |
| Proposal | Should we commission or approve this scope? | 250 to 2500 words | Summary, Need, Scope, Timeline, Budget, Next step |
| Policy brief | Which policy option should be chosen? | 400 to 1800 words | Summary, Problem, Evidence, Options, Recommendation, Sources |

Indonesian headings are listed in `templates/id/formats/` and accepted by the linter.

## Report

- The title states the main finding, including its scope and number if central.
- Page one answers the decision question: summary, main reasons, key number, and main limit. A reader who stops after page one should still know the answer and its uncertainty.
- Findings are claims, not topics. Each finding has evidence, period, sample, unit, and source.
- Separate fact, calculation, assumption, opinion, and estimate. Estimates are ranges with the assumptions that drive them.
- The risks section names what could invalidate the conclusion, what data is missing, and what the evidence cannot show. Do not treat it as boilerplate.
- Describe charts in text with period, unit, baseline, and takeaway. A chart earns its place only if it is clearer than the sentence. Every part of a chart needs a source.

## Pitch deck

- Decide the audience and the decision first: "After the last slide, this person will ..."
- Write all slide headings before any body copy. Read only the headings. If the story is not clear from them, design will not save it.
- Every slide has one claim heading and at most 80 words of body copy. One slide, one job.
- Standard order, trimmed to what the decision needs: title, problem, why now, solution, reachable market, evidence, business model, competition or alternative, go-to-market, team, risks, ask. Remove any slide that does not help the decision. Add technical slides only if the decision depends on them.
- Market size is calculated from the bottom up, with assumptions and sources. Not "1% of a trillion-dollar market".
- Acknowledge competitors and the status quo. Audiences find them anyway.
- Never invent customers, quotes, pilot results, or team credentials. Label projections as projections.
- For LinkedIn or social carousels, adapt slide count and vertical format through the channel profile, not by stretching 9 slides into filler.

## One-pager

- One page, four sections, one decision. If the reader needs an appendix, the one-pager is not finished.
- Problem names who is affected and what it costs now. Proposal says what is included and excluded. Evidence carries the strongest proof and assumptions. Next step names the decision, owner, and date.
- Write in complete short paragraphs. No decorative labels or icon rows.

## Proposal

- Summary, need, scope, timeline, budget, and next step are all required. Do not hide cost or exclusions.
- Scope lists deliverables, exclusions, responsibilities, assumptions, and acceptance criteria.
- Timeline names stages, dates, dependencies, and who approves each stage.
- Budget names currency, unit, what is included, what costs extra, and the validity period.
- State what is agreed versus what is still an assumption. Do not call a dependency guaranteed.

## Policy brief

- Keep it short and readable by a non-specialist: usually under 1500 words. The hard range is 400 to 1800 words.
- Compare at least two credible options, including the status quo or "do nothing", using the same criteria.
- Recommendation names who implements it, the trade-offs, how success is measured, and what evidence would change the advice.
- Evidence section states period, population, sample, method, and what the evidence cannot prove.
- Scope and limits stay near the claims they qualify. Never write "caused" from observational data unless the design supports it.
- Plain language, standard terms, one consistent form of address. No slogans.

## Second pass for business formats

- Does page one or slide 1 answer the reader's question?
- Does every heading and slide title match the evidence under it? Look for "most", "largest", "all", "always", "first" and try to falsify them.
- Are numbers, periods, units, denominators, and sources intact?
- Are risks, limits, assumptions, exclusions, and costs still visible?
- Is there an explicit next step with an owner or decision-maker and a date where relevant?
- Are all names, customers, quotes, and case studies real and permitted? If not, cut or mark `[fill in: ...]`.
