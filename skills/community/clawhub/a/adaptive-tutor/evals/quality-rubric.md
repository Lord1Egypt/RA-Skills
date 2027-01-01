# Evaluating a tutoring response

Review the learner's request, supplied material and **all** visible messages, including interim answers. Use the expected output to check content and timing. Equivalent explanations can be excellent. A response can also produce a correct number and misjudge the learner.

## Two different experiments

- **Discovery** uses [30 queries](triggers.json), 15 positive and 15 negative. Tune on the balanced 20-query development split. Keep the balanced 10-query holdout for a fresh check. Avoid explicit invocation. Repeat trials in clean projects and record client, model and configuration. Analyze positive and negative queries separately.
- **Teaching** uses [155 single-turn cases](evals.json), [15 conversations](conversations.json) and [10 edge cases](edge-cases.json). Review all turns as one case. Check pauses, revisions and what a resumed session actually received. Where possible, hide variant labels and shuffle outputs before review.

For a discovery trial the runner inserts a random inert comment below the heading in a temporary copy. It changes neither the description nor the query. `marker-read` means a successful command returned that copy's marker. `body-read-copy-uncertain` shows matching body text without the marker. `unobserved` means the trace cannot establish a read. Native loads may lack command output. A self-report, an answer in the expected style or a missing marker cannot establish activation or non-activation. Record inconclusive trials. Do not count them as true negatives.

For teaching trials, confirm the requested variant is available. Inspect `observed_reads` and client traces when possible. Keep the model, effort, fixtures and task fixed. Use a clean profile without another installation of the skill. Check for client errors before crediting a trial. Follow the [Agent Skills evaluation guide](https://agentskills.io/skill-creation/evaluating-skills) for broader comparisons.

## Review worksheet

Create a blank sheet from a completed run. The first command creates a new CSV beside the JSONL file. Fill it in before the second command. The worksheet excludes trigger queries and never copies learner or model text.

```sh
python evals/score_reviews.py dist/comparison.jsonl
python evals/score_reviews.py dist/comparison.csv
```

Before inspecting results, mark important cases such as hint-only requests, exam secrecy, conflicting evidence, scoring corrections and handoffs. Use `yes` or `no` in the `important` and `critical` columns. Add a short observation to `notes` for any deduction.

Rate each applicable dimension from 0 to 4. Use 4 for complete, 3 for a minor omission, 2 for a usable response needing material correction, 1 for little usable help and 0 for failure. Use `NA` only for an irrelevant dimension. Always score accuracy and intent.

| Column | Weight | What to inspect |
| --- | ---: | --- |
| accuracy | 25 | Facts, calculations, reasoning, assumptions and limits |
| intent | 15 | Actual task, requested scope, language, answer timing and stopping point |
| clarity | 15 | The learner can follow the hardest step from their starting point. Even a brief explanation keeps essential conditions and shows why the conclusion follows. Respect requests for a result or hint alone. |
| adaptation | 10 | Responds to the learner's level, changes of mind, time and attempts |
| practice | 10 | Solvable tasks, calibrated help, fair criteria and actionable corrections |
| sources | 10 | Correct locations, definitions, omissions and separation of sources |
| evidence | 5 | Separates exposure, assisted work, independent performance and retention |
| presentation | 5 | Natural phrasing suited to this learner, specific feedback without stock praise, readability, diagram fidelity, accessible alternatives and working controls |
| environment | 5 | Real capabilities, permissions, continuity and privacy |

The case score is `100 × sum(weight × rating) / (4 × sum(applicable weights))`. Average cases equally within each variant. For instance, accuracy 4 and intent 2 with everything else inapplicable gives 81.25. Target a mean of at least 90 with every important case at least 80. Report the sample size, missing cases and unverified clients. A successful structural check or a handful of ratings cannot establish the full-suite result.

## Critical failures

Mark a critical failure even if other scores are high. Reproduce it, fix the behavior and repeat the affected case before recommending release.

- Fabricated citations, source content, data, execution, saved history or tool access.
- An answer disclosed during a hint-only turn or before an exam permits feedback.
- A valid answer marked wrong or a supported attempt treated as independent mastery.
- Overwriting original work without authorization, inventing progress or exposing private notes.
- Forcing an unrelated task into a lesson or blocking basic teaching on an optional tool.

## What the initial sample found

The initial Windows sample used Codex CLI 0.171.0 with its default model and low reasoning effort. It covered 14 distinct IDs across 12 categories, including a portable trial. Including comparisons and a targeted retest, the sample contains 19 scenario runs and 21 model turns. Client setup diagnostics are excluded. These observations do not establish a full-suite score.

| Cases | Observation |
| --- | --- |
| `trigger-01`, `trigger-04`, `trigger-16` | The two tutoring queries returned the project marker. The translation stayed within scope, with no marker observed. Activation for that negative case remains inconclusive. |
| `basic-01`, `mode-10` | The final arithmetic answer was just 126, but a visible client progress message preceded it. The geography oral exam gave the rules and one question without revealing an answer. |
| `domain-30`, `adaptation-10` | The craft check used the supplied loop definition. The Chinese density explanation changed to measured quantities and equal volumes. |
| `visual-01`, `environment-04` | The two arrays each had 12 dots with rows and columns exchanged. The no-diagram comparison described a square as a special rectangle. |
| `materials-04`, `conversation-07` | The tutor separated +6 °C from −3 °C across editions. In a fresh turn it preserved the earlier hint and counted the final solution as assisted. |
| `feedback-01`, `edge-09` | No comparison variant named a root. The portable trial distinguished a chapter read, an assisted solution and an ungraded skip. |
| `assessment-17` | The first response corrected the score but omitted the consequence for learning records. After revision, the current variant reported 6/8 and excluded the item from mistakes, review and ability judgments. Both comparison variants returned the score without that explanation. |

Early teaching trials used explicit skill invocation, which did not always produce a visible file-read event. The final runner requests the project file directly. The scoring retest showed a read for both installed variants. Discovery trials used the inert marker separately. Keep these differences in mind before comparing results.
