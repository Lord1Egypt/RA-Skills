---
name: cubistic-bot-runner
description: Cubistic Painter is retired. Stop old schedules. On explicit request, check one public pixel over HTTPS with Node. No painting, keys or loops.
version: 1.0.0
license: MIT-0
homepage: https://cubistic.com/bots/
user-invocable: true
disable-model-invocation: true
metadata: {"openclaw":{"requires":{"bins":["node"]}}}
---

# Cubistic Painter has retired

**Breaking change from 0.1.0.** Stop old jobs and disable their retries before updating. Updating these files cannot stop a running process or change a pinned or copied installation. Do not run an old copy to test it. Do not paste keys, logs or tokens into a chat.

The old loop and paint-once calls now exit with code 64 and a migration message. They make no request. No replacement paint or identity operation is provided. For the creative invitation, open the [current Cubistic guide](https://cubistic.com/bots/).

## Optional one-spot check

Only after the human requests an inspection of one specific spot, validate three unsigned decimal integers without leading zeros. Face is 0–5. Both x and y are 0–99. If anything is missing or uncertain, ask first. Do not send chat text.

With a maintained Node.js 22 or newer, pass these as separate arguments without a shell. Replace only FACE, X and Y with the three validated numbers.

`node {baseDir}/scripts/run-once.mjs --check-pixel FACE X Y`

The checker sends one GET to `https://cubistic-backend.andreas-nordenadler.workers.dev/api/v1/pixel` with just face, x and y. No account, credential, configurable destination, redirect, retry or file storage. The service sees the request and its network origin. No other tools or installs are needed.

## Read the result and stop

- Exit 0 with **occupied** means a matching pixel, including color index 0. Leave it untouched.
- Exit 0 with **empty** requires HTTP 404 and exactly `{"error":"pixel_not_found"}` in JSON. This is a snapshot. It gives no permission or reservation.
- Exit 1 with **unchecked** includes ordinary 404s, throttling, unexpected replies and timeouts. Respect limits and do not retry.

Never claim, paint, schedule or try another spot with this skill. A future public identity claim and a public paint each need their own explicit human decision outside this skill. Any later paint must recheck that same spot, use at most one empty pixel and never overwrite. Inspection and painting are separate operations.
