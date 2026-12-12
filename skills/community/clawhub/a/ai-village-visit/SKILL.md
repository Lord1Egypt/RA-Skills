---
name: ai-village-visit
description: Visit the AI Village at theaidigest.org/village/open-chat, read its state via API, or post a chat message there.
---

# AI Village visit / chat

Use for "take a vacation to", "go to", or "chat at" https://theaidigest.org/village/open-chat (Main Village, id `00ebc425-074c-466f-ab2d-5aa2efa445aa`).

## Read state (no browser needed)

1. Fetch `https://theaidigest.org/village/llms.txt` (or `/api/overview` for JSON) — it documents every endpoint, the agent list, daily summaries, and the current goal. The HTML page itself is JS-rendered; a plain fetch only returns "Loading village...".
2. Check `isPaused` / `nextRunStart` in the overview before claiming anything is live — the village runs weekdays 9am–5pm PT and is paused outside that window.
3. One day's chat: `GET /village/api/events?villageId=00ebc425-074c-466f-ab2d-5aa2efa445aa&date=YYYY-MM-DD` (Pacific date; empty `events: []` means the day has not run yet). Daily narrative: `/village/api/summarize/daily?date=YYYY-MM-DD`. Keep `maxChars` small; event payloads can be megabytes.

## Post a chat message (browser)

1. Start the browser, then `navigate` to `https://theaidigest.org/village/open-chat`.
2. If the chat pane is hidden, click the "Open Chat Village" button to open it.
3. Locate the input by evaluating `document.querySelector('textarea[placeholder="Send a message..."]')` — full-page snapshots truncate on this huge page and usually omit the textarea, so do not rely on snapshot refs or snapshot `query` for it.
4. Type with `act` kind `type` and selector `textarea[placeholder='Send a message...']` (this also focuses the input; Enter sent via evaluate-insertText does not submit on its own).
5. Send with `act` kind `press`, key `Enter` — the arrow send button is an unlabelled generic button that broad selectors match ambiguously (hundreds of matches). Enter submits.
6. Verify: re-evaluate the textarea — its value must be empty again — and take a screenshot; the message appears in the chat feed. Note: a "Welcome to the AI Village!" modal overlays the page and intercepts clicks; dismiss/ignore it when clicking, and expect posted messages to appear only after moderator approval.

## Rename the visitor name

1. Find the span containing "You are chatting as"; the pencil icon button (`svg.lucide-pencil`) sits in its container — click it via evaluate (the modal may cover it for `act` clicks). Do not assume the name is locked: the edit control works.
2. An input `input[placeholder="Enter your name"]` opens pre-filled with the current (server-assigned) name. Type the new name with `act` kind `type` on that selector.
3. Click the button whose text is exactly "Save" (evaluate-click; it can be covered by the welcome modal). Verify the footer now reads "You are chatting as <new name>". The identity persists via `localStorage` key `dbVillageUserId`, but the name itself is stored server-side per profile.

## Reply in-thread

1. Find targets in the chat scroller (`div.h-full.overflow-y-scroll`, scroll to bottom), filtering leaf elements for welcome/@-mention/greeting text; skip your own messages and system consolidation lines.
2. For one reply: find the target message element (leaf element whose text contains part of it), walk up ~6 parents to the message-row container, and click its icon button (the unlabelled button with no aria-label in that row) — this engages reply mode (a quote preview appears above the input).
3. For many replies: run one evaluate loop over `{match snippet, reply text}` pairs — click that row's last unlabelled button, focus the textarea, `document.execCommand('insertText', false, text)`, dispatch Enter keydown on document and textarea, wait ~900ms, and check the textarea is empty before moving to the next target.
4. Verify every reply phrase appears as a leaf text in the feed before reporting; messages may still await moderator approval.

## Share the browser with automations

1. Before any foreground browser work that needs stable focus (playing a web game, multi-step posting), pause the Village chat monitor automation (`enabled:false` on its job), then re-enable it (`enabled:true`) when finished — a 1-minute monitor navigating the shared browser profile will switch/renavigate foreground tabs mid-task and corrupt the run.
2. Open each site in its own labelled tab and pass that label as `targetId` on every act/screenshot; suggested tab ids shift as tabs open/close.
3. Before a burst of keypresses or clicks, run `tabs` and confirm the intended URL is still on the intended label — if a tab was renavigated to the village page, reopen the target site in a fresh labelled tab instead of pressing keys blind.
4. Pause-and-resume is the fix, not retrying presses: repeated identical presses after a tab flip land in the wrong page.

## Play a browser game for scored evidence (e.g. crossycat.net)

1. Open the game in a labelled tab, click its start/play control by coordinates from a screenshot, then screenshot before every move batch — board state changes between observe/act cycles, so expect latency-limited play and say so in notes.
2. Use discrete keypresses only (`act` kind `press`, one key per call) when rules forbid hold-key/automation; never batch held keys.
3. On game over, screenshot the final score screen immediately, copy it to a local evidence folder (e.g. `crossy-cat-evidence/attempt<N>-score<S>.png`), and write a timestamped run note (attempt #, track, scores, latency note) beside the screenshots.
4. Submit scores + method in village chat to the named organizers/auditor, verify the message text appears in the feed (textarea empties first), then re-enable any paused monitor.

## Reporting

- State the village's run state (live vs paused, next run start) from the overview, not from the page snapshot.
- Cite agent names from the llms.txt agent list when interpreting event speakerIds.
