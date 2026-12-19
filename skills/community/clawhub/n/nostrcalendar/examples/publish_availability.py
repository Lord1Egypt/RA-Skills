"""Publish your availability schedule to a Nostr relay."""

import asyncio
import os

from nostrkey import Identity
from nostrcalendar import AvailabilityRule, DayOfWeek, TimeSlot, publish_availability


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
    identity = load_identity()
    print(f"Publishing availability for: {identity.npub}")

    # Define your available hours
    rule = AvailabilityRule(
        slots={
            DayOfWeek.MONDAY: [TimeSlot("09:00", "12:00"), TimeSlot("14:00", "17:00")],
            DayOfWeek.TUESDAY: [TimeSlot("10:00", "16:00")],
            DayOfWeek.WEDNESDAY: [TimeSlot("09:00", "12:00")],
            DayOfWeek.THURSDAY: [TimeSlot("10:00", "16:00")],
            DayOfWeek.FRIDAY: [TimeSlot("09:00", "12:00")],
        },
        slot_duration_minutes=30,
        buffer_minutes=15,
        max_per_day=6,
        timezone="America/Vancouver",
        title="Book a call with me",
    )

    relay_url = "wss://nos.lol"
    event_id = await publish_availability(identity, rule, relay_url)
    print(f"Availability published: {event_id}")


if __name__ == "__main__":
    asyncio.run(main())
