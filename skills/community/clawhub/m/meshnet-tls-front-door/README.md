# Meshnet TLS Front Door

An OpenClaw skill for putting HTTPS in front of a loopback-only service and reaching it over
**NordVPN Meshnet** — the case almost every guide skips in favour of Tailscale.

The skill covers the whole path: a local CA, server certs whose SANs include both `<host>.nord` and the
`100.x` address, a TLS proxy that forwards to `127.0.0.1`, cert distribution for phones, and a
verification that proves the handshake rather than the port.

It also opens with a **first-run decision** about the bind address — mesh-only versus `0.0.0.0` with the
boundary elsewhere — because on a private, non-shared subnet those are two defensible answers, not a
right one and a wrong one.


## Version note

**Use 0.1.2 or later. Do not pin 0.1.0 or 0.1.1.**

- **0.1.0** — the verification section's negative control could not fail. The skill tells you to install
  the local CA as a trusted root; 0.1.0's `curl` test then used the system trust store, which trusts that
  CA. The check passed for exactly the reader who set it up correctly.
- **0.1.1** — negative control fixed, but `cert-server.js` still ends `.listen(18791, '100.64.0.12')`.
  That literal is an example address; the script throws `EADDRNOTAVAIL` unless you happen to hold it.
- **0.1.2** — negative control fixed and both scripts guard their bind host.

## Install

```bash
clawhub install @UID-2/meshnet-tls-front-door
```

Or copy `SKILL.md` into your skills directory.

## What it does not do

It does not proxy HTTP semantics, terminate for multiple upstreams, or manage certificate renewal for
you. It is one hop, one cert, one service — which is usually all a home lab or a small fleet needs.

## Licence

MIT.
