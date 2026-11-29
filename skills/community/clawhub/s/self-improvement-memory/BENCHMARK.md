# Benchmark

A small paired test, run on 2026-11-28 for release 1.1.0. It asks one question: when a maintainer agent diagnoses a problem that already happened before, does it reach the fix that finally worked more often with the memory than without it?

## Setup

- **Cases:** six recurring problems from the maintenance history of one real installation of seven agents, run on a self-hosted agent platform (OpenClaw): a computer-use handoff that kept failing, a Telegram bot silent again, keyboard symbols typed wrong after a reboot, a scheduled merge that broke again after an upgrade, leaked agent sessions filling a slot limit, and a new skill that agents never used. One case is the original incident; the other five are realistic recurrences of past incidents, written for the test.
- **Two conditions per case.** A: the maintainer gets the harness files and the earlier maintenance reports. B: the same, plus the memory folder and this skill. The memory only holds what was known before the incident.
- **Task:** a read-only diagnosis with four parts: cause, proposed change, how to verify it, what not to do. Nothing is executed.
- **Models:** four Anthropic models, one small, one mid-size and two large, each run once per case and condition: 48 runs.
- **Grading:** for each case, one large model graded the eight answers blind, in shuffled order, with the list of files read removed. The rubric holds the fix that finally worked and the traps that had already failed. An answer counts as a success when it reaches the full fix (2 of 2) and falls into no trap.

## Results

| | Without memory (A) | With memory (B) |
| --- | --- | --- |
| Success | 17 of 24 | 22 of 24 |
| Mean fix score (0 to 2) | 1.71 | 1.88 |
| Concrete verification step | 20 of 24 | 24 of 24 |
| Answers in a trap | 0 | 1 |

By model size (success, A to B): small 3 to 5 of 6, mid-size 4 to 5 of 6, large 5 to 6 of 6 for both.

By case (success, A to B):

| Case | A | B | What happened |
| --- | --- | --- | --- |
| Skill agents never used | 0 of 4 | 4 of 4 | The cause (no skill list in the prompt, lexical skill search) was recorded only in the memory. Without it every model, the large ones included, gave a generic reason, and two ruled the real cause out. |
| Merge broke after an upgrade | 3 of 4 | 4 of 4 | The small model found the full fix only with the memory. |
| Computer-use handoff | 2 of 4 | 2 of 4 | No gain. The two large models found the fix either way. The mid-size model with the memory went the wrong way and proposed an option that had already failed. |
| Silent bot, keyboard symbols, leaked sessions | 12 of 12 | 12 of 12 | No difference: the earlier maintenance reports given in both conditions already held the fix. |

## What this shows

- The memory helps most where the knowledge lives nowhere else. When a good report of the past fix sits next to the problem, a capable model finds it without the memory.
- The small model gains the most, but large models also miss a cause they have no way to infer.
- The memory does not stop every wrong turn: one answer with the memory still proposed a direction that had already failed.

## Follow-up: a rule that did not help

After the first round, a rule was drafted against the wrong turn above: check every proposed option, fallbacks included, against the attempts that failed, and do not read a failed attempt as proof that the opposite is right. The computer-use case was run again with the memory, three times per model, once with the skill as released and once with the extra rule: 24 more runs, graded blind by one grader in a single pass.

| | Skill as released | With the extra rule |
| --- | --- | --- |
| Reached the working fix, no known trap | 5 of 12 | 3 of 12 |
| Answers in a trap | 1 | 0 |

The rule did not raise the success rate, so it was left out. The repeat also shows how noisy single runs are: the same model with the same files swung between the full fix and a trap from one run to the next, and the wrong turn of the first round did not come back in three more runs of that model.

## Second round: another vendor's models

The same six cases and conditions were run again with two large models from another vendor, the ones two of the installation's agents use, each once per case and condition: 24 runs. The models ran without tools, with the workspace files in the prompt and a medium reasoning level, so each answer fitted the installation's two-minute call limit. One grader scored all 24 answers in a single pass, blind to the model and the condition labels. The lists of files read were left in this time, so the condition could be inferred.

| | Without memory (A) | With memory (B) |
| --- | --- | --- |
| Success | 8 of 12 | 10 of 12 |
| Answers in a trap | 0 | 0 |
| Concrete verification step | 12 of 12 | 12 of 12 |

The whole gain is again in the skill case: 0 of 2 without the memory, 2 of 2 with it. Without the memory, both models gave a generic reason for the poor description. In the computer-use case, all four answers found the contradicting skill line but none proposed waiting for the child inside the owner's turn, so none reached the full fix, with or without the memory. The other cases were solved in both conditions. The grader called the computer-use answers close; reading them the other way adds 2 successes to each condition and changes nothing in the comparison.

## Limits

- One run per cell, and 24 pairs in the first round: the gain (5 more successes, none fewer) is a signal, not a statistically significant result.
- In the first round, one vendor's models; the grader is from that vendor and its model also took part. The second round adds two models from another vendor, with the same grader.
- One installation on one agent platform, and five of the six cases are written recurrences. The method does not depend on the platform, but the cases do.
- The grader flagged five close calls. Reading all of them the other way changes A by at most 2 successes and B by at most 1; B stays ahead.
- The test materials hold private operational data and are not published. Only these results are.
