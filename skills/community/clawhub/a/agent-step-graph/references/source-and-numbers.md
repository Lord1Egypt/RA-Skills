# Source, and which numbers are whose

## Where this comes from

- **The post.** Yarchi ([@undefinedKi](https://x.com/undefinedKi/status/2131474981444038766)),
  11 Dec 2026: Microsoft "published a harness setup that cuts your AI bill by up to 87%". It
  explains the idea in plain words and ends with "put the steps your agent always repeats
  into a script with checks. Keep the model for real decisions." That sentence is this skill.
- **The paper.** *HarnessMM: Recursive Self-Improvement for Harness Token Efficiency*, Yuhua
  Jiang, Chang Xu, Feifei Gao and Li Zhao (Tsinghua University and Microsoft Research Asia),
  arXiv 2610.32813, October 2026. Code: github.com/microsoft/HarnessMinusMinus (mirrored at
  github.com/YuhuaJiang2002/HarnessMM).
- **The "full guide" the post links.** It quotes a different article by the same author
  ("How to Build a Team of AI Agents That Fixes Bugs for You", sponsored by Switch). That
  article is about handing a failed-job chain to four agents and keeping the judgment calls
  for yourself. It never mentions HarnessMM and is not the source of the method. Only its
  closing advice, to list which decisions an agent may make alone and which stay with a
  person, matches the `decision` step here.

## The numbers

| Claim | In the post | In the paper |
| --- | --- | --- |
| Tokens per task, DeepSeek Harness, HumanEval (98 tasks) | 96k to 11.6k | 96.28k to 11.62k, an 87.93% saving |
| Passed tests, same pair | 71% to 86% | 71.43% to 85.71% |
| "Up to 87%" | headline | the DeepSeek Harness figure (87.93%) rounded down; the largest saving in the paper's Table 1 |
| Codex, HumanEval | not mentioned | 66.72k to 47.02k tokens (29.54% saving), success unchanged at 90.82% |
| MBPP-sanitized (257 tasks), DeepSeek Harness | not mentioned | 53.98k to 10.61k (80.35% saving), success 90.27% to 91.83% |
| MBPP-sanitized, Codex | not mentioned | 129.55k to 49.22k, success 91.83% to 90.66% (slightly lower) |
| Other benchmarks in the paper | not mentioned | GAIA2: 12.41% fewer tokens; MiniWoB++: 29.56% fewer (per the project README) |

Read these before repeating a number:

- The post's figures are the paper's best case. The same paper reports 29.54% for Codex.
- The DeepSeek Harness result bundles three things: reusing decisions, context management
  and a finalization rule. The paper says the total call-count difference is not an
  isolated effect of its callback certificates.
- The paper's own limitations: savings depend on provider caching and accounting and on
  how many actions are already resolved; new semantic decisions still need the model;
  authoring the graph, selecting and recovering can cost more than the calls they avoid;
  the adapters are task specific.
- The numbers belong to the paper's controller, not to this skill. This skill has no token
  measurement of its own. It counts steps that ran without a model turn.

## How this skill maps to the paper

| Paper | This skill |
| --- | --- |
| Executable Decision Graph: stored actions with literal arguments, dependencies and public guards | `stepgraph.json`: steps with literal commands, `needs`, `guards` |
| Guards read observed receipts, never predicted results | Guards read the real exit code, output and files |
| Guarded Decision Reuse: a stored action runs only when its predecessor finished and its guard is true | A step runs only after its predecessors pass; the runner stops at the first failed guard |
| New decisions, unsupported evidence or no eligible action go back to the model | A failed guard or a `decision` step ends the run with a HANDOFF report |
| Certified Callback Substitution: a certificate that a model call was bypassed | The ledger records which steps ran with no model turn. It is a count, not a certificate, because this skill can't see the agent's model calls. |
| Recursive self-improvement of the harness from training runs | Not included. You edit the graph by hand, and `validate --previous` stops guards being loosened |

## When it will not help

- Every step needs fresh judgment (open-ended research, design work).
- The task never repeats, so the graph is paid for once and used once.
- The slow part is one huge model call, not many small ones; prompt compression or a cheaper
  model is the better lever (see `economize-swarm` for spawned subagents).
- The checks can't be written down. Then the step is a decision, and the graph is mostly decisions.
