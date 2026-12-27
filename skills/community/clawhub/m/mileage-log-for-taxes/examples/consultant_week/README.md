# Example: a consultant's two days in New York

`Timeline.json` is an invented Android Timeline export: a commute from home to the office, a drive to a client and
back around a calendar appointment, a lunchtime walk, and a drive on 1 July with no appointment. `work.ics` holds
the appointment (and an all-day event, which is ignored).

    python scripts/mileage_log.py examples/consultant_week/Timeline.json --country us --calendar examples/consultant_week/work.ics --out examples/consultant_week/output

The client trips on 30 June become business at 72.5c with the appointment as their purpose; the commute is
excluded; the walk is left out; the 1 July trip is marked review. Had it been business, it would use 76c, the rate
from 1 July 2026.
