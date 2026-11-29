# Changelog

## 2.1.0 (2026-11-29)

In response to the ClawHub security audit of 2.0.2.

- **Private messages stay private.** The bridge used to send a DM on the first sendable group, or
  channel 0, even when that channel was open (no key, or the public default key), and relied on
  the firmware to pick PKI. Now:
  - when this node has a PKI key, a DM requests PKI explicitly (`sendData(..., pkiEncrypted=True)`),
    so the firmware cannot fall back to channel encryption (it skips automatic PKI on channels
    named `serial`/`gpio`, for example); while the contact's key is unknown the DM is refused with
    the reason, since current firmware would refuse it anyway;
  - a node without PKI (older firmware) uses a whitelisted group with a private key;
  - an open channel, or licensed (ham) mode, is used only with `dm_open_fallback: true`.
  Open channels are recognised by the firmware's rule, including the whole 16-byte default key
  family and short keys the firmware zero-pads into it. Sent records include the route used. Needs meshtastic Python 2.5+ for PKI sends.
- **Ignored messages:** still dropped by default. With `log_ignored: true`, the docs now say the
  text is kept, and `data/ignored.jsonl` is capped (`ignored_max_bytes`, default 1 MB, one rotated
  file) instead of growing without limit.
- **Setup wizard:** radio settings, new channels and share-link channels are written to the node
  only after an explicit confirmation that says cancelling will not undo them. If the wizard is
  cancelled, it lists what was already written instead of claiming "nothing saved".
- **setup-notify.sh** checks the gateway's binding before changing anything: `gateway.bind`, a
  `--bind` in the gateway's systemd unit, and the addresses the running gateway listens on. Beyond
  loopback it stops (hooks would be reachable from the network); `--allow-non-loopback` accepts that
  explicitly. If the binding can't be established (config or unit unreadable, gateway not
  running) it stops too. A `--port` in the unit is the port it probes and puts in the hook URL. The comment that claimed
  "loopback only" without checking is gone.
- A legacy (non-PKI) DM never uses channel 0: the firmware remaps it to the channel it last heard
  the contact on, which may be open. It needs a private secondary channel.
- Joining a share link in the wizard says, asks for and records that the link's radio settings
  are applied along with its channels.
- SKILL.md declares the capabilities the scripts use (`permissions`), describes the DM routing and
  the ignored log, and says that setup, the udev rule (sudo) and uninstalling are manual steps the
  agent never runs.
- Tests (repository only): `python -m unittest discover -s tests` and `bash tests/test_setup_notify.sh`.
- `.clawhubignore` keeps `tests/` out of the ClawHub package.

## 2.0.2

- setup-notify.sh keeps the OpenClaw hook token out of grep's argv.

## 2.0.1

- Security hardening: scripts never run sudo, input validation for OpenClaw setup.

## 2.0.0

- Setup wizard (USB/Wi-Fi, udev, node radio settings, group channel), whitelist v2, notifications.
