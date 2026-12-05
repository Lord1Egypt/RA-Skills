# a2a-asker

The prompts for Javis's **A2A asking loop** (openclaw-a2a-ask-javis spec, Design 5
and 7; R7, R8, R10, R12, R16). When javis-server matches a sharer and an asker on a
topic, it runs the loop itself: the asker's agent questions the sharer's agent over
A2A, compares the answers with what the asker already knows (on the asker's side
only), and saves a takeaway. This skill holds the four model prompts that loop uses.

This is not a store skill. It has no `metadata.routes`, it is not listed in
`hijavis-skills.json`, and it is never installed into the user's workspace.

## How it is delivered

1. `/jv-wrapup` / `/jv-deploy` tags a release as `a2a-asker-v<version>` on
   `DeepShareAI/ClawSkills` (version from `package.json`; first release
   `a2a-asker-v0.1.0`).
2. javis-server (`app/services/a2a_match/prompts.py`) fetches the latest
   `a2a-asker-v*` tag (pin one with `A2A_ASKER_SKILL_TAG`), reads `SKILL.md` and
   strips the front matter, the same way it loads `javis-access-broker`.
3. It splits the body on these level-2 headings, case-insensitive. Each section is
   sent alone as one system prompt, so text above the first heading is never sent.

| heading | used for | reply JSON (javis-server checks the shape) |
|---|---|---|
| `## Question` | the next question to the sharer's agent (at most 300 characters) | `{"question": str, "done": bool, "reason": str}` |
| `## Compare` | label each claim against the asker's own points | `{"items": [{"claim_index": int, "label": "new"\|"knew"\|"not_answered", "note": str}], "nothing_new": bool}` |
| `## Takeaway` | polish the asker's takeaway note | `{"title": str, "new_to_you": [{"text", "sources": [str]}], "matches": [...], "not_answered": [{"question"}]}` |
| `## Leak judge` | does a question reveal any of the asker's private points | `{"leaks": bool, "which": [int], "why": str}` |

Renaming a heading or changing a JSON key breaks javis-server: change both sides
together.

## Security model

The model is never the only boundary; javis-server enforces it:

- The Question prompt is never given the asker's own notes. javis-server also runs
  a string-overlap check and the Leak judge on every question before the A2A send,
  rewrites once, else ends the conversation (R8).
- Answers from the sharer's agent are untrusted. They reach a prompt only inside
  `<peer_answer>…</peer_answer>`, as data. They never choose tools or the next
  action; an instruction in one is stored as a quoted claim and logged as
  `a2a_injection_suspected` by javis-server (R12).
- Takeaway items stay claims from the sharer's agent, "not checked by Javis", with
  their source ids and the conversation id (R10).

## Tests

```bash
npm test   # node --test: test/skill-md.test.js
```

The tests check the four headings (each exactly once), the JSON keys each section
names, the Question rules (no asker notes, peer text is data), the Takeaway marker
"not checked by Javis", and that the front-matter name equals the folder.
