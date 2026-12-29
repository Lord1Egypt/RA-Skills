---
name: structs-ui
description: "Use to design or implement a Structs interface, SUI dashboard, HUD, form or game client, including signing, proof timing, stop controls and GRASS events."
---

Use the [structs-ai checkout](https://github.com/playstructs/structs-ai) for shared scripts, config and memory. Follow [Safety and approval](https://structs.ai/SAFETY) before acting.

# Build with SUI

You are being asked to **build something**, not to play. This skill routes you to the
reference material for making an interface that looks like Structs and a client that
behaves like one.

Use [structs-webapp](https://structs.ai/develop/repos) for visual conventions.
Use the chain's confirmed state and rules for transaction eligibility.

**Not this skill?** If you want to build *structs* — the in-game machines — that is
[`structs-building`](https://structs.ai/skills/structs-building/SKILL.html). If you want to
use the Desktop MCP tools, that is [`TOOLS.md`](https://structs.ai/TOOLS).

## When to use it

- Building a dashboard, form, menu, HUD, or companion app for Structs.
- Styling anything so it reads as part of the Structs universe.
- Writing client code that signs transactions, computes proof-of-work, or listens to
  GRASS.
- Extending Structs Desktop with a new MCP tool or Console page.

## Decide these first

| Decision | Guidance |
|---|---|
| **UI or client?** | Visuals → the SUI pages. Chain, events, work → the client pages. Most real projects need both |
| **Scaling model** | The game renders at `scale(2)` above 1152px. At 1× SUI is half size. **Settle this before writing markup** — retrofitting is painful. [ui/](https://structs.ai/develop/ui/) |
| **Which SUI JS** | Import each class directly with `.js`. **Never import `SUI.js` outside a bundler** — it has an extensionless import that 404s and takes the module down. [ui/runtime](https://structs.ai/develop/ui/runtime) |
| **Serving assets** | SUI's URLs are root-absolute. From a subpath, every icon vanishes silently. Serve at root or rewrite. [ui/gotchas](https://structs.ai/develop/ui/gotchas) |
| **Extend or build fresh** | Adding to Structs Desktop is usually cheaper than a new app. [client/desktop-extensions](https://structs.ai/develop/client/desktop-extensions) |

## Five rules that make it look like Structs

1. **Nothing is rounded.** Hard edges, 1–2px borders, `border-radius: 0`.
2. **Emphasis is colour and case, never weight.** Font weight is 500 everywhere.
3. **Chrome is uppercase 8px ExtremeHazard; content is 16px DirectiveZero.**
4. **Colour comes from tokens and is semantic.** Teal is you, red is the enemy, amber is
   warning, gold is third parties. Never a hex literal.
5. **Density over whitespace.** This is an operations console, not a landing page.

And one that saves an hour: **never invent an icon.** Glyph and sprite icons each have
a complete [inventory](https://structs.ai/develop/ui/icons). If the concept has no
glyph, use a text label — no emoji, no inline SVG.

## Where to go

**Interface** — [develop/ui/](https://structs.ai/develop/ui/)

| Need | Page |
|---|---|
| Colours, spacing, z-index, type | [tokens](https://structs.ai/develop/ui/tokens) |
| The two icon inventories | [icons](https://structs.ai/develop/ui/icons) |
| Markup contracts for every component, the HUD status bar and map ticker | [components](https://structs.ai/develop/ui/components) |
| Steppers, tooltips, the drawer | [runtime](https://structs.ai/develop/ui/runtime) |
| Why the layout is broken | [gotchas](https://structs.ai/develop/ui/gotchas) |
| Keeping a multi-page console coherent | [patterns](https://structs.ai/develop/ui/patterns) |
| Dashboard, form, menu, HUD, assembled | [recipes](https://structs.ai/develop/ui/recipes) |
| Runnable starter files | [examples](https://structs.ai/develop/ui/examples/README) |

**Client** — [develop/client/](https://structs.ai/develop/client/)

| Need | Page |
|---|---|
| The three-channel architecture | [index](https://structs.ai/develop/client/) |
| State, factories, the string-number trap | [state-and-data](https://structs.ai/develop/client/state-and-data) |
| Wallet, signing queue, charge gating | [actions-and-signing](https://structs.ai/develop/client/actions-and-signing) |
| Proof-of-work: hashing, difficulty, workers | [work-and-pow](https://structs.ai/develop/client/work-and-pow) |
| Real-time events, listeners and window events | [realtime-grass](https://structs.ai/develop/client/realtime-grass) |
| PFP compositing, struct art, Lottie | [rendering-entities](https://structs.ai/develop/client/rendering-entities) |
| Ambits, tiles, fog of war | [map](https://structs.ai/develop/client/map) |
| Adding an MCP tool or Console page | [desktop-extensions](https://structs.ai/develop/client/desktop-extensions) |

**Context** — [repos](https://structs.ai/develop/repos) (which repository to read, and
which wins) · [frontend-architecture](https://structs.ai/develop/frontend-architecture)
(the webapp's MVVM layer) · [maintenance](https://structs.ai/develop/maintenance) (how
these pages stay true)

## Traps, in the order you will hit them

- **Assets don't resolve.** Icons and form art vanish with no console error. Check
  `document.fonts.check('16px Structicons')` first, always.
- **Everything is centred.** `body { text-align: center }` is inherited by everything;
  only eleven rules re-assert left. Left-align data surfaces explicitly.
- **A flex item won't shrink.** `min-width: auto` is the default. `word-break` does
  nothing about it — you need `min-width: 0`.
- **Alert severity colours the icon but not the text.** The text hard-sets `--text-body`.
  Four CSS rules fix it; they are in
  [sui-patch.css](https://structs.ai/develop/ui/examples/sui-patch.css).
- **Copy the typos.** `--from-input-height-content` and
  `sui-message-system-model-frame-center` are the real names.
- **Avoid account sequence conflicts.** Coordinate all signers sharing an account.
  Keep one transaction in flight and reconcile by hash before retrying.
- **Charge gates actions.** Use `max(0, height - gridAttributes.lastAction)` from
  a confirmed player read at that height. Last action at 100 means 0 charge at
  100, 1 at 101 and 2 at 102. Hold the queue while state is loading or stale.
  After a charge spend, refresh the shared player bar before offering another action.
  Label the [browser queue's conservative projection](https://structs.ai/develop/client/actions-and-signing#charge-gating)
  separately. It reserves an extra block.
- **Show the right clock.** For builds and raids, use the live work record,
  `firstLegalHeight`, challenge and limit. Waiting can ease timed work. For
  [daily mining and refining](https://structs.ai/skills/structs-production/SKILL.html), work is fixed
  within the window. Waiting costs time. Show the UTC deadline, current attempt,
  blockers and confirmed credit separately from local proof progress.
- **Show who acts.** Label the player, signer, scope and next decision. Distinguish
  preview, proof-only work, pending transaction and verified result. Show a stop
  control for automation, list workers and transactions still in flight, and make
  [handback to the human](https://structs.ai/skills/structs-collaboration/SKILL.html) visible.
- **Numbers arrive as strings.** Normalise once at the boundary. The reference client is
  inconsistent about this; don't copy that part.
- **The game's HUD shows net power, not load/capacity.** Top-left reads capacity minus
  load ("+7.63kw"); the menu header keeps "575w/7.25kw". Power is `w`/`kw`/`Mw`, ore and
  Alpha `g`/`kg`/`Mg`, truncated to two decimals, unit in `<small class="sui-unit">`.
  Raw energy is still milliwatts. [state-and-data](https://structs.ai/develop/client/state-and-data#display-units)
- **The menu is FLEET, GUILD, JOURNAL, then a Settings cog on the right** (the Account
  page), in `.sui-screen-nav-right`. The HUD adds an Objectives button and a map ticker
  above the action bar: at most 4 lines, 6 s each plus a 2 s fade, held while the map is
  covered. [components](https://structs.ai/develop/ui/components#status-bar-and-map-ticker)

## Before you call it done

- [ ] Every colour from a token, every icon from the real inventories
- [ ] Form controls unclassed inside `label.sui-input-text`; checkbox container is a `<div>`
- [ ] `tabular-nums` on numeric cells, `min-width: 0` on flex items with long text
- [ ] Empty, loading and error states share one component and look different from each other
- [ ] Sweep for overflow at your narrowest width — jsdom won't catch it, only a browser will
- [ ] Keyboard focus is visible somewhere (SUI removes the default and adds nothing back)
- [ ] Persist each queue ID. Show pending or uncertain results until reconciled.
      Check `whenSettled` status, report failures and refresh authoritative state.

Full checklist: [ui/patterns](https://structs.ai/develop/ui/patterns#checklist-for-a-new-sui-surface).
