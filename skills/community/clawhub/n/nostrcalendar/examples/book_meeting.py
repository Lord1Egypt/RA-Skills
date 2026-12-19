"""Check availability and book a meeting slot."""

import asyncio
import os
from datetime import datetime

from nostrkey import Identity
from nostrcalendar import get_free_slots, create_booking


def load_identity() -> Identity:
    """Load the agent's identity.

    Primary path: the encrypted identity file written by nostrkey
    (Identity.save), unlocked with NOSTRKEY_PASSPHRASE. Fallback: a raw key
    in NOSTR_NSEC. With neither, a throwaway identity is generated so the
    example still runs.
    """
    path = os.environ.get("NOSTRKEY_FILE", "my-identity.nostrkey")
    if os.path.exists(path) and "NOSTRKEY_PASSPHRASE" in os.environ:
        return Identity.load(path, passphrase=os.environ["NOSTRKEY_PASSPHRASE"])
    if "NOSTR_NSEC" in os.environ:
        return Identity.from_nsec(os.environ["NOSTR_NSEC"])
    return Identity.generate()


async def main():
    agent = load_identity()

    # The person you want to book with
    target_pubkey = "replace_with_hex_pubkey"
    relay_url = "wss://nos.lol"

    # Check what's available on March 15
    date = datetime(2026, 3, 15)
    slots = await get_free_slots(target_pubkey, relay_url, date)

    if not slots:
        print("No available slots on that date.")
        return

    print(f"Available slots on {date.strftime('%Y-%m-%d')}:")
    for i, slot in enumerate(slots):
        print(f"  {i + 1}. {slot.start} - {slot.end}")

    # Book the first available slot. start/end are wall-clock strings in the
    # owner's timezone; start_ts/end_ts are the same instants in UTC.
    first = slots[0]

    event_id = await create_booking(
        identity=agent,
        calendar_owner_pubkey=target_pubkey,
        start=first.start_ts,
        end=first.end_ts,
        title="Quick sync",
        message="Would love to chat about the project",
        relay_url=relay_url,
    )
    print(f"Booking request sent: {event_id}")


if __name__ == "__main__":
    asyncio.run(main())
