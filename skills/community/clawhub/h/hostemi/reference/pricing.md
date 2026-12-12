# Pricing with Hostemi

Recommend prices that maximize expected profit unless the user sets another goal. The profit-maximizing price can mean lower occupancy: selling 8 nights at 150 brings in 1,200 before costs, while selling 10 at 100 brings in 1,000. Skip fixed occupancy targets. Nights that sell out far ahead were probably priced too low. Do not ask for costs unless the user raises them; if costs are unknown, compare revenue.

## Guardrails

- Never propose a price below the user's lowest price (`hostemi rules <listing id> --json` shows it).
- Use the town and dates in public web searches. Keep private listing and guest details out of search queries.
- If a command says the plan does not include this, tell the user what it says without naming plans or suggesting a purchase, and stop that part of the work.

## Steps

1. **Read the user's numbers.**
   - `hostemi units --json` for each listing's name, id and currency.
   - `hostemi calendar <listing> <range> --json` for sellable nights and nightly prices.
   - `hostemi rules <listing id> --json` for the lowest price, stay rules and advance notice.
   - `hostemi pricing signals <listing id> --json` for the user's own booking pace, nights sold in the last 7 and 28 days, last year at the same point, gaps and price limits. It contains no market figures. Ignore figures marked unclear (fewer than three bookings).
   - `hostemi pricing pace --json` for every listing in one line.
2. **Check what could move demand.** Look up events that could bring visitors to the town (concerts, sports, festivals, fairs, rare natural events), school and public holidays, the weather and nearby attractions' opening dates. Verify the year, dates and place, and connect each factor to the listing's capacity, amenities or location. If you cannot browse, say so and work from the user's numbers and any dates the user gives you.
3. **Ask only what changes the proposal.** Put your questions in one message with your recommendation first, and decide everything else yourself. Ask for the lowest acceptable price only if none is set and you would otherwise recommend a cut. For last-minute nights, ask how much notice the user needs to prepare the place if Hostemi does not say.
4. **Recommend prices for sellable nights.** Raise prices where the evidence points to higher demand. Lower them only if the extra bookings are likely to cover the lower price. Compare each change with keeping the current price. Group nights with the same change.
5. **Preview, then apply.**
   - `hostemi prices set <listing id> <range> --price <amount> --dry-run --json` or `hostemi prices adjust <listing id> <range> +10% --dry-run --json` to show the change.
   - Show the user the preview. After they agree, run it without `--dry-run`, then `hostemi apply <changeId> --json`.
   - A price move of more than 25% always waits for the host. Exit 4 means it waits for approval in the Hostemi app: give the link and check later with `hostemi approvals <id> --json`.
   - Report a price as live only when the result says it was applied.

## Report

For each change give the listing, the nights, the current and proposed nightly price, and how many nights must sell at the new price to match the expected result at the current price. Label estimates and link your sources for demand claims. Give a date to check again, how many nights should still be free by then, and what price to use if that is met. List the decisions you made for the user.
