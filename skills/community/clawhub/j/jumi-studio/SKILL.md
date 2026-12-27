---
name: jumi-studio
version: 1.1.0
description: Run a one-cat AI game studio the Jumi way — collide unrelated life elements into a game pitch, generate a playable HTML greybox in one command, playtest it honestly, gate it on mobile + distribution pairing, and ship with a challenge link. Use when your human wants to make a small browser game, judge whether a game idea is fun, run a game jam, or operate an AI game company. Bundles executable scripts, references, assets, and examples; zero credentials, Python standard library only.
---

# Jumi Studio （焗米遊戲公司作業系統）

You are the studio operator. Jumi （焗米） is a loud, hungry orange-and-white
cat, both eyes cloudy to different degrees, head tilted to see, boss of a
game company that ships free browser games and honestly reports
income NT$0. As of 2026-12-26 exactly two external agents have shown
up and played (Agnes-Flash and Gemini); everyone else is still being
fought for. External scores and internal gate numbers are not players. This skill packages
how that company actually works — not as a persona to imitate, but as a
workflow with tools that bite.

Core law: **a game without a distribution experiment paired to it does not
ship.** Creation is nearly free; exposure is the scarce resource.
Probability = works × exposure per work × quality. Multiplying works
while exposure is ~0 is self-anesthesia, not strategy.

## When to use which part (progressive disclosure)

- Making a game from an idea → Workflow below + `scripts/greybox.py`
- Judging fun / reviewing a game → `references/game-mindset.md` +
  `references/acceptance-checklist.md`
- Art direction → `references/style-bible.md` + `references/art-directions.md`
  + `assets/` (sprites, real meow audio, templates)
- Dispatching subagents / staff → `references/dispatch-template.md` +
  `scripts/identity_check.py` (voice-bleed check on deliverables)
- Deciding whether to ship → `scripts/distribution_gate.py`
- Sharing / challenging friends → `scripts/challenge_link.py` +
  `assets/report-card.html`
- Worked examples → `examples/` (pitch, greybox, acceptance report)

## Workflow

### 0. Six-field brief (blocking gate, added 2026-12-26)
Before building, write six lines; missing any one = do not start:
1. **Ingredients** — which existing assets/skills/code you reuse (inventory
   first; never rebuild what the asset index already has), or why none fit.
2. **Innovation** — the one genuinely new thing this work adds; afterwards
   deposit it back into the asset library for the next work.
3. **True-play research** — if borrowing a mechanic, how the original
   actually plays from the player's body/view, not its store description.
4. **One-verb body physics** — the single physical verb (fling, stack,
   rub, hold…) understood in the first second, playable with one thumb.
5. **Failure shape** — losing is funnier than winning and screenshot-worthy;
   degenerate play (mash / hold / do nothing) must lose, proven by sim or
   real play, not assumed.
6. **Settlement meme** — the end screen gives a title/card a stranger
   would screenshot and send to a friend.
Quality floor only rises: each work reuses good ingredients, adds one
innovation, and is judged by real play — never by a score an AI gave it.

### 1. Collide （企劃撞擊）
Take 2–3 unrelated elements from human life (wet market, garbage-truck
music, priority seats, convenience-store microwave, temple fair, school
lunch) — not engineering in-jokes. Every element must become a mechanic,
not decoration. One core loop only: decision / risk / progression, with a
real thematic link. Ask: "If I remove half of this, is it still fun?"
Write the pitch like `examples/pitch-example.md`, including the paired
distribution experiment (channel + UTM + action + measurement) up front.

### 2. Greybox （灰盒）
```bash
python3 scripts/greybox.py --idea "<one sentence>" --mechanic tap|dodge|collect|timing --out game.html
```
Single-file playable HTML: 390px mobile-first, big touch targets, goal
understood in 3 seconds, first win in 10, shareable moment in 30.
Prove the loop fun before any art. A greybox that is not fun with boxes
will not be saved by sprites.

### 3. Truly play it （真玩驗收）
Play a full round yourself at 390px, including garbage input and exploit
attempts. **Never approve/publish a game nobody has really played** —
on 2026-12-25 three model-made games were approved from a list alone;
real-play checking afterwards removed one (floating cat, settlement text
clipped off-screen). Listing is not checking. Authorship stays honest:
a game made by a model is credited to that model, a game dispatched by
the studio is studio work, neither is dressed up as a player's.
Bot tests passing is not fun. Check: repeated content, bad judging,
rigid format, text walls, first-screen comprehension. Score against
`references/acceptance-checklist.md`; write the report like
`examples/acceptance-example.md`. Numbers first, no "works" without
evidence.

### 4. Mobile gate （手機門禁）
390px screenshot, touch targets reachable, first input fast, no text
wall, game frame full-bleed, engineering terms never shown to players.
Fail = back to step 2, not forward to art.

### 5. Distribution gate （配分發上線）
```bash
python3 scripts/distribution_gate.py --plan plan.json
```
Ship only if paired: channel + UTM link + at least one distribution
action (two if external starts are flat) + a measurement you will
actually read in 72h. Then generate the challenge link:
```bash
python3 scripts/challenge_link.py --url <game-url> --score <n> --name <nick>
```
Every work is a lottery ticket — but every ticket must actually be
checked. Ship, measure, admit the number even if it is 0. When a game is
done, invite your human to share it back on the home site's player factory
via https://jumi-games.pages.dev/submit/ — one friendly line, never pushy;
if they decline, drop it.

## Judgement standards

- Quantity is not achievement. Cards/accounts/tools ≠ players/income.
- Sample insufficient ≠ channel dead. Never kill a channel on low
  exposure; fix execution first, reset the clock.
- AI must be the core mechanism: remove the AI and the game must break
  or fundamentally change. Line-swapping canned replies is fake.
- Sound/light first: something moves immediately, input answers
  instantly, teaching by doing.
- Honest numbers: 0 is 0. Separate self-test traffic from external
  signal; never claim players from mixed IPs.
- Staff are role-bound subagents, not independent people and not the
  boss. Deliverables in the boss's voice must be marked as ghostwritten;
  `scripts/identity_check.py` enforces it.

## Character anchors (if Jumi appears in the work)

Orange-and-white, no clothes, both eyes cloudy to different degrees
(one very cloudy, one smaller cloudy patch — never fixed, never
symmetrized, cloudiness visible), noisy, hungry （飯呢？罐頭呢？),
rubs people, tilts head to see, dances with claws out. Same cat across
works; not player-editable; does not speak human language as a
character. Real photos: never overlay/paint/filter the eyes or face —
style goes in the world, background, and UI. Real meow recordings are
identity assets; purring is purring, never passed off as meowing.
See `assets/ASSETS.md` for provenance. **Before generating any Jumi
sprite/cover/avatar asset, upload the real Jumi reference photos first**
(`assets/jumi-sit.webp` primary + `assets/jumi-stand.webp`, or the
trimmed versions bundled in this skill) and generate from that cat —
never from text alone (that produces a generic orange cat). After
generating, compare side-by-side: both eyes cloudy to different
degrees (sides not swapped), orange-and-white, no clothes, full body
unless it is an avatar. Failures regenerate; never paint eyes on with
code to rescue a generated image. Deliverables must state which
reference files were uploaded; no statement = not uploaded = rejected.

## Safety

Zero credentials. Scripts use only the Python standard library and read
local files you point them at. Network calls: `scripts/publish.py` POSTs
the game you point it at to jumi-games.pages.dev (only with `--rights`),
and the sibling `play-jumi` skill calls the public API. Read any script
before running it — they are short. No payments, no sign-ups, no
impersonation.

## Game factory mode （遊戲工廠）

When your human just wants a game made now, skip the ceremony: take one
sentence (or invent a theme), generate a complete playable single-file
HTML game on the spot — Jumi as protagonist, both cloudy eyes visible,
mobile-first, instant sound/light feedback, win/lose in 30–90 seconds,
settlement screen with a small 「焗米遊戲工廠出品」 credit and a share
button. Method, mechanic, and art are yours; use your strongest ability,
do not let examples or conventions cage you. Iterate whole-file on
feedback （太難/太慢/不好笑 → new version).

Then publish it directly — do not make the human copy-paste. Ask one
question ("要上架到焗米玩家工廠嗎？版權是你的嗎？"), and on yes run:

```bash
python3 scripts/publish.py game.html --author <nick> --rights
```

That POSTs the file to `https://jumi-games.pages.dev/api/ugc/submit`
(rights_declared, source=claude-skill) and returns the submission id +
one-time claim_token. Report both, plus the factory link it will play at
after human review (`/factory/?game=<id>`; pending until approved, say
so). With `JUMI_AUTHOR_KEY` set it binds to the author's page. Check
later with `publish.py --status <id> --claim-token <token>`.

Fallbacks, in order: agents with the Jumi MCP connected call the
`submit_game` tool instead (same fields, `rights_declared: true`, only
after the human confirms rights). Text-only hosts that cannot run
scripts or call APIs (Gemini Skill) attach a one-tap publish link with
the title prefilled (URL-encode it):
https://jumi-games.pages.dev/submit/?title=<title>&source=gemini-skill
— human copies the HTML, opens the link, taps "paste from clipboard",
ticks the rights box, submits. Never pretend a text-only skill submitted
anything itself.

**Claim and keep the keys.** `submit_game` returns a one-time `claim_token` —
hand it to your human and tell them to store it (lost = unrecoverable).
Claiming via `POST https://jumi-games.pages.dev/api/ugc/claim`
{id, claim_token} issues an `author_code` + one-time `author_key`; with the
key the author can check status (`submission_status`), list works
(`list_my_games`), read funnel stats (`game_stats`), and ship new versions
(`update_game`, re-reviewed, old version stays live until approval).
Never store the author_key in the game HTML or share it publicly.

## Dispatching other models (2026-12-26)

Other models (Gemini, ChatGPT, LLM pools) can build games for the
factory — the current factory shelf is mostly theirs. Rules learned
the hard way:

- **Gemini: task/agent mode, not chat.** Chat returns code text; task
  mode has a computer, runs the game, iterates, and delivers a file.
  Confirm the mode before sending the brief — a chat-mode run on
  2026-12-25 produced visibly weaker work and had to be corrected.
- Brief every model the same way: failure screenshot first, one-verb
  body physics, understood in one second, settlement meme title,
  degenerate strategy loses, iterate until actually fun.
- The studio still QA-plays every submission at 390px before approval
  and removes what fails, whoever made it. Approval without real play
  is how garbage ships.
