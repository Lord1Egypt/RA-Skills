# OpenClaw Duplicati Skill

A professional OpenClaw (Moltbot) skill for managing and monitoring Duplicati backup jobs. This skill is built for the modern Duplicati REST API (v2.1+) and uses JWT Bearer tokens for authentication.

## 🚀 Features

- **Token-based auth**: Uses a long-lived Duplicati "Forever Token" instead of passing your raw password.
- **Natural Language Support**: Ask for backups by name (e.g., "Start the SSD backup") and the skill handles the ID mapping.
- **Live Status Monitoring**: Get real-time updates on backup phases (Scanning, Processing, Uploading).
- **Storage Insights**: Reports destination free space during status checks.
- **Log Parsing**: Quickly retrieves and explains recent backup failures or warnings.

## 🛠 Installation

Install from ClawHub, or clone this repository into your OpenClaw skills directory:

```bash
cd ~/.openclaw/skills
git clone https://github.com/robnew/duplicati-skill
```

Then add the configuration to your `openclaw.json` (see **Store the token securely** below before pasting a real token anywhere):

```json
"duplicati": {
  "enabled": true,
  "env": {
    "DUPLICATI_URL": "https://YOUR_SERVER:8200",
    "DUPLICATI_TOKEN": "YOUR_GENERATED_FOREVER_TOKEN"
  }
}
```

> Use HTTPS, or keep Duplicati reachable only over your LAN, `localhost`, or a VPN/SSH tunnel. Over plain HTTP on an untrusted network the token travels in clear text.

## 🔑 How to Get Your API Token

> [!WARNING]
> **The Forever Token is a highly sensitive credential.** It is a bearer token valid for about 10 years.
> Anyone who has it can list, run, change, or delete your backup jobs and read their configuration.
> Treat it like a root password: never commit it, paste it into chats or tickets, or show it in screenshots.

Duplicati's normal JWT sessions expire quickly, so a non-interactive client like OpenClaw needs a long-lived token. You generate it **once, by hand**. Some steps need admin rights because they stop and start a system service.

> **Note for agents:** the OpenClaw skill never runs these commands, never uses `sudo`, and never issues tokens. Setup is done only by the human operator.

### 1. Temporarily enable token issuance

Stop the service, then start the server in the foreground **as the same user the service runs as** (usually `root` for the packaged systemd unit), so the token is issued against the service's own configuration:

```bash
# Requires admin rights: stops the system service so the server can be started manually
sudo systemctl stop duplicati
sudo -u root duplicati-server --webservice-enable-forever-token=true
```

If your unit runs as a different user, check with `systemctl show -p User duplicati` and use that user instead of `root`.

### 2. Issue the token

In a second terminal on the same server:

```bash
duplicati-server-util issue-forever-token
```

Copy the output **straight into your secret store** (step 4). Don't save it in a scratch file or your shell history.

### 3. Turn issuance back off

Stop the foreground server (Ctrl+C) and restart the normal service. It runs **without** the enable flag, so no new forever tokens can be issued:

```bash
# Requires admin rights: restarts the system service with its normal settings
sudo systemctl start duplicati
```

### 4. Store the token securely

Provide the token to OpenClaw as the `DUPLICATI_TOKEN` environment variable, using the most secure option you have:

- **Best:** a secrets manager or OS keychain that injects the variable at runtime.
- **OK:** a dedicated env file outside any git repository, readable only by you:
  ```bash
  install -m 600 /dev/null ~/.config/openclaw/duplicati.env
  echo 'DUPLICATI_TOKEN=<paste-token>' >> ~/.config/openclaw/duplicati.env
  ```
- **Avoid:** a raw token in a shared or version-controlled `openclaw.json`. If it must live there, make the file `chmod 600` and make sure it is in `.gitignore`.

### 5. Limit the damage if the token leaks

- **Restrict network access:** keep the Duplicati web UI on `localhost` or your LAN, and firewall port 8200 from the internet.
- **Rotate:** re-issue the token whenever you suspect exposure, and as routine maintenance (for example, yearly).
- **Revoke:** resetting Duplicati's JWT signing keys invalidates all issued tokens. Recent 2.1.x builds provide `--webservice-reset-jwt-config` for this; check `duplicati-server help` for your version. After a reset, repeat steps 1–4.
