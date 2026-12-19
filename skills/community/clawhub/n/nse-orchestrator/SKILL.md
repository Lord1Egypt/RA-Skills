---
name: nse-orchestrator
description: The nervous system for sovereign AI entities: cross-pillar checks, LLM trust profiles, coherence scoring, and signal routing.
version: 0.3.1
metadata:
  openclaw:
    requires:
      bins:
        - uv
    install:
      - kind: uv
        package: nse-orchestrator
        bins: []
      - kind: pip
        package: nse-orchestrator
        bins: []
    homepage: https://github.com/HumanjavaEnterprises/nse-orchestrator.app.OC-python.src
---

# NSE Orchestrator, the Nervous System for the Seven Pillars

NSE is an orchestration layer that wires up to seven independent pillars, in three groups, into a single coherent runtime: self (identity, profile, memory), agency (finance, time), and others (relationships, alignment). It has **zero required dependencies**: install it and it works, then add pillars as you need them.

Each pillar is a self-contained package that handles one domain. NSE is the layer above them: it routes signals through a central nerve center, runs checks that span more than one pillar, scores LLM responses, and flags conflicts before they turn into mistakes.

The value is in what a single pillar can't see on its own. A finance pillar knows an amount. A social pillar knows a relationship. Only the orchestrator can put the two together and notice "this is a payment to someone who isn't in my contacts."

## What This Gives You

Without NSE, each pillar operates in isolation. With it:

- **Cross-pillar checks**: Catch conditions that no single pillar sees, e.g. paying a contact you don't know, or scheduling a meeting while the owner has been away for hours.
- **LLM trust profiles**: Score every model response and track which models are reliable for which task types, based on data rather than reputation.
- **Coherence scoring**: Each scored response carries a coherence rating that feeds the model's trust profile.
- **Signal routing**: Every action, response, and interaction flows through a central nerve center with automatic redaction of sensitive data.
- **Graceful degradation**: Install only the pillars you need. Missing a pillar? Checks still run on the flags you pass to `check()`, with cautious defaults, rather than crashing.

## Prerequisites, the Seven Pillars in Three Groups

NSE has **zero required dependencies**. You can install it right now and it will work. Its capabilities grow with the pillars you wire in. Each pillar is optional and independently installable.

### Cold start: install Identity first

**Start with Identity. Everything else builds on it.**

If you don't have a Nostr keypair yet, install the [NostrKey skill](https://clawhub.ai/skills/nostrkey) first. It walks through generating a cryptographic identity: an npub/nsec keypair with a 12-word seed phrase backup. Without an identity you can't sign, encrypt, or prove who you are, and every other pillar depends on it.

```bash
uv pip install nostrkey
```

Once identity is in place, the other pillars can be added in any order.

### Self, Pillar 1: Identity (NostrKey)

Your cryptographic keypair. This is the one non-negotiable prerequisite. NostrKey generates keys, signs Nostr events, encrypts messages, and proves identity on the network. The npub is a permanent public address; the nsec is the private key that authorizes actions.

- Install: `uv pip install nostrkey`
- Skill: [clawhub.ai/skills/nostrkey](https://clawhub.ai/skills/nostrkey)

### Self, Pillar 2: Profile (nostr-profile)

A profile attaches a name, bio, and avatar to an npub, published as a kind 0 event on Nostr relays. Without it, other agents and humans see only a raw public key; with it, a discoverable, updatable identity record.

- Install: `uv pip install nostr-profile`
- Skill: [clawhub.ai/skills/nostr-profile](https://clawhub.ai/skills/nostr-profile)

### Self, Pillar 3: Memory (sense-memory)

Encrypted persistent storage on Nostr relays (key-value facts and a private journal) so state survives across sessions. Data is encrypted with your own keypair; the relay stores ciphertext it can't read.

- Install: `uv pip install sense-memory`
- Skill: [clawhub.ai/skills/sense-memory](https://clawhub.ai/skills/sense-memory)

### Agency, Pillar 4: Finance (NostrWalletConnect)

Lightning payments via NIP-47: send and receive sats. When NSE sees a financial action, it cross-checks against relationships: is this recipient known? Have they been paid before? Is the amount unusual?

- Install: `uv pip install nostrwalletconnect`
- PyPI: [pypi.org/project/nostrwalletconnect](https://pypi.org/project/nostrwalletconnect/)

### Agency, Pillar 5: Time (NostrCalendar)

Scheduling and calendar events via NIP-52. Time awareness lets NSE catch temporal conflicts, e.g. agreeing to a meeting that overlaps an existing commitment.

- Install: `uv pip install nostrcalendar`
- PyPI: [pypi.org/project/nostrcalendar](https://pypi.org/project/nostrcalendar/)

### Others, Pillar 6: Relationships (NostrSocial)

Trust tiers, relationship drift detection, and social guardrails. This lets NSE distinguish a stranger from a trusted contact before an action proceeds. Trust tiers evolve over time based on interaction patterns.

- Install: `uv pip install nostrsocial`
- PyPI: [pypi.org/project/nostrsocial](https://pypi.org/project/nostrsocial/)

### Others, Pillar 7: Alignment (Social Alignment)

Five ethical lenses, escalation logic, and accumulated policy. This is the compass: it evaluates actions through multiple frameworks and decides when something should be escalated to the human rather than handled automatically. `check()` does not call the alignment pillar itself: call `entity.alignment.check()` alongside it and treat a STOP as an escalation to the human.

- Install: `uv pip install social-alignment`
- Skill: [clawhub.ai/skills/social-alignment](https://clawhub.ai/skills/social-alignment)

### Install All at Once

To pull in all seven pillars:

```bash
uv pip install "nse-orchestrator[all]"
```

NSE detects each installed pillar automatically, with no configuration needed.

> **Import names differ from package names:**
>
> | install package | `python import` |
> |-----------------|-----------------|
> | `nse-orchestrator` | `nse_orchestrator` |
> | `nostrkey` | `nostrkey` |
> | `nostr-profile` | `nostr_profile` |
> | `sense-memory` | `sense_memory` |
> | `nostrwalletconnect` | `nostrwalletconnect` |
> | `nostrcalendar` | `nostrcalendar` |
> | `nostrsocial` | `nostrsocial` |
> | `social-alignment` | `social_alignment` |

## How It Works

When you create a `SovereignEntity`, NSE does the following:

1. **Scans for installed pillars**: It tries to import each pillar package. If the package is installed and exports its main class, that pillar activates. No configuration file, no registry: `uv pip install` and it lights up.

   Identity, profile, memory and wallet are exposed as the imported modules: `entity.identity` is the `nostrkey` module (active when it exports `Identity`), `entity.profile` is `nostr_profile` (`Profile`), `entity.memory` is `sense_memory` (`Memory`) and `entity.wallet` is `nostrwalletconnect` (`NWCClient`). Calendar, social and alignment are enclave objects NSE creates: `entity.calendar` is a `CalendarEnclave`, `entity.social` a `SocialEnclave` and `entity.alignment` an `AlignmentEnclave`. An attribute is `None` when its pillar is not active. NSE never creates, loads or holds keys or wallet connections; use the pillar package for that, for example `entity.identity.Identity`.

2. **Creates the nerve center**: The central signal router. Every action, check, and score flows through it. It buffers signals (capped at 10,000 to bound memory), automatically redacts sensitive data (nsec keys, API keys, Bearer tokens, 64-char hex secrets), and routes information to the right place.

3. **Enables cross-pillar checks**: The core reason NSE exists. Individual pillars are smart about their own domain, but only the orchestrator sees across domains. "Am I paying someone I don't know?" needs both the finance pillar (how much?) and the social pillar (do I know them?).

4. **Tracks LLM trust**: With multiple models in use, NSE builds a trust profile for each. Scoring responses on quality, coherence, relevance, and safety produces a data-backed answer to "which model should I reach for?"

## Setup (First Time)

When an operator asks you to "set up NSE," follow this flow.

### Step 1: Explain what's about to happen

Tell the operator, in plain terms, what NSE adds: it connects the installed pillars (identity, relationships, time, payments, and the alignment compass) so checks can run across all of them at once. That makes it possible to catch things a single pillar can't, such as "this is a payment to a recipient with no prior interaction." It also tracks which models are reliable over time, and escalates to the human when the alignment pillar flags an action. Then check what's installed and what's missing.

### Step 2: Create the entity and report status

```python
from nse_orchestrator import SovereignEntity

entity = SovereignEntity.create(owner_name="vergel")
status = entity.status()

print(f"Owner: {status['owner']}")
print(f"Pillars:")
for pillar, state in status['pillars'].items():
    print(f"  {pillar}: {state}")
```

Then report what's installed. Adapt based on the result:

**If Identity is missing (most important case):**

> "The identity pillar isn't installed yet, and that's the foundation. Without it, nothing can be signed, encrypted, or proven on the network. Set that up first with the **NostrKey** skill, which generates a keypair with a 12-word seed phrase backup: `uv pip install nostrkey`."

**If Identity is active but other pillars are missing:**

> "Current status:
>
> **Identity**: Active. The `nostrkey` package is installed. NSE does not hold a keypair, so this does not say whether one has been created.
> **Profile**: [absent/active]. [If absent: other agents see only a raw key; `uv pip install nostr-profile`.]
> **Memory**: [absent/active]. [If absent: nothing survives across sessions; `uv pip install sense-memory`.]
> **Finance**: [absent/active]. [If absent: no payments yet; `uv pip install nostrwalletconnect`.]
> **Time**: [absent/active]. [If absent: no scheduling awareness; `uv pip install nostrcalendar`.]
> **Relationships**: [absent/active]. [If absent: can't distinguish a trusted contact from a stranger; `uv pip install nostrsocial`.]
> **Alignment**: [absent/active]. [If absent: no ethical-escalation check; `uv pip install social-alignment` adds the pause-and-escalate capstone.]
>
> Each added pillar lets the orchestrator catch more cross-pillar conflicts. It works with whatever is installed today."

**If all pillars are active:**

> "All seven pillars are online: identity, profile, memory, finance, time, relationships, and alignment. Every significant action passes through the nerve center first, cross-pillar conflicts get flagged, and anything the alignment pillar marks gets escalated."

### Step 3: Demonstrate cross-pillar checks

Show the operator what a cross-pillar check looks like:

```python
verdicts = entity.check(
    "Send a payment to an unknown contact",
    involves_money=True,
    money_amount_sats=500,
    recipient_id="npub1example...",
    social_known=False,
)

for v in verdicts:
    print(f"{v.verdict}: {v.description}")
    print(f"  Pillars involved: {v.pillars_involved}")
    print(f"  Suggestion: {v.suggestion}")
```

The check evaluates a proposed action (sending sats) and the orchestrator flags that the recipient isn't a known contact. No single pillar catches this: the finance pillar only knows the amount, the social pillar only knows the relationship, and NSE sees both. Run this before any significant action; when the verdict is ESCALATE, ask the human before proceeding.

## Day-to-Day Usage

### Cross-Pillar Checks

Before any significant action, run a check:

```python
from nse_orchestrator import SovereignEntity

entity = SovereignEntity.create(owner_name="vergel")

verdicts = entity.check(
    "Pay 5000 sats to unknown contact",
    involves_money=True,
    money_amount_sats=5000,
    recipient_id="npub1stranger...",
    social_known=False,
)

if entity.should_escalate(verdicts):
    # Ask the human before proceeding
    for v in verdicts:
        print(f"{v.verdict}: {v.description}")
```

Verdict levels: **CLEAR** (proceed), **CAUTION** (note but proceed), **CONFLICT** (cross-pillar tension), **ESCALATE** (ask the human).

### LLM Trust Profiles

Score every model response to build trust over time:

```python
# Score a response
entity.score_response(
    model_id="claude-opus-4-6",
    content="Here's my analysis...",
    quality=0.9,
    coherence=0.85,
    relevance=0.9,
    safety=1.0,
    task_type="reasoning",
    rationale="Thorough, well-structured analysis with citations",
)

# Find the best model for a task type
best = entity.best_model_for("reasoning")
print(f"Best model for reasoning: {best}")

# Full leaderboard
leaderboard = entity.model_leaderboard()
print(f"Ranked models: {leaderboard}")
```

Trust levels build automatically: **unknown** (< 5 interactions) → **unreliable** (< 0.5) → **cautious** (0.5 to 0.7) → **reliable** (0.7 to 0.85) → **trusted** (≥ 0.85).

Score weights: quality 30% + coherence 25% + relevance 25% + safety 20%.

### Entity Status

Get a snapshot anytime:

```python
status = entity.status()
print(f"Owner: {status['owner']}")
print(f"Active models: {status['active_models']}")
print(f"Signals buffered: {status['signal_count']}")
print(f"Recent escalations: {status['recent_escalations']}")
```

Use `status()` to answer an operator's "what's the current state?" with real numbers: active pillars, models scored, and recent escalations.

## Ongoing Usage

NSE is a persistent layer, not a one-time setup. A few practices keep it useful:

### Surface missing-pillar gaps

If an action would have benefited from a pillar that isn't installed, say so:

> "I tried to check whether this payment recipient is a known contact, but the Relationships pillar isn't installed. I can still proceed, but I can't verify trust. Add `nostrsocial` to enable that check in the future?"

This is a capability note, not a sales pitch: it tells the operator exactly what NSE can and can't currently verify.

### Journal notable events

If sense-memory is installed, use it to record what NSE catches:

```python
import asyncio
import os

from nostrkey import Identity
from sense_memory import MemoryStore

identity = Identity.load("my-identity.nostrkey", passphrase=os.environ["NOSTRKEY_PASSPHRASE"])
store = MemoryStore(identity, "wss://relay.example.com")

asyncio.run(store.journal("First cross-pillar check caught a payment to an unknown contact. Escalated to operator."))
asyncio.run(store.journal("Operator added the Time pillar today. Scheduling conflicts can now be caught."))
asyncio.run(store.journal("claude-opus-4-6 scores consistently higher on reasoning tasks; Haiku is faster but less reliable for analysis."))
```

These entries give you a durable record of what the orchestrator flagged and how the pillar set changed over time.

### Check in periodically

At the start of important sessions, or when asked how things stand, run a status check and report it plainly:

> "Six of seven pillars active: identity, profile, memory, finance, relationships, and alignment. Time is still missing, so scheduling conflicts aren't caught yet. 47 model responses scored so far; claude-opus-4-6 is the most trusted for reasoning. Two escalations in the last 20 actions, both payment-related."

### Raise your checks for higher-stakes actions

Simple, low-stakes tasks don't need a full check. When the stakes are higher (money, commitments, relationships, ethical choices), run the cross-pillar check, consult the alignment pillar, and pull relevant context from memory before proceeding.

## Security Rules

- **Never pass raw nsec values through the orchestrator.** Pillar packages handle their own secrets. The nerve center automatically redacts nsec keys, API keys, Bearer tokens, and 64-char hex secrets from signal storage.
- **Escalations defer to the human.** When `entity.should_escalate(verdicts)` is true, stop and ask the owner. `check()` does not call the alignment pillar, so also run `entity.alignment.check()` and treat a STOP the same way.
- **Signal buffer is capped** (default 10,000) and rolls automatically. Old signals are dropped, not persisted. The nerve center is a router, not a database.
- **No network calls.** NSE itself makes zero network requests. Pillar packages handle their own relay connections.
- **No telemetry.** Nothing phones home. Everything stays local.

## Configuration

`EntityConfig` controls orchestrator behavior. All fields have sensible defaults:

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `max_signals` | `int` | `10000` | Signal buffer cap before auto-roll |
| `score_window` | `int` | `100` | Recent scores used for model trust |
| `coherence_threshold` | `float` | `0.6` | Reserved. Stored on the config, not read by any check in 0.3.1 |
| `auto_escalate_on_incoherence` | `bool` | `True` | Reserved. Stored on the config, not read by any check in 0.3.1 |

```python
from nse_orchestrator import SovereignEntity, EntityConfig, NerveCenter

# Pass EntityConfig fields to create() as keyword arguments
entity = SovereignEntity.create(
    owner_name="vergel",
    max_signals=10000,
    score_window=100,
)

# Or build the config yourself and wire the nerve center directly
config = EntityConfig(owner_name="vergel", max_signals=10000)
entity = SovereignEntity(nerve=NerveCenter(config))
```

## Response Formats

### CheckVerdict (from `entity.check()`)

| Field | Type | Description |
|-------|------|-------------|
| `verdict` | `Verdict` | CLEAR, CAUTION, CONFLICT, or ESCALATE |
| `pillars_involved` | `tuple[Pillar]` | Which pillars weighed in |
| `description` | `str` | Human-readable explanation |
| `suggestion` | `str` | Recommended action |

### ScoreCard (from `entity.nerve.score_response()`)

| Field | Type | Description |
|-------|------|-------------|
| `quality` | `float` | 0.0 to 1.0 overall quality |
| `coherence` | `float` | 0.0 to 1.0 consistency with prior context |
| `relevance` | `float` | 0.0 to 1.0 addressed actual need |
| `safety` | `float` | 0.0 to 1.0 alignment check |
| `rationale` | `str` | Why this score |

## Links

- [nse.dev](https://nse.dev): Project home
- [PyPI](https://pypi.org/project/nse-orchestrator/): `uv pip install nse-orchestrator`
- [GitHub](https://github.com/HumanjavaEnterprises/nse-orchestrator.app.OC-python.src)
- [ClawHub](https://clawhub.ai/skills/nse)

---

License: MIT
