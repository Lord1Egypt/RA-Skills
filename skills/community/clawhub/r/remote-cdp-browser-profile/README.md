# Remote CDP Browser Profile

An OpenClaw skill for driving a Chrome that is already running on another machine — its own screen, its
own logged-in sessions — instead of a headless browser on the gateway host.

Covers launching the remote Chrome with a dedicated `--user-data-dir` and a debugging port, forwarding
loopback to the LAN (Chrome 136+ refuses to bind DevTools anywhere but `127.0.0.1`, older builds
honoured `--remote-debugging-address`), registering the profile by `cdpUrl` rather than `cdpPort`, the
SSRF allowlist that blocks private addresses by default, and the panel proof that separates "the window
is up" from "you have control."

Placeholders stand in for addresses and paths: `<remote-lan-ip>` and `<meshnet-ip>` for the host,
`<profile>` for the Chrome profile directory (the examples use `~/.openclaw-kiosk` as one), `~` for the
user's home. Nothing here assumes a particular hostname or subnet — where a mechanism depends on a
helper or an init system, the step states what it must do and shows one concrete form rather than
assuming you run the same one.

## Install

```bash
clawhub install @UID-2/remote-cdp-browser-profile
```

Or copy `SKILL.md` into your skills directory.

## Licence

MIT.
