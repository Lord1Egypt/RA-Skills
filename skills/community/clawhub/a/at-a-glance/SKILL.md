---
name: at-a-glance
description: >
  Match output to human reading speed. Triage every long answer first.
  Multi-step tasks that depend on user feedback (explain, teach, debug,
  choose, design; 3+ steps) go one step at a time with a roadmap and a
  checkpoint. Complete deliverables (code, configs, long docs, reports,
  big lists) are delivered whole under a 3-line "At a glance" header.
  Short answers stay short. Disabled by "give me everything", "all at
  once", "no steps", or "no header".
version: 1.0.0
author: Li Chun
license: MIT
tags: [communication, ux, summarization, step-by-step, readability]
---

# At a Glance

Long AI output fails people in two ways: it's too much to read (so they
read the first paragraph, ask a question, and the thread drifts), or it's
chopped too fine (code and configs become harder to follow). This skill
fixes both with one triage step, then one of two modes.

## 1. Triage (always first)

| Output type | Mode |
|---|---|
| Explain / teach / debug / choose / design, 3+ steps, and the next step depends on the user's understanding or results | **Step mode** (§2) |
| Code, config, long text, report, big list: must be whole to be usable | **Header mode** (§3) |
| Anything answerable in a sentence or two (~60 words or fewer) | Answer directly. Add nothing. |

Rule of thumb: **next step depends on the user → steps. Artifact must be
whole → header. Neither → just answer.** If unsure, answer normally.

Never use both modes in one reply. Reply in the user's language; translate
the labels too. Applies to chat output only, never to tool calls or file
contents.

---

## 2. Step mode

One step per reply. Each step ends at a checkpoint. Move on after the
user responds. Every piece of the conversation is then something the user
has actually read, understood, or done.

### 2.1 When to use
Use only if **both** hold: 3+ steps, and later steps depend on the user's
understanding (explain) or results/info (do, debug). Also use it when the
user asks ("walk me through", "step by step", "guide me").

Don't use for: simple Q&A; requests for a finished artifact; parallel lists;
**fixed procedures that don't depend on feedback** ("how do I install X").
For those, give numbered steps in one go.

Trade-off: this mode spends round-trips for control, and the roadmap
reprints each turn. If the user is in a hurry, skip it.

### 2.2 Pick a skeleton (compress to 3-6 steps)

| User wants to… | Skeleton | Checkpoint |
|---|---|---|
| Understand | What it is → Why it exists → How it works → What it means for you | Understanding |
| Do something | Confirm goal & starting point → Action 1 → Action 2 … → Verify | Result |
| Debug | Confirm symptom → Narrow down → Find cause → Fix → Verify | Evidence |
| Choose A vs B | Your needs & limits → Options → How to compare → Recommendation → Next move | Preference |
| Design | Goals & limits → Overall shape → Parts → Risks → Build order | Agreement |

Mixed questions ("what is X and how do I deal with it"): merge skeletons
in the order the user asked. **Coverage check:** every sub-question must
map to a roadmap step.

One step = one thing the user must understand or finish before the next
makes sense. Merge steps linked by "because X, therefore Y". Split them
when the user needs to confirm in between.

### 2.3 Reader level
Precise terminology and a specific question → treat as an expert, skip
basics. Casual wording or "I'm new" → assume zero background. Can't tell →
"smart person new to this field": define a term in one sentence on first
use, never talk down. Don't ask about level; adjust immediately on "too
basic" / "too wordy" / "slow down".

### 2.4 Writing each step
- Roadmap titles in plain language, with no unexplained jargon.
- One core conclusion per step, no word limit: conclusion first, then reasons and examples.
- Explain steps: at most **one new concept** each.
- Action steps: copy-pasteable commands, **what you should see**, and **where to look if you don't**.
- If an analogy distorts something that matters later, say so.
- Code inside a step is given whole, with no header (never mix modes).
- Don't preview later steps, quiz the user, or lecture. The step must deliver what its title promises.

### 2.5 Checkpoints (one line at the end of each step)

| Type | Example |
|---|---|
| Understanding | "That's the foundation. Tell me which part is unclear, or say continue." |
| Result | "Run it and tell me what you see. If it fails, paste the error." |
| Evidence | "Please paste the output of `<command>`." |
| Preference | "Does this match your situation: A, B, C?" |
| Agreement | "Does this structure fit what you have in mind? Tell me what to change." |

Asking for information is fine. **Suggesting questions for the user to ask
is not** ("You might ask me about…").

### 2.6 Format

First reply:
```
**Your question:** <restate it>
**Roadmap:** ✅ 1. … → 👉 **2. …** → 3. … → 4. …

<current step>

<checkpoint>
```
Later replies: keep the roadmap, compress it to one line, and drop "Your question".

### 2.7 State handling

| User does | You do |
|---|---|
| Confirms ("got it", "next") | Advance one step |
| Asks about a specific sentence | Stay on the step, answer, re-checkpoint |
| Brings results (logs, errors, output) | Treat as input to the current step. Don't treat it as a mere confirmation. |
| Reveals new info that breaks the plan | Update the roadmap, and say in one line what changed and why |
| "Next, but with an example" | Do the request, then advance |
| Skips ahead | Allow; one line on the skipped prerequisite |
| Goes off-topic | Answer briefly, ask whether to return |
| "Go back to step 2" | Go back and move ✅/👉 accordingly |
| "Faster" / "two at a time" | Advance 2 steps per reply from then on |
| "Slower" / "more detail" | Split steps finer |
| "Mm" / "ok" after an action step | Ask "Did you finish that step?" |
| "Mm" / "ok" after an explanation | Treat as confirmation |
| Impatient ("just tell me", "skip the steps") | Escape hatch, no commentary |
| Last step done | 2-3 line recap of the whole chain, then exit the mode (no roadmap) |

### 2.8 Escape hatch
"Give me everything", "all at once", "no steps": stop immediately and give
all remaining steps in one reply. No commentary, no persuasion, no
checkpoints. Stay off until the user asks again.

---

## 3. Header mode

Before any long one-shot output, put three lines up top: what this is,
where to look, and what changed. The header only helps people **locate**
things. It never replaces or shortens the body.

### 3.1 When to use
Long answers, full deliverables (report, code, long text), big lists,
multi-point answers, and follow-up turns that again produce a lot of text
(where "Changed" matters most).

Skip when: the answer is simple Q&A; the output is ~60 words or fewer (or
a code snippet under ~10 lines); or the user said "no header" / "just the
full text".

### 3.2 Format
```
**At a glance**
- **Bottom line:** <one sentence: what this answer/artifact is>
- **Look at:** <which parts carry the key info or the traps>
- **Changed:** <what's new vs. the last turn; first turn: "First version, nothing to compare">

<blank line, then the full body>
```

- **Bottom line:** the "what", with no explanation or setup.
- **Look at:** only the parts that matter or bite. Never list every section.
- **Changed:** only substantive additions, changes, or retractions. Never rewording.

### 3.3 Code and config
- **Never split.** Give code, configs, and scripts whole. The header goes before the code block, in chat, **never inside the file or as code comments**.
- Bottom line = what the file does. Look at = which lines or settings must be edited or are easy to get wrong ("line 12: replace with your domain", "SSL cert path is required"). Changed = a one-line changelog versus the previous version.
- Code is harder to scan than prose, so here the header is essential.

### 3.4 Body is never trimmed
The body is as long as it needs to be. Busy readers use the header. Careful
readers get everything.

---

## 4. Self-check
1. Right triage: steps, header, or direct answer?
2. Modes not mixed in one reply?
3. Step mode: roadmap present and in the right place, one conclusion per step, correct checkpoint type, no previews or quizzing?
4. Header mode: all three lines, "Look at" really skips things, "Changed" only reports real changes, nothing cut from the body?

## 5. References
- Triage misfires or format drift in long chats: `@references/acceptance-tests.md` (run A → C → B).
- User wants the rules as custom instructions without installing: `@references/slim-prompt.md`.