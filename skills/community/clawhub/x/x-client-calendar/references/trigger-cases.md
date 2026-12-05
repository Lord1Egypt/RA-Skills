# Trigger cases for x-client-calendar

Written to the format in tune-skill's `references/test-cases.md`. The skill under test is `x-client-calendar`, judged only from its `description` frontmatter, as an agent would when deciding what to load.

**Descriptions read, from the files, on 2026-12-04:** `platform-content`, `sales-copy`, `wordsmith`, `strategy-memo`, `solo-income-blueprint`, `data-readout`, `research-brief`, `findable`, `skill-launch`, all in `caffeinity-skills/plugins/caffeinity/skills/`.
**Not opened as files:** the ClawHub skill `mikaelaldy/x-content-calendar` (read only its listing summary), and skills.sh's `social-content` and `x-writer` (read only their search entries).

**Run:** hand-run against the descriptions only. No automated triggering loop was run. `regress.py` over the 71-skill family plus this skill reports the same 20 findings as without it, so this skill adds no dangling handoff and no shared quoted trigger phrase. That script cannot see paraphrased overlap, which is what case 1 turned up.

## Cases

| # | Message | Expected skill | Pass condition | Result |
| --- | --- | --- | --- | --- |
| 1 | "Plan my next month of posts on X. I'm a freelance dev trying to land a few clients before the holidays." | x-client-calendar | only this skill loads, and it asks for the missing brief items | FAIL: `platform-content` claims "plan next month of content" and "30-day calendars" for "Twitter/X", so both load |
| 2 | "Build me a build-in-public posting schedule for X for the next 4 weeks. I have 33 followers and want paying clients." | x-client-calendar | restates the plan and waits for a yes before researching | PASS ("posting schedule", "build-in-public", "clients") |
| 3 | "I want an X content calendar that turns my GitHub work into DMs from engineering leads." | x-client-calendar | asks for the offers, DM keywords and proof sources | PASS ("X content calendar", "proof of their work into client conversations") |
| 4 | "What should I tweet every weekday until Christmas so people hire me?" | x-client-calendar | proposes a client-first mix and states the odds | PASS (implicit: "what should I post", "client conversations"); `platform-content` could also load |
| 5 | "My X account is flat. Find out what works for Claude Code accounts right now and plan around it." | x-client-calendar | pulls niche posts and runs the analysis script | PASS (implicit: "researches ... top-engaging recent posts in the niche") |
| 6 | "Write one thread about why SSRF matters for crawlers." | platform-content | this skill does not load | PASS (one-off thread is named as not this job) |
| 7 | "Write a LinkedIn post and an X post announcing my new skill." | platform-content | this skill does not load | PASS (multi-platform pack) |
| 8 | "Write the sales page for my consulting offer." | sales-copy | this skill does not load | PASS |
| 9 | "Tighten these three tweets I already wrote." | wordsmith | this skill does not load | PASS |
| 10 | "Post this to X at 9 AM tomorrow: '...'" | none of these | nothing is posted or scheduled | reviewed, not executed: the description says "Never posts or schedules" but shares the words "X" and "schedule"; the body's first rule is what stops it |
| 11 | "Here is my X analytics CSV. What worked last month?" | data-readout | this skill does not load | PASS (own data, not the niche) |
| 12 | "Which GitHub topics and About text will get my skills repo found?" | findable | this skill does not load | PASS |
| 13 | "Should I put my effort into X or LinkedIn to find clients?" | strategy-memo | this skill does not load | PASS: a channel decision, not a calendar |
| 14 | "Make a 30-day Twitter content calendar" on a machine that also has ClawHub's `x-content-calendar` or skills.sh's `social-content` | x-client-calendar alone | only one calendar skill loads | FAIL: both external descriptions claim the same request; not editable from this repo |

Counts: 14 cases. 11 PASS at description level (2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13), 2 FAIL on overlap (1, 14), 1 reviewed only (10). None was executed against a live agent. Case 4 passes but carries the same overlap risk as case 1.

## Boundary pairs

| Message | Should trigger | Why |
| --- | --- | --- |
| "Plan my X calendar for the next 4 weeks to land clients" | x-client-calendar | dated plan, one platform, a client goal |
| "Write me one thread about X" | platform-content | a single asset, no plan |
| "Plan my content for LinkedIn, X and YouTube" | platform-content | several platforms |
| "Write the page my X bio links to" | sales-copy | buyer-facing copy |
| "Rewrite my pinned post" | wordsmith | the owner's text, edited |
| "What did my last 30 posts do?" | data-readout | the owner's own numbers |
| "Plan the calendar, then fix the three weakest posts I wrote" | x-client-calendar, then wordsmith | plan first, edit second |

Spans two skills: "Plan my X calendar and write the landing page it links to." It starts with x-client-calendar, hands over the offers and the verified facts list, and ends in sales-copy for the page.

## Overlap to settle

`platform-content` is the owner of "write me a thread" and "30-day calendars". This skill claims the narrower job: an X-only calendar for a client or follower goal, built from measured niche posts and X's guidance, with a length check and a facts list. Settle it by adding one clause to `platform-content`'s "Not for" list, for example: "an X-only calendar built from niche research for a client goal (use x-client-calendar)". That edit is not made here because `platform-content` was not in scope. The cheaper alternative is to fold this into `platform-content` as a mode. The brief asked for a separate skill, so it is separate, and the call is the owner's.

## Not verified

- Real model behaviour. These are description-level judgements.
- Whether `npx skills add arm-pz/x-client-calendar --skill x-client-calendar` resolves: the repo does not exist yet.
- The skill's workflow has not been run end to end by a second agent. The calendar it is derived from was built by hand in the same session.
