# Demo Anti-Failure Checklist

## T-minus 1 hour (pre-run checklist)

- [ ] Battery fully charged (and charger packed)
- [ ] Latest firmware flashed and verified
- [ ] All wiring solid; no loose jumpers
- [ ] Demo environment ready (network / host app / phone pairing)
- [ ] Spare USB cable packed
- [ ] Backup demo video on the presentation laptop AND in the cloud
- [ ] Slides page numbers verified; backup slides after the thanks page

## Demo narration structure

1. Before: one sentence — "You are about to see [the feature] demonstrated [condition]."
2. During: point at the hardware — "this step is the [sensor] working; you can see [signal] on the [display/serial]."
3. After: bridge to data — "the numbers you just saw match the results on the testing slide."

A silent demo is a wasted demo. Narration is half the score.

## Crash lines (when it truly fails on stage)

Stay calm. Say: "The rig ran [X hours] continuously before this session; this room may have [interference]. I recorded the full demonstration earlier — let me play it."

Then play the video. Honesty + preparation = bonus points. Panic + improvisation = the opposite.

## Degraded-mode plans (prepare in advance)

| Demo dependency | Degraded mode |
|------|------|
| Cloud connectivity | Local offline mode with cached data |
| Phone app | Spare phone with everything pre-paired, or a screen recording |
| Camera/vision | Pre-captured input images processed live |
| Motors under load | Reduced load / lower speed variant that still shows control quality |

## Per-Topic-Type Slide Emphasis

Different topic types are examined completely differently — the slide emphasis must follow:

| Your topic type | Slide emphasis | The question they WILL ask (prepare a backup slide) |
|----------|------------|--------------------------|
| Classic control / environment sensing | Volume and precision of test data | "How is this different from a retail product?" |
| Robot car | PID tuning process + line-following algorithm | "How is this different from the kit I can buy?" |
| Wireless networking | Link diagram + network topology | "How do you handle packet loss / disconnection?" |
| AI voice | Demo video (the top scorer) + recognition-rate data | "Why offline recognition vs an online LLM?" |
| Machine vision | Recognition comparison images (correct / misclassified cases) | "Where did training data come from? What's the error rate?" |
| Host-PC + MCU pair | Host app screenshots + comms frame format | "How was the protocol designed? How do you handle message boundaries (partial or coalesced packets)?" |
| Motion control | Tuning curves (before vs after) | "How did you pick the parameters? What about oscillation?" |
| Signal processing / biomedical | Error analysis + sampling-rate rationale | "Is the accuracy sufficient? Regulatory considerations?" |

**Practical trick**: turn the "will-ask" answer into a **backup slide placed after the thanks page** — when the question comes, flip to it directly. The act itself scores (panel reads it as prepared).

## Offline Deck Timing and Metric Cross-Check Notes (`deck_check.py`)

- **Strict duration cells**: table mode locates the duration column from its header and only accepts whole-cell duration formats (`45s`, `2min`, `1:30`). Text like `response time 2 s` in a bullet cell is never taken as slide duration. Section mode only accepts a `Time:` / `Duration:` label line or a standalone duration line.
- **Cross-slide metric conflict (`DECK_SPEC_CONFLICT`, WARN)**: flags the same metric (accuracy, error, response time, sampling rate, communication range) stated with different values on different slides (ignore when one is a design target and the other a measured result).
- **Long single bullet (`--max-line-chars`, default 0 = off)**: when enabled, flags bullet items longer than the threshold as `SLIDE_LONG_LINE` WARN to catch paragraph walls pasted onto slides.


## Poster & Recorded Demo Video Checklists (Non-Slide Deliverables)

Many international programs also grade an **academic poster** or a **recorded demo video** alongside or instead of slides. Neither is a collage of slide screenshots.

| Deliverable | Structure / timing | Readability & anti-failure rules |
|---|---|---|
| Academic poster (A0/A1 portrait) | One-line problem -> method/architecture diagram (~40% of area) -> 3 core measured result charts -> conclusions & limitations -> QR code to repo/video | Title readable at 3 m (~72-90pt), body 24-32pt; <=800 words total; an examiner must be able to retell your contribution after 3 minutes |
| Recorded demo video (2-5 min) | 0:00-0:30 problem & user -> 0:30-2:00 uninterrupted end-to-end flow -> 2:00-2:45 measured metrics -> 2:45-3:00 one honest limitation | **Run locally with seeded demo data — never rely on venue or dorm Wi-Fi**; move mouse slowly, caption key clicks; play the MP4 back on a second device to confirm sync and legibility |

- Three-layer live fallback: local server + seeded data on your laptop, offline MP4 walkthrough, and static result screenshots inside slides. If the network or projector adapter fails, switch without stalling.

## Backup Slides vs Talk Timing (`deck_check.py`)

Closing acknowledgements, `Q&A` and 2-3 backup slides (BOM details, comparison tables) sit after the talk:

- Titles starting with `Acknowledgements`, `Thank you`, `Q&A`, `Questions`, `Backup`, `Appendix` (plus `--backup-slides 11,12`) are treated as backup slides.
- Untimed backup slides do not trigger `SLIDE_NO_TIME` (FAIL) and skip bullet/word/line density warnings.
- Slides with explicit time budgets still count toward total talk time; untimed backup slides never dilute talk share.
- Physical numbers on backup slides still participate in `--thesis` and `DECK_SPEC_CONFLICT` checks — panels read backup numbers verbatim.


## Metric baseline handoff (`--baseline`)

Pass the baseline JSON exported by `trace_check.py --export-baseline` (or pass the traceability matrix `.csv` directly):

```bash
python scripts/deck_check.py examples/demo_baseline_deck.md --baseline examples/demo_baseline.json --lang en
```

`BASELINE_TARGET_MISS` is FAIL for Must and WARN for Should; `BASELINE_DRIFT` (slide value differs from trace measured) and `BASELINE_MISSING` (Must keyword absent with a value on all slides including backup slides) are WARN. Fill the `Keywords` column in the trace matrix for custom metrics.
