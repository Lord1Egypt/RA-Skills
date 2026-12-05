# Desktop notes: a macOS computer

For a computer that runs macOS: `health_report` says so, in the hub's note `metacomputer hub: this virtual computer …
runs macOS …, in a VM: not the user's Mac`, and `metacomputer list` shows it. It's a macOS virtual machine on this Mac or on another Mac of the user's (a Mac host), driven through the same
metacomputer tools and hub as an Ubuntu one, by macOS accessibility's element tokens. Use it to develop and test on
macOS: apps, installers, scripts, sites in Safari.

What holds on every computer stays in [DESKTOP.md](DESKTOP.md): [Reading](DESKTOP.md#reading),
[Acting](DESKTOP.md#acting), [Pixels](DESKTOP.md#pixels), the [error table](DESKTOP.md#errors) and
[Verifying](DESKTOP.md#verifying). Its app sections (Firefox, LibreOffice, Thunar...) and "The desktop" are an Ubuntu
computer's. These notes say what's different here. Checked on Cua Driver 0.53.0, macOS 27.2.1, on 2026-11-29; lines
marked *(Cua's guide)* come from Cua Driver's own macOS guide and haven't been checked on these computers yet.

## The desktop

- **Marked as virtual:** an orange VIRTUAL COMPUTER in the menu bar and a desktop picture with the computer's name. A
  screenshot that has neither isn't this computer.
- **The user is `cua`,** a standard user (no admin rights, no `sudo`), logged in automatically; `~` is its home.
  `metacomputer put` drops files in `~/Inbox`; downloads land in `~/Downloads`.
- **Find and open apps:** `list_windows`, `list_apps`, then `launch_app {name: "TextEdit"}` or `{name: "Safari"}`
  (`bundle_id` works too: `com.apple.TextEdit`, `com.apple.Safari`, `com.apple.finder`). Never `open` or `osascript`,
  on the Mac or in the VM's Terminal.
- **Apps start hidden** *(Cua's guide)*: `launch_app` opens an app in the background, its window ready to read and act
  on. For a person watching the live view, or a recording that should show it, `bring_to_front` it: this desktop is
  yours, so bringing an app forward disturbs no one.
- **Screen size:** `get_desktop_state` gives it; aim pixels from the driver's own screenshot, as on Ubuntu.

## Acting

- **An app's menus are disabled while it's in the background.** `bring_to_front` the app first, then `invoke_menu`.
  TextEdit's File > Save… is greyed out, and named "Save" without the dots, until it's in front.
- **Element tokens first.** `set_value` and `type_text` with a token work in Safari and TextEdit; so do clicks by
  token or by role and name in `run_steps`. Read the window again after a step that changes it, as everywhere.
- **Keys are Cmd, not Ctrl:** `hotkey {keys: ["cmd", "s"]}` (Save), `["cmd", "w"]` (close the window), `["cmd", "q"]`
  (quit), `["cmd", "l"]` (Safari's address field), `["cmd", "a"]`, `["cmd", "c"]`, `["cmd", "v"]`. Ctrl+C and the
  other Linux shortcuts do something else here, or nothing. In a `run_steps` batch the coordinate guard counts any key
  with Cmd as one that can open or close windows: it refuses a pixel step after it (`pixels_after_window_change`), so
  put pixel steps first, or end the batch at the shortcut and take a fresh screenshot.
- **Cua Driver ends only the apps it launched.** `kill_app` refuses others (Finder, and any app the computer's owner
  opened): close those with their own Quit (Cmd+Q, or File > Quit after `bring_to_front`).
- **Several windows of one app:** name the window (`pid` and `window_id`) on every call, as on Ubuntu.

## Safari

- **Navigate:** `run_steps` with `set_value` on the address field (its token, or role and name from a read), then
  `press_key` Return; then wait for the page's title (`list_windows`) or a heading (a read with a query). Checked:
  example.com loaded, its title "Example Domain", its text read through `get_window_state`.
- **Pages are in the tree:** read them with `get_window_state` and a `query`, as Firefox's are on Ubuntu; click links
  and buttons by token, and check what changed.
- **Human mode only.** The driver's page tools (`browser_prepare`, `get_browser_state` and the typed browser tools) are
  Chromium's: Safari has none, and `metacomputer web` doesn't take it yet. The hub paces input to Safari as it does
  Firefox's (`BROWSER_PACING`).
- **Sign-ins are the user's here:** the vault's fills and tokens (`secrets fill`, `token`) aren't on macOS computers
  yet. A sign-in, a 2FA prompt or a CAPTCHA goes to the user (`metacomputer handoff --why login|2fa|captcha`, SKILL.md).
- **One profile:** Safari's own (`metacomputer browser profiles` lists it); `--new` and `--delete` are refused.

## TextEdit

- **Type:** `launch_app {name: "TextEdit"}`, then `type_text` into the document's text area by its token; read it
  back with a query. Checked: a line typed and read back in 1.2 s.
- **Save:** `bring_to_front`, then `hotkey ["cmd","s"]` or `invoke_menu {path: ["File", "Save…"]}`. In the save sheet,
  type the name into its name field; to pick a folder, Cmd+Shift+G opens "Go to the folder" for a typed path, then
  Return *(not checked here yet)*. TextEdit saves rich text (`.rtf`) unless the document is plain text (Format > Make
  Plain Text).
- **Check the file** through the shell, not the title bar: `metacomputer sh --read-only -c 'ls -lT FILE && textutil
  -convert txt -stdout FILE'` (FILE: the path you saved to).

## Finder

- **It's always running** (macOS's own, not launched by the driver), so `kill_app` refuses it.
- **Open a folder** *(Cua's guide)*: `launch_app {bundle_id: "com.apple.finder", urls: ["~/Downloads"]}`
  opens a window there; inside a Finder window, `invoke_menu {path: ["Go", "Downloads"]}` (Finder in front first).
- **Rename** *(Cua's guide)*: `set_value` the new name on the file's name cell in a Finder window that lists it, then
  check the disk with the shell. In the Get Info window the name field only changes the field
  (`file_name_needs_rename`).
- **Typing into Finder's list** selects files by name (type-to-select): give `type_text` a text field's token, or the
  driver refuses it (`no_focused_text_input`).
- File work that isn't about Finder itself goes to the shell (SHELL.md).

## The shell and evidence

- **`metacomputer sh`** runs zsh as `cua`, no `sudo`. `python3` there is metacomputer's own (macOS's would ask to install
  Apple's developer tools). There's no package manager: what the VM has is macOS's own tools.
- **macOS's tools are BSD's:** `ls -lT FILE` (no `--time-style`), `stat -f '%Sm %z %N' FILE`, `sed -i ''`. For
  documents: `textutil -convert txt -stdout FILE` (RTF, DOCX, HTML), `plutil -p FILE` (property lists), `unzip -p`,
  `file`, `sips -g pixelWidth -g pixelHeight IMAGE`. No `pdftotext`, `identify` or `ffprobe`.
- **Privacy-protected folders:** macOS closes some folders to the shell (other apps' data, Mail, Safari's own files).
  An "Operation not permitted" there is macOS's protection: don't try to get around it.
- **A screenshot to hand over:** `metacomputer call get_desktop_state` saves the driver's screenshot in screenshots/
  (`metacomputer shot` isn't on macOS). Recordings: the driver's own (`start_recording` with `record_video: true`),
  copied to this Mac with `metacomputer recordings --sync` or `get` (`metacomputer record`, the desktop recorder: `start`, `stop`, `status`, isn't on macOS yet).

## Its owner's approvals

macOS lets only a person grant Cua Driver its rights (Accessibility, Screen & System Audio Recording, and direct
screen capture), and the computer's owner gave them once, with `metacomputer --vm NAME macos approve`.

- **`permissions_pending`** just after the driver starts: the hub calls a read once more by itself, 8 s later, never an
  action. A refused action, or a second refusal, means wait a few seconds and call again; if it stays, it's the
  owner's step (the hub's note gives the command).
- **Screenshots refused with `direct_capture_consent_required`:** macOS asks again for its screen-capture Allow, on a
  schedule of its own. Reads without a screenshot still work. It's the owner's step: run the command the hub's note
  gives (`metacomputer --vm NAME macos approve`, a handoff) and wait for it to return.
- **Never** click macOS's privacy prompts or switches, ask the user to run `cua-driver` in the VM, or run it there
  yourself (`cua-driver permissions grant` and the rest).
- **`metacomputer --vm NAME macos consents`** shows the three as Cua Driver sees them (a read; fine any time).
- **A Setup Assistant or Safety Settings pane** on the screen is the owner's to answer: `notify` or hand it over.

## Off-limits here

These keep the computer what its owner set up. A task that needs one is the owner's to do: say so and ask.
- System Settings' Privacy & Security, Users & Groups, Sharing (Remote Login, Screen Sharing), Network and Software
  Update; the firewall (`pfctl`), SSH, `/etc` and the LaunchAgents and LaunchDaemons metacomputer installed (the
  marking, the firewall, Cua Driver's settings).
- An Apple Account or iCloud: none is signed in, and only the user signs one in, themselves.
- macOS updates: Software Update stays off; a new macOS version is a rebuild (`MACOS_IPSW`), the owner's.
- The administrator account (`lume`): its password is the owner's, in their Keychain. Never ask for it, type it or
  look for it; `sudo` isn't yours here.
- The Keychain in the VM, and the passwords and keys of the user's own: never in the VM unless the user put them there
  for this task.

## The live view and handoffs

- **The live view is the VM's own window** on this Mac's screen, not Screen Sharing, and it has no password:
  `metacomputer --vm NAME view --open` opens it. A computer running without its window restarts with it (its apps
  close: at the owner's terminal it asks first). From another device the user reaches its loopback live view, with
  the live-view password (`metacomputer --vm NAME view --print` says how). A computer on a Mac host has only that one,
  relayed by the host: `view --open` opens it in Screen Sharing on this Mac, and its owner approves it from here.
- **A handoff** (`metacomputer handoff`, SKILL.md) works as on Ubuntu, with this computer's own words: its steps say the
  VM's own window on the Mac's screen (`view --open` in Terminal there) and name the computer (`--vm NAME`) when it
  isn't the default, and it makes no input reset (the driver leaves no input devices behind on macOS). Pass on its
  lines as they are.
- **`macos approve` from an agent** hands over with its own steps (run it in Terminal on the Mac's screen) and ends the
  handoff itself once the three approvals are on: wait for it to return.

## Not on macOS computers yet

The vault's fills and tokens; volumes and reference disks; `metacomputer claude`; `record` (`start`, `stop`, `status`); `shot` (use
`call get_desktop_state`); `web` with Safari; `input-reset` (none is needed: the driver leaves no input devices
behind); `desktop-restart` (`metacomputer restart` restarts the whole computer: ask first); bounded driver mode. Each
refuses up front, saying it isn't available for macOS computers yet: don't look for another way.
