# olx-search

Agent skill for searching used goods on [OLX.ua](https://www.olx.ua) (Ukrainian classifieds): keyword search with price/state/city filters, parallel pagination with automatic price-range splitting past the 1,000-result cap, lot details (description, seller age, rating, last seen), and a Markdown table report + JSON dump.

Works as a plain Python CLI; packaged as an agent skill (`SKILL.md`) for Hermes Agent and ClawHub.

## Contents

| Path | Purpose |
| --- | --- |
| `SKILL.md` | Skill instructions: when to use, flags, report format, pitfalls, permissions |
| `scripts/olx_search.py` | Thin entry point |
| `scripts/olxlib/` | Implementation modules (http, parse, price, details, collect, analyze, report, options, cli) |
| `scripts/olx_run.sh` | Wrapper that runs the CLI with `$OLX_PYTHON` (default `python3`) |

## Requirements

- Python 3.10+ (3.9 cannot install `curl_cffi`)
- [`curl_cffi`](https://pypi.org/project/curl_cffi/) — `python3 -m pip install --user curl_cffi`

Cookies are optional: OLX serves search results to `curl_cffi` without them. If the site blocks requests, a Netscape cookie jar you own can be passed with `--cookies`.

## Usage

```bash
python3 scripts/olx_search.py --query "iphone 13 128" --price-from 4000 --price-to 9000 \
  --state any --max-pages 2 --out /tmp/olx --summary --top 10
```

Outputs `/tmp/olx_report.md` (table: price, title, city, freshness, seller, flags, link) and `/tmp/olx_data.json`.

Run `python3 scripts/olx_search.py --help` for all flags. See `SKILL.md` for the full workflow, report rules and known pitfalls.

## Permissions and side effects

- Outbound HTTPS GET only to `www.olx.ua` and `rating-cdn.css.olx.io`
- Writes two files at the `--out` prefix (`_report.md`, `_data.json`)
- Reads an optional cookie jar file
- No subprocesses, no writes elsewhere
- For personal use; respect OLX terms of service and keep request rate modest

## License

MIT — see [LICENSE](LICENSE).
