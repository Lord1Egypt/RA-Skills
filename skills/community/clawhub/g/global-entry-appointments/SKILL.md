---
name: global-entry-appointments
description: Find the soonest Global Entry interview appointment near a place, compare waits across CBP enrollment centers, and see how often cancellations open earlier appointments, using appt.now's live data.
version: 1.0.0
metadata:
  openclaw:
    requires:
      bins:
        - curl
    emoji: "🛂"
    homepage: https://appt.now/global-entry
---

# Global Entry appointments

Use this when someone asks about Global Entry interview appointments in the United States: where the soonest one is, how long the wait is at a center, whether cancellations come up, or how to get in sooner.

The data comes from [appt.now](https://appt.now/global-entry), an independent site that reads CBP's public appointment calendars about every four minutes. It is free, needs no key and no account, and is not affiliated with CBP.

## Getting the data

Every center in brief (about 140 of them):

```
curl -s https://appt.now/api/global-entry/centers
```

One center in full, by its id:

```
curl -s https://appt.now/api/global-entry/centers/7600
```

If your agent can use MCP servers, the same data is at `https://appt.now/mcp` (Streamable HTTP, no login) with three read-only tools: `find_centers` (near a city or ZIP code), `get_center` and `list_centers`.

## Reading it

- `next_appointment` is the soonest open interview, in the center's own local time. `wait_days` is how many days away that is. Both are null when nothing is open.
- `cancellations.per_day` is how many booked appointments reopened per day, for a time earlier than anything else bookable there. `typically_taken_in_minutes` is how long such a seat usually lasts.
- A center's full record adds `open_days` (each day with open seats), `recent_cancellations`, `new_dates_added` (when CBP released new dates), `enrollment_on_arrival` (airports that interview arriving travelers with no appointment) and `sooner_within_1000_miles`.
- `read_at` is when the data was read. `url` is the center's page.

Field by field: [what each number means](https://appt.now/global-entry/data).

## Answering

1. To find centers near a place, read the list and pick by `city` and `state`, or use `find_centers` over MCP, which sorts by distance.
2. Say when the data was read. These numbers change within minutes.
3. Link to the center's page (`url`) so the person can see the calendar themselves.
4. Appointments are booked only on CBP's site, https://ttp.cbp.dhs.gov/. Nothing here can book, hold or change one, and an open seat may be gone by the time someone gets there.
5. If the wait is long, the useful facts are: how often cancellations appear at that center, any sooner center nearby, and Enrollment on Arrival. The guide [How to get a Global Entry appointment sooner](https://appt.now/global-entry/get-an-appointment-sooner) explains each, and [the hardest centers to book](https://appt.now/global-entry/hardest-centers) ranks the ones with nothing soon.
6. A center's `alerts_url` is where a person can sign up for free email alerts when an earlier appointment opens there. Offer the link. Do not sign anyone up yourself.

## Example

"What's the soonest Global Entry appointment near Salt Lake City?"

Read the list, find Salt Lake City International Airport (id 7600) and nearby centers such as Boise, and answer with each one's `next_appointment` and `wait_days`, the time in `read_at`, and the links in `url`.
