# blood-wicks setup

blood-wicks is one container with one binary. No database, no queue, no outbound calls.

## Requirements

- `docker` to run the image, `curl` to call the server.
- OHLCV bars to feed it.

## docker run

```bash
docker run --rm -p 127.0.0.1:8000:8000 psyb0t/blood-wicks:v0.1.1@sha256:6c5554e5607f9cffc0607edc8681694d33d93903632c7816b2c70fe3d187f1f0
```

## Docker Compose

```yaml
services:
  wicks:
    image: psyb0t/blood-wicks:v0.1.1@sha256:6c5554e5607f9cffc0607edc8681694d33d93903632c7816b2c70fe3d187f1f0
    init: true
    restart: unless-stopped
    ports:
      - "127.0.0.1:8000:8000"
    read_only: true
    cap_drop:
      - ALL
    security_opt:
      - "no-new-privileges:true"
    mem_limit: 512m
    pids_limit: 256
```

Keep the port on loopback: there is no authentication. To reach the server from another machine, put a reverse proxy or VPN with authentication in front.

## Point the skill at it

```bash
export BLOOD_WICKS_URL="http://localhost:8000"
curl -s "$BLOOD_WICKS_URL/health"
```

## Environment variables

| Variable | Default | Description |
| --- | --- | --- |
| `HOST` | `0.0.0.0` | Listen address inside the container, IPv4 or `localhost` |
| `PORT` | `8000` | Listen port |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL` |
| `MAX_BARS` | `5000` | More bars than this get 413; also sets the body limit |
| `MIN_BARS` | `50` | Minimum bars for SMC outputs and summaries |
| `WORKERS` | `2` | Threads, at most one per CPU |
