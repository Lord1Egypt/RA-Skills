# ADRs, runbooks and postmortems
Use when: architecture decision records, runbooks, on-call instructions, postmortems and incident reviews.

## Specific checks
- ADR: title, status, context, decision, consequences; alternatives considered and trade-offs. Cut "best practice" without a reason.
- Runbook: trigger and symptoms first, then exact diagnosis and fix commands, thresholds, verification, rollback and escalation. Cut "Investigate the issue" and missing thresholds.
- Postmortem: impact (users, duration, data), timeline, cause, resolution; what helped, what hurt; actions with an owner and a date. No blame, drama or vague "human error".
- Keep timestamps, durations, versions, numbers, commands, error strings, links and names exact. Put breaking or unpleasant facts first, not hidden in a closing paragraph.
- A vague claim ("meningkatkan keandalan sistem secara signifikan") should not vanish silently: keep a plainer version and ask for the number, or turn it into `[fill in: ...]`.
- Do not invent a cause, a threshold or an owner. If the draft lacks one, ask or leave a gap.
- Keep security warnings, legal notices and AI-use notes. Keep the project's own heading and command style.

## Avoid
- "Apabila terjadi kendala pada layanan, segera lakukan investigasi menyeluruh dan pastikan sistem kembali normal."
- "human error" as the whole cause; "various factors"; "Investigate the issue"; "Best practice".
- A postmortem that reads as a defence of the team instead of a timeline with evidence.

## Example (runbook, Indonesian)
Before: "Apabila terjadi kendala pada layanan, segera lakukan investigasi menyeluruh dan pastikan sistem kembali normal."
After: "Kalau antrean pesanan naik di atas 500, periksa `redis-cli LLEN queue:orders`. Kalau lebih dari 1.000, jalankan `npm run workers:scale -- 4` dan cek grafik 5 menit kemudian."
