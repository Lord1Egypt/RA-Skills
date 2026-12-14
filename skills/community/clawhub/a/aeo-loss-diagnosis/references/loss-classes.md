# The six loss classes

Read before step 1. Each loss gets exactly one class. Work down this order and stop at the first that fits.

| Order | Class | Test | Typical fix `kind` |
| --- | --- | --- | --- |
| 1 | `not-a-fit` | A buyer who asks this would not actually pay for this product. | `none` (no fix; remove from the target list) |
| 2 | `wrong-facts` | The answer states something false about the product (price, plan limit, feature, mixed up with another company). | `correct-fact`: change the source that carries the claim, which may be your own old page |
| 3 | `technical-access` | The right page exists but the AI cannot read it: noindex for some crawlers, robots rules that differ on docs, price rendered only by JavaScript, an outdated URL still cited. | `technical-fix` |
| 4 | `missing-third-party-coverage` | The cited pages are outside articles, lists, videos or threads that cover the competitors and not you. | `outreach` or `claim-listing` |
| 5 | `missing-information` | No page on your site covers the subject, or the page leaves out what the answer uses to compare (a comparison table with your own row empty, no pricing, no workflow). | `edit-existing-page` first, `new-page` only when the site has nothing on the subject |
| 6 | `weak-positioning` | You were mentioned or your page was cited, but the answer gives a reason to pick someone else. Quote that reason. | `edit-existing-page` |

## Three outcomes to keep apart

- **Mentioned**: your brand appears somewhere in the answer.
- **Cited**: one of your pages is used as a source.
- **Recommended**: the answer tells the buyer to choose you.

A cited page that does not lead to a recommendation is a different problem from a recommendation with no cited page of yours. Record `own_status` honestly; the validator checks it against the sources.

## Reading the evidence

- Open the URL; the domain alone tells you almost nothing. The same publisher can host a roundup that matters and a post that does not.
- Count a source as used only when you can point to the sentence in the answer that matches it.
- A competitor appearing in the AI's first search before any list was found means the brand was already in play. Do not credit the page alone.
- One run is a sample. Mark single-run findings as such in `finding`.
- Do not overreach: a third-party mention correlating with visibility does not prove it caused the recommendation.
