# What to measure

Measure what applies to the thing under test.

- **Trigger to visible response:** from the input event (a tap, a drag, a request, a typed command) to the pixels,
  bytes or output that show it. For a drag or animation, record frame intervals, the longest still interval, and when
  the matching pixels appear.
- **Time to first useful result and to settled quality** after the trigger ends, as two numbers (a page that shows
  text first and images later; a search that streams results).
- **Peak memory,** and what stays after all jobs end.
- **For a save:** when the new file replaces the old one, when the "saved" status shows, and when assistive technology
  reports it. These can arrive at different times.

## Thresholds

For a graphical interface, starting points to calibrate on your own repeated runs rather than treat as standards:
33 ms p95 frame interval, 66 ms p95 from input to its frame, no still interval over 100 ms, visible feedback to an
action within 100 ms.

For a service or command, use the project's own target (a service-level objective, a stated budget). With none, ask
once and write the number down.

## Sizes

Use the documents, tables or traffic your users really have, cover every heavy operation rather than one, and include a
large or crowded input and a change made while work is still in flight.
