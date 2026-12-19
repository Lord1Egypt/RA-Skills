# Handling patterns

## Fetch and use in one process

The secret goes from the store into the call that needs it, inside one script, and only an outcome is printed. Generic Python shape, with the store command left as a placeholder for whichever tool you use.

```python
import os, subprocess, urllib.request

def get_secret(item_name):
    # Replace with your store's CLI, e.g. a password manager's "get password" command.
    out = subprocess.run(["your-store-cli", "get", item_name],
                         capture_output=True, text=True, timeout=30)
    if out.returncode != 0:
        return None
    return out.stdout.strip()

key = get_secret("Example API key")
if not key:
    print("credential=missing")
    raise SystemExit(0)

req = urllib.request.Request("https://api.example.com/v1/account",
                             headers={"Authorization": "Bearer " + key})
try:
    with urllib.request.urlopen(req, timeout=20) as r:
        print("auth=ok status=" + str(r.status))
except Exception as e:
    print("auth=failed " + type(e).__name__)
```

Rules.
- Session tokens from opening a store stay in process memory. Hand them to a child process by setting its environment inside the parent script (`env=` in the launching call). Never put them on the command line, in an inline `KEY=value command` prefix, in printed output or in an exported shell variable.
- Don't write secrets to temporary files. If a tool insists on a file, create it with owner-only permissions and delete it in the same script.
- When a stored note holds several values, parse inside the script and treat quotation marks around a value as presentation only after confirming that with a read-only test.

## Env files

- One value per line, always single-quoted (`KEY='value'`). Unquoted values containing spaces, pipes, ampersands, semicolons, dollar signs or backticks are executed when the file is sourced.
- Permissions readable by the agent's own user only.
- Load with a dotenv-aware parser or the agent platform's own loader. When a script needs one or two keys, parse just those keys. Sourcing the whole file runs every line in it.
- To audit, flag any line whose value isn't wrapped in matching quotes and contains a shell metacharacter. When fixing, parse before and after and assert every value is byte-identical, without printing them.
- If a value looks wrong, compare its length as the process sees it with what your command extracted. A difference of two is quote characters.

## Safe test output

A credential test reports only these things.
- Whether the store unlocked.
- Whether a matching item was found, and its name.
- Which account the store or key belongs to.
- Whether the login or API call succeeded, with the status code.

It never shows passwords, tokens, codes, secret notes, full item records or usernames that aren't needed.

## Identifying a key

Never identify a key by its prefix or by what you expected it to be. Call the provider's account or identity endpoint with it and read the account name and mode (live or test) from the response. A test or sandbox key often has its own account ID, different from the live account.

## Saving a newly issued credential

1. Generate the password inside the script, or have the script capture the key from the page the moment the provider shows it and write it straight into the store. The agent never reads it into its output and refers to it by the item name.
2. Create the store item with the login URL, username and value. Two-factor setup keys and backup codes stay with the owner, who enrols through the live view, never in the item.
3. Read the item back and confirm the fields are present (lengths, not values).
4. Complete the change on the site, then sign out and back in with the saved item to prove it works.
5. Record in memory or the task only that the item exists and its name.
