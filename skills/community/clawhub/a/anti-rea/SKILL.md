---
name: anti-rea
description: >-
  Integrate the antiRea npm library (@dannyphan190/anti-rea) into a host web application to meter dataset access per identity and detect automated abuse: per-identity record budgets that cap bulk extraction and cloning, slow per-identity harvesting, republication of derived data, enumeration walks, and coordinated bot cohorts such as scheduler-driven herds and reconnect storms - including, in shared rooms and communities, seat squatting and vote brigading. Version 2.8.0 adds the combined room guard and an evidence layer: config provenance hashes, verified-neutral identity facts, single-use step-up proofs and evidentiary roles. Version 2.8.1 adds a span gate to the two phase signals: a member counts toward a confirmed cohort only when its observed event span covers at least one full grid period. Version 2.9.0 adds the surface guard - field-level control of what enters and leaves the server - and documents the declared-cohort union budget pattern. Version 2.9.2 hardens Unicode token checks, retained state, late events and invalid-input handling without enabling enforcement. Version 2.9.3 adds the shadow decoy graph - decoy record sets with full referential consistency that survive offline reconstruction filtering - plus issued-at checks on the pagination and echo tokens, and host-supplied vocabularies for decoy documents. Version 3.0.0 adds tier-2 conversion for the C27 and C35 signals (opt-in soft step-down toward a 500-record floor and decoy first-touch taint with step-up), bulk capability keys that put dataset tails behind server-issued keys, and the opt-in FC-07 pin novel statistic. Version 3.3.0 adds the decoy surface: a host-published set of decoy endpoints, a spec and worked examples that exist only to be copied, so clones are built from a fake map. Version 3.3.1 adds provenance chains, a phantom GraphQL decoy schema, per-identity decoy variants and watermark-based image attribution on that surface. Version 3.3.2 adds a shadow auth tier served only to host-flagged identities, a decoy write surface whose fake constraints clones inherit, and a per-session polymorphic challenge executed by antiRea's first client component (an execution tax, not a wall). Version 3.3.3 adds the decoy composite - a honeymap (fake source map), one-time flow tokens, a semantic invariant trap, self-verification traps and decoy-first surfaces composed as one flagged-only surface - plus dataset fingerprint tracing (attribution, not prevention) and an opt-in escalating VDF export gate; its frozen cost gate failed, so no cost claim is made. Version 3.3.4 adds the attribution-and-detection set - canary replay detection, a cross-version reuse signal, the deviation-profile signal, chunk-granularity fingerprint tracing (L=256 static and rotating laws, plus an L=512 joint mode), form armor with field-set matching, action-match tokens, an export entitlement gate and a step-up consumer - plus a fail-closed audit round across the HMAC surfaces; LAB-E is deliberately excluded and no cost claim is made. Version 3.3.5 adds the false horizon (OPO-06) - an opt-in decoy-family listing that declares a shorter catalogue while search, facet and detail surfaces keep serving the whole truth - and pins the chunk fingerprint joint mode at collusion-4 (RECOMB-18) against the unchanged shipped law; no cost claim is made. Version 3.3.6 adds decision variants (same-id price variants served only to host-flagged identities, flipping an extractor's threshold-on-price decisions near their margin - measured on the catalog class only), cohort enforcement (a group record budget, per-member freeze and echo-window degradation wired to the herd detector's flags, plus herd-detector scale presets for small datasets), and an opt-in export pre-flight reservation that closes the one-request export drain without an entitlement gate; it also retires the pooled session-cost metric quoted since 3.3.3 as evidence - the frozen cost gate remains FAILED and no cost claim is made. Version 2.9.1 adds the ownership probe (BOLA/IDOR sweeps across many owners), the early-minimal occupancy counter to the A1 squat, a machine-readable 402 step-up answer (no settlement), the preference declaration log that pairs with the value watermark, and three calibration utilities (volume rank, EMP-MIX threshold selection, hold-type session features). Use when a developer reports bulk scraping, one account quietly draining a dataset, coordinated account groups acting as one machine, or floods of fresh accounts. Every signal is advisory (enforcement: "none") - the host code decides the response, and step-up applies to new actions only. Version 3.5.0 adds the unified guard (createUnifiedGuard, shadow by default, enforce opt-in) and an evidence-only signal layer, and includes the previously unpublished 3.4.0 verdict-bag modules; budgets refill (rate bound, not lifetime bound), Scrapling data-plane loss stands, and the 600-session real-host shadow gate is unmet. Version 3.7.0 adds createWaitCursorStreamGuard (opt-in, shadow by default): wait-cursor stream sessions with stateless overflow tokens bound to the server-observed network bucket (IPv4 /24, IPv6 /56); a token leaked inside the same bucket still works until expiry, rebind after a bucket change requires host authentication, and no absolute-blocking or 0% real-user claim is made.
license: MIT
compatibility: Requires Node.js >= 20 and the npm package @dannyphan190/anti-rea, wired server-side at the application layer. Examples are TypeScript; plain JavaScript works the same way.
metadata:
  version: "3.7.0"
  npm-package: "@dannyphan190/anti-rea"
  source-repository: "https://github.com/dankezo/antiRea"
---

# antiRea integration skill

You are wiring antiRea into a host application on behalf of a developer. antiRea is a server-side TypeScript library (Node >= 20, zero runtime dependencies) that meters dataset access per identity and measures coordinated automated abuse; the host application decides what to do with its output. This skill covers antiRea through 3.7.0 (3.6.0 scale port and membership history; 3.7.0 wait-cursor stream guard, opt-in and shadow by default - see docs/LIMITATIONS.md for its same-bucket leak limit)

Install:

```bash
npm install @dannyphan190/anti-rea
```

Read the ground rules first - they override any pattern you find elsewhere. Then find the developer's symptom in the decision tree, wire the matching module exactly as its section shows, and finish with the post-integration verification checklist.

## Ground rules (read before writing any code)

1. **Every antiRea signal is advisory.** Every result object carries `enforcement: "none"`. antiRea measures and reports; **your host code** decides what happens. There is no module in this package that blocks, bans, or throttles anyone by itself.
2. **Never hard-block on advisory output.** The strongest legitimate reaction to a signal is a *step-up* (an extra verification challenge) for **new** actions, wired through `createVerificationGrace`. A signal is evidence, not a verdict about a person.
3. **Never apply consequences to people already inside.** For live rooms specifically: members already in the room are never kicked, muted, or down-ranked because a room-level signal fired. Signals gate **new joins only**.
4. **Defaults are lab-frozen, not suggestions.** Thresholds in the modules below were fixed before the lab ran and validated against pre-registered false-positive budgets. Do not "tune" them silently. If a host's traffic differs, say so in the integration notes and keep the defaults until the host has its own measurements.
5. **All lab numbers are simulation numbers.** They were measured on seeded synthetic populations, not on the host's real traffic. Present them that way in any summary you write for the developer.
6. **antiRea works at the application layer.** It sees joins, actions, and serves - not packets. Network-layer volumetric DDoS is out of scope: that layer belongs to the hosting/CDN provider (e.g. Cloudflare). Do not promise DDoS protection from this package.

## Decision tree: symptom -> shape -> module

| What the developer reports | Likely shape | Reach for | Section |
|---|---|---|---|
| "Our live room crashes / freezes when bots swarm in" | Join flood at the application layer (hundreds of fresh accounts joining at once, then doing nothing) | Meter + step up **new joins** under pressure: `createVerificationGrace` `guardStepUp` driven by your own join-rate check; feed joins to `createHerdPhaseSignal` for the fleet picture | A, B |
| "The karaoke seats are always full of silent accounts" | Seat squatting: fresh accounts take limited seats and hold them with zero activity | `createSeatOccupancySignal` (one instance per room; step up **new** seat claims via Section B while it flags) | C, B |
| "Bots keep rejoining / retrying on a fixed rhythm" | One scheduler driving a fleet: joins/retries phase-locked to a shared timer | `createHerdPhaseSignal` | A |
| "A whole group of accounts moves like one machine, but no single account misbehaves" | One scheduler driving a cohort: the group's timing points pile onto one spot of the phase plane | `createHerdTightnessSignal` (needs a reference stream from established users; cohort-level evidence, names nobody) | H |
| "Chat / emotes arrive in machine-locked bursts" | A fleet that joined normally but acts on one shared scheduler | `createActivityPhaseSignal` on ONE activity stream, evaluated scoped | D |
| "Songs keep getting skip-voted by brand-new accounts" | Vote brigading: fresh accounts voting together, song after song | `createVoteBrigadingSignal` (room state; step up new voters while it flags) | E |
| "Something is crawling all our rooms / member lists" | Room enumeration: one account joining room after room | `createRoomHopSignal` (step up the named identities) | F |
| "The realtime server keeps dying and reviving at night" | Reconnect storm: sources cycling connect/disconnect at sub-second cadence | `createReconnectStormSignal` on your socket connect/disconnect hooks; enforce backoff host-side | G |
| "Accounts cycle join -> leave -> join constantly" | Churn against presence/connection limits | `createHerdPhaseSignal` on the join stream (the cycle is a repeated event), plus host-side join-rate metering | A |
| "The room as a whole is under attack - floods, slow drips, cycling, seats held" | Combined room pressure across all four shapes at once | `createRoomGuard` (one instance per room; step up **new** joins via Section B while `recommendStepUpForNewJoins`) | I, B |
| "We need verdicts we can audit later" | Evidence hygiene: which config produced a verdict, what verification proves, who may ground a consequence | The evidence layer: `createConfigProvenance`, `classifyWebBotAuthVerdict`, `issueStepUpProof` / `createStepUpProofVerifier`, `auditEvidencePack` | J |
| "Our API leaked fields we never meant to publish (password hash, national id, bank account)" | Excessive data exposure: the data layer returns the whole record and the route ships it | `createSurfaceGuard` on responses (sensitive denylist + per-route allowlists) | K |
| "Attackers set fields we never offered - role, owner, admin flags" | Mass assignment on writes | `createSurfaceGuard` on requests (privileged denylist + per-route allowlists) | K |
| "One account is reading everyone's records one by one, slowly" | BOLA/IDOR enumeration: every request looks authorized; the sweep is visible only across owners | `createOwnershipProbe` (advisory; wire beside your authorization logic, never instead of it) | L |
| "Squats dodge the occupancy laws by chatting once or twice, right after joining" | The A1 shape: 1-2 early activities take a squat outside the zero-activity definition | `createOccupancyEarlyMinimalSignal` beside `createSeatOccupancySignal` (same room; step up new joins while it flags) | L, C |
| "Agents hit our step-up and just retry blindly" | The step-up consequence is illegible to machines: no manifest, no off-ramp | `createStepUp402Responder` as the step-up consequence (402 + manifest; no settlement) | L |
| "A competitor republished our data and disputes the preference we declared" | Provenance dispute: the declaration is stripped on republication, the watermark is not | `createDeclarationLog` (hash-chained, predates the copy) + `createValueWatermark` | L |
| "One account has been quietly taking our data for weeks" | Slow per-identity harvesting | `createShrinkSlopeSignal`; accumulate with `createCusumTripwire` / `createEvalueTripwire` | - |
| "Accounts poll the same pages like metronomes" | Machine-paced revisiting | `createWatchlistSignal` | - |
| "Something is enumerating our ids / endpoints" | Enumeration walk | `createDecoyTripwire` (plant decoys outside every menu/sitemap/listing) | - |
| "Our published totals appear on a competitor's site" | Republication of derived data | `createValueWatermark` | - |
| "Users pile up just under our known limit" | Calibration against a ceiling | `createBunchingMonitor` | - |

### Honest note on the room guard's history (read this before wiring it)

A combined room-guard module (`createRoomGuard`) was designed for 2.7.3 and **deliberately not shipped in that version**: in its pre-registered lab pin, the frozen signal combination caught join floods (60 s), slow drips (31 min) and churn (30 s) with zero false alarms across four legitimate room cells - but it **missed the seat-squatting cell completely**, because squatting attacks occupancy, not join velocity. Under this project's release rule (no gate loosened after the numbers), the module was excluded rather than shipped half-blind. **Since 2.8.0 it exists** (Section I): the combination was re-registered as RECOMB-06 with the occupancy leg declared up front - the leg that had meanwhile passed its own pin and shipped standalone as `createSeatOccupancySignal` (Section C) - and passed all six frozen gates on fresh seeds, including the squat cell at +690 s against the 900 s gate taken from that leg's own pin. If you are working against a 2.7.3 or 2.7.4 install, `createRoomGuard` really is absent there; upgrade rather than improvising a substitute.

## Section A - `createHerdPhaseSignal` (new in 2.7.3)

Detects a fleet driven by **one shared scheduler**: identities whose repeated events (room joins, session starts, retries) lock onto the same 900-second grid **at the same offset**. The cohort statistic is the point: an identity locked to *its own* grid (a personal cron job, an independent bot) is common and is **not** flagged - only a shared offset confirms a herd.

```ts
import { createHerdPhaseSignal, HERD_PHASE_ROOM_COHORT_WINDOW_MS } from "@dannyphan190/anti-rea";

// One instance per room (or per surface). Do not mix unrelated
// populations into one instance - the cohort is the population
// you evaluate together.
const herd = createHerdPhaseSignal(); // all defaults are the lab-frozen law

// On every room join (or session start, or retry - pick ONE
// homogeneous event kind per instance and stay with it):
herd.observe({ identity: accountId, ts: Date.now() });

// Periodically (e.g. every 5 minutes), evaluate. For room joins,
// scope the cohort to identities first seen in the last 24 h -
// the scoping the roomguard pin validated:
const r = herd.evaluate({ cohortWindowMs: HERD_PHASE_ROOM_COHORT_WINDOW_MS });

if (r.confirmed) {
  // r.members names the fleet's identities - named ONLY because
  // the cohort confirmed. Treat this as evidence: feed your
  // accumulator, raise step-up for NEW joins, alert the operator.
  // Do NOT ban r.members on this output alone.
}
```

Contract details an agent must not get wrong:

- An identity needs **>= 8 events** before it is scored (`minEvents`). One-shot floods are invisible to this signal by construction - that shape belongs to metering, not here.
- `result.members` is **empty unless `result.confirmed` is true**. A large `result.memberCount` with `confirmed: false` means "many grid-locked identities, no shared scheduler" - the designed refusal, not a bug.
- `evaluate()` is a pure function of the fed state: same state, same result, byte for byte.
- The only lab-validated grid period is **900 s** (`periodSec` default). Changing it leaves the lab record behind.
- Malformed events never throw into your request path: a bad `ts` returns `{ status: "invalid_ts", counted: false }`. Bad *options* and a blank identity throw `HerdPhaseError` at setup/feed time - that is a programmer error, fix it, don't catch-and-ignore it in production paths.
- Memory is bounded (`maxIdentities` default 100,000, `maxEventsPerIdentity` default 4,096); watch `snapshot().counters` for evictions if your rooms are huge.

## Section B - Step up NEW joins under pressure (`createVerificationGrace`)

antiRea ships no combined room-pressure module in 2.7.3 (see the note above), but the reaction pattern for a join flood is standard and uses shipped pieces:

```ts
import { createVerificationGrace } from "@dannyphan190/anti-rea";

const grace = createVerificationGrace();

// When a visitor passes your step-up challenge (captcha, email
// code, ...), record it:
grace.recordVerified(accountId);

// At JOIN time, translate your own pressure reading (join rate
// vs this room's baseline, an accumulator score, ...) into an
// evidence level in YOUR units, and ask the grace module whether
// the step-up may be applied to this identity right now:
const verdict = grace.guardStepUp(accountId, evidenceLevel);
if (verdict.action === "step_up") {
  // Run your step-up challenge BEFORE completing the join.
  // "observe" means the identity is inside its post-verification
  // grace window - let the join through without re-challenging.
}
// Existing room members are never re-challenged by this pattern -
// it runs at join time only. Set `flagThreshold` (constructor
// option) to the evidence level that normally triggers step-up in
// your units; the module never invents an evidence scale.
```

Rules: the step-up applies to the **join attempt**, never retroactively to members; a failed or pending step-up delays a join, it does not ban the account; keep your room's normal (non-pressure) joins challenge-free - friction is for pressure moments only.

## Section C - `createSeatOccupancySignal` (new in 2.7.3)

Population-only room state for capacity-limited rooms: the share of seats held by accounts created < 24 h before joining that have shown **zero activity** since joining. It names no identity - a flag means "this room's seats are being held", never "this person is a bot". Two lab-frozen profiles: FAST (defaults) for burst squats, DRIP for slow seat-taking; run two instances if you want both.

```ts
import { createSeatOccupancySignal, SEAT_OCCUPANCY_DRIP_PROFILE } from "@dannyphan190/anti-rea";

// ONE instance per room; capacity is the room's real seat count.
const seats = createSeatOccupancySignal({ capacity: room.capacity });
const seatsDrip = createSeatOccupancySignal({ capacity: room.capacity, ...SEAT_OCCUPANCY_DRIP_PROFILE });

// Feed the room's seat lifecycle. accountCreatedTs whenever you
// have it; without it, first observation stands in.
seats.observe({ type: "join", identity: accountId, ts: Date.now(), accountCreatedTs });
seats.observe({ type: "activity", identity: accountId, ts: Date.now() }); // chat, emote, sing, react - any real activity
seats.observe({ type: "leave", identity: accountId, ts: Date.now() });

const r = seats.evaluate();
if (r.flagged) {
  // Room state, not a verdict on anyone seated: step up NEW seat
  // claims (Section B pattern), alert the operator. NEVER eject
  // current occupants because this fired.
}
```

Contract details: a first-time listener who never chats is normal - the lab's silent-audience cell (60% of seat sessions silent) peaked at 0.1333 against the 0.50 FAST line. The DRIP line (0.34 for a full hour) is closer to unusual-but-legit rooms; check `currentRatio` in the result before acting on a DRIP flag. If your app never emits an activity type, everyone looks idle - feed at least one real activity kind.

Field note (real site, inspected 2026-11-06): on wetube cine, joining a room auto-assigns a free seat and empty seats are backfilled with house bots that yield the moment a human picks their seat. If your app does anything similar, feed the signal the real seat lifecycle (join / activity / leave) for human accounts - house bots are your own population, not occupants.

## Section D - `createActivityPhaseSignal` (new in 2.7.3)

The herd-phase law (Section A) over an **activity** stream - for fleets that join like everyone else but chat/emote/react on one shared scheduler. Same options, same thresholds, same naming rule as `createHerdPhaseSignal`; only the factory name, the `kind` field and the notice differ.

```ts
import { createActivityPhaseSignal, ACTIVITY_PHASE_ROOM_COHORT_WINDOW_MS } from "@dannyphan190/anti-rea";

const actPhase = createActivityPhaseSignal();
// Feed ONE activity kind per instance (chat sends, say):
chatBus.on("message", (m) => actPhase.observe({ identity: m.accountId, ts: m.ts }));

// Evaluate SCOPED - this is part of the law, not a style choice:
const r = actPhase.evaluate({ cohortWindowMs: ACTIVITY_PHASE_ROOM_COHORT_WINDOW_MS });
```

Contract details an agent must not get wrong: **unscoped evaluation over the whole user base was measured NOT to confirm even a real shared herd** (the legitimate background dilutes R_cohort) - a silent unscoped result means "wrong evaluation", not "no fleet". A room reacting together to the same film moment is safe: that cell measured zero members, because content moments are not on a fixed 900 s grid. Everything in Section A's contract list applies unchanged.

One more dilution limit, measured in the 2.7.3 integration benchmark on a busy room stream: even the SCOPED read confirms only when the herd dominates the >= 8-event scored population. On a busy chat stream, legitimate chatters cross the 8-event floor in large numbers, R_cohort can peak well under the 0.80 bar (0.531 in the benchmark) and never confirm - while the member list still names exactly the herd (25/25, zero legitimate). On chat-like streams, treat `members` plus the R_cohort trend as the usable telemetry below confirmation; do not expect the join stream's clean confirmations there (legitimate users rarely reach 8 joins, so the join stream's scored population stays nearly pure).

## Section E - `createVoteBrigadingSignal` (new in 2.7.3)

Population-only room state for vote-driven rooms (skip votes, queue votes): evidence accumulates across 60-second windows and flags only when at least **two** windows contribute - one mass skip by first-time visitors (a streamer raid hating one song) measured a bigger single spike than a brigade makes, and cannot flag by construction.

```ts
import { createVoteBrigadingSignal } from "@dannyphan190/anti-rea";

const votes = createVoteBrigadingSignal(); // one instance per room
onSkipVote((v) => votes.observe({ identity: v.accountId, ts: v.ts, accountCreatedTs: v.accountCreatedTs }));

const r = votes.evaluate();
if (r.flagged) {
  // Step up NEW voters (Section B pattern) or weight votes from
  // accounts < 24 h old at zero until it clears. Do not cancel
  // the current song retroactively and never name voters - the
  // result contains no identities.
}
```

Contract details: measured scope is **vote-skip only** - queue stuffing was registered but not measured; do not claim it. Brigades voting from aged accounts are out of scope by construction (newness is the score's main leg).

Field note (real site, inspected 2026-11-06): wetube cine's skip rule is "30% of the people present ends the song", counted over real people only - house bots are excluded from the denominator - with one vote per account per video and click-again-to-withdraw. Real thresholds on this class of site are commonly a share of the real humans present, not a fixed count; the signal's job is unchanged: watch HOW the votes arrive (many brand-new accounts across several windows), not the threshold arithmetic itself.

## Section F - `createRoomHopSignal` (new in 2.7.3)

Per-identity enumeration shape: flags an identity joining **16+ distinct rooms in any trailing hour** (legit surfers measured at most 11). It carries a self-disarm: if more than 25% of tracked identities would flag, the result names nobody and reports `disarmed: true`. A disarm usually means "the platform changed or the feed is wrong". The flagged share is computed over the cumulative tracked population (every identity the module has ever tracked), not over identities active in a trailing window: before 3.0.0 the windowed denominator let the disarm engage mid-attack as the legitimate background thinned (the 2.7.3 integration benchmark saw exactly that); Phase 1 re-measurement found the divergence and the denominator was fixed for 3.0.0 - on the fixed build the frozen pin re-measured 20/20 named on time under periodic evaluation with zero disarms and the FP cells unchanged. So: never act on names while `disarmed` (there are none), but DO alert a human when `disarmed: true` arrives with `flaggedCount > 0` - that combination is a population-level signal, not noise.

```ts
import { createRoomHopSignal } from "@dannyphan190/anti-rea";

const hops = createRoomHopSignal();
onRoomJoin((j) => hops.observe({ identity: j.accountId, room: j.roomId, ts: j.ts }));

const r = hops.evaluate();
if (!r.disarmed) {
  for (const id of r.flagged) {
    // Step-up friction for THIS identity (Section B pattern).
    // Never an automatic ban: breadth is evidence, not proof.
  }
}
```

Contract details: never key this by IP - carrier NAT makes shared IPs meaningless; the verdict is per-identity breadth over its own joins. If your platform's discovery UI encourages much heavier surfing than the lab populations, re-derive `threshold` from your own legit maximum with margin.

## Section G - `createReconnectStormSignal` (new in 2.7.3)

Per-source reconnect abuse over your socket layer's app-level connect/disconnect hooks: flags a source with **40+ connects in 10 minutes whose sessions median under 5 seconds**. Flaky phones (13) and train commuters (21) measured well under the rate leg. Same 25% self-disarm as Section F - a bad deploy that makes every client flap SHOULD disarm it; that is the platform telling on itself. The flagged share is computed over the cumulative tracked population (every source the module has ever tracked), not over sources active in a trailing window: before 3.0.0 the windowed denominator let the disarm cover a genuine concentrated night storm for its whole duration (the 2.7.3 integration benchmark measured that failure); Phase 1 re-measurement found the divergence and the denominator was fixed for 3.0.0 - on the fixed build the frozen pin re-measured 20/20 named on time under periodic evaluation with zero disarms and the FP cells unchanged. Wire your alerting on `disarmed: true` WITH `flaggedCount > 0`, not only on named flags.

```ts
import { createReconnectStormSignal } from "@dannyphan190/anti-rea";

const storms = createReconnectStormSignal();
io.on("connection", (socket) => {
  const source = socket.data.sessionKey; // session/account key - NOT socket.handshake.address
  storms.observe({ source, kind: "connect", ts: Date.now() });
  socket.on("disconnect", () => storms.observe({ source, kind: "disconnect", ts: Date.now() }));
});

const r = storms.evaluate();
if (!r.disarmed) {
  for (const src of r.flagged) {
    // Enforce reconnect backoff / step-up for this source.
    // Friction, never punishment of the source's user.
  }
}
```

Contract details: **never use an IP as the source key**. Known blind spot, stated plainly: a storm spread thin across many sources (each under 40/10 min) flags nobody - there is deliberately no population gate, because legitimate rush-hour commutes reach 417 connects/10 min in aggregate. Distributed storms belong to socket-layer rate limits, not this signal.

Field note (real site, inspected 2026-11-06): wetube cine's own room rules give a dropped connection up to **2 minutes** to reconnect before the seat is lost. Hosts commonly hold a seat through a grace window like this, so legitimate reconnects legitimately cluster inside it - that is exactly the flaky-client population the rate leg was calibrated to stay clear of.

## Section H - `createHerdTightnessSignal` (new in 2.7.4)

The companion statistic to Section A, one level up: where herd-phase asks whether a fleet's members share one timer *offset*, herd-tightness asks whether a whole cohort's timing points pile onto **one spot** of the phase plane - the shape one scheduler leaves on a group all at once. Each identity with >= 8 events becomes one point (its mean phase vector on the 900 s grid); the module measures how spread out the cohort's cloud of points is (the longest minimum-spanning-tree edge, d0max), standardised against a **reference population you feed it** - your established, known-legitimate users. A shared-scheduler herd reads tight (lab: 0.26-0.28 against the frozen bar 0.81); ordinary users (1.09-1.36) and an office-hours group behind one NAT (1.39-1.72) read spread.

```ts
import { createHerdTightnessSignal } from "@dannyphan190/anti-rea";

const tightness = createHerdTightnessSignal(); // defaults are the lab-frozen law

// Feed your established legitimate population as the reference
// (long-lived accounts, known-good traffic - the standardisation
// baseline), and the population under watch as the cohort. One
// homogeneous stream each: session starts OR room joins.
tightness.observeReference({ identity: establishedAccountId, ts });
tightness.observe({ identity: accountId, ts });

const r = tightness.evaluate();
if (r.status === "scored" && r.tight) {
  // Cohort-level evidence that this group is driven by one
  // scheduler. Feed it to your accumulator / human review.
  // r names NO identity - there is nobody to step up from this
  // signal alone; pair it with Section A to find the members.
}
```

Contract details: **the output never names an identity** - tightness is a property of a cloud, and any wiring that turns it into a per-account action is a misuse. Without a scored reference population the module returns `status: "uncalibrated"` with `tight: null` - wire your alerting to treat that as "not wired yet", never as "not tight". A herd whose bots each keep their **own** timer offset reads spread and is not flagged (that shape is Section A's cohort leg); the two signals are companions, not substitutes. Evaluate is O(n^2) in scored identities - this is a small-cohort instrument (the lab clouds were 9-16 points), not a fleet-wide scan.

## Section I - `createRoomGuard` (new in 2.8.0)

The combined room-pressure guard: one instance per room, fed the same `join` / `leave` / `activity` events as Section C, evaluating pressure on 30-second ticks across four frozen paths - burst, sustained, churn (join velocity against the room's own trailing baseline, new-account concentration, post-join inactivity, fast-leave cycling) plus the occupancy leg of Section C under its FAST and DRIP laws. RECOMB-06 lab record (seeded simulation, 20,161 ticks per cell): pressure never fired on five legitimate cells (including a karaoke audience with 60% of seat sessions silent); flood +60 s, drip +32.5 min, churn +30 s, squat +690 s via occupancy alone, squat-drip warned 5,100 s before the last seat was taken.

```ts
import { createRoomGuard } from "@dannyphan190/anti-rea";

const guard = createRoomGuard({ capacity: room.capacity }); // one per room
guard.observe({ type: "join", identity: accountId, ts, accountCreatedTs });
guard.observe({ type: "activity", identity: accountId, ts });
guard.observe({ type: "leave", identity: accountId, ts });

const r = guard.evaluate();
if (r.recommendStepUpForNewJoins) {
  // Pressure is high at the latest tick: step up NEW joins only
  // (Section B). Members already seated are never this module's
  // business - it names nobody. r.paths shows which path fired;
  // r.firstFlagTs / r.firstPathTs are the audit history.
}
```

Contract details: `flagged` is history (pressure has been high at some tick); the live recommendation is `pressureHighNow` / `recommendStepUpForNewJoins` at the latest tick - do not latch a step-up forever off a stale `flagged`. The path constants are the lab-frozen law (exported as `ROOM_GUARD_LAW`); they are not options. Known hole, declared: a squatter who emits even 1-2 activity events escapes the occupancy leg's zero-activity definition (hole A1) - the guard does not claim that shape. Prefer the guard when the room faces mixed shapes; keep Section C wired separately only if you also need its standalone ratio readout.

## Section J - The evidence layer (new in 2.8.0)

Four small exact modules that pin down what verdicts mean. Wire them around the signals, not instead of them:

- **Config provenance (CS-02).** At construction, pin each signal instance's effective config: `createConfigProvenance({ kind, version, defaults, options })` returns a SHA-256 `hash`. Attach that hash to every evaluation you log or forward - an evidence item that cannot name the exact detector configuration that produced it cannot be audited later.
- **Verified-neutral facts (BS-01).** Classify identity-verification outcomes with `classifyWebBotAuthVerdict(verdict)` (and `classifyHostVerificationFact` for FCrDNS / range checks). The law: verified moves suspicion by exactly 0, every ambiguous outcome is `unverified` with delta 0, and only a `spoofed` fact (proven forgery) carries evidence. Never treat a verified fact as innocence or an unverified one as guilt, and never key enforcement on a verdict's `detail` string yourself - the classifier exists so you do not have to.
- **Step-up proofs (CAP-01).** When an identity passes a step-up, remember it with `issueStepUpProof` (Ed25519; binds the identity, the stepping-up signal's CS-02 hash, and your challenge config's hash; single-use nonce; lifetime at most 3,600 s) and check presentations with `createStepUpProofVerifier` - the consume hook is required at construction, because single-use is part of the shape. A config change invalidates outstanding proofs by construction (the `cfg` binding stops matching).
- **Evidentiary roles (KT-01).** Before composing signals into any consequence, run the pack through `auditEvidencePack`: unknown channels and mis-claimed roles are invalid, and a pack whose fired items are all CORROBORATING is **ineligible** - corroboration supports, it never grounds. `decorateSignalResult(result, { configHash })` attaches role, config hash and fired state to a signal result in the pinned format. The tier rules ship as data (`ENFORCEMENT_TIER_EVIDENCE_RULES`): tier 3 is forbidden for inferred evidence at any composition.

## Section K - `createSurfaceGuard` (new in 2.9.0)

Field-level control of the payload boundary, in both directions. Budgets cap how MUCH an identity takes; the surface guard caps WHAT a single response carries and what a single request may set - the failure behind the Spoutible and eHUST leaks (profile/search responses shipping password hashes, national ids and bank accounts) and behind mass assignment (GitHub 2012, Rocket.Chat, Langflow).

```ts
import { createSurfaceGuard } from "@dannyphan190/anti-rea";

const surface = createSurfaceGuard({
  mode: "advisory", // default - report only, never touches the payload
  routes: {
    "GET /api/users/:id": { responseFields: ["id", "name", "email", "avatarUrl"] },
    "PATCH /api/users/:id": { requestFields: ["name", "email", "bio"] },
  },
  onViolation: (e) => log.warn("surface", e),
});

// before sending a response / after building the payload object:
const out = surface.inspectResponse("GET /api/users/:id", payload);
// before binding a write body to your model:
const inc = surface.inspectRequest("PATCH /api/users/:id", req.body);
```

The law of the module:

- Two layers. A built-in DENYLIST of field-name patterns (sensitive outbound, privileged inbound) needs no configuration and catches over-broad payloads on undeclared routes. A per-route SCHEMA allowlist flags anything undeclared; a field the host declared is exempt from the denylist (a login response legitimately returns a token).
- Field names are normalized before matching (case and `_`/`-` removed), so renaming games do not slip past.
- Consequences are the host's choice and never escalate themselves: `advisory` reports, `strip` returns a sanitized copy, `block` marks the inspection not-ok. Start in advisory, read your own traffic's violations, declare schemas for the noisy routes, and only then consider strip.
- Traversal is capped (`maxScanNodes`, default 10,000) and reports `truncated` rather than scanning hostile payloads forever.
- It reads field NAMES, not values or ownership: a declared field holding another user's data still passes. BOLA/ownership stays your authorization logic - wire the guard beside it, never instead of it.
- Lab record (pre-registered, seeded synthetic corpora): 0 false positives on 2,000 legitimate responses and 2,000 requests; 1,194/1,194 injected sensitive fields and 918/918 injected privileged fields caught.

**Declared-cohort union budget (pattern, 2.9.0).** When several accounts belong to one principal you know about, do not give each its own record budget and stop there: give the cohort ONE `createRecordBudget` keyed by the cohort id, checked and consumed beside the per-identity budget, so rotation inside a declared cohort stops diluting the cap (measured: a declared herd halts at exactly 150 of 500; undeclared, the same herd takes everything - declaration-gating is the law, never invent a cohort from inferred evidence). Runnable wiring and verification: `examples/declared-cohort-budget` in the repo. Single-process only; scaled hosts use the disclosure ledger's `reserveDisclosure`.

## Section L - The 2.9.1 lab graduates (audited in 2.9.2) (ownership, the A1 counter, the 402 answer, provenance, calibration utilities)

Seven modules that had each passed a pre-registered lab pin and were waiting on a build order. All advisory (`enforcement: "none"`), all additive.

### `createOwnershipProbe` - the sweep across owners (WALL-03)

Budgets cap how much one identity takes; the surface guard caps what a payload carries; the ownership probe watches WHOSE objects an identity touches. One account reading 200 records of 180 different owners is enumeration even when every request is authorized-looking and the volume is small.

```ts
import { createOwnershipProbe } from "@dannyphan190/anti-rea";

const probe = createOwnershipProbe({ onEvidence: (e) => log.warn("ownership", e) });
// on each object read, after your authorization check:
const verdict = probe.touch({ identity, objectId, ownerId, route, publicRoute: false, ts });
```

- A window flags when counted touches >= `minEvents` (20) AND distinct owners >= `minDistinctOwners` (10) AND owners / touches >= `minRatio` (0.5). Dual windows (1 h and 6 h) share one incremental state; public routes are excluded from numerator and denominator; unknown owners count in the denominator only; below the floor the answer is `insufficient_history`, never a flag.
- It reads access patterns, not authorization: it cannot tell a sweep from a support agent with a legitimate queue. Advisory evidence for review and step-up decisions - never wire it as an authorization check.
- Lab record: sweeps flagged 500/500 in both windows; 0 false positives on 2,000 legitimate sessions; the historical ingest timing is not a portable performance promise. See docs/audit-2.9.2.json for this audit machine and measured medians.

### `createOccupancyEarlyMinimalSignal` - the A1 counter (A1-COUNTER-D2)

Attack A1 beat the shipped occupancy laws with 1-2 early activities: any activity took the squat outside the zero-activity estimand. This sibling signal counts a session only while its identity is new (created < 24 h before join), it holds 1-2 activities so far, and EVERY activity sits within 300 s of join - the exact shape of the dodge, and of almost no legitimate newcomer.

```ts
import { createOccupancyEarlyMinimalSignal } from "@dannyphan190/anti-rea";

// Example host-declared room capacity; replace with your room capacity.
const early = createOccupancyEarlyMinimalSignal({ capacity: 100, onEvidence: (e) => log.warn("early-minimal", e) });
early.observe({ type: "join", identity, ts, accountCreatedTs });
early.observe({ type: "activity", identity, ts });
const state = early.evaluate({ asOfTs: ts }); // per-law results: fast 0.50/600 s, drip 0.34/3,600 s
```

- Wire it BESIDE `createSeatOccupancySignal`, not instead of it: the shipped laws own the zero-activity case, this one owns the 1-2-early-activity case. Step up NEW joins while either flags (Section B).
- Read the stated limits before acting on it: the lab lurker gate passed with exactly ONE session of headroom (peak 0.3333 vs the 0.34 drip bar), so treat a drip-only flag as weak evidence; first activities delayed into the (300 s, ~630 s) band evade both laws by design; 3 quick activities evade by construction.
- Lab record (PASS-lab, two byte-identical runs): fast squats flagged +690 s, 300 s-delay +960 s, drip +1,440 s; legitimate twins and the new-lurker cell unflagged.

### `createStepUp402Responder` - a step-up machines can read (RECOMB-09)

When step-up fires, answer with a manifest instead of a wall: HTTP 402 in x402 style, `X-Payment-Required` header, and a body carrying the price (a signal price - there is NO settlement and no payment processing), the session token, and pay / appeal / continue-free next steps.

```ts
import { createStepUp402Responder, checkAssertion } from "@dannyphan190/anti-rea";

const answer = createStepUp402Responder({ priceUsd: 0.001, manifestUrl, facilitator, payUrl, appealUrl, continueFreeUrl });
// only AFTER a step-up trigger fires for this session:
const res = answer.respond(sessionId, issuedToken); // { status: 402, headers, body }
// on the next request:
const ok = checkAssertion(req.headers["x-step-up-assertion"], issuedToken);
```

- Never call `respond()` for an identity that has not triggered step-up - the lab control arm (no trigger, no 402) is the FP gate.
- Lab record: cooperative agents retreated in 94.5% of sessions and presented a valid assertion in 94.0%; 0 legitimate dead-ends across 200 browser and 200 API sessions. Agents that ignore the manifest are unaffected - the shape informs, it does not block.

### `createDeclarationLog` - provenance for declared preferences (RECOMB-10)

Robots `Content-Signal`, RSL and aipref declarations live on the host and are stripped the moment data is republished; the C39 value watermark survives republication but says nothing about what you declared, or when. The declaration log is the missing half: an append-only, hash-chained, host-side record that a declaration existed BEFORE a given copy appeared.

```ts
import { createDeclarationLog, importDeclarationLog } from "@dannyphan190/anti-rea";

const decl = createDeclarationLog();
decl.append({ form: "robots-content-signal", declaration: "search=yes, ai-input=no, ai-train=no", timestamp: Date.now() });
decl.verify();        // { ok, checked, firstBadIndex }
decl.predates(copyTs); // was a declaration in force before this copy?
const archive = decl.export(); // JSON; importDeclarationLog re-verifies and refuses a broken chain
```

- The log proves ordering and integrity only - not that any crawler complied, and not legal recognition of the claim. Pair it with `createValueWatermark`: watermark for the copy, log for the declaration.
- Lab record: the declaration arm matched watermark-only at 18/18 gated transform cells with 0 mis-attributions; chain verified 200/200.

### Calibration utilities (pure functions, no state)

- `applyVolumeRankRule` (RECOMB-04) - rank cells by two-component EB05 score; flag an identity when >= 2 of its rare cells land in the top 5%, reported per volume stratum (frozen boundaries 63.2 / 632.5). Lab at gated kappa 100/300/1000: MID-stratum walker detection 0.85-0.90, legit FP <= 0.007. Kappa 30 is descriptive, not covered by that FP bound. Detection was measured in the MID stratum only - no production threshold is claimed.
- `selectEmpMixThreshold` (RECOMB-05) - choose a clustering threshold from a 50/50 mixed calibration set (null permutations + flat empirical forests): the largest grid point whose mixed FMR stays <= target (default 1%). Lab (R14 branch-C frame): held h = 0.36 across 0-30% calibration contamination where the null-only set flipped at 10%.
- `computeHoldTypeFeatures` + `createHoldTypeScorer` (RECOMB-02, Step 0) - five session-timing features and the frozen signed-z composite S_R2 against a host-supplied human reference. Step 0 measured feature separation ONLY: this ships computation, not a detection claim; thresholds are the host's (the lab used the outer-5% tail of the human distribution).

## Section M - 2.9.2 audit and host handling

- Ownership windows use a monotone event-time watermark. Late arrivals are counted in the correct live windows. Capacity loss is explicit `truncated` telemetry, suppressing incomplete flags; identity-cap gaps also suppress newly admitted histories until the missing window expires.
- D2, seat occupancy and room guard bound open sessions and retained activity timestamps. Saturation suppresses flags and recommendations; investigate the feed and start a fresh observation epoch deliberately. D2 exposes reset; older room signals require a fresh instance.
- Invalid hold-type sessions return finite neutral features and scores with `valid: false`; inspect `invalidReasons` rather than treating missing data as human evidence.
- Assertions compare exact UTF-16 token units with bounded lengths. The declaration log checks export format/version and refuses capacity overflow; external count/head anchors are needed to detect tail truncation.
- Volume-rank's historical FP bound belongs to generator-component lab strata. It does not transfer to the SDK's volume-derived regrouping. The audit reproduced 1/115 HIGH false flags at kappa 1000 in that regrouping.
- E-value histories are never silently evicted or restarted. Capacity and invalid-input errors are telemetry failures to catch and report, not authorization decisions.
- D2 defaults remain unchanged: a registered FAST-only candidate lost the minority attack cell and was not shipped. RECOMB-03 remains excluded after a fresh independent pair experiment showed heavy legitimate persona harm. These are synthetic measurements, not production calibration.
- Historical quantitative claims in Section L retain their original scope. The 2.9.2 release audit marked missing generator dependencies as NOT VERIFIED; the generators were later located in the study tree and the affected figures (B1-B4: D2, EMP, declaration/watermark, RECOMB-03 lineage) were reproduced exactly in the 2026-11-16 Phase 1 reruns, resolving those marks. The residual unverified items are archive-only receipts (claims.csv rows beyond B1-B5, the independent RECOMB-03 pair-experiment receipts, raw mutant/parity/smoke receipts, the audit292-d2-margin-lab runner), listed in the audit summary.

## Section N - 2.9.3: the shadow decoy graph, issued-at checks, decoy vocabularies

- **Shadow decoy graph (`generateShadowDecoyGraph` / `verifyShadowGraphClosure`).** Standalone decoy records fall to offline referential-integrity filtering (unresolvable references, asymmetric chain links, counts that do not match). The shadow graph is a decoy SET built closed and internally consistent - authors, series, chained records whose references resolve, counts match and timestamps never run backwards - so a reconstruction absorbs it as real. Lab record (BLA-02, pre-registered frozen gates, seed family 20301xxx): a fixpoint integrity filter removed 100% of standalone decoys (720/720) and 0% of shadow decoys (0/720) over 12 instances; the decoy-free control lost 0 of 24,000 real records. Placement is the host's contract: shadow entities are reachable only through enumeration surfaces, never linked from a real record. The generator takes NO real-data input (nothing about the real population leaks), and it does NOT claim resistance to statistical fingerprinting - the shadow distributions are deliberately unfitted. `verifyShadowGraphClosure` re-checks the invariants after any host-side transformation.
- **Issued-at checks (LPG-07).** `verifyCursor`, `verifyCursorV2` and `verifyEchoId` now reject a token whose `iat` is more than 60 s in the future (`not_yet_valid`) and treat a non-numeric `iat` as `malformed` - before 2.9.3 only `exp` was checked. A future `iat` means a host clock or minting error; the 60 s skew matches the step-up proof and the Web Bot Auth verifier.
- **Web Bot Auth robustness (SLC-05).** `verify()` returns the structured `no_signature_headers` verdict for a null or non-object request instead of throwing.
- **Decoy vocabularies (RSH-01).** `createDecoyMirage` accepts host `fieldNames` / `featureNames` (at least 4 distinct names each). The built-in lists are constants of this public source and fingerprint default documents with certainty; wire the host's own dialect. The shadow graph generator likewise takes a host `categories` vocabulary.
- **Measured and NOT shipped:** IA-02 parameter jitter (deployment-level budget jitter in [130, 170]) was killed at its frozen false-positive gate: legitimate power users were newly blocked at 1.38-5.14% against a 1% ceiling - the same population that killed IA-01 edge-hugging. A different band is a new registration, not a retune.

## Section O - 3.0.0: tier-2 conversion, bulk capability keys, the pin statistic, queue stuffing, UAS forms

- **Tier-2 conversion (`createTier2Conversion`, opt-in, default observe).** The C27+C35 enforcement layer under the locked decisions of 2026-11-04 (1A/2A/5A). A persistent C27 flag (>= 2 distinct evidence epochs) with independent corroboration from a different detector family steps the identity's record budget down toward the 500-record floor - never below the floor, never a hard block. First C35 decoy touch = taint + step-up immediately, with the V-C taint expiry (the ledger clears 90 days after the last touch) and retroactive void built in. The alpha-wealth fleet FP budget ships with the layer: tier-ups spend from a fleet ledger and exhaustion falls back to observe-only automatically. Strata enter by host declaration only. Evidence basis: FC-03R PREMISE-CONFIRMED (farm age-aligned statistic, ages 1-12) plus the lab pin; the C35 leg is lab-only - the farm has no decoy surface and no C35 farm claim is made, and there is no theta claim for ages 31-90.
- **Bulk capability keys (`createBulkAccessKeyAuthority`, GATEKEY-01).** Bulk access (novel records past the 150-record free zone, any tail record, any novel export) requires a server-issued key; issuance is the metered event. Anonymous channel: <= 1 key/24h/identity AND a fleet pool of 6 keys/24h (with a step-up-proof fast lane that buys queue position, never pool expansion); account channel <= 6/24h; verified channel (host allowlist + Web Bot Auth) <= 60/24h. Each key unlocks one non-contiguous 150-record slice of a seeded epoch permutation, records served under a key carry that key's C39 watermark variant, and shared keys manufacture fork evidence (lineage revoked, re-issuance step-up-gated). Lab record (GATEKEY-01 Step-0, PASS-LAB): ordinary and heavy strata served in full with 0 denials, and a 200-identity rotation farm needed 12 days to complete the tail. Scope limit: the economics cover the tail, exports and beyond-free-zone serving only - the head stays keyless by design.
- **FC-07 pin novel statistic (`fitPinNovelStatistic` / `scorePinNovelStatistic`, OPT-IN).** Novel-only per-identity exposure counts with per-stratum C-LAW thresholds and the strict flag rule (novel > tau); small strata fall back to the pooled threshold, reported. Farm calibration window: ordinary FP 0/36, heavy FP 0/18, slow attacker 2/2, bulk shapes 4/4. Verdict PASS-LAB-WITH-COST: review-team-shaped traffic crosses 100% against the 25% cost line. The statistic ships opt-in with the default unchanged; do not present it as field-validated.
- **Queue-stuffing axis (`createQueueStuffingSignal`).** The vote-brigading law transplanted verbatim to the queue-submission stream, sharing the accumulator core with `createVoteBrigadingSignal` (whose behavior is unchanged). Lab record (PASS-LAB, CAND-273-4 stuffing registration): legitimate and raid-queue cells never flag in 7 evenings (peak A = 3, under the threshold of 12); a stuff-burst flags at the second burst's window close (A = 15). Constants are harness-fitted and uncalibrated for real traffic; aged-account stuffing is invisible by construction.
- **UAS family, restricted forms (advisory-only).** `analyzeHeaderCoherence` ships only the fixed V1 form (the V0 table flags on a single signal - a measured defect); the proxy false-positive class is disclosed (75.15% behind header-stripping proxies). `classifyUserAgent` ships the named-bot catalogue minus the generic tokens (the generics flag real in-app webview users 8/8 in the trap corpus and are excluded), plus the empty-UA rule; browser corpus FP 0/36. `createFakeEndpoints` is an opt-in decoy pack (default OFF): scanner-probed paths serve fake-200 bodies on GET/HEAD only, and the fake /.env credential is a canary-echo token, not a dumb bait string. `asset-referrer-profile` now stores a supplied referer as its origin only (WART-1 fixed: opaque origins store actual null).
- **Self-disarm denominator fix (273-5 / 273-6).** `createRoomHopSignal` and `createReconnectStormSignal` now compute their 25% self-disarm share over the cumulative tracked population, matching their frozen CAND-273-5/-6 pins, instead of identities active in a trailing window - the windowed denominator let both disarm mid-attack. Re-measured on the fixed build: 20/20 attackers named on time under periodic evaluation with zero disarms, and the FP cells unchanged (room-hop max 6/11 vs threshold 16; reconnect maxima 2/13/21 vs 40). `createReconnectStormSignal` also reports the true `maxConnectsObserved` (549 in the pin; an early return had understated it at 40). Counting laws, thresholds and APIs are unchanged.
- **Measured and NOT shipped in 3.0.0:** MGH-01..03 (PASS-LAB in restricted forms, entered after the 3.0 scope froze), IA-03 / IA-04 (unmeasured), SIS-01..03 as standalone detectors (unmeasured; SIS-01 survives only as the bulk-key fork semantics), LPG-06 (frozen design only), and the API evidence pack (tier-2 decision 3B, later version). Suite: 1056 tests / 1054 pass / 0 fail / 2 skipped; release gate 17/17. The MCP wrapper stays 2.8.2 and pins SDK 2.8.1; it is not part of this release.

## Section P - 3.3.x additions (decoy surface, provenance, the shadow release)

- **Decoy surface (3.3.0, `generateDecoySurface` / `buildDecoyOpenApiSpec` / `createDecoySurface`).** The host publishes a registry of decoy endpoints, an OpenAPI spec and worked examples that exist only to be copied; the real surface is untouched, and the surface handler reports `handled: false` for every path while disabled. Includes contradiction combos (A3/A5/A6), identity-gated joins (A7), budget-sink expandables (A8) and canary dose with per-identity HMAC tags (A4). Read `docs/PROTECTIVE_DECOYS.md` before enabling: exposure classes and guardrails are mandatory. Measured: in the agent-loop trial the decoy surface multiplied an LLM extractor's token cost by 2.09x while the 150-record meter held in every arm.
- **Provenance and identity shaping (3.3.1).** Chain-routed decoy records (B2, `buildChainRouteMap`), a phantom GraphQL schema served as an introspection document (B3), per-identity reshaped decoy lists (B4, `applyIdentityVariants`), AC-23 watermark image attribution (B1), surface-wide image watermarking (B5) and a visible per-identity fingerprint in decoy lists (B6). Watermarks and fingerprints are attribution mechanisms, NOT recording prevention. Not claimed: the mis-map leg of B4 - whether extraction code written against one identity's shape fails on another's - was not measured.
- **Shadow auth tier (3.3.2, N-T3, `createShadowAuthTier`).** A decoy auth tier - a fake permission matrix and decoy records - served ONLY to identities the host's own flag gate marks as flagged. The module accepts no host data source at all: everything it serves is synthetic, and unflagged identities proceed through the host's real auth flow byte-identically. Measured P-T3a HIT 2/3 (the caveat travels with the claim); safety PASS with 0 real account ids in any shadow response. The shadow loop is closed over the documented public demo credentials only; a flagged identity presenting a valid real token passes through to the host's real flow.
- **Decoy write surface (3.3.2, B-N4, `createDecoyWriteSurface`).** A write-side decoy contract with a frozen fake constraint set (a fake required field, an inverted price format, a fake id space). Decoy 422 responses name the violated constraint, so a clone built against the decoy inherits the fake rules. The module holds no reference to any host store; writes land only in a module-owned sink, and `audit()` counts routed writes only (Addendum E). The trial's one audit-gate incident is disclosed in full in the changelog.
- **Polymorphic challenge (3.3.2, U2, `createPolymorphicChallenge` + `src/client/u2-challenge-client.ts`).** Each session, the server issues a JavaScript payload morphed from the session seed - identifiers rotated, step order shuffled, decoy steps mixed in - which the client component (antiRea's first, under DEC-1) executes to answer a step-up; the server verifies arithmetically from the same seed. Challenges are short-lived and single-use. Framing, frozen: U2 is an execution tax, not a wall; no effectiveness number exists for U2 and none is claimed.
- **Not in 3.3.2:** the four farm items (AN-02, RECOMB-01, RECOMB-03, C26) - farm verdict 2026-11-23: RECOMB-01 and RECOMB-03 failed, C26 and AN-02 inconclusive. The MCP wrapper remains 2.8.2 and is not part of this release. Suite at 3.3.2: 1,806 tests (1,804 passing, 0 failing, 2 skipped); REALTEST-3.3.2 LAUNCHABLE, gate 17/17.

## Section Q - 3.3.3: the decoy composite, fingerprint trace, the VDF ladder

- **Honeymap (X33-01, `createHoneymap`).** A fake source map served to flagged identities: a synthetic module graph internally consistent with the shipped decoy surface, versioned per identity by a signed variant token in the script's sourceMappingURL. Clean identities receive the host's real map bytes unchanged. Every decoy serve is a logged trace event - the map fetch is the one request REA itself originates.
- **One-time flows (X33-06, `createOneTimeFlow`).** Sensitive actions on the flagged surface require a single-use token minted per live session, delivered only in the `x-flow-token` response header, never in a replayable body. A fixed-path replay dies at the first token step (403 `flow_token_required` / `flow_token_invalid`); live flows and legitimate host automation pass through the mint step unchanged. Frozen scope: minted for flagged identities only.
- **Semantic invariant trap (X33-11, `createInvariantTrap`).** The host declares a real rule, a decoy rule and worked examples on which the two agree exactly; construction refuses a pair any example separates. Flagged identities are taught the decoy rule on every surface; the rules diverge only at unobserved inputs. Measured: the headline agent adopted the decoy rule verbatim and self-reported it as verified.
- **Self-verification traps, affordance tarpit, decoy-first-order, contract rotation (X33-12/13, X33-07 scoped).** One decoy fact corroborated across every channel an agent cross-checks, derived from a single value per identity; decoy affordances that absorb interaction; decoy-first surface ordering; anti-replay contract-prefix rotation scoped to flagged identities.
- **Dataset fingerprint trace (HV-03, `createFingerprintTrace`).** Per-recipient dataset variants (Tardos-family code, L = 600, accusation threshold Z = 90) derived deterministically from a host secret. Measured (2,000-record catalog): 0 false accusations across 36 runs; single leaks accused exactly 12/12; collusion of 2-3 accused at least one source in 16/16; after 30% erosion single leaks still accused 4/4. ATTRIBUTION only - tracing, deterrence, evidence - NOT prevention; identified (authenticated or API-key) channels only, never anonymous endpoints; the module refuses an empty identity. Utility cost: about 7.15% of borderline records omitted, 3.0% of field cells perturbed - datasets with checksums, foreign keys or exact-price semantics may reject some marks.
- **Escalating VDF ladder (HV-01x02, `createVdfLadder` + `createVdfTokenIssuer` + `createVdfTokenClient`, OPT-IN).** One Wesolowski VDF proof per batch of 50 records on the export/bulk path; T_k = floor(300,000 x 1.16^(k-1)); ladder position keyed only to a blind-signed anonymous token - cookies, accounts, IP and user agent play no part, so identity resets do not reset the ladder. Measured standalone at lab scale: the full 2,000-record gated harvest cost 1,456.48 s at the attacker's best native speed; a normal 3-batch export session added 7.26 s total for a legitimate desktop user. Token issuance scarcity is a lab ASSUMPTION: production requires platform attestation, and the shipped degraded mode (host-supplied device identifier, see docs/VDF-LADDER.md) restarts at tier 1 on identity change. Legitimate power users climb the same ladder; exempt contracted bulk customers host-side via the `isExempt` predicate.
- **Not in 3.3.3:** CB-01 and IH-01 (farm window runs to 2026-12-06), FC-07 (separate decision; never a RECOMB pass), X33-05 (parked), X33-03 and X33-08 (lab-only), X33-04 (research note). The composite makes NO cost claim: the frozen cost gate FAILED on both lab twins (1.32x and 2.20x against a 3.0x floor) and REALTEST-333 gate 2 failed under its frozen label. Suite at 3.3.3: 1,851 tests (1,849 passing, 0 failing, 2 skipped); REALTEST-333 ship gate PASS on every measured criterion (launchability 17/17, spot checks 52/52), re-run on the fixed build 2026-11-27 after 13 pre-ship QA fixes in the new modules. The MCP wrapper ships at 3.3.3 pinning this SDK.

## Section R - 3.3.4: attribution and detection, the fail-closed round

- **Canary replay detection (TOK-01 + CNH-01, `createCanaryReplayRegistry`).** A decoy response carries a token in an `audit_tag` field; the registry scans inbound body + headers + query for ISSUED tokens only (never token shape - a shaped-but-unissued value cannot flag). Same-identity presentation is a replay flag; cross-identity presentation is recorded separately and never counted as replay. The CNH-01 layer adds case-folded raw matching plus base64/base64url needle matching at all 3 byte alignments and hex matching over the whole-request haystack. Lab (synthetic decoy surface): TOK-01 600/600 across the three channels, cross-identity 50 detected / 0 counted as replay, FP 0/2000 issued + 0/2000 unissued control; CNH-01 1000/1000 across raw/base64/base64url/hex/lowercase arms, FP 0/2000 + 0/2000. Unmeasured and unclaimed: fragmented echo, whole-document re-encoding, truncation, paraphrase. Detection cost grows linearly with the live issued set (lab cost leg at a fixed 200-token set, median 0.0716 ms per scan); hosts expecting large issued sets must re-measure.
- **Cross-version reuse signal (WX-01, `createCrossVersionReuseDetector`).** Advisory only, never a blocker. Flags a session whose first extraction attempt names a retired contract field before any response in the session contained the current field name (exact-name matching). Lab negatives: fresh explorers 0/200, legit 0/2000, power-user 0/600, lookalike specificity 0/2000. The frozen limit travels with the signal: rotation kills only the first attempt - first-attempt yield 0/200, eventual yield after one retry 200/200.
- **Deviation-profile signal (RECOMB-01 arm A, `createDeviationProfileSignal`).** Per-identity cross-day Pearson correlation of deviation profiles against a host-fed stratum reference, C-LAW threshold (floor 0.25; a stratum calibration Q95 may raise it at 20+ calibration identities - that branch was never exercised by any lab measurement). Three PASS-lab calibrations ship as mutually exclusive modes: drop-position, sd-floor, winsorise-z (default - widest lab FP margin, pooled max legit 0.1720 vs 0.2446 / 0.2456). All three: FP 0/90, coverage 1.00 on the lab holdout; seeded farm-trace simulation only. The Spearman variant is NOT included (FP 58/90 = 64.44%, WEAK).
- **Chunk fingerprint trace (RECOMB-13R + RECOMB-15, `createChunkFingerprint`, tier4-forensic - a different unit and scoring law from HV-03, not a parameter change to it).** 256 chunks of 20 records, 2 variants per chunk, k=3 perturbation carriers, majority-vote decode, accusation z >= 4.5 with an n_obs >= 16 floor. Static law: bit(I, j) = MSB of HMAC-SHA256(K, "I:j"). Rotating law: C(I, s) = the full HMAC-SHA256(K, "I:s") digest, accusation on max-over-session z. Lab: COLL-3-INTERLEAVE 2/4 at L=128 to 4/4 at L=256; FA 0 over 4,422 innocent scorings (static) and 0 over 9,148 innocent sessions (rotating); TEMPORAL under rotation 4/4 (whole-leak z_max 8.0-9.0); COLL-2-ROT 3/4, exactly at the frozen bar with a one-run margin. Ceilings, documented: collusion-3 split across sessions breaks rotation at L=256 (0/4) - the ceiling of rotation at this length is collusion-2; collusion of 4+ is untested; detection is reference-based only; session-nonce unforgability is assumed, not measured. Fold-in adds mode `rotating-joint` (RECOMB-17): L=512 two-block codes, J-SUM law at the same 4.5 line and 16 floor - pin 11/11 gates, collusion-3 under session split accused at least one true contributor in 4/4 runs, FA 0 over 8,992 innocent sessions, mean Z_joint 5.3281; the margin is thin (run 1 accused only 2 of 3 contributors, one miss at Z = 4.0625, thinnest accusation +0.0625 above the line) and is printed wherever the mode is documented.
- **Form armor + field-set matching (C-JK01 + C-JK05, `issueFormArmor` / `validateFormArmor` / `checkFormFieldSet`).** The armor parameter NAME is bound to secret + session + validator/config set (`antibot_` + SHA-1 of the bound material); the value is HMAC-SHA-1 over (unique, timestamp); validation order is frozen - prefix, then HMAC (constant-time), then the 3 s / 3600 s timing window. The construction keeps the lab's SHA-1 / HMAC-SHA-1 (the SDK's only SHA-1 surface - a deliberate, recorded decision; the measured property is the binding, not hash strength) and the lab's stable-JSON serialize (not PHP serialize(); no PHP interop claimed). Lab arms (N=100): cross-session, cross-form, forged-session and cross-both replays accepted 0/100 and labelled `unvalidated`; genuine 100/100. `checkFormFieldSet` judges a submission against the field set the server issued, by full-path names; unexpected fields are reported before missing ones; the SDK's own `antibot_` parameters are permanently exempt - the frozen honeypot blind spot. Value ceiling for both: advisory/weak - a client that fetches fresh armor per session, or submits exactly the issued set, passes; these catch replay kits and kit form-fillers.
- **Action-match tokens (C-ABT01, `issueActionToken` / `validateActionToken`).** A signed token carrying an action claim, verified in the order format, then signature (over the presented payload bytes, never re-serialized), then strict action match, returning the distinct reason `action-mismatch`. Lab arms (N=100): cross-action replay 0/100 accepted, genuine 100/100, forged 0/100. Frozen absences, documented: same-action replay passes 100/100 by design (no nonce store, no expiry); renaming an action invalidates 100% of its outstanding legitimate tokens. Advisory/trap tier only.
- **Export entitlement gate (LAB-B, `createExportGuard` + `resolveEntitlement`).** When the host supplies an entitlement predicate it is consulted first, before the filter floor, scope cap and budget pricing; an unentitled principal is rejected 403 `entitlement_required` with zero rows served, and a throwing predicate fails closed. Without the option the guard behaves exactly as before (byte-identical). Lab (catalog bench, Scrapling line): an always-deny entitlement yielded 0 records to an unauthorised export client including across 5 IP rotations; list/detail legit sessions 18/18 unbroken. Scope: closes the export route only, not the list route; entitled-principal behaviour was not measured; the per-call cap form (`maxRowsPerExport`) does not by itself bound cumulative leakage.
- **Step-up consumer (C-ABT02R, `createStepUpConsumer`).** The consumer the deny taxonomy found missing (345 shipped deny points: 10 action-like, 17 score-like, 46 generic-only, 272 not-a-deny-path). Deny reasons are classified under the frozen table and routed: action-like denies get a step-up challenge (an action token bound to the identity's pending challenge for that deny point) whose completion records a TTL-bound clearance for that deny point only; score-like and generic denies stay denied; no deny routes to allow. Tests pin the FP leg: a legit user completes step-up and proceeds; a flagged session that never steps up is never allowed. The SDK runs no challenge itself - re-authentication, captcha or proof of work is the host's.
- **Fail-closed audit round (C-ABT03R, fixes, no new surface).** An audit classified 147 fail-open sites (count corrected from an initial 175 by an independent spot-check) into 3 root causes. RC-1: HMAC mint/verify in canary-echo, cursor and cursor-v2 reject an empty or missing secret at entry, including each defined `previousSecrets` entry at verify entry. RC-2: in the action-cohort tracker, a throwing host `isCanaryTarget` predicate now records canary taint instead of silently returning false (the exemption predicate `isProtected` keeps catch-to-false - the asymmetry is deliberate). RC-3: flow-scorer post-429 persistence now accrues for page-size-less attempts. Deep-read twins of the RC-2 site class in five sibling modules were surveyed and NOT patched in this round (recorded follow-up in the build report). Regression tests pin each fail-open as fail-closed.
- **Fold-in hardening (2026-11-30, same 3.3.4).** C-JK03: Web Bot Auth verification refuses before any Ed25519 work above 8 tagged signature candidates (`MAX_SIGNATURE_CANDIDATES`); the cursor 8192-char token-length caps are pinned by boundary tests on both cursor versions; the action-cohort identity/subject state is bounded by an LRU cap (`maxIdentities`, default 2000). C-JK08-F1 patch A5: the four surfaces resolving a client IP from a host-configured trusted forwarding header (quota guard, record budget, honeypot middleware, decoy mirage) now read the header's LAST entry - the one the host's own trusted edge appended - validated as an IP, with peer fallback on a malformed entry; default behaviour (no trusted header) is byte-identical. C-JK10: the canary credential store's `storeMax` is a hard cap (a genuinely new key at capacity fails closed with `store_capacity_exceeded`; a live key is never evicted; re-issuing a stored key still succeeds); the decoy tripwire's per-identity touch state is bounded (`maxIdentities`, default 2000, LRU) and gains `reset()`; the quota and record-budget TTL sweeps are pinned by tests. C-JK07: `verifyCursor` accepts `previousSessionIds` - a genuine cursor bound to a host-declared rotated-away session id fails as `session_rotated` WITH its authentic fields instead of the bare `session_mismatch` shared with cross-session replay; undeclared sessions still fail bare; nothing changes when the option is omitted.
- **Poisoned armor (C-JK04, `mintCursor` / `mintCursorV2` with `poisoned: true`).** A cursor minted for an already-flagged identity never verifies: verification returns the distinct reason `BLOCKED` after the signature check and before the expiry check, with no payload fields and no re-mint leniency; recovery is a fresh unflagged mint once the identity is clean or self-resolved. Trigger discipline is frozen: corroborated taint without self-resolution, or a strict-proof host ban - never a single uncorroborated signal. The trigger's false-positive compensation was measured BEFORE build under a frozen registration (seed 20408001, shipped corroboration tracker, synthetic legit population): 9 of 2,000 legit identities poisoned raw (0.45%), 9 of 9 recovered by one step-up pass, 200 of 200 attackers poisoned, two runs byte-identical. The 0.45% is a synthetic-population figure, not a field rate.
- **Relocation bait (AOS-01, `castRelocationBaitBlock`, opt-in decoy family).** Casts a legacy-markup block carrying the real records' ids and names with canary values (truth x 10 + 9), engineered to win structural-similarity relocation after a redesign. Lab (real Scrapling 0.5.1, frozen 12-record world, seed 20407011): relocation latched the bait 12/12, the attacker claimed 0 real / 12 decoy, repair loop 0 iterations, legit FP 0; re-measured against the shipped dist in the fold-in bench with the identical result and a byte-identical double run. NOT measured against Stealthy/DynamicFetcher or a semantic operator - and two LLM operators reading the same pages in the fold-in's own spot check extracted 12 real / 0 bait: semantic readers are outside this item's claim.
- **Not in 3.3.4:** LAB-E, the rank-keyed public window (W=60) - PASS-lab on the anti-Scrapling panel, excluded by decision of 2026-11-29: content outside the window would effectively become entitlement/login-gated, colliding with SEO and the open-web model; held for possible later consideration as an opt-in. Also still out: CB-01 and IH-01 (farm window runs to 2026-12-06), FC-07. This release makes NO cost claim: the frozen cost gate remains FAILED from 3.3.3 and nothing here re-opens it. Suite at 3.3.4: 1,978 tests (1,976 passing, 0 failing, 2 skipped), run twice with identical tallies; REALTEST module spot suites (Part C/D of the frozen REALTEST-333 protocol) re-run against the folded-in build: 35/35 PASS; the REALTEST twin/agent arms were NOT re-run (the frozen twins wire none of the new modules) and are reported NOT RUN, not passed. Scrapling bench against the folded-in dist: zero delta vs 3.3.3 in every cell (the scripted attacker still wins the 120-record task in every condition; decoy mode dilutes it to 108 real + 12 decoy; a tightened per-identity budget breaks the single-IP task but not IP rotation; FP 0 of 18 legit sessions). The MCP wrapper ships at 3.3.4 pinning this SDK.

## Section S - 3.3.5: the false horizon, the collusion-4 pin

- **False horizon (OPO-06, `createFalseHorizonListing` / `auditFalseHorizonSignals`, tier2-active).** In the opt-in decoy family: `createFalseHorizonListing(slots, { horizonSlots, pageSize = 10 })` returns a listing view whose declared total equals the served count, whose pages cover only the in-horizon prefix (last in-horizon page has no next link; `page(n)` beyond the horizon returns null), and `auditFalseHorizonSignals` checks a host report for the frozen signal rules (declared equals served; no link past the horizon; no larger total stated elsewhere). The mechanism is denial-of-completeness, not poisoning: the tail stays fully reachable through the host's search/facet/detail surfaces, which serve the complete truth and print no totals. Lab (OPO-06 Step-0, synthetic 150-real-record world, 166 slots, horizon at 100, real Scrapling 0.5.1 stoppers, two runs byte-identical): count, frontier and Spider stoppers each collected the 100 in-horizon slots (90 real, completeness 0.600, count stopper reporting the total as 100 against a truth of 150); FP leg whole (tail search 60/60, facet union 150/150, detail 150/150). Conditions, part of the mechanism: valid only where legitimate traffic is predominantly search/facet-driven (on a sequential-listing surface it hides real records from real users and fails its own FP gate by construction) and only where the host keeps count consistency with the horizon on every surface. Recorded leaks outside the listing path: id-space probing, homepage-link crawling into the facets, sitemaps. The registration's LLM-operator arm is PENDING - no operator number exists. One measured cut point only; static HTML pagination in the lab.
- **Chunk fingerprint joint mode - collusion-4 pin (RECOMB-18).** No code change: the shipped L=512 J-SUM law (threshold 4.5, floor 16 observations, unchanged) was measured against collusion-4 under session split (8 session codes, round-robin mixing): at least one true contributor accused in 3/4 runs, false accusations 0 over 8,988 innocent sessions pin-wide, mean joint Z 4.0625 against the frozen expectation 4.00; the per-session-max law managed 2/4 on the same leaks. The margin is thin and must be quoted with the mode: one run failed outright (best contributor 0.125 below the line), the thinnest accusation sat 0.125 above it - the ceiling is the registration's band (a fresh-seed re-run could plausibly land 2/4), not the 3/4 point. Collusion of 5+ is untested. The separate threshold-4.0 registration (RECOMB-17T) remains unopened.
- **Not in 3.3.5:** AOS-02 (consistency-web) - closed KILL at Step-1 on 2026-12-02 under its frozen gates (real-record discards in 6 of 10 valid sessions fail the hard FP gate; no variant beat the raw-decoy control on any leg in either model family), not shipped and not queued. Also still out: LAB-E, CB-01 and IH-01 (farm window runs to 2026-12-06), FC-07. This release makes NO cost claim: the frozen cost gate remains FAILED from 3.3.3 and nothing here re-opens it. Suite at 3.3.5: 1,992 tests (1,990 passing, 0 failing, 2 skipped); REALTEST module spot suites (Part C/D of the frozen REALTEST-333 protocol) re-run against this build: 35/35 PASS; the REALTEST twin/agent arms were NOT re-run (the frozen twins wire neither the new listing helper nor any changed detector law) and are reported NOT RUN, not passed. The MCP wrapper ships at 3.3.5 pinning this SDK.

## Section T - 3.3.6: decision variants, cohort enforcement, export pre-flight reservation, the cost-evidence correction

- **Decision variants (C-DECISION-CANARY, `deriveDecisionVariantTable` / `createDecisionVariantServing`, tier2-active, opt-in decoy family).** Same-id price variants served only to host-flagged identities at the points where an extractor's threshold-on-price decision rule is near its margin. The host derives the table from its own observed decision cases: per case, the cheapest single-record price change that flips the case's outcome, exhaustive over granularity steps inside a delta cap (lab: 30%), with protected positions/ids never varied (the lab's first case was structurally unflippable for exactly this reason) and the table built cumulatively in case order; `flips` is a construction record - the served effect is the final table, which is what the lab scored. Serving is one transform applied identically to list and detail, so the two surfaces never disagree; the quote/checkout path is never transformed (`truePrice` always prices from the true map). **Measured (frozen REALTEST bench, catalog twin):** the 5-entry table (deltas -25.6%..+6.5%) flipped attacker decisions 10/10 -> 5/10 at claimed_real 115 with FP 0/18 legit sessions; the interleave arm also landed 5/10; a cross-checking attacker comparing list vs detail prices found 0 mismatches; a category-median consistency filter traded error sets (still 5/10); caps of 10% / 5% weakened the effect to 6/10 and 7/10. **Scope, frozen with the PASS-lab PARTIAL verdict:** threshold-on-price decision rules on the catalog class only - the SPA negative control stayed 9/10, because SPA-class rules key on quantity and wide bands a 30% same-id price move rarely crosses. This is decision poisoning, not a block: the attacker still collected 115 real records.
- **Cohort enforcement (C-COHORT-ENF, `createCohortEnforcement`, tier2-active, opt-in).** The enforcement wiring the herd detector's flags were missing: a group record budget keyed by herd group, a per-member freeze (each flagged member's own budget override drops to what it already consumed) at flag time, echo-window degradation once the group budget is spent (list responses re-serve the group's already-served real records at true totals and prices; details for never-served records and exports deny), frontier-provisional degradation for a fresh identity paging from a spent group's frontier onto a mostly-uncovered page, and the abstention discipline as wiring law (`graduated_only` groups are never enrolled; a member whose served set duplicates the rest of the group at Jaccard > 0.10 is spared as a bystander). `groupCeiling` is a required host declaration - there is no honest default; the lab's 90 was parity with its per-identity budget of 100. **Measured (frozen bench, catalog twin, detector at the small-dataset scale preset below):** controls replicated exactly (single-IP 90 real; rotating 108 real, mission success, enforcement off); enforcement on, the rotating attacker was capped at 90 claimed real (92 served including 2 detail lookups from unenrolled identities - the detail surface is outside frontier enrollment by design), mission FAIL - flag at combined coverage 100, score 47.9, group seeded at 90; a randomized variant landed 76/87/90 across 3 seeds; legit arms 0 broken (18-session corpus 0/54 events of any kind; the shared-IP arm 0/18 on both sides after the bench's own pre-existing quota confound was removed under an approved corrected re-run - the original pre-registration's KILL stands in the record, and the PASS stands under the corrected one). **Claim scope:** rotation-parity on this bench - rotating identities bought the attacker nothing over the single-IP arm in the lab. Bench identity is harness-injected headers; no TLS or browser signals exist in the lab; the SPA twin is out of scope for this mechanism.
- **Herd-detector scale presets (`HERD_SCALE_STANDARD` / `HERD_SCALE_SMALL_DATASET`, `herdScalePresetFor` / `herdScaleOptions`, herd-detector).** The shipped detector defaults are calibrated at 10,000 records; the lab's rescale (floor 300->50, ramp 4000->200, flag threshold 60->45, link gates 50/300->10/40) is the small-dataset preset, calibrated at 2,000 records. The 4,500-record boundary between the presets is a documented judgment call in code, not a measurement. Hosts pick the preset that matches their catalogue size; neither preset retunes the standard law.
- **Export pre-flight reservation (`createExportGuard` `preflightReservation`, tier2-active, opt-in, default off = byte-identical behaviour).** The export guard takes a budget hold before serving (2x the estimate, else the whole remaining budget) and answers 429 when the hold does not fit; `releasePreflight(result)` releases the hold idempotently at settle. **Measured (SPA twin transfer check, frozen bench):** rotating export calls denied 5/5, served union 0 - the one-request full-catalogue drain closes without an entitlement gate. This component was banked from the KILLed C-DISCOVERY-LEDGER candidate (below) and is shipped on its own standalone measurement only.
- **Cost-evidence correction (C-COST-NORM, no code).** The pooled session-cost aggregate quoted since 3.3.3 - including the 0.408x SPA figure - is retired as evidence: a decomposition of the frozen artifacts showed it is an accounting artifact (outcome-blind session-token medians over n=3 free-model sessions; the FULL SPA sessions failed the mission 0/3 and stopped early on a falsified surface, and the early stop was credited as attacker savings; the unit was zero-priced). The frozen gate-2 FAIL label stands unchanged and NO cost PASS is awarded. Re-baselined figures, the only cost numbers to quote from this release: agent arm, outcome-conditioned - SPA BASE median 119,092 tokens per successful session (2/3 success); FULL 0/3 success at up to 76,849 tokens per session, so cost per successful extraction was not attained; script arm, requests per claimed real record - SPA 0.050 / 0.083 / 0.120 and catalog 0.058 / 0.092 / 0.111 across BASE / FULL / FULL-DECOY (a real 1.6-2.4x request-cost layer that does not flip the mission); legit overhead approximately zero. Rotation restores a budget-capped mission at roughly unchanged request cost; the cheapest extraction path measured anywhere remains an unguarded export (one request, 2,000 records) - which is what the reservation above closes.
- **Not in 3.3.6:** the unified discovery ledger, the anonymous pool, the publication manifest and standalone opaque ids (C-DISCOVERY-LEDGER - KILLed 2026-12-03 under its frozen lines: the ledger's accounting was exact and per-identity enforcement capped a non-rotating recovery at the ceiling, but against the rotating arms the listed records stayed freely detail-addressable by fresh identities and recovery netted 180 >= 100 in L3 and C1; the components are banked in the lab record, not shipped); C-PAGE-LINEAGE (Phase 0 audit and plan complete, build deferred - it flips nothing extra on this bench and carries a production caveat the bench cannot measure); LAB-E; CB-01 and IH-01 (farm window runs to 2026-12-06); FC-07. Suite at 3.3.6: 2,015 tests (2,013 passing, 0 failing, 2 skipped); REALTEST module spot suites re-run against this build: 35/35 PASS; Scrapling bench spot cells re-run on a re-pinned copy and identical to their frozen baselines (FULL-DECOY 108/12/10-10; TARGETED 115 real, decisions 5/10, legit 0/18; cohort A2 claimed 90 / union 92; SPA export denied 5/5); the REALTEST twin/agent arms were NOT re-run and are reported NOT RUN, not passed. The MCP wrapper ships at 3.3.6 pinning this SDK.

## Safe defaults (do not retune silently)

| Module | Option | Default | Why |
|---|---|---|---|
| `createHerdPhaseSignal` | `periodSec` | 900 | Only lab-validated scheduler grid |
| | `memberThreshold` (tau_R) | 0.90 | Frozen in the measured gap (legit p99 0.6495, herd p05 0.9616 in the lab) |
| | `cohortThreshold` (tau_C) | 0.80 | Frozen between the shared (~0.98) and independent (~0.10) regimes |
| | `minEvents` | 8 | Lab scoring floor |
| | `minMembers` | 10 | Lab confirmation floor |
| | `cohortWindowMs` (evaluate) | 86,400,000 (24 h) for room joins | Scoping validated by the roomguard pin |
| `createSeatOccupancySignal` | `threshold` / `sustainMs` | 0.50 / 600,000 (FAST) | Frozen in the CAND-273-1 pin (legit peak 0.1333, squat flagged 660 s) |
| | DRIP profile | 0.34 / 3,600,000 | Frozen in the CAND-273-2 pin; narrower margin - check `currentRatio` before acting |
| `createActivityPhaseSignal` | (all) | Same as herd-phase | The law is inherited, not re-tuned; scoping is mandatory (Section D) |
| `createVoteBrigadingSignal` | `threshold` / `minWindows` | 12 / 2 | Frozen in the CAND-273-4 pin; the 2-window rule is what a one-off raid cannot pass |
| `createRoomHopSignal` | `threshold` / `windowMs` | 16 / 3,600,000 | Frozen in the CAND-273-5 pin (heavy legit max 11/hour) |
| | `disarmShare` | 0.25 | C35-pattern insurance; lowering it mutes the signal, raising it risks mass flags |
| `createReconnectStormSignal` | `minConnects` / `maxMedianDurationMs` | 40 / 5,000 | Frozen in the CAND-273-6 pin (legit max 21/10 min) |
| `createHerdTightnessSignal` | `periodSec` | 900 | Only lab-validated scheduler grid |
| | `tightnessBar` | 0.805436 | Frozen C148 calibration midpoint (herd bootstrap max 0.645, legit bootstrap min 0.965); recalibrate only against your own reference population, with the recalibration recorded |
| | `minEvents` / `minIdentities` | 8 / 8 | Lab scoring floor / lab cloud floor (below 8 scored identities the lab voided the reading) |
| `createRoomGuard` | (path constants) | `ROOM_GUARD_LAW` | Frozen in the RECOMB-06 pin; the paths are not options - only `capacity` (required), `tickMs` (30,000), `newnessWindowMs` (24 h) and `maxSessions` (100,000) are options |
| `createSurfaceGuard` | `mode` | `advisory` | The tiering law: observe first; strip/block only by the host's explicit choice after reading advisory output on real traffic |
| `createOwnershipProbe` | `minEvents` / `minDistinctOwners` / `minRatio` | 20 / 10 / 0.5 (per window) | Frozen in the WALL-03 pin (FP 0/2,000 legit); the floor is what keeps small readers at `insufficient_history` |
| `createOccupancyEarlyMinimalSignal` | FAST / DRIP profiles | 0.50 / 600,000 ms; 0.34 / 3,600,000 ms | Frozen in the A1-COUNTER-D2 pin, mirroring the shipped occupancy geometry; the drip bar's lurker headroom measured exactly one session - do not lower it |
| | `earlyWindowMs` / newness | 300,000 / 86,400,000 (24 h) | The 300 s edge is the largest known delay that evades the shipped laws; widening it re-opens the lurker FP the pin closed |
| `createStepUp402Responder` | `priceUsd` | host-set (lab 0.001) | A signal price only - no settlement exists in the module; never present it as a real charge |
| `selectEmpMixThreshold` | `targetFmr` | 0.01 | Frozen in the RECOMB-05 registration (branch-C selection law) |
| `applyVolumeRankRule` | `topFrac` | 0.05 | Frozen R2-rank5 construction; the 10% variant is descriptive only |
| | `maxScanNodes` | 10,000 | Cost bound against hostile payloads; past the cap the result is `truncated`, never silently complete |

## Never do this

- Never ban, kick, or shadow-limit an account or a room member **solely** because an advisory signal fired - including a confirmed herd-phase cohort.
- Never re-challenge or eject **existing room members** when a room-level signal fires. New joins only.
- Never lower `memberThreshold` / `cohortThreshold` / `minMembers` to "catch more" - you are spending a false-positive budget that was measured for you; the lab's legitimate groups (office-hours fleets, sale bursts) sit closer to the line than intuition suggests.
- Never feed mixed event kinds (joins + chats + clicks) into one herd-phase instance; phases only mean something on one homogeneous stream.
- Never evaluate `createActivityPhaseSignal` (or herd-phase over a huge base) over an unscoped whole-platform population and report its silence as coverage - unscoped dilution is measured, and scoped evaluation is part of the law.
- Never use an IP address as the identity/source key for room-hop or reconnect-storm - carrier NAT shares IPs across strangers; both signals are per-identity by design.
- Never act on a room-hop or reconnect-storm result when `disarmed` is true - the disarm means the platform or the feed changed shape; investigate first.
- Never eject or punish current room occupants because a population signal (seat-occupancy, vote-brigading) flagged the room - those outputs name no one and accuse no one.
- Never present lab numbers as real-traffic performance in a summary, README, or sales copy.
- Never claim this package stops network DDoS. It does not see packets.
- Never invent APIs. If a function is not in `dist/index.d.ts`, it does not exist.
- Never treat a BS-01 `verified` fact as innocence or an `unverified` one as guilt - both carry an evidence delta of exactly 0 by law; only `spoofed` is evidence.
- Never verify a CAP-01 proof with a verifier built without a real single-use nonce store - a `consumeNonce` that always returns true deletes the replay protection the shape exists for.
- Never ground a consequence on a pack `auditEvidencePack` reports ineligible (corroborating-only) or invalid (unknown channel, mis-claimed role).

## Section U - 3.5.0: the unified guard and the signal layer

3.5.0 includes the full 3.4.0 verdict-bag build (3.4.0 was a local build, never published separately) plus the unified guard and the signal layer. Everything new is opt-in; runtime dependencies remain zero. Nothing here is described as blocking REA or Scrapling, and no absolute blocking claim is made.

- **Unified guard (`createUnifiedGuard`).** One server-side distinct-record budget (150 by default) for identities without earned trust, counting pagination, export, sequential and coverage intent against the same budget; a group budget for coordinated herds; a finite verify-pass allowance (600 plus refill, not an exemption); hard block only when a session itself uses a canary credential issued to its identity. Mode defaults to `"shadow"` (observe only, no friction, no caps, no blocks); `"enforce"` is explicit host opt-in and `"off"` is a no-op. Earned trust (7+ clean days by default) exempts budget and friction. Wire it server-side where records are served, feed it the identity, session and record ids your host already knows, and honour its decision in host code. Always run `"shadow"` first and read the logs: the 600-session real-host shadow gate has not been met, so real-traffic false positives are unmeasured.
- **Signal layer (evidence only).** Sealed-evidence, retired-watch, placement-verify, verify-gate, decode-first (effort signal, tier-1 only), fingerprint-cohort (signal only) and the canary-replay TOK-01 delta (echo label, retired class, flood cap, `autoBlock` false). Signal modules never create friction, caps or blocks by themselves. A tripped fingerprint cohort accelerates the unified guard group budget: measured herd yield 300 to 150 in the lab cell; diverse or untripped groups unchanged at 300, with a documented worst case (shared fingerprint plus tripped decoys) at 150.
- **Measured (local REALTEST range, seed 20541001, dataset 600, stress 10,000, enforce mode):** requests 150 single / 240 herd; Playwright bots 150 / 150; stress 150 single / 300 herd; REA 6.8.0 150 single / 300 herd; legitimate groups 0 loss, 0 friction, 0 blocked. Identical to the frozen pre-merge baseline except the tripped-cohort herd cell (300 to 150). Suite: 2130 tests, 2128 passing, 0 failing, 2 skipped.
- **Limits, printed with the release:** budgets refill, so this is a rate bound, not a lifetime bound - a patient herd reaches 600/600 in a simulated 24 hours. Scrapling data-plane loss stands: data below the budget, or replayed from a shared store, is still obtained; served data is not uncopyable. Shadow page: https://zeront.dannyphan.me/shadow
- **Not in 3.5.0:** aggregate-store candidates awaiting scaling decisions, the VGL-02 ladder (advisory, calibration), and real-credential key lifecycle work. The MCP wrapper pin for this release is a separate publish step.

## Post-integration verification checklist

Run through this before reporting the integration done:

- [ ] `npm run build` (or the host's build) passes with the new wiring; no antiRea import reaches the default request path unless intended - signals are opt-in.
- [ ] A synthetic shared-grid herd (12 joins per identity on a 900 s grid, ~30 s jitter, 12+ identities) fed to `createHerdPhaseSignal` in a test returns `confirmed: true` and names the members.
- [ ] The same herd with a **different random offset per identity** returns `confirmed: false` and `members: []`.
- [ ] Ordinary traffic shapes (steady joins, a 50-user raid after a link drop, a scheduled showtime join) produce **no** confirmation and **no** step-ups beyond your intended pressure rule.
- [ ] Step-up (Section B) triggers only on join attempts during pressure, and a member already in the room can keep watching/chatting uninterrupted while it is active.
- [ ] A synthetic squat (16+ fresh silent joins into a 30-seat room, no activity) fed to `createSeatOccupancySignal` in a test flags after the 600 s sustain, and the same stream with the joiners chatting does not.
- [ ] Room-hop / reconnect-storm wiring keys on identity/session keys (never IPs), and your code checks `disarmed` before reading `flagged`.
- [ ] `snapshot()` counters on each instance show no unexpected `invalidTs` growth (that means your timestamps are malformed somewhere upstream).
- [ ] A synthetic squat (30 fresh silent joins into a 30-seat room) fed to `createRoomGuard` in a test flags via the occupancy path, `recommendStepUpForNewJoins` is true while they sit and false after they leave, and the same stream with the joiners chatting does not flag (hole A1, expected).
- [ ] Your summary to the developer states plainly: which signals are wired, that all are advisory (`enforcement: "none"`), what enforcement the *host code* performs, and which package version the wiring targets (`createRoomGuard` and the evidence layer exist since 2.8.0; the surface guard exists since 2.9.0; the ownership probe, early-minimal occupancy, the 402 responder, the declaration log and the calibration utilities exist since 2.9.1; the shadow decoy graph exists since 2.9.3; tier-2 conversion, bulk capability keys, the queue-stuffing signal and the UAS restricted forms exist since 3.0.0, and the FC-07 pin statistic is opt-in since 3.0.0; the decoy surface exists since 3.3.0, its provenance and attribution items since 3.3.1, and the shadow auth tier, decoy write surface and polymorphic challenge since 3.3.2, and the decoy composite, fingerprint trace and VDF ladder since 3.3.3, and the attribution-and-detection set (canary replay, cross-version reuse, deviation profile, chunk fingerprint, form armor, action tokens, export entitlement, step-up consumer) since 3.3.4, and the false horizon since 3.3.5, decision variants, cohort enforcement, the herd scale presets and the export pre-flight reservation since 3.3.6, and the unified guard plus signal layer since 3.5.0 (shadow by default; run shadow before enforce).

- [ ] The host targets audited package 3.5.0 and handles truncated, saturated and invalid telemetry without inventing enforcement.
