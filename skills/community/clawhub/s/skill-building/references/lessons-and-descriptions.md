# Lessons and descriptions

Read this when writing a description or wording a lesson. Handling the correction itself is in the learning-from-corrections skill.

## Descriptions

The description is the only part of the skill the agent sees before deciding to load it. Write it in the words the user types, lead with the job, and add the symptom triggers.

Weak, then better.

- "Email marketing best practices." Better is "Use when writing the newsletter, a promo email or a welcome sequence. Plans the angle, writes subject options and checks rendering on mobile."
- "Helps with the catalogue." Better is "Use when updating the product catalogue, fixing a price or publishing a new item. Edits only the listed fields and checks the live listing after."
- "A comprehensive framework for code review." Better is "Use when reviewing a pull request or asked to check a diff before merge. Runs the tests, reads every changed file and reports blocking issues first."
- "Skill for skills." Better is "Use when writing a new agent skill or fixing one the agent ignores."

Tests for a description.

1. Take three real requests the user has made for this job, and two from parts of the subject nobody has asked about yet. Would the agent pick this skill from its description alone? If one of them wouldn't match, add its wording.
2. Read the descriptions of the closest neighbouring skills. If two could match the same request, sharpen the boundary in both or merge them.
3. Count the characters. Past about 300 the trigger gets buried. Move the detail into the body.

## Lessons

A lesson is one imperative rule plus the reason. It tells the next agent what to do and why, so it can apply the rule to a case nobody foresaw.

Log, then lesson.

- Log. "Last week the agent booked the plumber for a slot the customer had already cancelled." Lesson. "Re-read the customer's latest message before confirming a booking, because a change can arrive after the job was queued."
- Log. "The client complained that we sent the invoice twice." Lesson. "Search sent mail for the invoice number before sending, because a retried job can send a duplicate."
- Log. "Agent used the wrong price list for the quote again (see ticket)." Lesson. "Quote only from the newest dated price list in the folder, because older lists are kept for history."
- Log. "Owner said the summary was too long and only the decision mattered." Lesson. "Lead status reports with the decision needed in one sentence, because the owner reads the first line and skips the rest."

Checks for a lesson.

- It starts with a verb the agent can act on.
- It holds one rule. If it says "and also", split it.
- It carries the reason, so the agent can tell when the rule applies.
- It has no names, dates, ticket numbers or story.
- It would help on a different kind of case within the skill's subject. Swapping one client or file for another is too easy a test. If it only fits today's example, generalise it or leave it out of the skill.

## Where a lesson sits inside a skill

Put it at the step where the agent will be when it matters, not in a list at the bottom. If the detail is long, put it in the topic's reference file and leave a one-line pointer at the step.
