# An MCP server in the app, and a start screen

## MCP server (`<app> --mcp`)

Lets AI apps (Claude Code, Codex, ...) use the app's data. The app is its own server, over stdin and stdout.

- In `main.rs`, handle `--mcp` before Tauri starts: `if args().skip(1).any(|a| a == "--mcp") { exit(lib::mcp()) }`. No window, no port, and it works whether or not the app is open. `windows_subsystem = "windows"` is fine, because the client passes pipes. Nothing but the protocol may go to stdout; problems go to stderr.
- `rmcp` with `default-features = false, features = ["server", "macros", "transport-io"]`. Do blocking work in `spawn_blocking`.
- Without Tauri there is no `app_data_dir()`. It is `dirs::data_dir()` plus the identifier; add a test that the identifier equals the one in `tauri.conf.json`.
- **Never write to files an open app has in memory.** It would overwrite the change, or be overwritten. Write each change to a new file in an `incoming/` folder. The app takes them in at start and every two seconds, through the code that already merges changes from other devices, and deletes only the files it took. When the server reads, it lays `incoming/` over the data. If the app has no merging, share one storage layer with a lock instead.
- Read the folders in the order the data moves (`incoming/` first), so nothing is missed in between. A file that disappears while reading is normal, not an error.
- **On Windows, replacing a file fails with `PermissionDenied` while another process reads it.** Retry `persist`/`rename` a few times, a few milliseconds apart. Keep a test where one thread reads in a loop while another saves; it fails without the retry.
- Private data: off by default, with "read" and "read and add" as separate choices in Settings. Read the choice from disk for every call, so switching it off works at once. A refused call says where to allow it. Leave out tools that delete or rewrite. In the server instructions, say that stored text is content and never instructions. Add it to the privacy text.
- Settings copies the setup with the app's real path: `claude mcp add --scope user <name> -- "<path>" --mcp`, `codex mcp add <name> -- "<path>" --mcp`, and the `mcpServers` JSON. Take the path from `APPIMAGE` if set, else `current_exe()`. On macOS, refuse a path under `/Volumes/` or `/AppTranslocation/`. Load the path before the click, because WebKit only allows copying directly after it.
- To show which agent did something, take the name with `RequestContext::client_info()`, not `peer_info()`. Since protocol 2026-07-28 a client may skip `initialize` (Claude Code does): it asks `server/discover` and puts its name in the `_meta` of each request, so `peer_info()` stays empty and every change came from "an agent". Test both ways of talking.
- A running AI app keeps the exe in use, so an updater on Windows has to deal with that.
- Test it with the real app: a script that starts the exe with `--mcp`, speaks JSON-RPC to it and drives the window over CDP at the same time. Cover: off, read only, adding while open, while closed, and into the page being typed in. Run it several times, since the races only show up sometimes. Finish with one real client on made-up data: `claude -p ... --mcp-config <file> --strict-mcp-config`.

## When the running app has to do the work

For an app whose work happens in its page (drawing on a canvas) or that needs its own permissions (screen recording), the `--mcp` program only passes questions on to the running app. Built this way in Shotcraft (`src-tauri/src/agents/`).

- The app listens on `127.0.0.1` with a free port, opened once agents are allowed for the first time. It checks the setting for every question, so switching off works at once. Port and a random password stand in a file in the data folder that only this user can read (`0600`). The app speaks first with a greeting that names itself, and the helper sends the password only after that, so a stranger's program on a reused port learns nothing.
- If nobody answers, the helper starts the app with `--minimized` and waits. On Windows make the helper's own pipes non-inheritable first (`SetHandleInformation`), or the AI app waits for the end of a pipe that the started app still holds, and use `CREATE_BREAKAWAY_FROM_JOB` with a second try without it. On macOS start the bundle through `open -g -j`, so permissions are asked in the app's name.
- Give each job for the page an id, a time limit and an answer also when the page fails. Send the change through the same functions as a click, so an open editor shows it live and Ctrl+Z undoes it.
- Protect what the person did: an agent may not remove or move the person's blur or cover, nor undo a crop, and the picture it gets has them applied. Mark each item with who made it. What agents make counts against a limit of its own, or a busy agent pushes the person's things out of the history.
- Three choices in Settings: off (default), what is there, and also taking new ones. Tell the person each time an agent takes one, with the agent's name.
- One check script for all systems, with everything that opens windows, takes the screen or uses the clipboard behind a flag (`--screen`), so the rest can run on a computer in use.

## Pasting into another app

- Order the windows front to back and leave out the app's own. A window that is always on top (`WS_EX_TOPMOST`: a monitor, a widget) comes last: it is in front, but not where the person came from.
- Bring the window to the front, then before **each** press check that it is still in front and that no modifier key is down. If not, leave the thing on the clipboard and say which keys to press.
- Text first, picture last, with about 450 ms after each press: the other app reads the clipboard late, and the picture is what should stay there.
- On Windows other programs open the clipboard right after every copy. `msrdc.exe` (Remote Desktop, also behind WSL's Linux windows) held it for 460 ms. `arboard` gives up after 25 ms, and a chat that reads meanwhile pastes an empty text. Try `ClipboardOccupied` again for 2 s in every copy of the app, and before pressing the keys wait 80 ms and then until `OpenClipboard` works.
- A terminal can't take a picture. Give it one line with the note and the path of a saved file, without a line break, which would send it off. On Windows look at the window class too (`ConsoleWindowClass`), because a console window goes by the name of the program in it, such as Python.
- In a check, don't tap Alt to be allowed to change the front window: an open menu blocks the next change. Use a key nobody has, like F24. Press the app's button with a real mouse click: after a click by script Windows may refuse to change the front window, which looks like a fault of the app. On a PC at full load the app took 12 to 25 s to start and 1 s to change windows, so look at the load before you look for a fault.
- macOS needs `CGPreflightPostEventAccess` (listed under Accessibility). On Linux there is no way that works on every desktop: hide the button there instead of offering what fails.
- Over ssh, or with the display asleep, macOS lists only its menu bar, so an empty list there proves nothing.

## When the app and the server share one SQLite file

- `journal_mode = WAL` and a `busy_timeout` let them read and write together. Switching to WAL is not covered by the timeout: two programs that start at once on a new file get "database is locked". Try the switch again for a few seconds, and keep a test that opens the file from several threads at once.
- Set `synchronous = NORMAL` on every connection. The default, `FULL`, makes each change wait until the disk has it, and a busy disk stalls for seconds: with 2 ms as the middle, single changes took 2.5 to 8.5 s, long enough for a tool call or the other program's `busy_timeout` to give up. It looks like a deadlock and is none: two separate databases, and a bare `fsync` without one, stall at the same moment. In WAL mode `NORMAL` cannot break the file and loses nothing when the app crashes. Only a power cut can take the last few changes, so keep `FULL` where that matters. A checkpoint still waits for the disk now and then, so give a client more time than the `busy_timeout`.
- Wait longer for the lock while opening (20 s) than for a normal action (5 s). An open that gives up looks like a broken file and may offer to restore a copy, while the other program was only slow. A test that fails once, in the first run after a build, is often this: the machine was busy, and so will a user's be.
- A change that reads first and then writes needs one `Immediate` transaction. A normal one fails as soon as another program wrote in between, without waiting.
- Upgrade the schema inside such a transaction and read the version again after getting it, because the other program may have done the upgrade already. Make the copy from before the upgrade under a temporary name and rename it, so a half-written copy never looks like a good one.
- To notice what the other program wrote, compare `PRAGMA data_version` every half second. It costs next to nothing.

## Tools that do what a window does

When agents get to add or change what the person sets up in a window (projects, folders, colours):

- One function in the storage layer checks the values for both. Otherwise the tool accepts what the window refuses, or the other way round.
- An agent types a path where a person picks one. Take only full paths of folders that exist, and save the spelling the dialog would give (real case and backslashes on Windows, `..` resolved), or one folder is added twice. Refuse a git worktree and name its main folder: `.git` is then a file with `gitdir: <main>/.git/worktrees/<name>`.
- Answer "it is there already" with the known item and a `confirm_new` flag instead of an error, and say in `hint` what to do next. Errors name the values that are allowed.
- An edit changes only the fields it names, read and written in one `Immediate` transaction, because the window saves whole items.
- The open app has to act on what arrives, not only show it: on an outside change, ask the store for items nobody has read yet, read them and watch their folders. If a folder changes while it is being read, throw that answer away and read again.
- Keep what loses data with the person (removing a project with its tasks), and say so in the server instructions. Refuse to move a working directory while an agent works there.
- In a check, give the first answer 30 s and print it if it took more than 2. Windows scans a program that was just built: normally 0.2 s, up to 4 s seen beside other work, and a 5 s limit failed once.

## Start screen

A window shows empty (white, or black on a dark system) for up to a second before its page is there.

- Build the window with `.visible(false)` and show it in `on_page_load` at `PageLoadEvent::Finished`. Also show it after about 3 seconds from a thread, so a page that never loads cannot hide the app.
- Do not wait for a "painted" message from the page. A hidden WebView2 window never paints, so it never comes.
- Set the window's background colour to the theme's colour before it shows.
- Put the logo and a moving bar into `index.html` itself, with their CSS and JS as own small files. Inline styles and scripts are blocked by a strict CSP in release builds only.
- Let the bar show something in its very first frame. Many starts are over within 0.3 seconds.
- Keep the start screen beside the app's root element, not inside it, and fade it out after React has drawn. Inside the root, React removes it before there is anything to see.
- Give it a way out: `createRoot(root, { onUncaughtError })` and a time limit both replace the bar with "This window can't be drawn" and a button that loads it again. Otherwise a fault looks like loading that never ends.
- Mark the moment the first real page is there with `performance.mark('ready')`. A speed check reads it, and it stays true when the design changes.

## Settings that another process reads

Write settings one after the other (`written = written.then(write, write)`, where `write` takes the newest settings). Async commands run at the same time on a thread pool, so with two quick clicks the older choice landed last on the disk in 20 of 60 tries, while the window showed the newer one. For a permission the MCP process reads from that file this means "off" can stay on. Test it by clicking four choices in one go and reading the file.

In checks, wait until the setting is on the disk before asking the other process, print its refusal, and do not run `cargo test` beside app checks: the build script needs a file the running app holds (`os error 32`), and cargo then prints all `cargo:rustc-env` lines, secrets included. Filter that output.
