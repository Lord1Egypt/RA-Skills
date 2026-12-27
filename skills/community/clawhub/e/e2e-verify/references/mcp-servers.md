# Verifying an MCP server end to end with a real client

A real client shows what protocol-level tests miss: how a model reads the tool descriptions, which tools it calls in
which order, and what it does when a call fails.

## Run it headless

- **Claude Code:** `claude -p "<task>" --mcp-config mcp.json --strict-mcp-config --allowedTools "mcp__<server>"
  --output-format stream-json --verbose`. `--strict-mcp-config` keeps the user's other servers out of the run.
  Over ssh on a Mac it fails with "Not logged in", because the sign-in lives in the login keychain, which ssh sessions
  can't unlock. Use another client there, or run it in the GUI session.
- **Codex:** `codex exec --json --skip-git-repo-check -C <scratch> -c mcp_servers.<name>.command="<abs path>"
  -c mcp_servers.<name>.tool_timeout_sec=1200 "<task>"`. The default tool timeout is about 60 s, too short for tools
  that call a model.
  - With `approval_policy="never"`, every MCP call is refused ("MCP tool call requires approval"), and the model then
    works around the server by reading its source, running the CLI or writing its own stdio client. That proves nothing
    about the server.
  - The workspace sandbox also confines the server it spawns, so a tool that runs another CLI (a nested `codex`)
    is blocked. Run in a scratch folder with `--dangerously-bypass-approvals-and-sandbox`, and say in the prompt
    "do all of it through the <server> MCP tools; don't run shell commands or read the source".

## Judge the trace, not the final message

Parse the JSON stream and list each tool call with its arguments and a short result. Check:

- that the order of calls matches what the server's instructions and `next_steps` suggest;
- errors and retries. A call that succeeded only after a retry with different arguments is a finding, for example a
  relative `dest` resolved against the server's working directory instead of the folder argument;
- the files on disk, not the model's summary of them.

Write each bug as a stdio test that starts the server binary, so it can't come back.
