# Choosing, testing and scheduling questions

For a user who wants ongoing tracking. A question here is a prompt in the tools. These are working rules from our own tracking, based on a few runs, not laws.

The best set is the smallest one that still finds most of the useful pages within the budget. Don't fill up to a number. Suggestions from setup are candidates too, not a set to approve whole.

## 1. Pick different angles

A reworded question mostly returns pages you already know. A new angle returns new ones. Take one question per angle:

| Angle | Example |
| --- | --- |
| Best of | "best <category> for <audience>" |
| Another audience or constraint | "<category> for <small group> with <feature>" |
| The job | "how do I <job>" |
| Price | "how much does <category> cost" |
| Where to buy or find it | "where can I find <thing>" |
| Alternatives and comparisons | "<competitor> alternatives" |

Price and "where do I find" questions brought the most new pages in our own link building tracking. Most rewordings of "best X tools" brought none.

With few questions, test new angles. With many, work on the ones whose answers never name the brand, and pause near-copies.

## 2. Test before you schedule

1. **Read what exists.** `list_ai_visibility_prompts`, `list_ai_visibility_answers` and `get_ai_visibility_settings` cost nothing. Keep a private copy of the prompts and settings as they are now, so every change can be undone.
2. **Draft a few candidates**, one per missing angle. Follow the privacy rules in `SKILL.md`: Search Console terms stay private until the user approves the exact wording.
3. **Quote.** `estimate_ai_visibility_cost` with `promptCount` set to the number of candidates gives the most one run of them can cost and what they would add in an average month. It answers in dollars. When `get_ai_visibility_access` says `billing: credits`, the run is paid in credits, so ask for a maximum in credits and check it against the run's own quote.
4. **Ask.** Show the exact questions, engines, markets, the most the test can cost and what happens afterwards. Get the approval `SKILL.md` step 2 requires: each question and its recurring use. Only `active` prompts run, and what `active` means depends on tracking:
   - **Tracking off** (`enabled: false`): a run you start still works and nothing repeats. But every active prompt starts repeating once tracking is turned on, so pause the ones you drop first.
   - **Tracking on**: an active prompt also joins the schedule until you pause it. Say so before asking.
   - **Only a one-off yes**: don't add a prompt. Use `create_ai_overview_check` instead: up to 10 searches, Google only, no settings changed.
5. **Add and run once.** Add the approved ones with `batch_update_ai_visibility_prompts` and `status: proposed`: those never run. Read the prompts and settings back. Engines, markets and frequency must match what the user approved: the estimate can assume another market than the one the workspace has. Fix a difference or ask again. Only then set them to `active` and call `create_ai_visibility_run` with their `promptIds`, so only the new ones are paid for. Check its quote against the approved maximum before confirming. When the settings say `collector: agent`, this tool refuses: the user's own agent asks the questions and imports the answers.
6. **Wait** 10 to 30 minutes, then read the answers per `promptId`. The monthly cap counts test runs too, and a run over the cap is dropped after it was queued. If nothing arrives, check the cap and the balance. Don't start the run again blindly.

## 3. Score each question

Compare like with like: one day of answers per question, on the same engines and market. For a tracked question take its newest full day. Treat a URL with and without `www.`, tracking parameters or a trailing slash as one page. Then count for each question:

- **New shared pages**: pages no other question found that two or more engines cite. With only one engine, one run can't show this: leave the question undecided until a second approved run on another day, then count pages that came up in both.
- **Overlap**: the share of its pages that its closest question also found.

| Result | Do |
| --- | --- |
| One or more new shared pages | Keep |
| None, and about a third or more overlap | Pause (`status: paused`, never delete: the history stays) |
| None, and little overlap | Undecided. Test once more on another day, or pause it when money is tight |

Decide one question at a time, weakest first, and score the rest again after each pause. Two new questions that find the same new pages each look worthless next to the other: keep the better one.

One run shows which pages come up. It never proves that mentions went up or down. The same question asked on two days shared only 8 to 12 of its top 15 pages, so ignore small differences.

## 4. Set how often each one runs

- **Weekly** for most questions.
- **Daily** for a few core buyer questions, and for gaps where links or content are being worked on right now. Move them back to weekly afterwards.
- **Monthly** only as a rough snapshot. One answer per engine can't tell a change from chance.

Priority sets the rhythm unless the workspace changed it: High runs daily, Normal at the settings' cadence, Low monthly. Check the priority of a suggestion before approving it, or set `cadenceOverride` on the prompt. Weekly prompts run on Mondays, monthly ones on the 1st.

Give each question a `category` for its topic. `get_ai_visibility_overview` can then be read per topic.

**Engines before markets.** Engines cite largely different sites. Cover the ones the buyers use before adding a market. Some cost about five times as much per answer: when money is tight, use those only for core and gap questions (`enginesOverride`).

## 5. Leave room in the cap

A scheduled run is skipped when the average month or what this month already cost plus this run is over `monthlyBudgetUsd`. So:

- A cap below the monthly estimate stops every scheduled run.
- A cap just above it can lose the last run in a month with five Mondays.

Recommend a cap that covers five weekly runs plus every daily run. About a fifth above the monthly estimate does that. Add the cost of planned tests. The smallest cap the setting accepts is 1 US dollar, so a small set gets that. The user decides the amount. Re-estimate after every change of prompts, engines, markets or frequency.

## 6. Compare the right periods

- **Weekly questions**: the last 4 weeks against the 4 before, by topic, never one question alone. The baseline takes 4 weeks, the first real comparison 8.
- **Daily questions**: 7 days against 7 is the shortest useful read, 28 against 28 the better one.
- **Never across a change.** When questions, engines, markets or frequency changed, start a new baseline on that date and tell the user. The tools still show the window before, so say that it doesn't compare.
- **After a change to how brands are matched**, the last 90 days of answers are matched again. Start a new baseline here too, and don't compare with numbers from an older report.

## 7. From pages to targets

1. Open each new page before calling it a target. Many are help docs, homepages or product sites.
2. Rank sites by how many different topics cite them. Near-copies of a question count as one topic.
3. For weekly questions, count runs, not days: a page the same question cites in two of its last four runs keeps coming back, and one cited by two or more engines in a single run is a good lead.
4. Then `find-link-targets` and `judge-link-targets` as usual.

## Example

Pawlane (invented) sells scheduling software to dog groomers. It has one active question, "best scheduling app for dog groomers", with answers from four engines in one market. Scheduled tracking is still off. The user approves four test questions: 4 questions x 4 engines = 16 answers at most.

| Test question | New shared pages | Overlap | Decision |
| --- | --- | --- | --- |
| "top dog grooming software" | 0 | 60% | Pause: a rewording |
| "how much does dog grooming software cost" | 4 | 20% | Keep, weekly |
| "how do I stop no-shows at my grooming salon" | 3 | 5% | Keep, weekly |
| "scheduling app for mobile groomers with route planning" | 1 | 40% | Keep, weekly |

The agent pauses the rewording. The first question stays, now daily. Together that is about 174 answers in an average month and 184 in a long month with five Mondays. The agent quotes both, proposes a cap a fifth above the estimate (or the smallest one the setting accepts), and turns tracking on only after the user approves the four questions, engines, market, frequency and cap.

What it tells the user: "Three of the four new questions found pages we didn't know. I'd track those weekly and your main question daily. In four weeks we have a baseline, in eight the first fair comparison."
