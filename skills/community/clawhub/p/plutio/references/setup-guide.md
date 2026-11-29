# Plutio Skill Setup Guide

Complete instructions for setting up and configuring the Plutio skill for the first time.

> **Credentials never go into chat or onto a command line.** Don't paste them into a message to
> OpenClaw (chat transcripts and logs may be kept), and don't pass them as arguments (shell history
> and process lists can expose them). Since version 2.0.0 the CLI refuses `--app-key` and `--secret`.

## Step 1: Get Your Plutio API Credentials

1. Log in to your Plutio workspace (e.g., `https://yourname.plutio.com/`)
2. Go to **Settings** (click your profile icon)
3. Navigate to **API** (left sidebar)
4. Click **Create New Application**
5. Give it a name (e.g., "OpenClaw Integration")
6. Copy and save, ideally straight into your password manager:
   - **Client ID** (also called App Key)
   - **Client Secret** (also called Secret Code)

**⚠️ Security**: Store these securely. Never commit them to version control.

---

## How the CLI finds your credentials

In this order:

1. the environment variables `PLUTIO_APP_KEY` and `PLUTIO_SECRET`;
2. stdin, if you add `--credentials-stdin`: two lines, the app key first, then the secret;
3. a hidden prompt, when you run the CLI yourself in a terminal.

If none of these is available (for example, the agent runs it without the variables), the CLI
stops with exit code 2 instead of waiting. The subdomain comes from `--subdomain` or
`PLUTIO_SUBDOMAIN`; it is not a secret.

---

## Step 2: Configure in OpenClaw (Recommended)

The skill declares `PLUTIO_SUBDOMAIN`, `PLUTIO_APP_KEY` and `PLUTIO_SECRET` in its metadata, with
the last two marked as secrets. Enter them in the skill's settings in OpenClaw, or keep them in the
gateway environment file and reference them in the skill entry as `"${PLUTIO_APP_KEY}"` and
`"${PLUTIO_SECRET}"`. The agent then has them in its environment without anyone typing them in chat.

If you ask the assistant to set up Plutio, it will point you to these settings. It will not ask you
to send the credentials in a message.

---

## Step 3: Command-Line Setup (Alternative)

For using the CLI yourself in a terminal.

### macOS & Linux

**Option A: Hidden prompt (nothing to set up)**

Just run a command (see Step 4). Without the environment variables, the CLI asks for the app key
and the secret without echoing them.

**Option B: Environment variables for one session**

`read -rs` reads without echo, so the values don't end up in your shell history:

```bash
export PLUTIO_SUBDOMAIN="your-subdomain"
read -rsp "Plutio app key: " PLUTIO_APP_KEY && echo && export PLUTIO_APP_KEY
read -rsp "Plutio secret: " PLUTIO_SECRET && echo && export PLUTIO_SECRET

# Check that they are set, without printing them
[ -n "$PLUTIO_APP_KEY" ] && [ -n "$PLUTIO_SECRET" ] && echo "Plutio credentials set"
```

**Option C: Bitwarden**

```bash
# Install Bitwarden CLI if not already installed
# (On macOS with Homebrew: brew install bitwarden-cli)

# Unlock your vault
export BW_SESSION=$(bw unlock --raw)

# Retrieve credentials into the environment (the arguments are item names, not secrets)
export PLUTIO_APP_KEY=$(bw get password "Plutio API Key")
export PLUTIO_SECRET=$(bw get password "Plutio API Secret")
export PLUTIO_SUBDOMAIN="your-subdomain"
```

Or pipe them straight into one command, without environment variables:

```bash
{ bw get password "Plutio API Key"; echo; bw get password "Plutio API Secret"; echo; } |
  python3 ~/.openclaw/workspace/skills/plutio/scripts/plutio-cli.py --subdomain your-subdomain --credentials-stdin list-projects
```

Avoid putting the secrets in a shell profile (`~/.bashrc`, `~/.zshrc`): that stores them in plain
text and hands them to every program you start.

---

### Windows (PowerShell 7)

**Option A: Hidden prompt (nothing to set up)**

Just run a command (see Step 4). Without the environment variables, the CLI asks for the app key
and the secret without echoing them.

**Option B: Environment variables for one session**

`Read-Host -MaskInput` (PowerShell 7.1+) reads without echo, so the values don't end up in your
history:

```powershell
$env:PLUTIO_SUBDOMAIN = "your-subdomain"
$env:PLUTIO_APP_KEY = Read-Host -MaskInput 'Plutio app key'
$env:PLUTIO_SECRET = Read-Host -MaskInput 'Plutio secret'

# Check that they are set, without printing them
[bool]$env:PLUTIO_APP_KEY -and [bool]$env:PLUTIO_SECRET
```

**Option C: Bitwarden**

```powershell
# Install Bitwarden CLI via Chocolatey or download from bitwarden.com/download
choco install bitwarden-cli

# Unlock vault
$env:BW_SESSION = & bw unlock --raw

# Retrieve credentials into the environment (the arguments are item names, not secrets)
$env:PLUTIO_APP_KEY = & bw get password "Plutio API Key"
$env:PLUTIO_SECRET = & bw get password "Plutio API Secret"
$env:PLUTIO_SUBDOMAIN = "your-subdomain"
```

Avoid putting the secrets in your PowerShell profile (`$PROFILE`): that stores them in plain text.

---

## Step 4: Test the Connection

Once configured, test with a simple command. No credentials on the command line:

### macOS/Linux
```bash
python3 ~/.openclaw/workspace/skills/plutio/scripts/plutio-cli.py list-projects
```

### Windows (PowerShell 7)
```powershell
python3 $env:USERPROFILE\.openclaw\workspace\skills\plutio\scripts\plutio-cli.py list-projects
```

**Expected output**: List of your Plutio projects. Add `--subdomain your-subdomain` if
`PLUTIO_SUBDOMAIN` is not set.

---

## Step 5: Create an Alias (Optional, Saves Typing)

The alias only shortens the path. Credentials still come from the environment or the prompt.

### macOS/Linux

Add to `~/.zshrc` or `~/.bashrc`:

```bash
alias plutio='python3 ~/.openclaw/workspace/skills/plutio/scripts/plutio-cli.py'
```

Then reload and use:
```bash
plutio list-projects
```

### Windows (PowerShell 7)

Add to your profile:

```powershell
function Invoke-Plutio {
  python3 $env:USERPROFILE\.openclaw\workspace\skills\plutio\scripts\plutio-cli.py @args
}
Set-Alias -Name plutio -Value Invoke-Plutio
```

Then use:
```powershell
plutio list-projects
```

---

## Troubleshooting

### "Unauthorized" Error
- ✅ Check that Client ID and Client Secret are correct
- ✅ Verify credentials are from the **same Plutio workspace**
- ✅ Make sure credentials were copied completely (no extra spaces)

### "No Plutio credentials available" (exit code 2)
- ✅ Set `PLUTIO_APP_KEY` and `PLUTIO_SECRET` (Step 2 or 3), or run the command in a terminal to get the prompt
- ✅ In automation, use `--credentials-stdin`

### "--app-key is no longer supported"
- ✅ You are using the pre-2.0.0 syntax. Remove `--app-key …` and `--secret …` from the command; set the environment variables instead

### "Module not found" or Python Error
- ✅ Ensure Python 3 is installed: `python3 --version`
- ✅ Verify the path to plutio-cli.py is correct
- ✅ On Windows, use `python3` not `python`
- ✅ No packages to install: the CLI uses only the Python standard library

### Token Cache Issues
Token is cached locally for ~1 hour. To force a refresh:
- Delete the token file and retry:
  - **macOS/Linux**: `rm ~/.config/plutio/token.json`
  - **Windows**: `Remove-Item $env:USERPROFILE\.config\plutio\token.json`

### "Rate Limited" (429 Error)
- Plutio allows 1000 API calls per hour
- Wait before retrying
- Batch operations when possible

---

## Security Best Practices

### Do NOT:
- ❌ Paste credentials into a chat with the agent
- ❌ Pass credentials as command-line arguments
- ❌ Print them to check they are set (`echo $PLUTIO_SECRET`)
- ❌ Hardcode credentials in scripts or shell profiles
- ❌ Commit credentials to version control
- ❌ Share credentials via email or chat (unencrypted)

### Do:
- ✅ Use the skill's OpenClaw settings (secrets) or the gateway environment file
- ✅ Store them in Bitwarden or another password manager
- ✅ Use hidden prompts (`read -rs`, `Read-Host -MaskInput`, or the CLI's own prompt)
- ✅ Rotate credentials periodically
- ✅ Use different credentials for development vs. production (if possible)

### Credential Rotation

If you suspect your credentials were compromised (for example, they were pasted into a chat):

1. Log in to Plutio
2. Go to **Settings** > **API**
3. Delete the compromised application
4. Create a new application with new Client ID/Secret
5. Update the values in OpenClaw or your password manager
6. Delete old token cache

---

## Next Steps

Once configured, you're ready to:
- List projects and tasks
- Create new tasks
- Update task status, priority, assignees, due dates
- Batch operations
- Integrate with workflows (calendars, reminders, etc.)

See [powershell-workflows.md](powershell-workflows.md) (PowerShell) or [examples.md](examples.md) (bash) for common workflows.

---

*Last updated: 2026-11-29*
