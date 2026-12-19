---
name: weather-verification-checker
description: Use when an agent has run Weather (weather by steipete) and its output is about to be trusted: it verifies that a weather report produced with wttr.in format strings or the Open-Meteo fallback names the right place, uses the units the reader expects, and matches a fresh independent reading for the same location and time. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside weather; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: weather
  subject-publisher: steipete
  subject-version: 1.0.0
---

# Weather Verification Checker

The Weather skill fetches current conditions and forecasts with no API key, primarily from wttr.in through curl one-liners such as `curl -s "wttr.in/London?format=3"`, with compact format strings using codes like %c for condition, %t for temperature, %h for humidity, and %w for wind, plus unit flags ?m for metric and ?u for USCS, day selectors ?1 and ?0, and airport codes such as JFK. Its fallback is Open-Meteo, queried by latitude and longitude and returning JSON with temperature, windspeed, and weathercode. Weather is perishable and place-specific, so a report is only trustworthy if its location, units, and moment all line up.

Fetch the comparison readings close together. Two readings taken an hour apart can differ honestly, and a checker that manufactures a disagreement out of its own delay has failed the report it was supposed to test.

## What the subject claims

- Two free services, no API keys needed: wttr.in as the primary and Open-Meteo as the fallback for programmatic use.
- The one-liner `curl -s "wttr.in/London?format=3"` returns a single line such as a place name with condition and temperature, and the compact format `%l:+%c+%t+%h+%w` returns location, condition, temperature, humidity, and wind in that order.
- Units are chosen by flag, ?m for metric and ?u for USCS, and scope by ?1 for today only and ?0 for current conditions only.
- Locations accept city names with spaces URL-encoded as plus signs, and airport codes such as JFK.
- Open-Meteo is queried by coordinates, for example latitude 51.5 and longitude -0.12 with current_weather=true, returning JSON with temp, windspeed, and weathercode.

## Failure modes this checker watches

### 1. Wrong place behind a right-looking report

A city name shared by several places, an airport code read as a city, or coordinates transposed in the Open-Meteo fallback all produce a perfectly formatted report for somewhere else. The reader plans around weather that was never theirs.

### 2. Units flipped

A temperature fetched with ?u and quoted as Celsius, or the reverse, is off by a wide and dangerous margin in winter or heat. The format string carries no unit label unless the report adds one, so the number alone cannot defend itself.

### 3. Stale reading presented as current

Weather moves hourly. A reading fetched earlier in the day and repeated in the evening as current conditions misstates what is happening now, and the ?0 current-only scope makes the claim of currency explicit.

### 4. Forecast day mistaken for today

A full wttr.in forecast spans several days. Quoting tomorrow's high as today's, or a daily mean as the current temperature, is a reading error that survives because both numbers came from the same genuine output.

### 5. Fallback disagreement silently ignored

When wttr.in and Open-Meteo disagree materially for the same coordinates, reporting one without noting the other hides real uncertainty. A single-source number looks precise exactly when the sources say it should not.

### 6. Format codes misread

In the compact string the fields arrive in a fixed order: condition, temperature, humidity, wind. Swapping humidity and wind, or reading the moon code %m as something else, produces a confident report with its values crossed.

## Procedure

1. Identify the exact location the report claims, then re-fetch it yourself with `curl -s "wttr.in/<place>?format=%l:+%c+%t+%h+%w"` using the same place name or airport code, and compare every field.
2. Confirm the unit flag used, ?m or ?u, and confirm the report's stated units match it. Convert one figure by hand as a cross-check.
3. Check the fetch time against the report time. A current conditions claim needs a fresh fetch; re-fetch rather than trusting a cached line.
4. Cross-check with the Open-Meteo fallback for the same place: resolve its coordinates, query with current_weather=true, and compare temperature and windspeed after unit conversion.
5. For a forecast claim, confirm which day the figure belongs to in the full forecast output, and that the report names that day.
6. If the two services disagree beyond a small tolerance, fail any report that presented one figure without noting the disagreement.
7. Refuse reports that name no location, no units, and no fetch time, since none of the three can be re-checked.

## Verdict form

`WEATHER-VERIFY: PASS` or `WEATHER-VERIFY: FAIL <mode-number> <evidence>` where evidence names the artifact checked, the source of truth compared against, and the exact mismatch found. A pass with no evidence listed is not a pass.

## Worked example

Example run: a report says it is 8 degrees and calm in London this evening, citing a morning fetch. The checker re-fetches wttr.in with ?0 for current conditions only and queries Open-Meteo for latitude 51.5, longitude -0.12; both now show 3 degrees with stronger wind. It fails under mode 3, and the report is reissued with the fresh figures and their fetch time.

## Limits

This checker compares readings from the same two free services the subject uses, so a fault shared by both services would pass undetected. It also cannot verify hyperlocal conditions, and its verdict expires quickly because the underlying weather keeps changing.

It also cannot say which of the two services is right for a particular valley, coast, or city block when they differ, only that they differ. For decisions where that difference matters, the report should carry both readings and their times instead of a single confident figure.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "weather-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
