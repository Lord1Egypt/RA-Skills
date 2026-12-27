---
name: honest-job-hunt-interview-prep
description: |
  Build a written interview brief: likely questions with what
  each probes, STAR answer outlines from the master profile
  only, questions to ask, gap prep, and a company angle from
  the posting. Use after the honesty check, when the user asks
  for interview prep.
license: MIT
metadata:
  version: "0.1.0"
---

# Interview Prep

Interview prep is a written brief, not a rehearsal. It tells
the user which questions are likely, what each question is
really probing, which of their own stories answers it, where
the gaps will be probed, and what to ask back. Every answer
outline comes from the master profile. Nothing is scripted
word for word: a memorized script sounds memorized, and a
follow-up question breaks it.

## Inputs

- The tailored resume and the honesty report for this
  posting.
- The requirement map, with MATCH, PARTIAL, and GAP labels.
- The posting text, for the company angle.
- The master profile, for STAR outlines.

## Steps

### 1. Likely questions

Write 8 likely questions, each with what it probes, in one
line. Derive them from three sources:

- The top requirements: "Tell me about a time you did X"
  for each of the top 3 must-haves.
- The gaps: one question per GAP item, because a good
  interviewer probes exactly there.
- The role shape: one question about working style, one
  about a failure or a hard trade-off, one about why this
  company and role.

For each question, state what it probes. Example: "Probes
whether the scale claim on the resume holds up under
follow-up questions." The probe line is what makes the
brief useful: it tells the user what to prove, not just
what to say.

### 2. STAR outlines from the profile only

For the 5 most likely questions, write a STAR outline:
Situation, Task, Action, Result, in 2 to 3 sentences each,
drawn only from the resume and the profile. Every number
matches the profile digit for digit, with its evidence ID.
No invented detail. If the profile holds no story for a
question, say so and mark it a preparation gap, with the
closest adjacent story named honestly.

Do not write full scripts. Outlines leave room for the
user's own words, which is what survives follow-up
questions.

### 3. Gap prep

For each GAP item in the honesty report, write the question
most likely to expose it and an honest answer shape: name
the gap in one sentence, name the adjacent strength, name
the concrete step being taken to close it. Never rehearse
denial. A gap admitted cleanly, with a step attached, reads
as self-knowledge. A gap papered over reads as a risk.

### 4. Questions to ask

Write 5 smart questions to ask them, grounded in the
posting: about the team, the first 90 days, how success is
measured, the hardest part of the role, and one question
tied to a specific posting detail. No generic questions
that could be asked anywhere. Each question carries the
posting line it came from.

### 5. Company angle

One short paragraph: what the company does, in the posting's
own terms, and why the user's background fits this role
specifically. Only facts from the posting or supplied by
the user. No invented company facts, no market claims, no
funding or growth claims unless the posting states them.

## Output

One file: `interview-brief.md`, from
`templates/interview-brief.md`. Report the count of
questions, the count of gap-prep items, and any question
with no profile story behind it. The brief is preparation.
It never claims to predict the interview.
