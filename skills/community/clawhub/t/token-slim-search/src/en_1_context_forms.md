# Three-scene context forms

- Build result cards: read-only local parsing of json, jsonl, html and txt into uniform cards.
- Trim result context: query-window clipping, relevance ranking, normalized URL dedup, domain allow/block filtering.
- Check relevance and fidelity: zero key-number/URL loss and zero structural errors; empty results or fidelity failures fall back to the untouched original.

Originals stay read-only; only the copy sent to the model changes.
