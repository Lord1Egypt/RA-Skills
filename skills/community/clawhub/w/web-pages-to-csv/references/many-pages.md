# Many pages at once

Use this script when the list is longer than about 20 pages. It reads each URL through the HTTP API, saves every page as a Markdown file and writes `index.csv`, so you can take the fields from the files without loading all the texts into the conversation.

It needs Python 3.8 or newer and no packages. Show it to the user, save it in their project as `scrape_pages.py`, and run it:

```bash
python3 scrape_pages.py urls.txt pages/
python3 scrape_pages.py urls.txt pages/ --render --country us
```

`urls.txt` has one URL per line. The API key is optional and comes from the `PING_API_KEY` environment variable. Without it the limit is 25 pages a day and 2 requests at a time. The script sends the key only to `https://scraper.pingnetwork.io` and refuses redirects.

It writes one `.md` file per page and `index.csv` to the folder you name, and nothing else. The files stay there until the user deletes them.

Run the same command again to read only the pages that are still missing, for example after the free pages reset at 00:00 UTC. To start over, use a new folder.

```python
import argparse
import csv
import json
import os
import pathlib
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

API = "https://scraper.pingnetwork.io/v1/scrape"
RETRY = {"timeout", "provider_error", "service_unavailable", "concurrency_limit",
         "network_error"}
STOP = {"trial_limit_reached", "free_limit_reached", "insufficient_balance",
        "blocked_limit_reached", "unauthorized", "account_disabled",
        "redirect_refused"}
FIELDS = ["file", "source_url", "final_url", "status_code", "fetched_at", "error"]

key = os.environ.get("PING_API_KEY", "").strip()
stop_reason = None
stopped = threading.Event()


class NoRedirects(urllib.request.HTTPRedirectHandler):
    """Never follow a redirect, so the API key goes to API and nowhere else."""

    def redirect_request(self, *args):
        return None


opener = urllib.request.build_opener(NoRedirects)


def call(url, options):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    body = json.dumps({"url": url, "format": "markdown", **options}).encode()
    request = urllib.request.Request(API, data=body, headers=headers, method="POST")
    try:
        with opener.open(request, timeout=70) as response:
            return json.load(response), None
    except urllib.error.HTTPError as error:
        if 300 <= error.code < 400:
            return None, ("redirect_refused", f"The API answered HTTP {error.code}")
        try:
            details = json.load(error)["error"]
            return None, (details["code"], details["message"])
        except (ValueError, KeyError, TypeError):
            return None, ("service_unavailable", f"HTTP {error.code}")
    except OSError as error:
        return None, ("network_error", str(error))


def read(number, url, options, folder):
    global stop_reason
    row = {"file": "", "source_url": url, "final_url": "", "status_code": "",
           "fetched_at": "", "error": "skipped"}
    for attempt in range(2):
        if stopped.is_set():
            return row
        data, error = call(url, options)
        row["fetched_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        if data:
            name = f"{number:04d}.md"
            (folder / name).write_text(data["content"], encoding="utf-8")
            row.update(file=name, final_url=data["final_url"],
                       status_code=data["status_code"], error="")
            return row
        code, message = error
        row["error"] = f"{code}: {message}"
        if code in STOP:
            stop_reason = message
            stopped.set()
            return row
        if code not in RETRY:
            return row
        time.sleep(5)
    return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("urls")
    parser.add_argument("folder")
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--country")
    args = parser.parse_args()

    lines = pathlib.Path(args.urls).read_text(encoding="utf-8").splitlines()
    urls = list(dict.fromkeys(line.strip() for line in lines if line.strip()))
    folder = pathlib.Path(args.folder)
    folder.mkdir(parents=True, exist_ok=True)
    index = folder / "index.csv"
    options = {"render": args.render}
    if args.country:
        options["country"] = args.country

    done = {}
    if index.exists():
        with open(index, newline="", encoding="utf-8") as file:
            done = {row["source_url"]: row for row in csv.DictReader(file) if row["file"]}
    first = max((int(row["file"][:-3]) for row in done.values()), default=0) + 1

    with ThreadPoolExecutor(5 if key else 2) as pool:
        todo = [url for url in urls if url not in done]
        jobs = {url: pool.submit(read, n, url, options, folder)
                for n, url in enumerate(todo, first)}
        rows = [done[url] if url in done else jobs[url].result() for url in urls]

    with open(index, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {sum(1 for row in rows if row['file'])} of {len(rows)} pages in {folder}")
    if stop_reason:
        print(f"Stopped early: {stop_reason}")


main()
```

After it runs:

1. Open `index.csv` and list the rows with an `error`.
2. Take the fields from the `.md` files. When all pages share one layout, write a short parser and check it on five files by eye.
3. Join the result with `source_url` and `fetched_at` from `index.csv`.
