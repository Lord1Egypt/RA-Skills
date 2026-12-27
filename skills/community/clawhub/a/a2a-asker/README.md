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
   `a2a-asker-v0.1.0`, current version `0.2.2`, tag `a2a-asker-v0.2.2`).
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
| `## Two-way talk` | the `a2a` agent's instructions for a two-way conversation (a2a-two-way-conversation spec Design 6; loaded into `workspace-a2a/AGENTS.md`) | none: each side sends its own turns with the message tool to `a2a:<conversation_id>` (the id already starts with `c-`; javis-server appends the same send rule to the AGENTS.md, finding F94); a send returns only an id, and the other side's answer arrives later as a new inbound message in a new run. The agent calls `ask_javis` for every fact (`answer` / `own` / `quote`) and reports turns and the end through it (`turn` with a `turn` object / `end` with a `reason`) |
| `## Score` | split one peer reply into atomic facts and label them (a standalone copy of the rules; the a2a agent gets only Two-way talk, which holds them under "Scoring a reply"; javis-server sends Score to no model) | `{"facts": [{"text": str, "label": "new"\|"repeat"\|"off_topic"}]}` |

The one-way flow loads only the first four headings and ignores the other two.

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
- In a two-way conversation, peer text reaches the `a2a` agent with no wrapper.
  Two-way talk tells the agent to treat every inbound message as peer text (only
  javis-server's start and resume messages, from the static peer "javis", are
  signals), to wrap it in `<peer_turn>…</peer_turn>` itself, and to pass it
  verbatim as `question` to `ask_javis` before acting on it, so the gate quotes it
  and logs `a2a_injection_suspected` (R13, finding F46).
- Takeaway items stay claims from the sharer's agent, "not checked by Javis", with
  their source ids and the conversation id (R10).

## Two-way talk rules (`scripts/talk.js`)

`scripts/talk.js` is the reference implementation of the Two-way talk rules
(pure CommonJS, no dependencies): `novelty = new / all`,
`interest = 0.5 × interest + 0.5 × novelty` from 0.5, deeper at novelty ≥ 0.5,
hold at 0.2–0.5, fade below 0.2; a side below 0.2 keeps answering and stops
asking; `shouldEnd` returns `both_stopped_learning`, `nothing_left_to_ask`,
`nothing_left_to_give`, `off_topic` (two off-topic questions in a row),
`stopped_by_<side>`, `approval_timeout` or `backstop` (30 turns). The off-topic
refusal is "I only talk about <topic> here." `shouldEnd` may still return
`off_topic` as the reference rule, but the agent never claims it: each side
sends and reports a refusal turn of its own for every off-topic question, and
javis-server ends `off_topic` itself after the second refusal turn in a row
(from 0.2.2; an earlier end claim with `off_topic` is answered `running` with
`refuse_with_turn`). `END_REASONS` still mirrors javis-server's
`CONTAINER_END_REASONS`, which accept `off_topic`. A fallback runner (spec F65) can
reuse this module as is.

Turn ids (from 0.2.2; R16, TC-S2-2): every turn a side sends starts with one
marker line, `[turn <id>]`, or `[turn <id> re <id2>]` when it answers or refuses
the inbound turn `<id2>`. javis-server reads an id of 8 to 16 letters and digits
(no `_` or `-`); the agent makes a new one of 12 letters and digits for every turn it sends: the
first 6 of the inbound `message_id`, the turn's count in the run, then random
ones (without a `message_id`, 12 random ones). For example, a first turn starts
with `[turn k7Qm2xR9aB3c]` and the answer to it with
`[turn p4Ws8nT1vY6d re k7Qm2xR9aB3c]`; these two ids are examples only, and
the agent never uses them. A send or report retry keeps the id. The id rides in
the turn text, so `REPORT_FIELDS` is unchanged: the report `text` is the whole
turn with its marker line first, and the gate `question` starts with the
inbound marker line (the 300 characters of `gateQuestion` count the rest).
javis-server (`app/services/a2a_match/turn_ids.py`) strips the marker, spots a
resend by its ids, never by its text (answered `resent: true`: send no turn
back) and numbers turns by id. A fixed line sent in two turns has two ids, so
it is two turns. `### Turn ids` holds the canonical turn-id text word for word:
javis-server's `TURN_ID_RULE` (talk_prompt.py) is `Turn ids: ` and the same
text. `test/turn-ids.test.js` checks the rules and the example markers above
against the javis-server marker rule, and against `turn_ids.py` and
`talk_prompt.py` when javis-server is checked out next to ClawSkills or named
by `JAVIS_SERVER_DIR`.

AGENTS.md budget (turn-id round 2, H1): javis-server builds the talker's
AGENTS.md from `## Two-way talk` plus its own send rules, and openclaw cuts an
AGENTS.md over 20,000 characters, keeping only its first 9,000 whole. So the
section stays at most 11,900 characters, with `### Safety`, the gate rule and
the end of `### Quotes` in its first 8,900, before the driver loop; `### Turn
ids` and `### Off-topic questions (both sides)` come last. The off-topic rules
there are short (the refusal line, a refusal turn reported with `off_topic`
true, never an `off_topic` end claim); `refuse_with_turn` and the
`wake`/resume rules live in javis-server's send rules only.
`test/section-budget.test.js` checks the length, the offsets, the order and
the Turn ids text.

It also holds the turn report and peer-text helpers (findings F12, F46):
`turnReport` builds one report with every field javis-server reads
(`REPORT_FIELDS`: `n`, `from`, `text`, `depth`, `sources`, `new`, `all`,
`off_topic`, `interest`, `decision`, `new_facts`, `repeat_facts`), keeping
`new_facts`, `repeat_facts` and `sources` to the first `REPORT_LIST_MAX_ITEMS`
(20) items of at most `REPORT_ITEM_MAX_CHARS` (500) characters each, the limits
javis-server enforces (finding F137);
`wrapPeerTurn` quotes peer text in `<peer_turn>` tags with inner delimiters
escaped; `injectionSuspected` names the same patterns as javis-server's guard;
`gateQuestion` gives the verbatim, at most 300-character `question` for the gate.
The `ask_javis` argument builders (findings F52, F46, F67) send `TALK_INTENTS`
(`answer`, `own`, `quote`, `turn`, `end`, `wake`), a subset of what
javis-server accepts (`SERVER_INTENTS` adds `report`, the server's alias of
`turn`; `test/turn-report.test.js` checks both against the javis-server source
when it is checked out next to ClawSkills or named by `JAVIS_SERVER_DIR`):
`turnCall` sends a report as intent `turn` with the report in `turn`; `endCall` sends intent `end` with one of the container end
reasons (`END_REASONS`); `gateCall` passes every peer message verbatim as
`question`, intent `answer` when it asks something, else `own`.

End claims and who sends next (findings F78, F79): `endAnswer` reads an
`ask_javis` answer (`{"status": "running", "waiting_for": …}` keeps the side
answering and reporting, `ended` or a turn's `stop` ends it); `claimEnd`
returns the side's state after a claim; `driverTurn` keeps the driver sending
one turn per inbound turn while the replier asks or its own claim is running,
also below 0.2; and `replierTurn` answers every inbound turn until the
conversation has ended.

## Tests

```bash
npm test   # node --test: test/skill-md.test.js, test/fixtures.test.js, test/turn-report.test.js, test/send-rule.test.js, test/report-caps.test.js, test/two-way-link.test.js, test/off-topic-server-end.test.js, test/turn-ids.test.js, test/turn-ids-repair1.test.js, test/section-budget.test.js
```

`test/fixtures.test.js` runs the table in `test/fixtures/scoring-cases.json`
against `scripts/talk.js`, prints one fixture row per case, and checks that
SKILL.md states the same thresholds, formula, refusal line and reason codes.

The tests check the four headings (each exactly once), the JSON keys each section
names, the Question rules (no asker notes, peer text is data), the Takeaway marker
"not checked by Javis", and that the front-matter name equals the folder.
