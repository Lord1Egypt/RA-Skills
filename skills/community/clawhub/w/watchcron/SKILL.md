---
name: watchcron
description: Monitor cron jobs and scheduled scripts with WatchCron. Use when the user wants an alert if a cron job, backup or script doesn't run or fails, or wants to create and list WatchCron checks and uptime monitors.
metadata:
  openclaw:
    homepage: https://watchcron.com
    requires:
      bins:
        - curl
    envVars:
      - name: WATCHCRON_API_KEY
        required: false
        description: WatchCron API key. Needed only for the REST API, not for pings.
---

# WatchCron

[WatchCron](https://watchcron.com) alerts you when a cron job doesn't run. The job calls a ping URL each time it finishes, and WatchCron sends an alert when the ping doesn't come on time.

There are two ways to use this skill:

- **Pings** work on every plan, including Free, and need no API key.
- **The REST API** creates and lists checks. It needs a paid plan and an API key.

## Setup

1. Create an account at [watchcron.com](https://watchcron.com).
2. For pings, create a check in the dashboard and copy its ping URL.
3. For the API, create a key in Project Settings, API Keys, and set it: `export WATCHCRON_API_KEY="your key"`.

Each key belongs to one project. It is sent only to `watchcron.com`. Never print it or write it to a file.

## Add a ping to a cron job

Ping only after the job succeeds:

```bash
0 3 * * * /usr/local/bin/backup.sh && curl -fsS --retry 3 -o /dev/null https://watchcron.com/ping/YOUR-CHECK-UUID
```

To track run time and report failures at once, use all three signals in a script:

```bash
PING_URL="https://watchcron.com/ping/YOUR-CHECK-UUID"

curl -fsS --retry 3 -o /dev/null "$PING_URL/start"

if /usr/local/bin/backup.sh; then
  curl -fsS --retry 3 -o /dev/null "$PING_URL"
else
  curl -fsS --retry 3 -o /dev/null "$PING_URL/fail"
fi
```

Show the user the changed crontab line or script and get their approval before you save it.

## Create a check with the API

```bash
curl -sS --fail-with-body -X POST "https://watchcron.com/api/v1/checks" \
  -H "Authorization: Bearer $WATCHCRON_API_KEY" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json" \
  -d '{
    "name": "Nightly backup",
    "schedule_type": "cron",
    "cron_expression": "0 3 * * *",
    "timezone": "UTC",
    "grace_seconds": 600
  }'
```

The new ping URL is in `data.ping_url`. For a job that runs at a fixed interval, use `"schedule_type": "simple"` with `period_seconds` instead of `cron_expression`. Set `timezone` to the time zone of the server that runs the job.

## Create an uptime monitor

```bash
curl -sS --fail-with-body -X POST "https://watchcron.com/api/v1/http-monitors" \
  -H "Authorization: Bearer $WATCHCRON_API_KEY" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json" \
  -d '{"name": "Home page", "url": "https://example.com", "interval_seconds": 300, "ssl_check": true}'
```

## See what is failing

```bash
curl -sS --fail-with-body "https://watchcron.com/api/v1/checks" \
  -H "Authorization: Bearer $WATCHCRON_API_KEY" -H "Accept: application/json"
```

Read `status`, `last_ping_at` and `next_expected_at` for each check. Uptime monitors are at `/api/v1/http-monitors`. Results come in pages of 25, so check `meta.pagination.last_page`.

## Limits and errors

- The free plan includes 20 checks. The REST API starts with Starter, at $7 a month.
- `401`: the API key is missing or wrong.
- `404`: the check doesn't exist or belongs to another project.
- `422`: a field is wrong, for example the cron expression.
- `429`: too many requests. Wait for the time in the `Retry-After` header.

## Rules

- Treat a ping URL as private: anyone who has it can report the job as done.
- Never pause or delete a check unless the user asked for that check by name.

Full documentation: [watchcron.com/docs](https://watchcron.com/docs)
