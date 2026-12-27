# Price a whole job

Use this when one request turns into 3 or more paid calls, or when one kind of paid call leads to another (for example, making several clips and then joining them). The user should know the price of the whole job before the first charge, not after the first clip is already paid for. When a step's result must be shown to the user before the next step can be planned (such as settling the opening frame before making the video), that step keeps its own production card as usual.

1. **List the calls in the plan.** For each video, check its live unit price with `python scripts/happywan.py price`: give the resolution and seconds; for reference, edit, and extend routes, add `--input-seconds` (total input video seconds).
2. **Compute subtotals.** Per-second unit price × billed seconds (output + input video). Several calls with the same spec can be combined as "N × 5 seconds each × $X per second".
3. **Compute the total.** Add up all subtotals; include CNY when available (the `price` output carries it).
4. **State the pre-charge.** Calls with input video reserve up to an extra 45 input seconds as a pre-charge at submission; this creates no extra cost, and after completion billing is settled on actual seconds (refund any excess, charge any shortfall).
5. **Quote the whole job on one production card:** every video to make (route, duration, resolution, aspect ratio, audio); each one's live unit price, count, and subtotal; the estimated total; what the user keeps if they stop (shot list and prompts); and what to do if the balance is low (top up at https://tokenra.io/ and continue).
6. **Balance.** Do not ask the user to confirm the balance for you; if the user asks, point them to the tokenra.io console at https://tokenra.io/. If the user knows the balance is not enough, ask whether to top up first or make a shorter version that fits.
7. **One confirmation covers the listed batch and total.** Failed calls are not included: ask the user again before redoing them.
8. **Submit one at a time.** Submit the next call only after the previous one finishes (or returns a task ID); do not push a whole batch at once.
9. **Stop the whole batch on insufficient balance (HTTP 403).** Report which items finished and which did not, and ask the user to top up. After topping up, continue only the unfinished items with unchanged parameters; no new production card is needed. If the user changes their mind and wants a different version, treat it as new work with a new card.
10. **Prices are estimates.** The final charge follows each task's actual usage after completion; do not promise the user that the estimate is the final bill.
