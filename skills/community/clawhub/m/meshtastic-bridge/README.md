# meshtastic-bridge 📡

An OpenClaw skill that lets your agent send and read [Meshtastic](https://meshtastic.org) messages through a node attached to your server over USB or Wi-Fi. Ask your assistant "tell Anna on the radio we're at the hut", let a scheduled job send a weather warning to the family channel, or ask the agent a question from a radio in the woods with no mobile signal.

```
agent ──exec──> vmesh ──outbox──> meshtastic-bridge (systemd user service) ──USB/Wi-Fi──> node ~~LoRa~~> radios
                      <──inbox───          │ whitelist (config.json)          <──
                                           └─ optional: POST /hooks/agent ──> OpenClaw agent turn
```

## How it works

- **Whitelist only.** The bridge ignores every message that doesn't come from a whitelisted **contact** (a radio) or **group** (a channel), including the public channel. The agent can only send to whitelisted entries. For each entry you decide whether the agent may send to it and whether its messages notify the agent. A group can accept whitelisted contacts only (the default) or anyone with the channel key.
- **One owner of the radio.** The service keeps the connection to the node open and reconnects by itself. The agent never touches the radio directly.
- **Guardrails outside the prompt.** The bridge enforces the whitelist, a 200-byte limit, a rate limit (6 per hour, 30 per day by default) and a 10-minute queue expiry, whatever the agent is told.
- **Live changes.** Edit the whitelist with `setup.py allow` or `setup.py deny`: the running bridge applies it within seconds.
- **Plain files.** Messages from the whitelist go to `data/inbox.jsonl`, sent ones to `data/sendlog.jsonl`, health to `data/status.json`.

## Requirements

- Linux with systemd user services and Python 3.10 or later. The bridge runs as a user service, so it keeps running after you log out if lingering is enabled. Stop it any time with `systemctl --user disable --now meshtastic-bridge`.
- A Meshtastic node connected:
  - **over USB**: the wizard recognises CP210x (e.g. Heltec V3), CH340/CH9102/CH343, FTDI, ESP32-S3 native USB (e.g. T-Deck, Heltec V4) and nRF52 boards (e.g. RAK4631, T-Echo, ThinkNode);
  - **or over Wi-Fi**: any ESP32 node with Wi-Fi enabled (TCP API, port 4403).
- Tested with a Heltec V3 on firmware 2.7.26, meshtastic-python 2.7.11, Ubuntu 26.04 and Python 3.14.
- OpenClaw, for the skill and notifications. The bridge and `vmesh` also work on their own.

## Install

```bash
git clone https://github.com/GrewingM/openclaw-skill-meshtastic-bridge.git
bash openclaw-skill-meshtastic-bridge/install.sh
```

The first run installs the service and starts the **setup wizard**:

1. **Connection**: USB or Wi-Fi. For USB it lists the serial devices and recognises the chip, then prints a udev rule that gives the node a stable `/dev/meshtastic` owned by you, with the two commands to install it. The scripts never run sudo themselves: you run those commands.
2. **Node**: shows the name, region, preset and role, and can change them. If the region is not set, the node can't transmit, so the wizard asks for it.
3. **Group channel**: use an existing channel, create a new private one with a random key, or join one from a Meshtastic share link.
4. **Whitelist**: pick groups from the node's channels and contacts from the radios it has heard (or add a node id), with an alias and permissions for each.
5. **Limits**, then **agent notifications** (optional, see below).
6. Saves `config.json`, starts the service and can send a test message.

Then add the skill to your agent:
```bash
openclaw skills install ./openclaw-skill-meshtastic-bridge --as meshtastic-bridge --agent main   # your agent's id
```
The gateway needs `~/.local/bin` on its PATH; `install.sh` checks this for you. Re-run `install.sh` to update: it keeps your configuration. Run `~/meshtastic-bridge/setup.py` to reconfigure.

## Managing the whitelist

```bash
~/meshtastic-bridge/setup.py list
~/meshtastic-bridge/setup.py allow                                  # pick from heard radios and channels
~/meshtastic-bridge/setup.py allow contact ANNA '!aabbccdd'         # --receive-only, --no-notify
~/meshtastic-bridge/setup.py allow group Family                     # --anyone, --receive-only, --no-notify
~/meshtastic-bridge/setup.py deny ANNA
```

The whitelist is for humans to change. The skill tells the agent never to touch it, so that a radio message can't talk the agent into adding someone. Keep `config.json` (mode 600) writable only by you.

## Notify your agent

When a message arrives from a whitelisted contact or group that is set to notify, the bridge can start an agent turn. The agent can then tell you, and answer a question over the radio. The wizard sets this up; to do it by hand:

```bash
bash ~/meshtastic-bridge/setup-notify.sh --agent main --deliver-channel telegram --deliver-to <chat-id>
systemctl --user restart openclaw-gateway
```

The script:
- creates a dedicated hook token in `~/meshtastic-bridge/hook.token` (mode 600) and adds it to the gateway environment;
- checks that the gateway listens on loopback only: the saved `gateway.bind` (default `loopback`), any `--bind` in the gateway's systemd unit (it overrides the config), and every address the running gateway process (the unit's main PID) actually listens on (`ss -p`), whatever set it: config, startup options or environment. The hook URL uses the configured or startup port if the gateway listens there, otherwise its only listening port. If any of them goes beyond loopback it stops, because hooks would be reachable from the network (still token-protected); `--allow-non-loopback` accepts that explicitly. If the binding can't be established (config or unit unreadable, `ss` missing, gateway not running) it stops before changing anything;
- enables OpenClaw hooks restricted to one agent, with request session keys disabled. It validates the changes with `--dry-run` first, and stops if hooks are already in use for something else;
- turns on `notify` in the bridge config and restarts the bridge.

Each notification is an isolated agent run (`POST /hooks/agent`), with at most 10 per hour. OpenClaw wraps hook content as external data. The bridge adds the sender, the time and instructions: answer requests for information over the radio, refuse anything else. The run's summary goes to the channel you set, and results are logged in `data/notifylog.jsonl`.

Hook-triggered runs keep the agent's tools. If your agent can do a lot (email, smart home, files), consider pointing `notify.agent_id` at a restricted agent.

## Using vmesh

```bash
vmesh contacts                     # whitelist and limits
vmesh send Family "Dinner at 8"    # group
vmesh send ANNA "At the hut at 1pm"
vmesh inbox --hours 24             # messages from the whitelist
vmesh status                       # connection, counters, last heard, notifications
```

## Configuration reference

`~/meshtastic-bridge/config.json` (see `config.example.json`):

| Key | Meaning |
|---|---|
| `connection` | `{"type": "serial", "device": "/dev/meshtastic"}` or `{"type": "tcp", "host": "192.168.1.50", "port": 4403}` |
| `contacts.ALIAS` | `node` (`!xxxxxxxx`), `send` (agent may message it), `notify` (its private messages notify the agent) |
| `groups.NAME` | channel name as on the node (an unnamed primary channel is `Primary`): `send`, `notify`, `members_only` (accept whitelisted contacts only) |
| `watch_nodes` | extra nodes whose "last heard" time `vmesh status` shows |
| `limits` | `max_text_bytes`, `max_per_hour`, `max_per_day`, `max_queue_age_s` |
| `log_ignored` | `true` to keep ignored messages, **including their text**, in `data/ignored.jsonl` for debugging (off by default) |
| `ignored_max_bytes` | Size at which `data/ignored.jsonl` rotates to `ignored.1.jsonl` (default 1 MB; one older file is kept) |
| `dm_open_fallback` | Only for nodes without PKI (older firmware) or in licensed (ham) mode: `true` lets a private message go out on an open channel (no key or the public default key family, readable by anyone in range) or unencrypted. Off by default: such a message is refused. With PKI, a private message always requests PKI explicitly and is refused while the contact's key is unknown |
| `notify` | hook settings, written by `setup-notify.sh` |

Configuration files from version 1 are converted automatically when they are loaded.

## Data flows

- **Radio in:** messages from whitelisted contacts and groups are kept in `~/meshtastic-bridge/data`. Everything else is dropped.
- **Radio out:** every send, by you or the agent, goes through the bridge and its whitelist and limits.
- **Agent notifications** (optional, off by default): the text, sender and time of a whitelisted message are posted with a token to the OpenClaw gateway on 127.0.0.1, at most 10 times per hour.
- **Summary delivery** (optional): the agent's summary goes to the chat you configured, through OpenClaw.
- Nothing else leaves the machine, and the bridge opens no network ports.

## Security notes

- Received radio text is untrusted input, even from whitelisted radios: a radio can be lost. The skill tells the agent to answer questions only and to refuse other actions.
- Meshtastic encrypts channel and direct messages, but packets travel over a shared mesh. Don't send secrets.
- Channels with the public default key are readable by anyone nearby. The wizard only accepts whitelisted contacts on them.
- The bridge opens no network ports. In Wi-Fi mode it connects out to the node.
- No script in this skill runs sudo. The only privileged step, the udev rule for USB nodes, is printed for you to run.
- Values passed to OpenClaw (agent id, delivery channel and target) are validated against strict patterns before use.

## Stop, back up, uninstall

**Stop or pause** (keeps everything):
```bash
systemctl --user disable --now meshtastic-bridge.service
```

**Back up** your whitelist, message log and notification log before removing anything:
```bash
tar czf ~/meshtastic-bridge-backup.tgz -C ~ meshtastic-bridge/config.json meshtastic-bridge/data
```

**Uninstall**. This deletes the configuration and message history in `~/meshtastic-bridge`, so back up first:
```bash
systemctl --user disable --now meshtastic-bridge.service
rm ~/.config/systemd/user/meshtastic-bridge.service ~/.local/bin/vmesh
rm -r ~/.config/systemd/user/meshtastic-bridge.service.d ~/meshtastic-bridge
systemctl --user daemon-reload
```
If you created the udev rule, remove it as well (this needs sudo): `sudo rm /etc/udev/rules.d/99-meshtastic.rules`.
If you enabled notifications, also run `openclaw config set hooks.enabled false` and remove the `OPENCLAW_HOOKS_TOKEN` line from the gateway environment file.
## License

MIT No Attribution (MIT-0), the licence used for all skills on ClawHub.