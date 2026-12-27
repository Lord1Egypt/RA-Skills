# Authentication and configuration

## Get an API key

1. Open tokenra.io: https://tokenra.io/
2. Sign up or sign in
3. Open the **API Keys** page (https://tokenra.io/keys)
4. Click **Create API Key** and copy the generated key

If you run the script before a key is configured, it exits with status code 2 and tells the user to get a key at https://tokenra.io/. Pass that message on to the user, then run the setup command.

## First-time setup

```text
python scripts/happywan.py init
```

The script shows https://tokenra.io/ and the steps to get a key, prompts the user to paste the key, then validates it with `GET /v1/models`. Once valid, the key is saved to `~/.tokenra/config.json` with file permissions 0600 (POSIX).

- HTTP 401 during validation: the key is invalid, it is not saved, and the user is told to create a new one.
- Validation passes but the model list does not include `happywan`: the key is still saved, with a note to check the key's group.
- HTTP 429, other HTTP statuses, or an unreachable network: the key is still saved, with a note.

After setup succeeds, other tokenra.io skills installed on the same machine (such as the Nano Banana 3 image generator) need no separate configuration; they share the same config file.

## Key lookup order

The script looks up the key in this order, first match wins:

1. `--api-key` command-line argument (temporary override, not saved)
2. Environment variable `TOKENRA_API_KEY`
3. The `api_key` field in `~/.tokenra/config.json`

## Set the environment variable

**Windows Command Prompt (current session)**
```cmd
set TOKENRA_API_KEY=your_token_here
```

**PowerShell (current session)**
```powershell
$env:TOKENRA_API_KEY = "your_token_here"
```

**Persist it (append to your PowerShell profile)**
```powershell
Add-Content $PROFILE "`n`$env:TOKENRA_API_KEY = 'your_token_here'"
```

**macOS / Linux (current shell)**
```bash
export TOKENRA_API_KEY=your_token_here
```

## Key security

- The config file `~/.tokenra/config.json` is set to permission 0600 (POSIX); on Windows, make sure only the current user can read it.
- Never write the key into a file committed to a code repository.
- Never expose the key in logs, screenshots, or replies; the script never prints the key.
- The tokenra.io console lets you revoke or regenerate a key at any time.

## Key expired or invalid (HTTP 401)

Create a new key at https://tokenra.io/keys, then run again:

```text
python scripts/happywan.py init
```

The new key overwrites the old one. HTTP 429 (rate limit or saturated upstream load), 500, and 503 are temporary errors; do not rerun `init` for them.

## Config file format

```json
{
  "api_key": "your_token_here"
}
```

If you edit this file by hand, make sure the JSON is valid and restore permissions to 0600 after saving.
