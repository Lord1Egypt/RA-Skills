# Evidence ledger (`aeo/ledger.json`)

Open when you start step 2. `python3 scripts/loss_ledger.py check` enforces this shape; `examples/ledger.example.json` is a filled sample (fictional company, fictional URLs).

```json
{
  "site": "https://example.com",
  "run_date": "2026-12-05",
  "engines": ["claude", "chatgpt"],
  "losses": [
    {
      "id": "Q07",
      "question": "exact buyer question",
      "intent": "high | medium | low",
      "competitor_wins": 3,
      "runs": 3,
      "quote": "the sentence in the answer that makes the recommendation",
      "recommended": ["CompanyA", "CompanyB"],
      "own_status": "recommended | cited | mentioned | absent",
      "sources": [
        {"url": "https://...", "owner": "competitor | publisher | community | directory | own-site", "opened": true, "contribution": "what the page gave the answer"}
      ],
      "searches": ["queries the AI ran, if visible"],
      "added_brands": ["names the AI added that the buyer never typed"],
      "own_page": "https://example.com/page or none",
      "class": "one of the six",
      "finding": "one sentence of what the evidence shows",
      "fix": {"kind": "edit-existing-page", "target": "exact page, source or fact", "evidence_url": "one of the opened source URLs", "summary": "what to change"}
    }
  ],
  "couldnt_check": [{"url": "https://...", "reason": "timeout"}]
}
```

Rules the validator enforces:

- IDs are unique and non-empty. `class`, `intent`, `own_status`, `owner` and `fix.kind` use the values above.
- A loss needs a `quote`, a `finding`, an `own_page` (a URL or `none`) and at least one source.
- A source with `"opened": true` needs a `contribution`. A source with `"opened": false` must also be listed in `couldnt_check`.
- Every loss except `not-a-fit` needs a `fix` with a `target` and an `evidence_url` that is an opened source of that loss.
- `own_status: "cited"` or `"recommended"` needs at least one source with owner `own-site`.
- Warning only: `new-page` proposed while `own_page` is not `none`; a loss with a single run; more than 10 losses.
