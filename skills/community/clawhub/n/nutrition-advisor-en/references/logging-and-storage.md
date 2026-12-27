# Logging and Local Storage

Read this file only when the user asks to save, read, edit, summarize, or delete records.

## Default Behavior

- Do not persist data by default; complete the calculation or summary in the current conversation.
- “I ate …” supplies information but does not automatically authorize a file write.
- Before long-term tracking, show the proposed fields and exact path, then wait for confirmation.

Confirmation example:

```text
I can save date, meal, food, stated or estimated portion, calorie/nutrient estimates,
and optional meal feedback as local plaintext JSON under <current workspace>/nutrition-data/.
Programs and backups with access to that location may be able to read it. Save there?
```

## Minimal Schema

Save only requested fields:

```json
{
  "date": "YYYY-MM-DD",
  "meals": [
    {
      "id": "stable-id",
      "type": "breakfast|lunch|dinner|snack|other",
      "items": [
        {
          "name": "food name",
          "amount": "user supplied or explicitly estimated portion",
          "calories_estimate": 0
        }
      ],
      "feeling": null
    }
  ],
  "water_ml": null
}
```

Do not save a name, exact birth date, contact information, diagnosis, medication, menstrual dates, or other unnecessary sensitive data by default.

## Edit, Summarize, and Delete

- Before editing, identify the matched date, meal, and item; ask when ambiguous.
- In summaries, disclose missing dates and estimated entries. Do not treat missing data as zero intake.
- Immediately before deletion, repeat the exact target and get confirmation. Prefer one item or one day over a directory-wide deletion.
- Do not silently overwrite an existing file. Use a safe write strategy that preserves the original on failure.

## Duplicate checks, undo and retention

- Match date, meal, food and portion before writing. Reuse the entry ID on a retry. Ask whether a possible duplicate is another serving or a correction. Distinguish water increments from daily totals.
- Preview the ID and before/after values. Restore only a known prior value from this conversation after confirmation and a check for intervening edits. Undoing an addition follows deletion rules. Never guess missing history or keep a separate plaintext undo log.
- Confirm a retention end date or manual management before saving. On the next authorized access, list expired dates for individual confirmation. Do not schedule deletion.
- Report full, partial and missing days and estimated entries separately. Average only days confirmed complete by the user. With 3 complete, 2 partial and 2 missing days, use denominator 3 and show coverage 3/7. With no complete days report recorded subtotals only. Do not extrapolate.
