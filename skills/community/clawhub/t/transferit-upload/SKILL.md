---
name: transferit-upload
description: Uploading a local file or folder to transfer.it for large-data backup/sharing. Uses the transferit CLI MEGA backend headless — no browser automation needed.
---

# Upload to transfer.it via CLI

1. Check for the CLI: `export PATH="$HOME/.local/bin:$PATH"; which transferit`. If missing, install with:
   `pip3 install --break-system-packages --user git+https://github.com/j3rry01v/transfer-it-cli.git`
   The repo owner is `j3rry01v`; a misspelled URL makes git clone fail with a username prompt.
2. Start the upload in background with a log file:
   `nohup transferit upload /path/to/folder --title "Name" --expiry 30d --sender marco-agent@proton.me > /tmp/transferit-upload.log 2>&1 &`
   - `--sender` is required whenever `--title`, `--message`, `--expiry`, or `--password` is used; the CLI exits with a usage error before uploading without it.
3. Within ~60s, read `tail -20 /tmp/transferit-upload.log` to confirm real progress (per-file bars, speed, ETA). A usage error there means fix the args and restart the same command.
4. Poll completion with `tail` and `ps aux | grep -c "[t]ransferit"`; when the log prints the transfer link, send that link to the user.
5. Use the default MEGA backend; it uploads over WebSockets headless, so skip OpenClaw browser automation for these uploads (its file paths are restricted and large payloads exhaust resources).
