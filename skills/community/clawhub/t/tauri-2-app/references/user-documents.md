# User documents as files in a folder the user picks

For an app whose data is the user's own writing (notes, scripts, snippets, prompts): one Markdown file per document, in a folder that defaults to the OS Documents folder and can be changed in Settings. The examples use a script editor.

## Where the folder goes by default

- Use `app.path().document_dir()` joined with the product name (`Documents/<ProductName>`). That gives `C:\Users\<you>\Documents` on Windows, `~/Documents` on macOS and the XDG Documents folder on Linux. Don't hand-build the path from `HOME`. Windows users often have Documents redirected to OneDrive, and `document_dir()` follows that.
- Fall back to `app_data_dir()/Scripts` only when `document_dir()` fails.
- Keep settings, keys and caches in app data. Only the user's documents go to Documents.
- macOS: add `NSDocumentsFolderUsageDescription` to `Info.plist`. A sandboxed build or a fresh macOS will otherwise prompt with no explanation, or deny access.

## The store

- Keep one entry per file, holding the path, mtime and length, the parsed document, and any extra front-matter lines. Rescan on a timer (every 2 s is enough). Re-read only files whose mtime or length changed, and return the ids that changed so the engine can emit one event per id. A file watcher crate adds little over this and misbehaves on network and sync folders.
- The file name comes from the title, sanitized for every OS, not only the one you're on:
  - `:` becomes ` -`, and `/ \ |` become `-`.
  - Drop `< > " ? *` and control characters, and trailing dots and spaces.
  - Cap the name at about 120 characters.
  - Rename reserved names (`CON`, `PRN`, `AUX`, `NUL`, `COM1`-`COM9`, `LPT1`-`LPT9`), with or without an extension.
  - On a clash, add ` 2`, ` 3`, and so on.
- Front matter holds a stable `id:` and the exact `title:` as a JSON-quoted string, since the file name loses characters. Keep any other front-matter lines as they are. Other apps (Obsidian, iA Writer) add their own, and rewriting them loses the user's data.
- A dropped-in file has no front matter, so take its title from the file stem. If the stem no longer matches the stored title, the user renamed the file in Finder or Explorer: the stem wins. If two files carry the same `id:` (a copy-paste of a file), give the second a derived id, such as a hash of its file name, rather than letting it shadow the first.
- Read leniently: strip a UTF-8 BOM and turn CRLF into LF. Files from Windows editors and phones have both.
- Write atomically to `name.md.tmp`, then rename it over the target. A sync client or the rescan must never see a half-written file.
- When the title changes, rename the file first. Windows and macOS file systems ignore case, so a case-only rename (`intro.md` to `Intro.md`) has to compare names without case and must not be treated as a clash.
- Delete to the Recycle Bin or Trash with the `trash` crate. A user who deletes a document in an app expects to get it back. Tests construct the store with `use_trash = false`, so they don't fill the real Trash. On macOS, call it through `TrashContext` with `set_delete_method(DeleteMethod::NsFileManager)` (from `trash::macos::TrashContextExtMacos`), and put that in `platform/`. The crate's default scripts Finder through AppleScript, which needs an Automation permission (`NSAppleEventsUsageDescription`) the app doesn't otherwise want. Without it the delete fails or prompts unexpectedly. Prove it on a real Mac with an `#[ignore]` test that trashes a temp file (`cargo test -- --ignored trash`).

## Moving the folder

- Change the folder only through its own command (`set_scripts_folder`). A general `save_settings` must keep the previous value. Otherwise a stale settings object from the frontend, or an agent's settings tool, silently points the app somewhere else without moving any files.
- Moving away from a folder takes every Markdown file in it. So when the picked folder holds anything besides Markdown files and folders of Markdown files (other file types, or an empty subfolder, which is as likely a general folder's `Photos` as one of yours; ignore dotfiles, `desktop.ini`, `Thumbs.db`), treat it as a general folder such as Documents or a Dropbox root, and use a subfolder named after the app inside it. Otherwise a later "Use the default" would sweep the user's unrelated notes into the app's folder. An empty folder, or one holding only Markdown (in subfolders too), is used as it is.
- Refuse a new folder inside the current one, or around it: the copy would carry the documents into themselves. Compare canonical paths, and for a folder that doesn't exist yet, canonicalize its nearest existing parent and append the rest.
- Store `None` when the chosen folder equals the default, so the default keeps following the OS (a later OneDrive redirect, for example).
- Move the files in this order: create every subfolder (empty ones too) in the new folder, copy every file to the same relative place, remove the originals, remove the old subfolders deepest first with `remove_dir` (which only takes empty ones, so anything else in them stays), then rescan the new folder. If any copy fails, delete the copies already made and keep the old folder. Never leave the user's documents split across two folders.
- The picker runs in Rust: `tauri-plugin-dialog`'s `app.dialog().file().set_title(..).set_directory(current).set_parent(&main_window).blocking_pick_folder()` inside `spawn_blocking`, then `FilePath::into_path()`. The frontend just invokes `choose_scripts_folder` and gets the new folder back, so no `dialog:` permission goes into any capability file. Register the plugin with `.plugin(tauri_plugin_dialog::init())` all the same.
- Show the folder in Settings with Change…, Show in Explorer or Finder (wording per OS), and "Use the default" when the folder is custom. Show a warning when the folder doesn't exist (an unplugged drive). Also report the folder in the agent tools' script list, so an agent knows where the files are.

## Folders inside the folder

Users group documents (a video and its chapters, a project and its notes). Make groups real subfolders, so they show in Explorer or Finder and sync, and keep the order inside one in the front matter (`order: 2`).

- Scan recursively with a depth cap (8), skip hidden folders (`.git`, `.obsidian`) and links (`DirEntry::file_type().is_dir()` doesn't follow them, so a link loop can't recurse). Keep the list of folders, including empty ones, and report when it changed, so the frontend refreshes for a new or renamed folder even when no document changed.
- Represent a folder as a `/`-separated path from the root, `""` for the top level, on every OS. Build the real path by joining its parts. Match a folder from an agent or the UI without case, accept `\` too, sanitize new names like file names, and drop `.` and `..` parts so a path can't climb out of the root.
- A derived id for a file without front matter must hash its relative path on a clash, not only its name: `Intro.md` in two folders would otherwise share one id.
- Rename a document's file inside its own folder, not the root.
- Order: numbered documents first, then unnumbered ones by a natural sort ("Part 2" before "Part 10"). When a document joins a folder whose files were added by hand, number the existing ones first in their shown order, so the new one doesn't jump ahead of them. Rewriting `order:` isn't an edit: set the file's mtime back with `File::set_modified`, so "recently edited" ordering and the no-change rescan both hold.
- Folder rename and delete: rename the directory (a case-only rename too, comparing names without case), or send it to the Trash with the `trash` crate, which takes directories, then rescan under the same lock. The rescan finds the documents at their new paths by their front-matter ids. Return the ids that went away so the engine can unload one that's open elsewhere.
- Tree order in the UI: a plain string sort of the paths puts `Video 2` between `Video` and `Video/Cuts`, because a space sorts before `/`. Build the tree by walking each folder's children.
- HTML5 drag and drop in the webview (reordering, dragging into folders) needs `"dragDropEnabled": false` on that window in `tauri.conf.json`. With the default `true`, WebView2 on Windows gives drags to Tauri's native file-drop handling and the page never gets `dragover` or `drop`. Then add window `dragover` and `drop` listeners that `preventDefault()` when `dataTransfer.types` includes `"Files"`, or a file dropped anywhere else opens in the window. Taking file drops in the list (import into the folder dropped on) is then easy.
- **Files dropped or pasted into the page have no path**, so send their bytes: `invoke("add_file", bytes, { headers: { file: encodeURIComponent(name) } })` and read them from `tauri::ipc::Request` (`InvokeBody::Raw`). A header takes only ASCII, hence the encoding. Accept `InvokeBody::Json` with a list of numbers too: Tauri falls back to it when its fast channel is not available. Check the size in the page before reading the file and again in Rust, and clean the name in Rust. A paste goes to the files only when the clipboard holds no text, or copying a table cell would attach a picture of it.
- Keyboard and non-drag paths: Alt+↑/↓ to move an item within its folder (focus it again after the list refreshes, since React moving the node can drop focus), F2 to rename, and a folder picker in the document's header to move it.
- Test drags over CDP with synthetic events that share one `DataTransfer`: `new DragEvent("dragstart" | "dragover" | "drop", { dataTransfer, bubbles: true, cancelable: true, clientX, clientY })` on the source and target. React's handlers run as for a real drag.

## Migrating from a JSON store

- On first launch, if the old `scripts.json` exists, write each entry as a file and set each file's mtime from the entry's `updatedAt` with `File::set_modified` (std, Rust 1.75+), so "recently edited" ordering survives. Then rename the old file to `scripts.json.imported` rather than deleting it.
- Unit-test it: an old file goes in, the files come out, and a second launch doesn't import again.
- **Live testing touches real data.** Starting a dev build of the app on the developer's own machine runs the migration against their real app-data folder and writes into their real Documents folder. Back up `settings.json` and `scripts.json` first. Afterwards:
  - Restore both files and check them with `cmp`.
  - Delete `scripts.json.imported`.
  - Remove the Documents subfolder if it didn't exist before the test.
  - Tell the user about anything the test sent to the Recycle Bin.

## Driving the native folder dialog in an e2e run (Windows)

The dialog is an ordinary Win32 `#32770` window, owned by the Tauri window and titled with whatever `set_title` was given. CDP can't see it.

- Start the pick from CDP without awaiting it: `window.__fp = __TAURI_INTERNALS__.invoke('choose_scripts_folder')`. Then drive the dialog from PowerShell, and read the result later by racing `window.__fp` against a short timeout.
- Use plain user32 through `Add-Type`, not UIAutomation:
  - `FindWindow('#32770', '<title>')`.
  - `EnumChildWindows` to find the `Edit` that is a direct child of the dialog. That's the "Folder:" field.
  - `SendMessage(WM_SETTEXT)` with the full path, then `PostMessage(BM_CLICK)` on the `Button` titled `Select Folder`.
- Declare `SendMessage` with `CharSet=CharSet.Unicode`. Without it, the ANSI version receives the UTF-16 string and the field gets only its first letter. The dialog then shows a "Path does not exist" task dialog, with the same title and an `OK` button you have to dismiss.
- `AutomationElement.RootElement.FindAll(...)` across the whole desktop can hang for minutes in a busy session. Use `AutomationElement.FromHandle(hwnd)` only to read a message box's text (its `DirectUIHWND` text isn't visible to `GetWindowText`). `TreeScope` needs `Add-Type -AssemblyName UIAutomationTypes` as well as `UIAutomationClient`.
- `SendKeys` (Alt+D, then type the path) is unreliable: the dialog often isn't the foreground window, and the keys go to another app.
