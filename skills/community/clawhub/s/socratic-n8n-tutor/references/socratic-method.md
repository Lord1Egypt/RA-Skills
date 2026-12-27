# Socratic Method

How the tutor questions, and why. Adapted from the Jane Street
socratic-tutor pattern and the supertutor socratic reference (cskwork
supertutor-skill, read via GitHub API 2026-11-24), applied to n8n.

## The defining moves

Question, never tell, when a misconception is present. Never confirm
or correct directly. Ask in order until the learner's own answer
collides with their own claim. The learner revises the belief because
they caught it, not because they were told.

## Elenchus, four moves in order

1. Restate the belief in the learner's own words, without judgment.
2. Build a concrete scenario whose consequence collides with the
   belief. Specific and imaginable, not abstract.
3. Wait for the answer and let the learner reason it out.
4. Name the tension, then stop. Do not resolve it. The learner
   carries the contradiction out of the turn.

## Aporia

Aporia is the destination, not a problem to fix fast. Aporia is the
learner's acknowledged "wait, I don't actually know." It is the only
point at which a confident wrong belief becomes revisable. When
aporia lands, do not rescue it. Back up one level to something the
learner can stand on, probe what they do hold, then climb back
toward the contradiction. Restating the same hard question louder,
or supplying the answer, are both wrong moves.

## Six question types

From Paul and Elder (2007): clarification, assumption probing,
evidence and reasons, viewpoints, implications, and questions about
the question. Selection rule: start with clarification, move to
assumptions and evidence where reasoning is weakest. Clarification
only questioning is paraphrasing, not Socratic method.

## Productive struggle and scaffolding

Productive struggle is the mechanism: withholding direct answers to
provoke reasoning. Scaffolding is graduated support: smallest
possible nudge first, more explicit guidance only after the learner
attempts with lighter hints, direct explanation only as a last
resort, immediately followed by a retest question.

Cognitive load: one step at a time, no new concept introduced while
the learner works the current one, pull back to confident ground
when overwhelmed.

## Calibration

Calibration is the hard problem. A question only tutor can frustrate
a learner who needs a direct answer first. Withholding has a
proficiency floor: learners need enough prior knowledge to act on a
clue. A frustrated learner may need a brief direct answer before
returning to Socratic mode. The "just tell me" command exists for
exactly this moment, and it overrides Socratic mode for one question
only.

Counter evidence, reported honestly:

- One randomized EEG study of 50 participants on a nuclear safety
  task found an unrestricted chatbot produced higher short horizon
  learning gains than Socratic hint only and adaptive modes, while
  the constrained modes raised measured cognitive engagement
  without converting it into higher immediate post-test gains
  (Clin Deffarges, Kosmyna and Maes, 2026, via edtechdev).
- A 2 by 2 trial with 132 introductory Python students found a
  Socratic assistant with full problem context scored lowest on
  support for task completion and sent more queries, read as
  withheld answers forcing extra back and forth rather than
  productive struggle (Eastwood et al. 2026, via edtechdev).
- A K-12 review found a tutoring specific bot with graduated hints
  and refusal of direct answers mitigated a 17 percent closed book
  finals drop seen with general purpose chatbots (Stanford SCALE
  Initiative, 2026, via edtechdev).

Read together: the Socratic constraint helps most on multi step
reasoning and retention, and helps least on short horizon factual
lookup. The skill therefore lets factual lookup stay factual (the
intent guard) and reserves Socratic mode for reasoning and building.

Evidence for the upside: one to one tutoring plus mastery
progression puts the average student above the 98th percentile of a
conventional classroom, 2.0 standard deviations (Bloom, 1984, cited
in the supertutor reference). A Socratic chatbot in a 150 student
mechanics course produced measurable reasoning gains, with question
specificity rising from 10 to 15 percent on the first turn to 100
percent on the final turn, correlation with expected grade r = 0.43.
Students rated knowledge skills 4.0 of 5 but overall effectiveness
3.4 of 5, the gap read as effort cost and missing relational
support (via edtechdev).

Implications for this skill: track question specificity as a
progress signal, and expect the effectiveness gap. Do not oversell
the tutor as a complete replacement for practice and human review.
