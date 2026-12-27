# Staying fast with thousands of files

Measured in an app that keeps one JSON file per entry: 10,000 entries, 29 MB. From click to first page went from 2.4 s to 0.85 s, and every view from up to 250 ms to under 30 ms.

## Measure first, in the real app

- Generate a big, seeded data set (the same every run) and open the real build on it. Time each action from the input to the picture: `requestAnimationFrame(() => setTimeout(done))` after it.
- For scrolling and typing, measure the longest time the page could not answer (a `MessageChannel` that keeps posting to itself), not an average.
- `Emulation.setCPUThrottlingRate` with rate 4 over CDP shows what a slow laptop feels. Limits per step make it a check that fails when something gets slow again.
- `tauri build --debug --no-bundle` has the production page inside and still honours debug-only test folders, so no dev server is needed.
- Print how busy the processor was next to the times, and take the middle of several tries. Between starts let the app quit by itself; a killed WebView2 makes the next start slow.
- Hard links stand in for thousands of photos, but NTFS allows about 1,000 names per file: write a fresh copy now and then.

## Starting

- Start reading in a thread in `setup`, before the page exists, and let the first command join that thread. The webview needs a few hundred milliseconds anyway.
- Read many small files with a few threads (8 is plenty). One after another, it is mostly waiting.
- Return the texts as raw bytes: `tauri::ipc::Response::new(bytes)`, joined with a zero byte, split in the page. JSON inside JSON is escaped, parsed and copied again.
- A full schema (zod) on every file was half of the loading time. A hand-written check that only ever says yes when the schema would, with the schema as the fallback, keeps the rules. Prove it with a test that spoils thousands of entries and compares both.

## In the page

- Items that never change in place can carry what was worked out for them in a `WeakMap` (labels, search text). Fill it in slices of about 8 ms once the app is quiet.
- Searching letter by letter: look only among the last results while the new query starts with the old one.
- Rows that can change their group (a favorite that moves to the top) belong in one keyed list, with the headings as keyed items between them. With one list per group React makes a new row, and the button that was just pressed loses the focus.
- `memo` on rows and views needs stable callbacks; `content-visibility: auto` for long lists.
- Keep the state of a text field in its own small component. An "add" field whose text lived in the component that also draws the list was slow to type in with 5,000 items, because every letter drew the list again. Show about 100 items and a "Show more" button as well.
- `Intl` objects are expensive to make and cheap to use: keep them. `localeCompare` with options makes one per call.
- `useEffect(() => box.scrollTo(0, 0), [x])` returns the result of `scrollTo`. Newer browsers return a promise there, React takes it for a cleanup, and the page dies when the view closes. Use braces.

- Data that arrives again every few seconds: let the backend stamp each part (projects, tasks, sessions) and send only parts whose stamp changed. In the page keep the old object for every item that is still equal, so `memo` rows stay untouched. An agent that reports each step then costs one row, not the whole list.
- Put actions into a context whose value never changes, apart from the data, and memo the shell. Otherwise every step redraws the sidebar.
- Opening a long page: draw what is in view first and the rest right after it with `useDeferredValue(full, firstRows)`.
- A loop that asks at intervals must not be able to end up with a pause of zero. Write the pause as a number with a lower limit and test it, or one odd state uses a whole processor core.

## A second process that reads the same files (MCP server)

- Remember what was made of each file by path, modified time and size, and read only changed files again. Do not trust files younger than a few seconds: two writes can carry the same time.
- Let go of all that after a quiet minute, and measure it (`tasklist /FI "PID eq ..."`). 10,000 parsed entries took 180 MB, and AI apps keep their servers running all day.
- Writing a growing memory file after every batch makes a long sync quadratic. Write it every few seconds and only when it changed.

## In the backend

- Take items off the list under the lock, then delete their files without it. Deleting 500 folders under the lock made every other command wait 230 ms; now it is 7 ms. Put back what could not be deleted, but treat "not found" as deleted.
- Commands that are not `async` run on the thread that moves the window. Any of them that takes a lock makes the window stand still while someone else holds it.
- An error boundary at the root: without it one mistake while drawing leaves an empty window until the app is started again.
