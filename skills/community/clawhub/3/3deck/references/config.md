# `3deck.json`

Lives next to the flat deck. It is both the build config and the wizard's state. Paths are relative to this file.

```json
{
  "source": "deck.html",
  "zones": [
    { "label": "Basics", "chapters": ["Principles", "Background"] },
    { "label": "Solution", "chapters": ["Solution", "Rollout"], "mark": "station" },
    { "label": "Outlook", "chapters": ["Outlook"] }
  ],
  "order": ["Principles", "Background", "Solution", "Rollout", "Outlook"],
  "renumber": [["02 Principles", "01 Principles"], ["<div class=\"foot\">01 Background</div>", "<div class=\"foot\">02 Background</div>", 3]],
  "text": "world",
  "look": { "bg": "#04060A", "accent": "#4FD8FF", "accent2": "#3BE0A0", "dim": "#8FA3B8", "frame": 0.72, "fog": 0.0016, "fov": 42 },
  "rail": true,
  "variants": [
    { "name": "tower", "scene": "builtin:tower", "out": "build/deck-tower.html", "title_suffix": " · 3D" },
    { "name": "zh", "source": "deck.zh.html", "scene": "scenes/my-space.js", "out": "build/deck-zh.html",
      "zones": [{ "label": "基础", "chapters": ["原则", "背景"] }] }
  ],
  "wizard": {
    "step": 4,
    "notes": ["user: principles belong at the bottom", "user: change the order in the 3D version only"]
  }
}
```

| Field | Meaning |
| --- | --- |
| `source` | the flat deck. A variant may set its own (e.g. one per language) |
| `zones` | **Zone 0 is the base: the lowest, nearest or first place reached.** `label` shows on the zone rail and the scene's signs; `chapters` are the chapters placed in the zone; `mark` (optional) asks the scene for a particular landmark (each scene lists its marks at the top of its file) |
| `order` | Optional. Chapter order in the 3D version. The cover stays first and the end stays last; a chapter's slides move together |
| `renumber` | Optional. Chapter numbers that follow a new order. `[old, new]` requires `old` to appear exactly once in the flat deck; `[old, new, n]` requires exactly n times (e.g. a footer shared by a chapter's three pages). A count mismatch fails the build. This is the only text change allowed |
| `look` | Colour and camera defaults. `bg` background and fog colour; `accent`/`accent2` key colours; `dim` secondary lines; `frame` default `fx`; `fog` density (0 = none); `fov` field of view; `theme` (`dark`/`light`) is written to `<html data-theme>` for the flat deck's styles; `camera` is the pace of camera moves, `"gentle"` (default) or `"lively"` (`references/scene-contract.md`, "Travel limits"). In a space the place and its light set the colours of the world; `look` tints only the light lines, the screens' accents, the rail and the leader lines, so a bright garden keeps the deck's accent and needs no other look |
| `text` | Where the words live: `"world"` (on the objects the pages talk about, through `data-on` surfaces and `data-at` callouts) or `"float"` (glass panels in front of the scene). Asked in step 2; default `"world"` with `"scene": "space"` (a space is built to carry the pages), `"float"` otherwise. With `"world"`, `verify.mjs` lists content pages that still float |
| `rail` | Show the zone rail on the right. Default true |
| `variants` | One flat deck can produce several 3D versions. A variant may override `source`, `scene`, `look`, `zones`, `order`, `renumber`, `out` and `title_suffix` |
| `scene` | The scene, chosen in step 2: `space` for a room built from the `space` description, `builtin:<name>` for a scene shipped with the skill, otherwise a relative path to a scene file. `outline.mjs --init` leaves it empty and `build.mjs` stops until it is set. Set it once at the top; `variants[].scene` overrides it for one variant only |
| `space` | The place for `"scene": "space"` (a room or an outdoor site): `room`, `light` and one station per zone with its items (`references/space.md`). A variant may override it. `build.mjs --names` lists the names it offers |
| `strip_scripts` | Optional. When true, removes every `<script>` from the flat deck |
| `wizard` | Wizard state: `step` reached, and `notes` with the user's decisions on scope and taste, in their words |

Build every variant with `node scripts/build.mjs 3deck.json`, or one with `--only <name>`. Each goes to its `out`, relative to `3deck.json` (default `build/<name>.html`); set `out` to the delivery path when there is one.
