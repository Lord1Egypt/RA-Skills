# Optional: an Obsidian board

Read only when the person opens the project as an Obsidian vault and wants the task notes as columns. The notes work
unchanged in any editor; nothing in the main method needs Obsidian.

## What was verified (2026-12-14, Obsidian's official help)

- Kanban is a built-in layout of Bases, added in app version 1.14: "Display files as cards organized into columns
  based on a grouped property." The help page names a plugin requirement only for the Map layout. So no plugin is
  needed, but an Obsidian older than 1.14 has no Kanban; use a table view there.
- The syntax page documents `type: kanban`, `groupBy` (property and direction) and `groupOrder` (the order and
  visibility of columns). It does not document a column-width key, so none is used here; the app may add one (`columnWidth`) itself.

Check the current help (obsidian.md/help/bases/views and /bases/syntax) before relying on this; Obsidian changes.

## `tasks/tasks.base`

```yaml
filters:
  and:
    - file.inFolder("tasks")
    - file.ext == "md"
views:
  - type: kanban
    name: Board
    groupBy:
      property: phase
      direction: ASC
    groupOrder:
      - planned
      - todo
      - in progress
      - done
    order:
      - file.name
      - priority
```

`groupOrder` fixes the column order; with no `groupOrder`, columns follow the property's values. `blocked_by` has no
space in its name because Bases property names with spaces need extra syntax.
