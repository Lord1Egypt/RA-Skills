---
name: confidant
description: Request an API key, password or token through a browser form and save it to a user-approved file. Use for credential setup when the user needs to enter a secret outside chat.
homepage: https://github.com/aiconnect-cloud/confidant
user-invocable: true
disable-model-invocation: false
metadata: {"openclaw":{"emoji":"🔐","requires":{"bins":["bash","curl","jq","npm"]},"files":["scripts/request-secret.sh","scripts/check-server.sh","scripts/setup.sh"]}}
---

# Confidant

The user enters the secret in a browser. Keep the value out of chat, command arguments, screenshots and logs, including partial or masked values. Use it only for the task the user authorized.

## Local handoff

Replace `{skill}` with the directory containing this file, as provided by the host. Run the scripts in a trusted working directory. Use a private, long-running process or a private tmux session so the user has time to submit the form.

1. Choose a non-sensitive label and the requested destination. Confirm before replacing a credential or writing to a different location.
2. Check for an existing server and tunnel. Reuse a trusted server. Leave other processes running. If an unapproved tunnel is active, choose an unused port for the local request.
3. Run the request script. Open the local form for the user or privately share only the local link with them. A localhost link works on the machine running Confidant.
4. Wait for the user to submit the form. The script handles polling and saving. Report only the outcome and the agreed destination after the command succeeds. Keep the raw output private. If the destination already exists in JSON mode, no request is created. Ask for another approved destination or confirm replacement interactively. If saving was interrupted after retrieval, check the destination before requesting a fresh submission.

```bash
bash "{skill}/scripts/check-server.sh" --json
bash "{skill}/scripts/request-secret.sh" --label "OpenAI API Key" --service openai --json
```

With `--json`, read the first JSON object for the link and wait for the CLI result. Use `localUrl` for local handoffs. The default `url` can point to an existing public tunnel even when `--tunnel` was omitted. If an unexpected tunnel is reported, stop the request and choose another port. The form accepts one submission and expires after 24 hours.

## Remote handoff

**Ask for approval before starting or using a public tunnel.** Explain that the tunnel makes the service publicly reachable while active. Traffic passes through a third party such as localtunnel or ngrok. The provider may be able to read a submitted secret where it terminates HTTPS. Confidant does not provide application-level end-to-end encryption for this flow. Offer the local form if the user prefers to keep the submission on their machine.

After approval, verify the provider and hostname before privately sharing `publicUrl` with the intended user. If it is missing, report that remote access is unavailable. Leave firewall settings unchanged.

```bash
bash "{skill}/scripts/request-secret.sh" --label "OpenAI API Key" --service openai --tunnel --json
```

## Access and installation

- **Shell and files.** Bash runs the bundled scripts. The CLI writes to the selected destination with mode `0600`. The scripts use temporary files under `/tmp` for startup logs and tunnel discovery and may inspect local process and port information.
- **Network.** The script checks the local server, sends the label and expiration to `localhost` to create the request, checks the local ngrok API on port 4040 and delegates polling to the CLI. The server may listen on all network interfaces. Use a trusted network. The browser sends the secret to the form endpoint only when the user submits it.
- **Packages.** Requires Node.js 18+, npm, Bash, curl and jq. The request script uses the installed Confidant CLI when its version is 1.6.3. Otherwise it runs `@aiconnect/confidant@1.6.3` through npm without replacing the global installation. New tunnels use an installed `lt` command or download `localtunnel@2.0.2` through npm. Confirm any required downloads outside the approved setup.

Optional setup installs missing commands globally. Run it only with the user's approval.

```bash
bash "{skill}/scripts/setup.sh"
```

## Request options

| Flag | Behavior |
| --- | --- |
| `--label <text>` | Required form description. Keep credentials out of this field. |
| `--service <name>` | Save to `~/.config/<name>/api_key`. |
| `--save <path>` | Save to the specified private file instead of using `--service`. |
| `--env <name>` | Pass the variable name to the CLI. Requires a save destination. |
| `--port <number>` | Server port from 1 to 65535. Defaults to `CONFIDANT_PORT` or 3000. |
| `--timeout <seconds>` | Startup timeout for the server or tunnel. Defaults to 30 seconds. |
| `--tunnel` | Start localtunnel if no existing tunnel is detected. |
| `--json` | Return structured output. Treat the entire output as sensitive. |

Use one save destination for agent workflows. Omitting both can print the full secret. With a destination, CLI output can still contain a masked value.

`check-server.sh` accepts `--port` and `--json` and reports server and tunnel status. For request failures, check the exit code and report a short explanation without forwarding raw output.

| Exit | Meaning |
| --- | --- |
| 0 | Success |
| 1 | Invalid arguments, existing destination (`DESTINATION_EXISTS`), or CLI error |
| 2 | Missing dependency |
| 3 | Server startup timeout or crash |
| 4 | Request creation failed |

The polling CLI can also return a nonzero exit code for an expired or unavailable request.

## Direct CLI and agent handoffs

For workflows outside the scripts, the installed CLI provides `serve`, `request` and `serve-request`. Keep their output private. The `get` and `get-request` commands can retrieve a value and consume a one-time request. Leave retrieval to the running script when it is already polling.

For a separate agent-to-agent transfer, verify the destination and get the user's authorization for that specific transfer. Use `confidant fill "<approved-request-url>" --secret -` with private standard input. For human handoffs, the user fills the form.
