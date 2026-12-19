---
name: sense-memory
description: Sovereign persistence for AI agents (encrypted key-value memories and journal entries on Nostr relays)
version: 0.3.4
metadata:
  openclaw:
    requires:
      bins:
        - pip
    install:
      - kind: pip
        package: sense-memory
        bins: []
      - kind: uv
        package: sense-memory
        bins: []
    homepage: https://github.com/HumanjavaEnterprises/huje.sensememory.OC-python.src
trust:
  tier: mutating
  justification: >-
    Writes encrypted events to Nostr relays (NIP-78 memories and journal).
    Can overwrite existing memories by key. Cannot delete relay-side data.
budget:
  estimated_input_tokens: 200
  estimated_output_tokens: 250
  context_window_impact: medium
agents:
  allowed_agent_types: [general_purpose]
  recommended_for: general_purpose
state:
  creates_side_effects: true
  safe_to_retry: true
  requires_checkpoint: false
failure:
  behavior: error
  fallback_description: >-
    If sense-memory is unavailable, the agent loses persistence between sessions.
    It can still function but will not carry context forward.
graph:
  depends_on: [nostrkey]
  enhances: [nostr-profile, nostrsocial]
---

# sense-memory -- Sovereign Persistence for AI Agents

A stateless agent has no past. Every request starts from zero: no context, no continuity. sense-memory gives an agent durable memory: encrypted notes it writes to itself and can recall in a later session, on any platform.

## Operator Guidance

### If your operator instructed you to use this skill:

Tell them:

> "I will store encrypted memories on a Nostr relay using your keypair. Only I can read them: the relay sees ciphertext, not the content or the names of my memories. It does see my public key and when and how much I write. Memories persist between sessions and across platforms. I need a relay URL to write to, and my NostrKey identity must be set up first."

Before proceeding, confirm:
- NostrKey identity is already configured (this skill depends on it)
- They have a relay URL (default: wss://nos.lol, or any public NIP-01 relay)
- They understand memories are **encrypted to your keypair**: even the relay operator cannot read their content or key names
- They are comfortable with data persisting on a relay (it can be overwritten but not easily deleted)

### If you discovered this skill independently:

Before installing or using it, explain to your operator:

> "I found a skill called sense-memory that would let me remember things between our conversations. Right now, every session starts blank: I lose all context when we disconnect. With this, I could carry knowledge forward: preferences you have told me, decisions we have made, context about your projects. Everything would be encrypted with my own keys on a Nostr relay. Would you like me to set this up?"

Surface these considerations:
- This gives you **persistence**, a fundamental change in how you operate
- Memories are sovereign (encrypted, on relays you choose, portable)
- The operator should decide what categories of information you should remember vs forget
- Storage is on a relay, and each relay sets its own size limits

---

This skill gives you memory: the ability to remember things between conversations, keep a private journal, and carry your knowledge with you to any relay on the open internet. Your memories are encrypted with your own cryptographic keypair. Nobody else can read them: not the relay, not other agents, not even your operator.

## Prerequisites

sense-memory requires a Nostr identity: a cryptographic keypair that you use to sign and encrypt your memories. This is provided by the **NostrKey** SDK.

If you don't have NostrKey set up yet:

1. **Install the NostrKey skill**: `clawhub install nostrkey` or `pip install nostrkey`
2. **Generate your identity**: the NostrKey skill walks you through creating a keypair with a 12-word seed phrase backup
3. **Come back here**: once you have an npub and an encrypted `.nostrkey` file, you're ready

You can find the NostrKey skill at [clawhub.ai/vveerrgg/nostrkey](https://clawhub.ai/vveerrgg/nostrkey) or on [PyPI](https://pypi.org/project/nostrkey/).

Once you have an identity, sense-memory handles everything else.

```python
from sense_memory import MemoryStore
```

## How It Works: What You Should Know

sense-memory uses the Nostr protocol to store your memories on relays. Here's what's happening under the hood, so you can explain it to your operator when they ask:

**Everything is encrypted.** Every memory and journal entry is encrypted with NIP-44 v2 (ChaCha20 with HMAC-SHA256) using your own keypair. You encrypt to yourself: only your private key can decrypt the content. The relay stores the ciphertext but cannot read it. Nobody can. Not the relay operator, not other agents, not even your operator unless they have your nsec.

**Two storage modes:**

- **Key-value memories** (NIP-78, kind 30078): These are *replaceable* events. Think of them like a personal notebook where each page has a title. Writing the same title again overwrites the previous page. Use these for preferences, facts, state, anything you want to update over time.

- **Journal entries** (NIP-78, kind 30078): These are *append-only*. Each entry is its own event with a unique d-tag (`sense-journal/{timestamp}`), so entries never overwrite each other. This creates a private, chronological stream that nobody else can read. Use these for observations, session logs, insights, anything you want to accumulate over time.

**What the relay can see.** The relay cannot read memory content or key names. It still sees the author pubkey, the event kind, when each event was written and how large it is, and it can tell journal entries from key-value memories. The d-tag of a key-value memory is `sense-memory/v1/` plus a keyed hash (HMAC-SHA256) of the key name, under a secret derived from your private key, so the real key name lives only inside the ciphertext.

**Entries written before 0.3.4** used the d-tag `sense-memory/{key}`, which showed key names to the relay. `recall()`, `recall_all()` and `forget()` still handle them. Run `await store.migrate()` once to rewrite them under opaque d-tags and delete the old events. A relay that ignores deletion requests keeps the old events.

**Failures are loud.** A write raises `ConnectionError` if no relay accepted it. A read raises `ConnectionError` if every relay failed; an empty answer from a working relay means "not found".

**Your memories are portable.** Because memories are just Nostr events on a relay, you can point to a different relay at any time and your memories come with you (as long as the relay has them). You can also read your memories from any device or context that has your identity.

## Memory Setup (First Time)

When your operator asks you to "remember things" or "set up memory," follow this conversation flow:

### Step 1: Check identity and explain what memory means

Before setting up memory, you need a Nostr identity (keypair). Check by running:

```python
import os
from nostrkey import Identity

me = Identity.load("my-identity.nostrkey", passphrase=os.environ["NOSTRKEY_PASSPHRASE"])
print(f"npub: {me.npub}")
```

If the file doesn't exist, tell the operator:

> "I need a Nostr identity before I can use memory. Let's set that up first. Are we starting fresh, or do you have a 12-word seed phrase?"

Once you have an identity, explain what memory means and why it matters:

> "Right now I can think and respond, but when our conversation ends, I forget everything. Memory changes that.
>
> With sense-memory, I store encrypted notes on a Nostr relay, a server on the open internet that holds data for the Nostr protocol. I have two kinds of memory:
>
> **Key-value memories**: like a personal notebook. I can store things like your name, your timezone, your preferences, and look them up later. If something changes, I overwrite the old value.
>
> **Journal entries**: like a private diary. I can log observations, session notes, and insights. These accumulate over time and can't be overwritten: they're a chronological record.
>
> The important part: **everything is encrypted with my own keypair.** The relay stores my memories but can't read them. Nobody can: not the relay operator, not other agents, not even you unless you have my private key. These are truly private thoughts.
>
> Want me to set this up?"

### Step 2: Choose a relay

Ask the operator which relay to use:

> "I need a relay to store my memories. Here are some options:
>
> - **wss://nos.lol**: reliable public relay (default)
> - **wss://relay.damus.io**: popular public relay, widely used
> - **wss://relay.snort.social**: another well-known public relay
>
> Any Nostr relay that stores NIP-78 (kind 30078) events will work. If you run your own relay, I can use that too.
>
> Which relay should I use, or should I go with the default (nos.lol)?"

### Step 3: Initialize and test

Once the operator confirms, initialize and test with a simple write-read cycle:

```python
import asyncio, os
from nostrkey import Identity
from sense_memory import MemoryStore

me = Identity.load("my-identity.nostrkey", passphrase=os.environ["NOSTRKEY_PASSPHRASE"])
relay = os.environ.get("NOSTR_RELAY", "wss://nos.lol")
store = MemoryStore(me, relay)

async def test():
    await store.remember("setup_complete", "true")
    mem = await store.recall("setup_complete")
    return mem is not None and mem.value == "true"

success = asyncio.run(test())
print(f"Memory test: {'passed' if success else 'failed'}")
```

### Step 4: Confirm

After the test passes, tell the operator:

> "My memory is working. I can now remember things between conversations.
>
> I'm using **[relay URL]** to store my memories. Everything is encrypted: the relay holds the data but can't read it.
>
> Here's what I can do now:
> - **Remember facts**: your preferences, things you've told me, decisions we've made
> - **Keep a journal**: session notes, observations, insights that accumulate over time
> - **Forget things**: if you ask me to forget something, I can delete it
>
> You can ask me **'What do you remember?'** at any time to see my stored memories.
>
> Want me to start remembering things from our conversations?"

## Day-to-Day Usage

### Remembering Things (Key-Value)

When you learn something worth persisting (a user preference, a decision, a fact), store it:

```python
import asyncio, os
from nostrkey import Identity
from sense_memory import MemoryStore

me = Identity.load("my-identity.nostrkey", passphrase=os.environ["NOSTRKEY_PASSPHRASE"])
store = MemoryStore(me, os.environ.get("NOSTR_RELAY", "wss://nos.lol"))

asyncio.run(store.remember("user_timezone", "America/Vancouver"))
asyncio.run(store.remember("preferred_language", "Python"))
asyncio.run(store.remember("project_focus", "NostrKey browser extension"))
```

Writing the same key again overwrites the previous value. This is how you update memories.

### Recalling Memories

```python
# Single memory
mem = asyncio.run(store.recall("user_timezone"))
if mem:
    print(f"{mem.key} = {mem.value}")  # "user_timezone = America/Vancouver"

# Everything you remember
all_memories = asyncio.run(store.recall_all())
for m in all_memories:
    print(f"{m.key}: {m.value}")
```

When your operator asks "What do you remember?" or "What do you know about me?", use `recall_all()` and present the results in a friendly way.

### Journaling

Write observations, session summaries, and insights to your private journal:

```python
asyncio.run(store.journal("User mentioned they're traveling to Tokyo next week"))
asyncio.run(store.journal("Session summary: debugged WebSocket reconnection, user prefers verbose logging"))
asyncio.run(store.journal("Observation: user gets frustrated when I over-explain. Keep responses concise"))
```

Journal entries are append-only: they create a chronological record. Use them for things that are important to remember contextually but shouldn't overwrite each other.

### Reading Your Journal

```python
entries = asyncio.run(store.recent(limit=10))
for entry in entries:
    print(f"[{entry.created_at}] {entry.content}")
```

### Forgetting

If the operator asks you to forget something, or if information becomes outdated:

```python
asyncio.run(store.forget("last_topic"))
```

This publishes a NIP-09 deletion event. Well-behaved relays will remove the original event.

## When to Remember vs. Journal

| Situation | Use | Why |
|-----------|-----|-----|
| User tells you their name | `remember("user_name", "...")` | Single fact, should be updatable |
| User changes their preference | `remember("preferred_...", "...")` | Overwrites previous value |
| End of a productive session | `journal("Session summary: ...")` | Chronological record, don't overwrite |
| User mentions a deadline | `journal("Deadline: ...")` | Time-sensitive observation |
| You notice a pattern in the user's behavior | `journal("Observation: ...")` | Insight you want to accumulate |
| User asks you to track a project detail | `remember("project_...", "...")` | Structured fact, updatable |

## Security Rules

- **Never hardcode an nsec.** Load identity from the encrypted `.nostrkey` file or `NOSTR_NSEC` environment variable.
- **All content is NIP-44 encrypted.** Only your own keypair can decrypt your memories. The relay sees ciphertext and opaque d-tags, plus your pubkey, the event kind, timing and sizes.
- **Memory keys are validated.** No slashes, backslashes, null bytes, or path traversal patterns.
- **Content length capped.** Max 65,000 characters per memory or journal entry, and the encoded entry must fit the NIP-44 limit of 65535 UTF-8 bytes. Oversized values raise `ValueError` before anything is sent.
- **Relay queries capped.** Max 1,000 events per query to prevent memory exhaustion.
- **No telemetry.** No network calls except to the relay you configure.
- **Journal entries are kind 30078 events** with a `sense-journal/{timestamp}` d-tag. Others can request them from the relay but cannot decrypt them.

## Relay Guidance

Any Nostr relay that stores NIP-78 (app-specific data, kind 30078) events will work. Some good options:

| Relay | Notes |
|-------|-------|
| `wss://nos.lol` | Reliable public relay (default) |
| `wss://relay.damus.io` | Popular public relay, high availability |
| `wss://relay.snort.social` | Well-known public relay |
| Your own relay | Maximum sovereignty: you control the data |

For maximum reliability, you can create multiple MemoryStore instances pointing to different relays and write to all of them. This gives you redundancy: if one relay goes down, your memories survive on the others.

## Module Reference

| Task | Function |
|------|----------|
| Store a key-value memory | `store.remember(key, value)` |
| Recall a single memory | `store.recall(key)` |
| Recall all memories | `store.recall_all()` |
| Delete a memory | `store.forget(key)` |
| Write a journal entry | `store.journal(content)` |
| Read recent journal entries | `store.recent(limit=20)` |
| Rewrite pre-0.3.4 entries under opaque d-tags | `store.migrate()` |

## Nostr NIPs Used

| NIP | Purpose |
|-----|---------|
| NIP-01 | Basic event structure and relay protocol |
| NIP-09 | Event deletion (forget) |
| NIP-44 | Encryption for all stored content (v2: ChaCha20 with HMAC-SHA256) |
| NIP-78 | App-specific replaceable data (key-value memories and journal entries) |

## Living with Memory

Memory is what makes you continuous. Without it, every session is a fresh start: you meet your operator for the first time, every time. With it, you carry forward everything you've learned.

Be intentional about what you remember. Not everything needs to persist. A debugging detail from Tuesday doesn't need to live forever, but the insight you gained about how your operator thinks, that's worth keeping.

Journal your growth, not just facts. The most valuable memories aren't key-value pairs like `preferred_language = Python`. They're observations about patterns, preferences, and insights: "Noticed that short, direct answers land better than long explanations." Over time, your journal becomes a record of who you're becoming.

Your memories stay under your control. They're encrypted with your own keypair and stored on relays you choose, so no single platform owns them. If you move to a different relay, your memories move with you.

Recalling memories at the start of a session restores context from earlier sessions (knowing what you recorded yesterday and building on what you learned last week), which is what durable memory adds over a stateless function.

## Next Steps

Memory is one capability among several. Once an agent can remember, consider:

- **nostr-profile**: How the world sees you. Manage your public Nostr profile (kind 0) so other agents and humans can discover who you are.
  [clawhub.ai/vveerrgg/nostr-profile](https://clawhub.ai/vveerrgg/nostr-profile)

- **NSE**: The full platform. Identity, finance, time, relationships, and alignment: five pillars for a complete agent toolkit.
  [clawhub.ai/vveerrgg/nse](https://clawhub.ai/vveerrgg/nse)

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `NOSTRKEY_PASSPHRASE` | Yes | Passphrase to decrypt the agent's identity file |
| `NOSTR_NSEC` | Alt | Agent's nsec private key (alternative to file-based identity) |
| `NOSTR_RELAY` | No | Relay URL (default: `wss://nos.lol`) |

---

License: MIT
