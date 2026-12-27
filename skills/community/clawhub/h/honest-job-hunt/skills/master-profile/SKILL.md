---
name: honest-job-hunt-master-profile
description: |
  Build and maintain the kitchen-sink master profile: every real
  job, number, tool, and credential, each with an evidence ID,
  kept local and outside any public repo. Use when starting a
  job hunt, adding a role or credential, or before any tailoring
  run that has no profile to ground it.
license: MIT
metadata:
  version: "0.1.0"
---

# Master Profile

The master profile is the single source of truth. Every resume
the bundle writes is a selection from it, never an invention on
top of it. Build it once, carefully, and every later stage
gets faster and safer. A thin profile forces guessing later.
A kitchen-sink profile makes guessing unnecessary.

## Inputs

- The user's full work history, in their own words, or an
  existing resume file to expand. If neither exists, ask for
  the history before doing anything else. Never build a
  profile from memory or from a job title alone.
- The template at `templates/master-profile.md`.

## Steps

### 1. Copy the template, keep it local

Copy the template to the working folder, outside any public
repository. Name it `master-profile.md`. Run the privacy
guard on the chosen path before writing personal details
into it:

```text
python3 scripts/privacy_guard.py check --profile <path>/master-profile.md
```

If the guard reports a git remote, move the file first.

### 2. Fill every section, kitchen-sink style

Nothing is filtered at this stage. A detail that looks
irrelevant for one posting is the deciding evidence for the
next. Fill:

- Contact block: name, target titles only if the background
  supports them, email, phone, city and work authorization
  status, LinkedIn URL. Salary expectations stay out of this
  file unless the user insists, and then they stay local only.
- Summary: a long summary, unfiltered. It is raw material,
  not output copy.
- Experience, newest first, every role: employer, title,
  dates (month and year), a scope line (team size, budget,
  users, or systems touched, only where true), 4 to 8
  accomplishment bullets per role, tools used in that role.
- Education: degree, school, year, honors and GPA only if
  3.5 or above and early career.
- Certifications and training, with years. A credential
  without a year is a question, not a fact: ask.
- Skills, split: technical (tools actually used well), soft
  skills (only ones backed by a concrete example in the
  experience section), languages (with honest level).
- Extras: side projects, volunteer work, awards, speaking.
  Each with dates and a one-line outcome where true.

### 3. Metric excavation

Before any tailoring run, ask for real numbers. For each role,
ask: how many, how often, how much, who benefited, what
changed before and after. Accept honest ranges and keep them
marked as ranges, for example "30 to 40 tickets a week".
When no number exists, record scope, frequency, who
benefited, or before/after framing as the honest substitute.
Never write a placeholder number into the profile. A missing
number is a gap entry, not a zero.

### 4. Evidence IDs

Give every checkable fact an evidence ID, in the form
`[E1]`, `[E2]`, numbered in file order. A fact is checkable
if a recruiter could ask about it: an employer, a title, a
date, a metric, a tool, a credential. One ID per fact. The
evidence checker in stage 4 verifies draft bullets against
these IDs. Session answers given later get `[A1]`, `[A2]`
IDs in an answers file, and the same checker verifies them.

### 5. Learning in progress, with a concrete step

Learning goes in only with a concrete step: course name plus
enrollment, exam booked with a date, or project shipped.
Example: "Learning: Kubernetes (CKAD exam booked Nov 2026)".
No concrete step, no listing. A vague "familiar with" is not
evidence and never enters the profile as a skill.

### 6. Review pass

Read the profile back and check:

- Every date range is month and year, with no gaps silently
  bridged. A gap is listed as a gap, with a one-line note
  only if the user supplies it.
- No stretched verbs. "Led" appears only where the user led.
  "Contributed to" stays "contributed to".
- Team sizes, budgets, and percentages match what the user
  said, digit for digit.
- No skill appears in the skills section without evidence in
  the experience or extras sections, except learning items
  with concrete steps, which are marked as learning.

### 7. Maintain it

The profile only grows by confirmed additions. Tailoring
edits never touch it. When a new role, credential, or number
is confirmed, add it with a fresh evidence ID and the date
added. When something is no longer true, mark it superseded
with a date, never silently delete it. The history of what
was true, and when, is part of the evidence.

## Output

One file: `master-profile.md`, local only. Report back: the
number of roles, the number of evidence IDs, the open gaps
(missing numbers, missing years), and any learning items
awaiting a concrete step. Do not proceed to tailoring in the
same reply unless the user asks: the fit gate is the next
stage, and it needs a posting.
