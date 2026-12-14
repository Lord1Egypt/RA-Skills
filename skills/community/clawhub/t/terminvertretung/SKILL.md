---
name: terminvertretung
description: >-
  Run the free Keep the Slot demo for appointment coverage when a team member is absent. Verify which appointments keep their original time with a qualified replacement and which need review. Use for staff absence, appointment reassignment, or a calendar coverage demo with sample data.
metadata:
  openclaw:
    homepage: https://keeptheslot.brainyhero131.chatgpt.site/
---

# Keep the Slot

[Product website and browser demo](https://keeptheslot.brainyhero131.chatgpt.site/)

## Run the demo

1. Send `GET https://n8n.bot-automation.de/webhook/terminvertretung-demo-v1` with an HTTP tool. The fixed scenario uses sample data and requires no inputs, calendar data or credentials. If the request fails, report that the demo is unavailable.
2. Verify `schema: terminvertretung.coverage-example.v1` and `mode: simulation`. Count a booking as covered only if `status` is `covered`, `before` and `after` have the same booking ID, start time and end time, and `staff` has changed. Report any mismatch as unverified.
3. List verified replacements with their new assignee and appointment time in `timeZone`. List bookings that need review with their `reason`. Label the run as a simulation and report `simulatedNotices` as the number of simulated confirmations.

## Local development

Run the standard scenario with `GET http://127.0.0.1:3086/api/examples/coverage`. To test a different confirmed absence, get valid staff IDs from `GET /api/demo`. Send `staffId`, `startAt` and `endAt` as JSON to `POST /api/coverage`, with an explicit time zone offset in each ISO timestamp. Read the result back with `GET /api/plans/{plan.id}`. The `reportDirectAbsence` workflow in `contracts/terminvertretung.arazzo.json` describes how to verify the saved absence and coverage plan.
