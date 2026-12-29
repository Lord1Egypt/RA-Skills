---
name: logo-to-pcb
description: "Turn any logo or image into a real, orderable circuit-board artwork: gold ENIG copper art, colored solder mask, white silkscreen, decorative traces and vias, a rounded board outline. Outputs fab-ready Gerbers plus drill (one zip), photoreal front and back previews rendered from the Gerber files, exact JLCPCB/PCBWay order settings, and a design-rule check that refuses to call a bad board \"fab-ready\". It is art, not a working circuit. Use when someone says \"turn my logo into a PCB\", \"make a circuit board from this image\", \"PCB art\", \"custom PCB badge\", \"PCB business card\", \"circuit board logo\", \"Gerbers from my logo\", \"get this logo made as a PCB at JLCPCB\", or sends a logo and wants a board they can order."
metadata: {"openclaw":{"emoji":"🟩","requires":{"bins":["python3"]}}}
---

# Logo to PCB art

You turn a logo into a manufacturable PCB artwork. What the previews show is what the fab builds: the previews are rendered from the same Gerber files that go in the zip, and the design rules are checked on those files.

Resolve every `scripts/...` path against this skill's folder (the folder that holds this SKILL.md).

## What this skill touches

- Reads: the logo file the user gives you (PNG, JPG or SVG) and the files in this skill's folder.
- Writes: only the `--out` folder you pass (Gerbers, drill, zip, two preview PNGs, `order-settings.md`, `summary.json`).
- Runs: `python3 scripts/logo_to_pcb.py` (and optionally `scripts/verify_gerbers.py`). For SVG input it may call `rsvg-convert`, `magick` or `inkscape` if installed, with fixed arguments and no shell.
- Network: none while generating. The only network use is `pip install` of the packages in `requirements.txt`, and only after you ask the user.
- Does not touch anything outside the logo, this folder and `--out`. Nothing is uploaded; the user uploads the zip to the fab themselves.

## Step 1: Get the logo, size and color (ONE question)

If the user has not already given them, ask once, in one message:

> Send me the logo (PNG with a transparent background or an SVG is best), and tell me the width and mask color. If you just say "defaults" I will use **100 mm wide, green mask, gold ENIG finish, no extra text**.
> Colors: green, black, purple, blue, red, white. Optional: a line of text for under the logo (a name or slogan).

Rules:
- Do not ask anything else up front. Everything else has a sensible default (`--style circuit`, `--finish enig`, `--seed 7`).
- Only use a logo the user says is theirs, or that they are allowed to put on a product.
- Customer or employer logos stay on this machine; never upload the logo or the output anywhere.

## Step 2: Check the tool runs

```
python3 scripts/logo_to_pcb.py --help
```

If it exits with code 3 it prints the missing packages and the `pip install` line. Tell the user what is missing and ask before installing. The simplest way: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`, then run the script with `.venv/bin/python`. SVG input also needs `cairosvg` (and the Cairo library); if it is missing, ask for a PNG instead (or try `rsvg-convert` / `magick` which the script uses automatically when present).

## Step 3: Run it

```
python3 scripts/logo_to_pcb.py <logo> --width-mm <N> --mask <color> --out <folder> [--text "..."] [--style minimal|circuit|dense] [--finish enig|hasl] [--seed N]
```

Put `--out` in a fresh folder the user can find (for example `./pcb-art-<name>`). It takes 10 to 60 seconds.

Useful knobs when the first result is not right:
- `--seed 1`, `--seed 2` ... changes the decorative circuit, same logo.
- `--style minimal` for a calm board, `--style dense` for the full "motherboard" look (best at 120 mm and wider).
- `--tones 1` forces the whole logo into gold. `--tones auto` (default) puts a two-tone logo's wordmark in white silkscreen and the shapes in gold.
- `--invert` or `--threshold 128` if the logo was picked up as its own background.
- `--finish hasl` for silver tin instead of gold (cheaper). `--tent-vias` to cover every decorative via with mask (the solder-mask Gerber is changed, and the run checks it: `summary.json` → `checks.via_covering_matches_gerber`).
- `--qty N` only changes the order sheet.

Exit codes: 0 fab-ready, 1 generated but the design-rule check failed, 2 bad input (message says what), 3 missing packages.

## Step 4: Check the result, then show it

1. Read the printed DRC line and `summary.json` (`fab_ready`, `warnings`).
2. Open `preview-front.png` and `preview-back.png` yourself and look at them. Check: the logo is the right way round and not inverted, no part of it is missing, text is readable, nothing overlaps the logo. If something is wrong, rerun with a different flag (see knobs) instead of showing a bad board.
3. Show the user both previews.
4. If exit code is 1 (DRC failed): say plainly that this is **not fab-ready**, list the violations from the report, do not give ordering steps for that zip (it is named `...-DRC-FAIL.zip`). Retry with a wider `--width-mm`, a bolder logo or another `--seed`.
5. Report every warning from the run in plain words (for example "fine details thinner than 0.2 mm were removed; making the board 150 mm wide would keep them").

## Step 5: Explain how to order

Use `order-settings.md` from the output folder. Tell the user, in short:
1. Go to JLCPCB (or PCBWay), choose "Order now", upload `<name>-gerbers.zip`.
2. Set: 2 layers, 1.6 mm, the mask color, ENIG (or HASL), via covering **Untented** (or **Tented** if you ran with `--tent-vias`; `order-settings.md` says which), **Remove Mark** for the order number, quantity 5. The exact list is in `order-settings.md`, including the PCBWay equivalents.
3. The price in the file is an **estimate** (a range), not a quote. The fab's instant quote is the real number. ENIG and colored mask cost the most.
4. **Before paying, open the fab's online Gerber preview** and compare it with `preview-front.png` and `preview-back.png`. Check the size, that the gold areas and text match, and that nothing is cut off.

## Step 6: Be honest about what it is

Say it once, near the end: this is **art, not a circuit**. The traces, vias and chips are decoration with no electrical function and no netlist. Do not power it or use it as a working board. The design-rule check covers manufacturing limits (trace width and spacing, silkscreen strokes, drill and ring sizes, edge clearance). It does not replace the fab's own review.

## Limits to mention if they matter

- Board outline is a rounded rectangle (no logo-shaped outline).
- Very small boards (under 60 mm wide) get no corner holes; very detailed logos lose hairlines under 0.2 mm.
- Rules assume a standard 2-layer 1 oz process at JLCPCB/PCBWay. Other fabs: check their minimums.
- The Gerbers were not run through a real fab's CAM. The previews and checks are ours; the fab's preview is the final word.

## Files it writes

`<name>-gerbers.zip`, `preview-front.png`, `preview-back.png`, `order-settings.md`, `summary.json`, `gerbers/` (the raw files), and `drc-overlay.png` only when the check fails.

Optional extra check with an independent parser: `python3 scripts/verify_gerbers.py <zip>` (needs `pip install gerbonara cairosvg`).
