# Sending tool connectors

Each connector reads health data from one sending tool and returns rows in the shared format in `schema.json`. All calls are read only GET requests. Python 3 standard library only.

| File | Tool | Env var | What it fills |
| --- | --- | --- | --- |
| `instantly.py` | Instantly API v2 | `INSTANTLY_API_KEY` | inboxes, warmup_score |
| `smartlead.py` | Smartlead | `SMARTLEAD_API_KEY` | inboxes, warmup_score, sent_7d, spam_rate_7d (warmup, last 7 days) |
| `apollo.py` | Apollo | `APOLLO_API_KEY` (master key) | inboxes |
| `lemlist.py` | lemlist | `LEMLIST_API_KEY` | inboxes, mailbox errors |

Each file names the endpoint and the vendor doc page it follows at the top. The lemlist field mapping is not confirmed against a live response; check one real response first.

## Run

```bash
python3 connectors/smartlead.py --fixture        # sample data, no key, no API call
SMARTLEAD_API_KEY=... python3 connectors/smartlead.py --json
```

## Rules every connector follows

1. Health only. A row never carries `brand`, `purpose`, `status`, `client`, `status_since`, `next_action`, or `rest_until`. People set tags; syncs write health. `_base.check_no_tags` enforces this.
2. Keys come from the server environment. Never put a key in page code, a CSV, or a URL you log.
3. A failed read goes into `errors` on the row. It never becomes a zero or a clean result.
4. One row per domain. Inboxes are grouped by the part of the address after `@`.

## Add a tool

Add one file, `connectors/<tool>.py`, with:

```python
def fetch(env):          # read only GET calls, key from env
    ...
def to_rows(raw, now=None):   # raw API data -> list of schema rows
    ...
if __name__ == "__main__":
    sys.exit(cli("<tool>", fetch, to_rows))
```

Then add `fixtures/<tool>.json` with a small sample response and a test in `tests/test_connectors.py`. Nothing else in the skill changes.
