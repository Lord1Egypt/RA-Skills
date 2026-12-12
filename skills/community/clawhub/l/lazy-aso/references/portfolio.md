
# App kill or grow

Indie developers with several apps lose most of their time on apps that will never pay. The fix is to look at the same three numbers for every app, in the same order, and ignore everything else.

## The three numbers, in this order

1. **Real positions.** A rank only counts with two things next to it: how many apps the search returns, and whether people search it. "#1" in a search with 2 results, or a search nobody types, is a **position without traffic**. Report it as that, never as a win.
2. **Installs.** First-time downloads from App Store Connect (Sales and Trends, or Analytics). Not impressions, not page views.
3. **Trials and paid subscriptions.** From RevenueCat, Adapty, Superwall or App Store Connect subscription reports.

Everything else (screenshots, retention curves, crash rates, keyword counts) matters only when it changes one of these three. Don't put it in the review.

## The decision rule

We use this rule for our own portfolio. It's a working rule, not a law: adjust the thresholds to your prices.

Install → trial conversion, judged on **200+ installs**:

| Install → trial | Call | What to do |
|---|---|---|
| **2% or more** | **Grow** | Put marketing time here: short videos, more countries and localizations, paid search on exact keywords. |
| **About 1%** | **Fix** | The traffic is fine, so the product is the problem: onboarding, paywall, offer. One more iteration, then judge again. |
| **Under 0.5%, even after a fix** | **Leave** | Keep it live, stop investing. Search traffic is the warmest intent there is; if it doesn't convert, colder channels won't save it. |

Under 200 installs there's no verdict yet. The problem is reach, not the product. Go back to keywords (see `references/keyword-doors.md`) before judging.

Also check trial → paid before calling an app a winner. A trial spike can collapse at billing: count failed renewals and refunds separately.

## Workflow

1. List every app with the same period for all (last 28 days is a good default).
2. For each app, get the three numbers. For positions, list the top 5 searches with rank, number of results and demand. If demand is unknown, say so.
3. Fill the table:

| App | Top searches (rank / results / demand) | Installs | Install → trial | Trial → paid | Call |
|---|---|---|---|---|---|

4. Sort by call: Grow first. Give one concrete next action per app, and at most one for "Leave" apps (usually none).
5. Say where the user's time should go this week, in one sentence.

## Rules

- Never report a position without the result count beside it.
- Never call an app dead from positions alone. Installs and trials decide.
- A negative call ("no demand", "dead niche") needs two independent sources, because nobody re-checks a closed door.
- Keep the report to the three numbers. Don't pad it.

