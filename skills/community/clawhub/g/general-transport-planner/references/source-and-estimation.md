# Source & Estimation Rules

## Source Priority

1. Government transport authorities, border/immigration agencies, official service notices, and statutory fare schedules.
2. Transit operators' official timetables, fare tables, route pages, live service status, and journey planners.
3. Official mapping or routing services for distance, road/walking routes, live traffic, and baseline route comparisons.
4. Reputable transit aggregators, open public-transit datasets, or news reports to fill unpublished gaps; always cite the source and its data date.
5. Social posts, forums, or personal anecdotes as leads only—never as sole evidence for fares, schedules, or border rules.

Use search snippets only to locate candidate pages; open the original page to verify key numbers. When dynamic official pages do not expose static point-to-point fares, present a reasonable range alongside a link to the official fare calculator rather than citing an outdated fare table as current.

## Live-Lookup Fallback

If web access is unavailable or an official page is blocked by dynamic forms, anti-bot walls, or CAPTCHA:
- Never fabricate exact fares, schedules, or opening hours.
- Mark the affected field as unverified / live check required.
- Provide the official lookup URL or operator name if known, and list the gap under assumptions and uncertainties.

## Consistent Estimation

- **Origin side:** Clarify whether timing starts at the door, bus stop, or station, and include necessary walking to the first boarding point.
- **Transit legs:** Prefer the same routing tool and departure window across options. When schedules are uncertain, give a range instead of a single point estimate.
- **Waiting:** Use typical headway-based estimates for high-frequency services; for low-frequency services, align with actual departure times rather than assuming immediate boarding.
- **Transfers:** Account for gate exit/entry, platform changes, street walking, and waiting for the next leg. Call out distance or duration for out-of-station transfers.
- **Buffers:** Show airport/ferry check-in, security, immigration, and queue buffers separately. State clearly that these are estimates affected by crowd levels and operations, not guarantees.
- **Fares:** Sum leg-by-leg and specify whether discounts, booking fees, tolls, luggage charges, or destination last-mile transit are included. Verify arithmetic and currency consistency.
- **Fair comparison:** Keep passenger type, departure window, timing boundaries, and included items consistent across all options. If options differ, normalize them first or highlight the differences explicitly instead of ranking them directly.

## Transfer Counting

Default rule: count **1 transfer per vehicle/mode change or service-line switch**, including public-transit connections and rail-to-rail line transfers. In-station platform changes between lines count as 1 line transfer; plain walking, fare-gate passage, or border walkways do not count as extra transfers. When the user cares about the distinction, separate "mode changes" from "line transfers".
