---
name: jsmind
display_name: jsMind mind maps
description: "jsMind is an open-source mind-map kernel for people and agents. People can view, edit, and export maps in the browser. This skill tells an agent how to create and edit the same maps with the jsmind CLI. Use whenever the task produces or changes a map: building, editing, restyling, exporting, or answering a question about one."
version: 2.2.2
metadata:
  jsmind:
    cli: ">=2.2.0 <3"
---

jsMind is an open-source mind-map kernel. jsMind V2 is its TypeScript rewrite. People can view, edit, and export maps in the browser. Agents can create, read, and change those maps with the jsmind CLI.

Project site: https://developers.jsmind.online
Source: https://github.com/hizzgdev/jsmind-v2

# jsmind — one recipe per action

Everything this CLI does is three steps: **find the node, write, validate**. The actions below differ only in the middle step, so finding is described once and then referred to as *find*.

**Do not write the map file yourself** — no editor, redirect, script, or read-modify-write. That bypasses `write → validate → rollback`, the only thing between you and a corrupted map.

`jsmind` below is the CLI on your PATH. Installed as a project dependency instead, run every command as `npx jsmind@2`; bare `npx jsmind` resolves to 1.x, which ships no `bin`. Installation is in [INSTALL.md](INSTALL.md).

Which command owns what: `mind` owns structure — add a child, move, remove — plus the document style; `node` owns one node's own fields — text, side, folded, style; `create`, `validate`, `export` and `context` sit at the top level. If you are looking for a command and it is not in the table below, that split is usually why. One exception: folding many nodes at once is also in `mind` (`expand-all` / `collapse-all` / `expand-to-depth` / `expand-to-node`), because those methods live on `JmMind`, not on a node; `node set-folded` is only for one node. Those four are `Since: 2.5.0` — an older CLI answers `Unknown mind subcommand` — so check `jsmind --version` before reaching for one.

## Find: a label the user said → the id a command needs

```
$ jsmind context map.json --highlight "Earth"
highlighted:
  "Earth" -> "root"/"jm-mws4xqjr"

fullmap:
root            Solar system {side=center}
jm-mws4xqjr       Earth {side=left}
jm-mws4xr1g         Moon
jm-mws4xrqq       Mars {side=left}
```

- The id is **the last one on the line**. Everything before it is the path, not the answer.
- Whole label, case-insensitive: `hot` finds `Hot`, `H` finds nothing. Use the label as the tree spells it — `fullmap:` prints the tree in the same output.
- Searches the whole document regardless of `--depth`, so a deep node is findable without raising it.
- `(no match)`: the file has no such label. Do not retry a shorter guess; take a label from `fullmap:`.
- `(+N more)`: several nodes share the label, and the id given is the first in document order. Use a longer label that only one node has.
- Repeatable: `--highlight "Earth" --highlight "Mars"` answers both, one line each.
- `--ids-only` cannot be combined with `--highlight` in text mode (exit 2); add `--json` for ids without labels.
- Labels over 40 characters print with an ellipsis; `--full-text` when the long label is the target.
- `context` prints two levels and stops. `--depth <n>` raises the limit — `--highlight` ignores it — and nothing warns you when the tree was cut, so a missing grandchild looks like missing data rather than like a display limit.

**An id belongs to this version of the file.** After any write, find again; never reuse an id from an earlier round, and never take one from a tree you remember.

## The actions

| the user wants | the command, after *find* |
|---|---|
| a new map | `jsmind create map.json --title "..."` |
| a child under X | `mind add-child map.json --parent-id <id> --text "..." [--side left\|right]` |
| rename X | `node set-text map.json --node-id <id> --text "..."` |
| move X under Y | `mind move map.json --node-id <id> --parent-id <id> [--position <n>]` |
| a first-level branch on the other side | `node set-side map.json --node-id <id> --side left\|right` |
| collapse or expand X | `node set-folded map.json --node-id <id> --folded true\|false` |
| collapse or expand the whole map | `mind collapse-all map.json` / `mind expand-all map.json` (Since: 2.5.0) |
| expand to depth N | `mind expand-to-depth map.json --depth <n>` (Since: 2.5.0) |
| expand a node and its ancestors | `mind expand-to-node map.json --node-id <id>` (Since: 2.5.0) |
| delete X | `mind remove-node map.json --node-id <id>` |
| colour one node | `node set-style map.json --node-id <id> --tone <tone>` |
| restyle the whole map | `mind set-style map.json --default-tone <tone>` |
| a picture | `validate map.json`, then `export image map.json out.png` (Since: 2.3.0) |
| an answer about the map | `context map.json --json [--depth <n>]`, or `mind find map.json --node-id <id>` |

Five of those need more than the table says:

- **New map**: build the root first, then branch by branch — every `--parent-id` needs an id you already have. Around 7 root children at most, unless the user asked for a count or a depth. Choose the side as you add: `--side` is one word now, one `node set-side` per branch later, and a new root child defaults to the right. `create` does not make parent directories, and `--force` over an existing file is not an edit. It replies `created <file> (root node id <id>)`: take that id as the first `add-child`'s `--parent-id` instead of running `context` to find it. The root's id is data, not the word `root` — a document written or edited elsewhere can name it anything.
- **add-child**: the reply `added node (id jm-xxxx) under <parent>` carries the new id — use it for the next command instead of finding that node again. One node per call: there is no batch form, so five parameters under one parent is five commands. `--side` applies only when the parent is the root; below that the side is inherited, and passing it exits 2 with a message naming the first-level branch to move instead.
- **move**: *find* twice, once for the node and once for the parent. `--position` is an index among the parent's children, counted across both sides in the order `fullmap:` prints them; past the end it appends. `move` takes no `--side` — an unknown flag is only warned about — so a side is set with `node set-side`, which itself applies to first-level nodes only.
- **delete**: takes the subtree with it — children and grandchildren go too, and nothing asks twice.
- **answer**: `--json` obeys the same `--depth` limit as the printed tree, so a node count taken without it loses the deepest level; pass `--depth <n>` when the answer needs the whole tree. Reading is not a change: no write in a question.

## Colour: tone first, raw colours are the exception

- A tone is the theme's named pair — a box fill plus the text colour drawn on it — and the colour the user names is usually the whole question. In the stock palette: `primary` blue, `success` green, `warning` orange, `danger` red, `info` light blue, `accent` purple, `default` white.
- `--background` fills the box, `--color` paints the text, `--border-color` draws the box outline. Each overrides one part and leaves the rest to the tone, so `--color blue` on a `primary` box is blue text on blue. Reach for them when the user names a colour no tone has, or when two nodes must differ inside one tone.
- Precedence is node `tone` > document `defaultTone` > `default`, so a node's tone is visible only when it differs from the document's. "Make the whole map warm" is `mind set-style`, not an override on every node.
- A style block stores only what differs from the theme: `--clear <flag names, comma-separated>` is how one override comes back, `--reset` drops all of them and cannot be combined with `--clear` or with a field flag.

## Rules that outlive one action

- Every write validates and rolls back on failure. `validate` before `export` is still worth running: it names what is wrong, one block per problem, and lists all of them.
- Exit codes: `0` done, `1` invalid data or an id not in the file, `2` the command line is wrong, `3` IO or environment. Read the code before deciding what broke.
- `--backup` keeps `map.json.bak` before writing; `--dry-run` prints what it would write and writes nothing. Both apply to `create` and to the `mind` and `node` subcommands that write — `find` and `list-edges` only read — but not to `export`.
- An option the command does not take is reported on stderr and **ignored**, and the command still exits 0 — a misspelt flag still produces a map. `--strict` turns that into exit 2.
- `export image` takes its output path as the positional after the kind and overwrites it in place; `--output` does not redirect it. Use a second path when both pictures are wanted. It needs Chromium (`CHROME_PATH` for a binary outside the standard locations); a permission prompt on the first run is the browser starting, not a failure.

## After an export: four checks

Open the png and score each pass or fail. "Looks fine" is not a pass.

1. **Crushed text** — glyphs overlap or draw outside the box: smaller `--font-size` on that node, or split the label.
2. **One side overloaded** — `node set-side` moves a first-level branch and everything under it.
3. **A branch this task needs open is folded** — `node set-folded --folded false`.
4. **Lines cross** — move the first-level branch the crossing hangs off; `mind move` when the parent is really the wrong one.

## Commands you are most likely to forget

One list, most-used first. Every line names a command the CLI in this repository really has; do not retype one from memory if it is not here. An unmarked line is in every version the page's `cli` range covers. A line ending in `Since: <version>` needs that version or newer, and on an older CLI it exits 2 — either with `Unknown mind subcommand` for a subcommand that did not exist yet, or with `Unexpected arguments` for a kind word added later to a command that already existed. Check `jsmind --version` before reaching for one.

```
context <file> [--highlight <text>]... [--depth <n>] [--full-text] [--json]
mind find <file> --node-id <id>
mind add-child <file> --parent-id <id> --text <label> [--side left|right] [--position <n>] [--folded true|false]
mind set-style <file> --default-tone <tone>
node set-style <file> --node-id <id> --tone <name>
node set-style <file> --node-id <id> --background <css-colour>
node set-folded <file> --node-id <id> --folded true|false
mind expand-all <file>  # Since: 2.5.0
mind collapse-all <file>  # Since: 2.5.0
mind expand-to-depth <file> --depth <n>  # Since: 2.5.0
mind expand-to-node <file> --node-id <id>  # Since: 2.5.0
validate <file>
export image <file> <out.png>  # Since: 2.3.0
create <file> --title <title>
node set-side <file> --node-id <id> --side left|right
node set-style <file> --node-id <id> --font-size <n>
node set-text <file> --node-id <id> --text <label>
mind remove-node <file> --node-id <id>
mind move <file> --node-id <id> --parent-id <id> [--position <n>]
```

## Not on this page

Run `jsmind <command> --help`. A top-level command prints its own block; a group prints the group's page, so `mind add-child --help` and `mind --help` are the same page and that is where a subcommand's flags live. Either way it is one block, not the whole manual, so it is cheap. Do not guess a flag — see the `--strict` note above for why a wrong one is silent.

Two worked sessions are in [references/build-session.md](references/build-session.md) and [references/change-session.md](references/change-session.md). This page is self-contained; they show the shape of a whole round.
