# Desktop app pitfalls

Only for graphical desktop apps driven through accessibility queries or synthetic input. The tool that watches the app
can mislead as much as the app.

## Timing through accessibility queries

- Find the relevant node once, then poll its property directly. Rediscover it only if the window or node is replaced.
- Time the queries themselves, so a slow query is not counted as app work. In one project a breadth-first search for
  a canvas node followed by direct polling cut the longest query from 7-8 s to under 90 ms on the same document.

## Targets that are not where they seem

- An accessibility node can exist outside its visible panel, or under a fixed footer. Before a pointer action, check
  the target against the panel's visible bounds.
- For keyboard scrolling, check where the focused control is painted, not only that it has focus.
- A picker reached through a waiting dialog can be visible while focus is elsewhere. Check the first focused control
  when it opens, then cancel and reopen it in the same window and repeat the keyboard action.

## Timeouts and first frames

- On a timeout, capture the screen and the accessibility tree first. Fix stale input but keep the original assertion.
- For a dialog that opens or changes size, capture the first visible frame and the settled frame when the difference
  matters.
- Before a long replay on a newer build, check shortcuts, menu paths, visible control names and any saved-file
  inspector, so the script is not testing last week's interface.

## Drags, keys and saves

- For Escape during a drag, check the key was delivered before the button was released.
- For a stalled save, record whether the temporary file already holds the intended edit, whether the old file is
  still in place, and what the save worker is waiting on. A complete temporary file and a "saving" indicator can mean
  the program is waiting on storage.

## Environment isolation

A session bus or desktop daemon started for the replay can touch your own session's settings or sockets. Give it
private configuration and runtime directories first, and confirm afterwards that your own desktop settings and
accessibility socket are unchanged.
