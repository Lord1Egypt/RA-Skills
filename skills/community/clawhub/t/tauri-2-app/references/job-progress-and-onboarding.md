# Long jobs, progress and first-run onboarding

For apps whose Rust core runs long jobs (imports, analysis, AI calls, export) and that greet new users with a welcome flow.

## Progress lines are a contract

The core's progress callback stays a plain `&dyn Fn(&str)`, so a CLI, an MCP server and the app can share it. The lines it emits are a small, stable protocol:

- `[n/total] <item>: <detail>` for each item, e.g. `[3/9] report-03.pdf: indexed`.
- A stage line when a stage starts, e.g. `scanning 21 files` or `exporting 3 items`.
- **Every item reports, including those with nothing to do** (`already up to date`, `skipped`, `failed (…)`). Otherwise the count stops short of the total, and items show as queued for the whole run.
- Don't report items you won't process. Reopening unchanged data should report nothing, not "0 of 21".

The frontend parses lines in a pure module (`lib/progress.ts`). `start(job, now)` and `advance(state, line, now)` return `{ stages, done, total, item, detail, eta, finished }`. Unit-test them with the lines from a real run.

Each job kind has a stage list. When the core skips a stage that has nothing to do, mark it done as soon as the next stage starts. Show an ETA only once at least 2 items are done.

The job hook keeps the progress in a ref as well as in state, so the end of a run reads the last line synchronously:
- **Work that never started returns `null`:** for example, a file picker closed with Cancel. Show no "Done" for it.
- **A stopped job shows "Stopped",** not "Failed", and raises no error toast.

## Show it working

- **A floating progress card,** which the user can keep working behind. It holds:
  - the stage stepper;
  - a determinate bar with "3 of 9 · about 20 s left";
  - an indeterminate shimmer while a stage has no count;
  - the current item, with a thumbnail when the items are files;
  - Stop.

  It shows "Done" briefly, then leaves.
- **A 2 px bar under the toolbar** for the whole job.
- **Rows or tiles show their own state** (queued, working, done), from `progress.finished` and the job's targets.
- **Results land live.** While a stage writes results, refresh the view at most once a second. Refreshes then overlap, so give each request a number and apply only the newest answer:

  ```ts
  const asked = useRef(0);
  const refresh = useCallback(async () => {
    const n = ++asked.current;
    const view = await call<View>("refresh_view");
    if (n === asked.current) setView(view);
    return view;
  }, []);
  ```
- **Notices are toasts, not a status line.**
  - Toasts stack and keep their action buttons (Undo, Show).
  - Info toasts clear themselves; errors stay until dismissed.
  - A repeat of the same text replaces its earlier toast.

## Onboarding without bothering existing users

- **Settings get a version bump.** The migration counts anyone who already has recent items (or any other sign of past use) as onboarded, so the welcome flow only greets new users. Cover it with a test such as `old_settings_with_recents_count_as_onboarded`.
- **Keep the setup state `null` until it loads,** and render nothing for the flow until then, so a returning user never sees it flash.
- **The guided first run is one card at a time.** Each step is stored once (`guide: { opened, firstJob, exported }`). A pure `nextGuide(setup, state)` decides which card shows, and is unit-tested. The first real action finishes onboarding, even if the user skipped the flow.
- **Teach by doing the real thing.** Shotcraft's first start has the user take a real screenshot with the shortcut and paste it; the step moves on by itself when the picture arrives. Permission first (Mac only), "Start with the computer" last, Skip always there. Hold update windows and editors back until it is over.
- **Help & setup reopens the flow** by setting `onboarded = false` in the frontend only. Closing the flow saves it as finished again.

### Finding the user's projects and tools

- **Decide once whether to show the guide,** when the first data is there, and keep that in state. A guide shown "while the list is empty" ends in the middle as soon as another program adds the first item.
- **Look where the coding agents already wrote it down:** the keys of `projects` in `~/.claude.json` and `[projects.'…']` in `~/.codex/config.toml`, then folders with the usual names (`GitHub`, `code`, `projects`, …) below home and Documents. Take only the folder names from those files. Leave out network paths (they can wait a minute and ask for a password), temporary and hidden folders, Downloads, worktrees, and a home folder that is itself a repo.
- **One thread for each folder and one deadline for all,** in a helper process that can be ended. A sleeping drive then only loses its own folders.
- **Tick little.** On a whole computer, tick only what an agent worked in and what has recent commits. Everything else stays in the list, unticked.
- **Try the search on a real computer, read only, before calling it done.** Made-up folders missed two things: far too many ticked entries, and paths in lower case. `canonicalize` gives the right letter case on Windows but follows junctions, so correct each part from its parent's `read_dir`.
- **A tool that is installed but does not answer is a third state.** `--version` can run into its time limit on a busy computer. If the page ignores that error, the card says "Looking…" forever. Say that it does not answer, ask again every few seconds, and don't change the user's default tool meanwhile.
- **Installing happens in the maker's own installer in a terminal,** and the card looks again every few seconds and when the window gets the focus. Check it with a stand-in for the terminal, never with the real installer.
- **Let the helper that opens the app for checks skip the guide** when the data folder is new, so the other checks don't change.

## Save a choice when the user makes it

Write the user's picks (a provider, a model, a default target) to settings in their own command (`choose_provider`), called from the picker. Never save them as a side effect of a job. A job may run with an override, such as an "offline" toggle, and that override would then silently replace the user's choice. Jobs take the choice as an argument and leave settings alone.

Optimistic toggles update the UI first. If the save fails, reload the saved state from the backend, then rethrow so the caller shows the error. Never leave the UI showing a value that was never saved.

## State that must outlive a remount

A view keyed to force a reset (`<Editor key={epoch} />` after a reload) loses all its local state after every job. Choices the user expects to stick, like "apply to selected" vs "apply to all", live in the parent. Pass them down as `value` and `onChange`, and reset them only on purpose, for example when a different document or folder opens.

## Global shortcuts vs focused controls

A `window` keydown handler for single-key shortcuts takes keys away from whatever control has focus (Enter opens an item, arrows move, digits set a value). Skip it when the control owns the key:

```ts
function ownsKey(e: KeyboardEvent): boolean {
  const el = e.target instanceof Element ? e.target : null;
  if (document.querySelector("[data-popover]") || el?.closest("[role=menu], [role=dialog]")) return true;
  return (e.key === "Enter" || e.key === " ") && el?.closest("button, a, [role=menuitem], [role=switch], [role=radio]") != null;
}
```

Mark an open popover with `data-popover`. No shortcut applies while one is open, even if focus is still on its trigger. The keymap itself should already skip inputs and textareas.

## Checking it in the real app

Drive the release build over CDP; see [`updater-and-e2e.md`](updater-and-e2e.md).

- **Back up the app's settings file first,** because onboarding and guide state are written to it while you test. Restore it afterwards and compare the files byte for byte.
- **For a fresh first run, start from a missing settings file,** then walk every onboarding step.
- **Keep CDP scripts in files on Windows.** Windows mangles backslashes in a script passed as a command-line argument, so `"D:\\data\\…"` ends as an "Invalid Unicode escape" (`\u…`) syntax error. Match paths with a regex on their last segment.
- **Record, don't wait for one element.** Fast local jobs can start and finish between two polls. Record every progress-card and toast text in a loop, then assert on what was seen.
