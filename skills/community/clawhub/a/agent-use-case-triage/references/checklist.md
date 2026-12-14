# The 15 questions

Answer from evidence the user gives you. When unsure, leave `unknown` and ask.
`yes` = clearly true, `partly` = true with caveats, `no` = false.

## Technical fit: can an agent do this well?

| Key | Ask | Evidence that earns a `yes` |
| --- | --- | --- |
| `orchestration` | Does it span several steps or systems with reasoning between them? | Named systems and the hand-offs between them |
| `judgment` | Does each case need interpretation of context, ambiguity or policy? | Examples where two experts could read a case differently |
| `steerability` | Is there a written SOP, policy or template, or could one be written in days? | The document, or a named person who will write it this week |
| `verifiable_output` | Is the output structured and checkable? | A report, filing, extraction or decision memo someone can mark right or wrong |
| `definability` | Can you name trigger, inputs and what done looks like? | Three one-line answers |

`judgment = no` is a hard stop: work that follows fixed rules is code, not an
agent.

## Commercial fit: is it worth building?

| Key | Ask | Evidence that earns a `yes` |
| --- | --- | --- |
| `business_value` | Is there a measurable outcome (cost, cycle time, capacity, revenue, risk)? | A baseline number |
| `volume` | Is volume high enough to clear an ROI bar after cost per case? | Cases per week and an hours-per-case figure |
| `error_tolerance` | Can the workflow live with the agent's error mode? | What a wrong answer costs, and who would catch it |
| `controls` | Are controls layered so one miss does not reach the output? | A maker-checker step, reconciliation or sign-off |
| `durability` | Will it still be worth having in a year? | A reason new model abilities will not remove the need |

`business_value = no` is a hard stop: nothing to measure means nothing to prove.

## Build readiness: is it ready for a dedicated team?

Answer `in_place`, `dated` (a firm date exists), `missing` or `unknown`.

| Key | Ask |
| --- | --- |
| `systems` | Source systems and APIs named, credentials and network paths confirmed, a test environment that mirrors production? |
| `process_knowledge` | Current SOPs, written decision logic, and the edge cases experts handle by instinct? |
| `data_access` | Read access to live production data, ideally with a way to snapshot it? |
| `people` | A business owner who settles disputes, SMEs with weekly review time, an engineer, a sponsor, a team ready to change how it works? |
| `security` | The security and compliance review path identified and started early enough to run alongside the build? |

Any `missing` means not ready. `dated` counts as ready but the date must be
kept; the article's own experience is that most schedule risk sits in this list.

## How the script scores

- `yes` = 2, `partly` = 1, `no` = 0, summed per axis to 10 at most.
- Agent-shaped needs 7 or more on both axes, no hard stop, and
  `simpler_option = none`.
- Shaped and ready = Build. Shaped, not ready = Delay. Not shaped, ready =
  Redirect. Not shaped, not ready = Backlog.
- The grid label is for context only: one axis high means "agent candidate,
  prove the other case first"; both low means deprioritise.
