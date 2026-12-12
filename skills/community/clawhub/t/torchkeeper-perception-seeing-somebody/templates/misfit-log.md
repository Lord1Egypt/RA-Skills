# Misfit log (template)

A somebody is known by the misfit: the surprise that does not fit the card.
Record it the day it happens. By the due date, either the card is revised or
the non-revision is explained. Overdue misfits are flagged by
`instruments/misfit.py` against the JSONL form:

```json
{"date":"2026-01-01","surprise":"what did not fit","due":"2026-01-08",
 "card_revision":"what changed on the card","resolved":true}
```

| Date | Surprise | Due | Card revision / explanation | Resolved |
|------|----------|-----|-----------------------------|----------|
|      |          |     |                             |          |
