# Whole-product pass

Build the inventory from the build you are testing, not from memory: its menus, commands, endpoints, tools,
panels, dialogs, shortcuts and empty states. For each row: starting state, input, expected, observed.

## Inventory table

| Area | Action | Start state | Input | Expected | Observed | Status |
|---|---|---|---|---|---|---|
| Export | Save as | document with 2 layers | menu, name, Enter | file opens with 2 layers | ... | pass / fail / blocked: reason |
| Orders API | Create, then fetch | empty test database | POST, then GET | same order comes back | ... | pass / fail / blocked: reason |

Cover the error states too, and the options of each tool. Mark a row blocked or unverified with the reason. A
disabled action gets its reason noted, then is tried again once its prerequisites exist. When measuring performance,
mark the start and end of each action in the same replay and link the numbers from the row.

## Task runs

Add a few tasks that go from nothing, or from a supplied input, to a usable result. Examples, from different kinds of
product; adapt them to yours:

- Drawing or design app: make a small deliverable with a shape, edited text and an effect, and export it with
  transparency; import a photo, transform it, save, close and reopen.
- Web service: sign up, create something, share it with a second account, delete it, and check what the second
  account now sees.
- Chat bot: ask for something, interrupt it with a second request, restart the bot, and check what it remembers.
- Data notebook: from raw file to final chart in a fresh kernel, then change one input and rerun only what depends
  on it.
- Anything with a stylus or touch input: draw or gesture, revise, undo, and check which settings survive reopening.

## Variations

- Change the order of steps or move focus mid-way.
- Send the same command through a second entry point (menu, shortcut, context menu, API, command line).
- Repeat a long sequence to watch memory, history length and recovery.
- Use disposable files and accounts for clipboard, import and fault cases.

## When a reference product informs the workflow

Record the shared goal, the input and the actual paths in both products. Compare lost discoverability and unexpected
results as well as click count.
