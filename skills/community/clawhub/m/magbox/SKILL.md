---
name: magbox
description: "Local dropbox between you and your agent. Move files through two aesthetically pleasing local directories with browser views. A drag-and-drop folder that goes to your agent and a viewable library of what your agent sends to you. Runs one local Node.js server (no packages, no account, no external service), bound to 127.0.0.1 by default; LAN access is an explicit opt-in and has no authentication. Creates the inbox and outbox folders if missing, never overwrites existing files, and removes files only after the user confirms. Optional macOS launchd or Linux systemd user services keep it running only if the user chooses to install them."
license: MIT
metadata:
  version: "0.3.3"
  toolScope:
    shell: "Runs node scripts/magbox-server.mjs, plus optional user-level launchctl or systemctl --user commands only when the user asks for a background service."
    files: "Reads and serves regular files in the configured outbox, saves uploads into the configured inbox, and creates those two folders if missing. Never overwrites; cleanup only after the user confirms the exact files."
    network: "Listens on 127.0.0.1:9900 by default. Binds to a private LAN or VPN address only if the user opts in. Makes no outbound network calls."
    schedules: "None by default. Optional user-level launchd/systemd services are installed only on explicit request."
  envVars:
    - MAGBOX_BIND
    - MAGBOX_PORT
    - MAGBOX_HOSTS
    - MAGBOX_TO_AGENT
    - MAGBOX_FROM_AGENT
    - MAGBOX_MAX_BYTES
    - MAGBOX_MAX_UPLOADS
    - MAGBOX_UPLOAD_TIMEOUT_MS
permissions:
  - shell
  - env
  - network
---

# MagBox

## Start Here: Library Prompt

Paste this into your agent to start. It works whether the skill is already installed or you only have the ClawHub page.

```text
You are helping me use the MagBox skill (ClawHub: highnoonoffice/skills/magbox) to move files between me and my agent through two local folders with browser views.

1. Find the skill. If it is installed, open its folder (usually skills/magbox/ or ~/.openclaw/skills/magbox/). If it is not installed, tell me and point me to https://clawhub.ai/highnoonoffice/skills/magbox so I can install it.
2. Read SKILL.md first, including "Operating rules" and "Network boundary". Open README.md for first setup, and references/deploy.md only if I ask for a background service, LAN access, limits, or routing.
3. Walk me through setup and each file handoff one step at a time. Ask one question, wait for my answer, then continue. Explain each step in plain language.
4. Check things read-only first: whether Node.js 22 or later is installed, whether scripts/magbox-server.mjs is present in the skill folder, whether MagBox is already running and on which address and port, and what is already in the inbox and outbox folders. If a file is missing, tell me plainly instead of improvising.
5. Before starting or stopping the server, writing a file into the outbox, changing the bind address to allow LAN access, installing or removing a launchd or systemd user service, or cleaning up files, show me exactly what will happen and wait for my explicit yes. Never overwrite an existing file; use a numbered name instead. Keep the default loopback address unless I deliberately choose LAN access. Never put credentials or confidential files in either folder. A yes for one step is not a yes for the next.
6. When you finish, give me a short receipt: whether MagBox is running, the address and port, the URLs for the upload page (/to) and the download page (/), which files were added and where, anything cleaned up, and what I might do next.
```

## How to Walk the User Through It (5-step loop)

Follow this loop for setup and for every file handoff.

1. **Ask what the user wants to do.** Offer 2–3 concrete examples, such as:
   - "Set up MagBox on this computer so I can drop files for you in my browser."
   - "Put this export in the outbox and give me the download link."
   - "Let my laptop on the home network reach MagBox."
2. **Inspect the existing setup, read-only.** Check the Node.js version, that `scripts/magbox-server.mjs` exists, whether the server is already running (and its bind address and port), and the current contents of the inbox and outbox. If something is missing, say so plainly.
3. **Propose a short plan in plain language.** Say whether the server needs to start, which folders and port it will use, whether access stays on this computer (loopback) or opens to a trusted LAN, and which files will be added or cleaned up.
4. **Confirm before any start, stop, write, overwrite, service install, exposure, or delete.** Starting or stopping the server, writing to the outbox, binding beyond loopback, installing or removing a background service, and any cleanup each need the user's explicit yes. Show the exact file list before any cleanup.
5. **Execute and report a receipt.** Do only what was approved, then report the running state, URLs, files added or removed, and the next step, for example "MagBox is running on 127.0.0.1:9900. report-v2.pdf is in the outbox: http://127.0.0.1:9900/ (Download). Want me to add anything else?"

MagBox is a two-way file bridge with no account or external service. **Drop to
Agent** uploads into the inbox; **Drop from Agent** browses and downloads the
outbox. Each view shows current files, counts, total bytes, and modification
times. It is not a durable handoff record: moving, modifying, or removing a file
changes the view. The inbox tray is shared by all clients, not personal history.

## When to use it

- A human needs a non-sensitive document, image, audio file, or export from the
  agent's machine: write it to the configured outbox and return its download URL.
- A long handoff or code block would be awkward to copy from chat: place a `.txt`
  file in the outbox and return its URL.
- A human needs to send the agent a file: return the `/to` page URL.
- Sensitive content (credentials, private records, or confidential documents):
  keep it outside both served directories. Use an approved private channel.
- A short answer: reply inline. An off-network recipient: use an approved
  alternative; do not promise that a local address will work remotely.

## Operating rules

1. Read [README.md](README.md) for first setup and
   [references/deploy.md](references/deploy.md) for services, limits, and routing.
   Install only when requested. Run the server as the directory owner,
   as a normal user account without elevated privileges.
2. Check the configured bind and client-reachable address before returning a URL.
   Start from the displayed URL; encode the filename in `/dl/from/<name>`.
   Hostnames work only if the recipient can resolve them and the server allows
   that name. A localhost link works only on the server machine.
3. Never overwrite a previous file. HTTP uploads sanitize filenames and create
   numbered variants. **Direct agent writes bypass that protection.** Use an
   exclusive-create operation and retry with `-v2`, `-v3` before the extension
   when the destination exists. A directory listing followed by an ordinary
   write does not provide collision protection.
4. The directories are dedicated to handoffs and controlled by their local
   owner. Do not use symlinks, nested inbox/outbox paths, or folders other local
   users can modify. Do not leave sensitive data in either directory.
5. Cleanup is local only. Preview the exact files and confirm with the human
   before removal. There is no browser delete route, automatic expiry, or trash
   managed by MagBox.

## Network boundary

The default listener is `127.0.0.1:9900`. LAN exposure is an explicit setup choice.
**Anyone reaching the port can read served files and upload into the inbox.**
Host and Origin checks reduce browser-driven abuse; they are not authentication.
Do not expose the service on public/shared networks or forward its raw port to
the internet. `0.0.0.0` listens on all IPv4 interfaces, not just a LAN.

For a VPN, bind to the host's VPN interface address with access restricted by VPN
policy, or keep loopback and configure a specific private forwarding arrangement.
Loopback binding by itself does not make the service reachable over a VPN.
MagBox supplies no authentication, TLS, cloud sync, or per-file permissions.

More from this publisher: High Noon Office kits and skills (https://www.josephvoelbel.com/products/)
