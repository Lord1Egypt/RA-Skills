# An AI chat that edits the user's document through their own CLI

A chat panel beside an editor that runs the Claude Code or Codex CLI the user already has installed and signed in to, so it bills their subscription and needs no API key in the app. The CLI edits a private copy of the document and the app syncs those edits back.

## Off by default, opt in from Settings

A setting (`assistantEnabled: false` by default) gates the whole feature: the header button, provider detection (it runs each CLI's `--version`, so don't do it until the feature is on), and the backend `send` command, which refuses when it's off. Nothing spawns until the user sends a message. Persist the default provider (`"auto"` or an id) and a model per provider, and sanitize an unknown provider back to `"auto"` on load.

## Finding the CLI (Rust, in a pure function with a fake file system)

`locate(provider, machine, exists)` takes the OS, home, PATH dirs, `%APPDATA%` and an `exists` closure, so it's fully unit-testable.

- Native installers first: `~/.local/bin/claude(.exe)`, `~/.local/bin/codex`. Then `/opt/homebrew/bin`, `/usr/local/bin`, then PATH. A GUI app launched from the Dock or Finder has a minimal PATH, so add those folders to the child's PATH too. Fixed folders aren't enough when the CLI is an npm script (`#!/usr/bin/env node`) and `node` comes from nvm; see [the login-shell PATH anti-pattern](anti-patterns.md#finding-user-clis-with-the-inherited-path-on-macos).
- Windows npm installs are `.cmd` shims, which `Command::new` can't run without `cmd /c` (and its quoting bugs). Resolve the shim to what it runs: Codex's vendored `codex.exe` under `node_modules\@openai\codex\node_modules\@openai\codex-win32-<arch>\vendor\<triple>\bin\`, Claude's `bin\claude.exe` or `node cli.js`. A shim whose target is missing doesn't count.
- `Path::join` follows the host OS, so tests with Windows paths must be `#[cfg(windows)]`, or they fail on the Mac CI even though the code only runs on Windows.
- Model lists: Claude takes aliases (`fable`, `opus`, `sonnet`, `haiku`, "" for its default). Codex keeps its list in `~/.codex/models_cache.json` (`models[]` with `slug`, `display_name`, `visibility == "list"`).

## One turn

1. Write the document to `app_data/assistant/work/<id>/script.md` and the standing instructions to a file next to it. The CLI's working folder is that work dir.
2. Spawn with the prompt on stdin, the API-key variables (`ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`, `OPENAI_API_KEY`, `CODEX_API_KEY`) removed so it uses the sign-in, `CREATE_NO_WINDOW` on Windows, and `process_group(0)` on Unix so Stop can kill the whole tree (`taskkill /T /F`, `kill -TERM -pid`). Keep the child setup in `platform/`.
3. Claude: `-p --output-format stream-json --verbose --include-partial-messages --settings {"disableAllHooks":true} --strict-mcp-config --permission-mode acceptEdits --append-system-prompt-file <file> --allowedTools Read Glob Grep … [--resume id] [--model m]`. Hooks off because a user's Stop or SessionStart hook can hijack or hang `-p`; MCP off because the turn only needs the file and start-up is faster. `acceptEdits` approves edits inside the working folder only.
4. Codex: `exec [resume <id>] --json --skip-git-repo-check -c sandbox_mode="workspace-write" … [-m model] -`. It has no system-prompt flag, so put the instructions in an `<instructions>` block at the top of a session's first prompt.
5. A sync thread polls the work file (every 400 ms) and writes changes into the real document through the normal update path, so the editor and any other views update live. Keep the body from before the turn as the undo snapshot.
6. Parse stdout line by line into events (session id, thinking, text deltas, whole text blocks, tool starts and ends, result). Build the reply as ordered parts (`text` / `tools`) so steps show where they happened. Throttle UI emits for text deltas (60 ms).
7. Codex wraps every command in a shell: `/bin/zsh -lc '…'` on macOS, `"C:\…\pwsh.exe" -Command "…"` on Windows (a quoted path), and the command may come as a string or an argument array. Unwrap all of these before showing "Running …", or the step list shows the user's home path.
8. Finish: settle running steps, strip the `<next>` block into suggestions, save the CLI session id per provider (clear it when a resume fails), set the undo snapshot when the document changed, emit the whole chat.

## Prompt rules

- Tell it the file is the only thing it may edit and that saving it is how it changes the document; ask for small targeted edits that keep the user's wording, then one or two lines on what changed.
- Selected text goes in `<context>` blocks labelled with where it came from (the section title), apart from what the user typed.
- Ask for 2–3 next requests in a `<next>` block at the end and show them as chips (Tab picks the first). While a reply streams, hide a `<next>` block that has started arriving, including a partial `<ne` tag.
- When the user switches provider mid-chat, the new one's first turn gets a short recap of the earlier messages.

## UI

- Right panel (~360 px) with New chat and close. User bubbles right-aligned in the accent tint; assistant replies with a "Claude · Haiku" label, Markdown, and an "Edited" badge.
- Tool steps as a dotted list: green dot done, spinner running, red ✕ failed; consecutive identical steps collapse to "×N"; subagent steps fold away.
- Live status line: spinner, shimmering phase text ("Thinking…", the current tool), elapsed seconds, Stop with an Esc hint. Blinking cursor on streaming text. Respect `prefers-reduced-motion`.
- The document is read-only while a reply runs (switch the editor to its preview, show a banner with Stop), and the composer flushes unsaved typing before sending so the CLI edits the latest text.
- Undo bar after an edit. Composer: attachment chip for the selection (dismissible), auto-growing textarea, Enter sends, Shift+Enter newline, provider and model selects, the account it runs on, a round send/stop button.
- Render replies with a small Markdown parser that returns a tree, never HTML. Links open only for `http`, `https` and `mailto`, through a backend command that checks the scheme again.
- Empty state with starter requests; a "No AI CLI found" state with install commands and Check again.

## Verifying

Run a real short turn with each provider (a cheap model), Stop one mid-reply, and Undo one, in the running app over CDP. CDP's `setSelectionRange` doesn't fire React's `onSelect`; dispatch a `keyup` on the textarea after setting the selection.

## Working with another app through its command

For a tool that is an app of its own with a command next to it (it starts agents, lists them, sends them text):

- Read its source at a release tag, not only its documentation, and write down every command you use with the exact answer. Check that the program found is really that tool: short names are taken by others too.
- **Look up its own permission default.** A tool can let its agents run everything without asking while your app never passes such an option. If your app can't change that from outside, say so where the person chooses the tool.
- Names of terminals and windows can end with the tool. Keep an id that stays (pane, session, folder) and look the rest up again before you send.
- A long text on a command line has a limit (32,767 characters on Windows, quotes count twice). Put a longer one in a file and send its path.
- "Not running" is an answer, not a failure: a queue waits and says why, running work is not given up.
- Build against a stand-in that answers like the command, then **try every command once on the real one**. If its maker has a server or headless build, compare its checksum and run it in a container without network. The agent in it can be a script of 50 lines that calls the hooks the tool installed and writes the transcript file, so no account is needed.
