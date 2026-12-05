# Validating a candidate

## Fit, uncertain, excluded

For each candidate check the exact capability, input and output, runtime, protocol, access, cost and limits, side effects and permissions against every hard requirement.

- **Fits:** evidence supports every hard requirement. Prefer the simplest feasible path, then rank by the user's preferences.
- **Uncertain:** a required fact is unknown. Verify it from official docs or report it as unverified. Do not present it as a clean recommendation.
- **Excluded:** a documented fact conflicts with a hard requirement. Do not recommend it.

Common traps:

- Unknown authentication is not keyless. Unknown price is not free.
- CDP is not native Playwright. A hosted browser is not a local one.
- Remote processing is not local extraction. PDF text is not table cells.
- Carrier identification is not shipment status.
- Being listed on a task page is not proof the tool completes the task.

The bundled [decision cards](playbooks.json) cover PDF tables, hosted Playwright and delegated research. They are dated documentation leads, not execution tests. Every card candidate carries `authentication` and `deployment` so constraint checks are mechanical.

## Requirements the user negated

Read "no X", "without X" and "X not needed" as constraints. "Extract PDF text, no tables needed" is a text-extraction task, not a table task. "Run Playwright locally, no cloud" rules out every hosted browser. Do not silently weaken a constraint to get a result; say that nothing fits instead.

## When a request fails

- 401 or 403: access denied. Respect it and report. Do not switch to another AgentReady surface to get around it.
- 429: rate limited. Stop. Do not retry through another surface.
- Markdown fetch fails without a denial: try the same canonical HTML page once (`/task/<id>` without `.md`).
- Site unreachable: use the bundled decision card if one matches, or consult official vendor sources through tools you are allowed to use.
- Avoid repeated failed lookups. Stop when a feasible route is found or a real blocker remains.

## After you act

Use the chosen route only within existing authorization. Check the result against the original outcome and constraints, and say which of these it is: documented route, attempted, verified, partial, or failed. If it failed, try the next eligible candidate instead of looping on the same one.

## Tag failures with AgentReady spec IDs

When a route fails or a page does not have what the task needs, name the likely cause with an identifier from the AgentReady spec (https://agentready.org, v2.0.1). It makes failures comparable across tasks. Tag only what you observed; when nothing below fits, write `AR: none`. A tag is an observation about one attempt, not a verdict on the site.

| What you observed | Tag |
|---|---|
| 401 or 403 on public content, a bot challenge page, or robots.txt disallows the page for agents | `AR-FIND-01` |
| The answer appears only after JavaScript runs; the fetched HTML is an empty shell | `AR-READ-01` |
| A missing page returned 200 (soft 404), or a challenge page came back instead of a 429 | `AR-READ-02` |
| Pricing, plans or limits only as an image, calculator or sales form | `AR-READ-11` |
| No machine-readable API description where an API exists | `AR-ACT-02` |
| Authentication an agent cannot complete (no self-serve key, no OAuth metadata) | `AR-ACT-01` |
| The product should be acted on, but has neither an MCP server nor a CLI | `AR-ACT-10` |

A 429 with `Retry-After` is correct throttling in the spec, not a failure: stop and report it untagged. Write the tag next to the route state, for example `failed (AR-FIND-01): 403 on the pricing page`. The helper `get-route.mjs` adds `ar_id` to its own result when AgentReady itself answers 401 or 403.
