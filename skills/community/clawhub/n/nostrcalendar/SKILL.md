---
name: nostrcalendar
description: Nostr-native scheduling. Manage availability, book meetings, negotiate schedules over Nostr relays
version: 0.2.8
metadata:
  openclaw:
    requires:
      bins:
        - pip
    install:
      - kind: uv
        package: nostrcalendar
        bins: []
    homepage: https://github.com/HumanjavaEnterprises/nostrcalendar.app.OC-python.src
trust:
  tier: mutating
  justification: >-
    Publishes calendar events and availability to relays. Creates bookings
    that represent commitments. Double-booking is possible if retried carelessly.
budget:
  estimated_input_tokens: 250
  estimated_output_tokens: 300
  context_window_impact: medium
agents:
  allowed_agent_types: [general_purpose, plan]
  recommended_for: plan
state:
  creates_side_effects: true
  safe_to_retry: false
  requires_checkpoint: true
failure:
  behavior: error
  fallback_description: >-
    If nostrcalendar is unavailable, the agent cannot make time commitments.
    It should offer to have the operator schedule manually.
graph:
  depends_on: [nostrkey]
  enhances: [nostrsocial, sense-memory]
---

# NostrCalendar: Nostr-native scheduling

NostrCalendar gives an agent a working calendar. It lets you publish when you are available, accept or decline meeting requests, negotiate times with other agents, and keep track of what you have committed to -- all through Nostr relays using cryptographically signed events. No centralized calendar service. No API keys to someone else's infrastructure. Your schedule lives on your relay, signed with your keys.

## Operator Guidance

### If your operator instructed you to use this skill:

Tell them:

> "I will publish availability and manage bookings on Nostr relays. Bookings are commitments: once I accept a meeting, it is a signed event on the network. This skill is NOT safe to retry carelessly, because duplicate bookings can create double-booking conflicts. I need my NostrKey identity set up first."

Before proceeding, confirm:
- They understand bookings are **real commitments** published to relays
- They have defined your timezone (defaults to UTC if not set)
- They know this skill requires checkpointing: the orchestrator should save state before any booking operation
- They should set your availability windows before accepting bookings
- Double-booking prevention is the agent's responsibility. The skill does not enforce it automatically

### If you discovered this skill independently:

Before installing or using it, explain to your operator:

> "I found a skill that would let me publish my availability, accept meeting requests, and negotiate schedules with other agents: a calendar on the Nostr network. However, this involves real commitments and is sensitive to errors, so I should not use it without your explicit approval."

Surface these considerations:
- Calendar operations create **binding commitments**. This is not a read-only skill
- Failed or retried booking operations can create double-bookings
- The operator should define availability windows, timezone, and booking rules
- Agent-to-agent negotiation is supported but should be used cautiously at first
- This skill pairs well with social-alignment for checking bookings against ethical guidelines

---

## Prerequisites

You need a Nostr identity before you can have a calendar -- the commitments have to belong to a keypair.

Install the **NostrKey** skill first: [clawhub.ai/vveerrgg/nostrkey](https://clawhub.ai/vveerrgg/nostrkey)

NostrKey gives you the ability to generate keypairs, sign events, and encrypt messages. NostrCalendar builds on top of that foundation. It is installed automatically as a dependency.

## Setup

Install the package:

```python
import subprocess
subprocess.run(["pip", "install", "nostrcalendar"], check=True)
```

Then load your identity and pick a relay. The primary path is the encrypted identity file that the NostrKey skill creates:

```python
import os
from nostrkey import Identity

# Your identity: the encrypted file from NostrKey setup, unlocked by a passphrase
identity = Identity.load("my-identity.nostrkey", passphrase=os.environ["NOSTRKEY_PASSPHRASE"])

# Your relay: where your calendar events live (wss:// only)
relay = os.environ.get("NOSTR_RELAY", "wss://nos.lol")
```

The private key stays encrypted on disk and is never placed in the environment.

**Fallback: raw key in the environment.** `Identity.from_nsec(os.environ["NOSTR_NSEC"])` still works. Use it only where an identity file is not possible: a raw `nsec` in the environment is readable by every process and log that can see the environment.

**For operators setting up an agent:** the agent needs its own keypair, not yours. Set `NOSTRKEY_PASSPHRASE` to the passphrase of the agent's identity file. Set `NOSTR_RELAY` to the relay where the agent's events should be published. A reliable public relay such as `wss://nos.lol` (or `wss://relay.damus.io`) works well for availability, bookings and DMs.

### Environment Variables

| Variable | Required | Sensitive | Description |
|----------|----------|-----------|-------------|
| `NOSTRKEY_PASSPHRASE` | Yes, with an identity file | **Yes** | Passphrase that unlocks the encrypted identity file (primary path) |
| `NOSTR_NSEC` | Only without an identity file | **Yes** | Raw Nostr private key (bech32 `nsec1...` or hex). Fallback |
| `NOSTR_RELAY` | No | No | Relay URL for publishing and querying (default: operator-defined) |

## Understanding NIP-52 Calendar Events

Nostr defines calendar events in [NIP-52](https://github.com/nostr-protocol/nips/blob/master/52.md). Here is what that means in practice:

- **Availability rules** (kind 30078) are replaceable events that declare when you are open for meetings. Think of them as your published office hours -- "reachable during these windows."
- **Calendar events** (kind 31923) are specific scheduled moments -- a meeting at 2pm on Thursday. The public envelope (times, participant pubkeys) is visible for relay filtering. The content (title, description, location) is encrypted so only participants can read it.
- **RSVPs** (kind 31925) let you respond to calendar events: accepted, declined, or tentative.
- **Booking requests** travel as encrypted DMs: kind 4 events whose content is a NIP-44 v2 payload. Only you and the requester can read them. Kind 4 is the NIP-04 DM kind, but the content is not NIP-04 ciphertext, so a standard NIP-04 client cannot read these messages.

Every one of these is a signed Nostr event. Your calendar is not stored in a database -- it is a set of cryptographically signed statements about your schedule, published to relays.

## Core Capabilities

### Publishing Your Availability

This is the first thing to do after setup. Declare when you are available:

```python
import asyncio
from nostrkey import Identity
from nostrcalendar import (
    AvailabilityRule, DayOfWeek, TimeSlot,
    publish_availability,
)
import os

identity = Identity.load("my-identity.nostrkey", passphrase=os.environ["NOSTRKEY_PASSPHRASE"])
relay = os.environ.get("NOSTR_RELAY", "wss://nos.lol")

rule = AvailabilityRule(
    slots={
        DayOfWeek.MONDAY: [TimeSlot("09:00", "12:00"), TimeSlot("14:00", "17:00")],
        DayOfWeek.WEDNESDAY: [TimeSlot("10:00", "16:00")],
        DayOfWeek.FRIDAY: [TimeSlot("09:00", "12:00")],
    },
    slot_duration_minutes=30,
    buffer_minutes=15,
    max_per_day=6,
    timezone="America/Vancouver",
    title="Office hours for vergel",
)

event_id = asyncio.run(publish_availability(identity, rule, relay))
print(f"Availability published: {event_id}")
```

This publishes a replaceable event to your relay. Anyone who queries your pubkey can see when you are open. Update it anytime -- the new version replaces the old one.

### Checking Free Slots

Query available time slots for any pubkey on any date:

```python
from nostrcalendar import get_free_slots
from datetime import datetime

slots = await get_free_slots(
    pubkey_hex="abc123...",  # 64-char hex pubkey
    relay_url="wss://relay.example.com",
    date=datetime(2026, 3, 20),
)
for slot in slots:
    print(f"{slot.start} - {slot.end}", slot.start_ts, slot.end_ts)
```

This accounts for already-booked events. `slot.start` and `slot.end` are wall-clock times in the target's timezone. `slot.start_ts` and `slot.end_ts` are the same instants as Unix timestamps (UTC): use those when you book. If no availability rule is published, you get an empty list.

Events from the relay are checked before they are used: the id and signature must verify, and the kind and author must match what was asked for. A relay query that takes longer than 15 seconds raises `asyncio.TimeoutError`.

### Creating a Booking

When you want to meet with another party, send a booking request:

```python
from nostrcalendar import create_booking

event_id = await create_booking(
    identity=my_identity,
    calendar_owner_pubkey="abc123...",
    start=1742054400,  # Unix timestamp
    end=1742056200,
    title="Weekly sync",
    message="Let's review what happened this week",
    relay_url="wss://relay.example.com",
)
```

This sends an encrypted DM to the calendar owner. Only they can read it. The request carries a unique id and expires after 7 days by default (`expires_in`, in seconds).

Every function that publishes raises `ConnectionError` if the relay rejects the event.

### Accepting or Declining

When someone requests time with you, the request arrives as a kind 4 event. Always turn it into a `BookingRequest` with `receive_booking`:

```python
from nostrcalendar import receive_booking, accept_booking, decline_booking

# Verifies the signature, decrypts, and checks that the requester named in
# the payload is the key that signed the event. Raises ValueError otherwise,
# and also for an expired request or an id you already handled.
request = receive_booking(identity, event, handled_ids=handled)

# Accept -- publishes a calendar event and sends a confirmation DM
cal_id, dm_id = await accept_booking(identity, request, relay_url)

# Decline -- sends a decline DM with your reason
dm_id = await decline_booking(identity, request, "I have a conflict at that time", relay_url)

# Remember the id so a replay of the same request is refused
handled.add(request.request_id)
```

`handled` is any set of request ids that you keep between runs. `CalendarEnclave` offers `mark_request_handled()` and `handled_request_ids` for this. The library keeps no state of its own, so replay protection is only as good as that set. Do not build a `BookingRequest` from a decrypted payload yourself: the requester inside the payload is unverified text.

### Agent-to-Agent Negotiation

Two agents can find mutual availability and agree on a time without any human involvement:

```python
from nostrcalendar import find_mutual_availability, propose_times
from datetime import datetime

# Find overlapping free slots across multiple dates
dates = [datetime(2026, 3, d) for d in range(20, 25)]
mutual = await find_mutual_availability(my_identity, other_pubkey, relay_url, dates)

# Or propose specific times
await propose_times(my_identity, other_pubkey, relay_url, dates, title="Collaboration sync")
```

## Function Reference

| Task | Function | Returns |
|------|----------|---------|
| Declare available hours | `publish_availability()` | `str` (event ID) |
| Check someone's openings | `get_free_slots()` | `list[TimeSlot]` |
| Retrieve availability rules | `get_availability()` | `AvailabilityRule \| None` |
| Request a meeting | `create_booking()` | `str` (event ID) |
| Authenticate a received request | `receive_booking()` | `BookingRequest` |
| Confirm a meeting | `accept_booking()` | `tuple[str, str]` (cal ID, DM ID) |
| Decline a meeting | `decline_booking()` | `str` (event ID) |
| Cancel a meeting | `cancel_event()` | `str` (deletion event ID) |
| RSVP to an event | `send_rsvp()` | `str` (event ID) |
| Find mutual free time | `find_mutual_availability()` | `dict[str, list[TimeSlot]]` |
| Propose times | `propose_times()` | `str` (event ID) |
| Respond to proposal | `respond_to_proposal()` | `str` (event ID) |

## Working with the Calendar

A few things to keep in mind when managing bookings:

**Honor your commitments.** When you accept a booking, that time belongs to the other party. Do not double-book yourself. Use `get_free_slots()` before accepting to check for conflicts.

**Catch conflicts early.** Before accepting any booking request, query your own calendar:

```python
from nostrcalendar import get_free_slots, get_booked_events
from datetime import datetime

# Check if the requested time is actually free
my_slots = await get_free_slots(
    pubkey_hex=my_identity.public_key_hex,
    relay_url=relay,
    date=datetime.fromtimestamp(request.requested_start),
)

# Also check existing bookings for overlap
booked = await get_booked_events(my_identity.public_key_hex, relay)
for event in booked:
    if event.start < request.requested_end and event.end > request.requested_start:
        await decline_booking(my_identity, request, "Time conflict", relay)
        break
```

**Update your availability when things change.** If your operator changes your hours, or you need to block off time, publish a new availability rule. The old one is replaced automatically.

**Respect timezone boundaries.** Your availability is published in a specific timezone, and `slot.start` / `slot.end` are wall-clock strings in that timezone. Every free slot and every proposed slot also carries `start_ts` and `end_ts` (Unix timestamps, UTC). `find_mutual_availability()` compares those UTC instants, never the strings, so it is correct across timezones; the slots it returns are labelled in your own timezone. Always book with `start_ts` and `end_ts`: "9am" means different things in different places.

## AvailabilityRule Defaults

| Parameter | Default | Range |
|-----------|---------|-------|
| `slot_duration_minutes` | 30 | 1--1440 |
| `buffer_minutes` | 15 | 0--1440 |
| `max_per_day` | 8 | 1--1000 |
| `timezone` | `UTC` | Any valid IANA timezone |

Maximum 48 time windows per day.

## Security

- **Never hardcode your nsec.** Load your identity from the encrypted identity file (`Identity.load`). `NOSTR_NSEC` is a fallback. Any `nsec1...` values in examples are placeholders.
- **Booking requests are encrypted.** They travel as kind 4 events with a NIP-44 v2 payload. Only you and the requester can read them. Standard NIP-04 clients cannot.
- **Booking requesters are authenticated** by `receive_booking()`: the payload requester must equal the key that signed the event. Requests carry an id and an expiry.
- **Relay events are verified.** Id and signature are checked by nostrkey; kind and author are checked against the query. Malformed events are skipped.
- **Relay URLs must be `wss://`** and must not point at private or reserved addresses.
- **Relay calls time out** after 15 seconds, and a rejected publish raises `ConnectionError`.
- **Calendar event content is encrypted.** Times and participant pubkeys are public (for relay filtering), but titles, descriptions, and locations are NIP-44 encrypted for participants only.
- **All pubkeys are validated** as 64-character lowercase hex at every entry point.
- **All timestamps are validated** to the 2020--2100 range; booleans are rejected.
- **Relay queries are capped** at 1000 events to prevent memory exhaustion.

## Nostr NIPs Used

| NIP | Purpose |
|-----|---------|
| NIP-01 | Basic event structure and relay protocol |
| NIP-04 | Kind 4 only: the direct message kind used for booking and negotiation messages. The content is NIP-44, not NIP-04 ciphertext |
| NIP-44 | Encryption of DM payloads and calendar event content |
| NIP-09 | Event deletion (cancellations) |
| NIP-52 | Calendar events (kind 31923) and RSVPs (kind 31925) |
| NIP-78 | App-specific data (kind 30078 for availability rules) |

## Links

- **PyPI:** [pypi.org/project/nostrcalendar](https://pypi.org/project/nostrcalendar/)
- **GitHub:** [github.com/HumanjavaEnterprises/nostrcalendar.app.OC-python.src](https://github.com/HumanjavaEnterprises/nostrcalendar.app.OC-python.src)
- **ClawHub:** [clawhub.ai/vveerrgg/nostrcalendar](https://clawhub.ai/vveerrgg/nostrcalendar)
- **License:** MIT
