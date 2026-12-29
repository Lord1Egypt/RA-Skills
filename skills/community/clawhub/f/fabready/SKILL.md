---
name: fabready
description: Get a finished KiCad board ready to order from JLCPCB — scrub the BOM for missing or placeholder part numbers, generate the pick-and-place (CPL) file in JLCPCB format, snap a board outline that misses closing by a fraction of a millimetre, assemble the validated fab package zip, and compare supplier quote files (LCSC, DigiKey, Mouser exports) against the BOM line by line — fixing only the mechanical problems it can prove, on copies and never in place, and reporting the rest. Use when a fab house emails back about a BOM row, CPL rotations, or an open outline, or when preparing a KiCad project folder for a JLCPCB order. Not for designing or routing boards, not for generating Gerbers (it assembles and validates Gerbers you exported from KiCad), and not for placing the order — a human always orders.
license: MIT
compatibility: Requires Python 3.10+ and pip, and a checkout of the KiCad Preflight engine (RakTikoo/kicad-preflight) pointed to by FABREADY_PREFLIGHT_SRC — without it the commands stop with a clear message; there is no fallback parser. Python standard library only; no network.
---

# FabReady

**Measured results, method, and limits:** https://raktikoo.github.io/fabready/proof.html

## What this tool does

A board is designed — and then the fab emails back: a BOM row has no
part number, the pick-and-place file cannot be vouched for, the
outline misses closing by a fraction of a millimetre. FabReady works
on exactly those mechanical problems. It fixes the ones it can prove,
on copies and never in place, reports the rest with reasons, and
assembles the validated package you upload to JLCPCB. It never
changes electrical intent (no track moves, no net changes, no
footprint swaps), and it never uploads or orders anything.

FabReady is the layer on top of the free MIT KiCad Preflight engine:
Preflight *checks*, FabReady *fixes, packages, and proves*.

## Install

```bash
pip install fabready
```

This provides the `fabready` module (`python -m fabready ...`). The
KiCad Preflight engine must be available via
`FABREADY_PREFLIGHT_SRC=/path/to/kicad-preflight`.

## Run

```bash
python -m fabready bom-scrub BOM.csv
python -m fabready cpl BOARD.kicad_pcb
python -m fabready outline-snap BOARD.kicad_pcb [--out NEW.kicad_pcb]
python -m fabready package PROJECT_DIR [--out ZIP]
python -m fabready quotes BOM.csv QUOTE.csv QUOTE.csv [--boards N]
python -m fabready agent PROJECT_DIR [--out DIR]
python -m fabready watch PROJECT_DIR [--interval SECONDS]
```

- `bom-scrub` — report-only: missing/placeholder part numbers,
  quantity vs reference-count mismatches, duplicate references, and
  what *would* change under the exact-match rule. Writes nothing.
  Stock flags come from a bundled, clearly labelled SAMPLE dataset —
  live LCSC lookup is not built, and every report says so.
- `cpl` — generates the CPL in JLCPCB format with a coverage report.
  Mid Y follows the KiCad position-file convention (verified against
  a real board's own position files; see Limits for what is not
  verified).
- `outline-snap` — conservative v1: snaps a single open chain of
  root-level `gr_line` items on Edge.Cuts with exactly one gap
  > 0.01 mm and ≤ 0.25 mm, only when the result does not
  self-intersect and area changes by < 0.1%. Anything else — arcs,
  circles, rects, multiple gaps or chains, a larger gap — abstains
  with a stated reason and writes nothing. With `--out` it writes the
  snapped copy; the original is never edited.
- `package` — assembles and validates the orderable zip: your
  exported Gerbers and drills, a CPL generated from the board, and
  the BOM re-headed to the JLCPCB format with values unchanged.
  Verdicts: `ready` (complete — which is not a DFM pass),
  `incomplete` (each missing piece named, no zip), `abstain` (reason
  stated, no zip).
- `quotes` — compares supplier quote/cart files against the BOM:
  the LCSC cart/order export, the DigiKey cart/myLists export and
  the Mouser order/cart export, identified by content, never by
  filename. Per BOM row: each supplier's price and stock as given in
  their file, the cheapest eligible offer marked, lines a supplier
  did not quote, and lines where a supplier quoted a different part
  number than the BOM asked for — flagged as a substitution, never
  accepted silently. Fields a format does not carry (LCSC and
  Mouser state no stock or lead time; DigiKey states no lead time)
  are reported as "not in file", never inferred. Files in, files
  out — no live lookup. Spec: `docs/QUOTES_SPEC.md`.
- `agent` / `watch` — run the pipeline over a project folder when
  board files change, writing the package and a report (changes,
  fixes with evidence, abstains with reasons) to an out dir. The
  project itself is never edited.

## Reading the results

Every run states what was fixed and how it was verified, what was
abstained on and why, and the claim scope — what was checked and what
was NOT covered. Abstain beats guess: when a fix cannot be verified,
FabReady says so and leaves the file untouched.

## Limits

- **Bottom-side CPL rotation follows the mirror formula, still
  unconfirmed by a real order.** Two shipped production CPL files
  (164 bottom-side parts each) show every submitted rotation equals
  (180 − stored) % 360, and since 0.2.3 FabReady emits bottom-side
  rotations as (180 − stored + offset) % 360, reproducing both
  shipped files exactly. The files are strong evidence but not a
  verified order record — treat bottom-side rotation values as
  unproven until a real order confirms the formula.
- **KiCad 5 boards are read for CPL since 0.2.3.** Boards in the
  KiCad 5 format (footprints stored as `(module ...)`) are read;
  in earlier releases they produced an empty CPL with no parts
  emitted — a defect recorded on the proof page and fixed in
  0.2.3. An empty CPL now always carries a plain warning saying
  why.
- **The per-part rotation-offset table is deliberately empty.**
  Top-side CPL rotations pass through unadjusted and flagged;
  offsets will only be added from verified real orders, never
  guessed.
- **The KiCad PCM plugin has not yet been run inside KiCad** (built
  and headless-tested 2026-12-19; no KiCad was reachable from the
  build environment) and has not been submitted to the PCM.
- FabReady does not generate Gerbers and never calls KiCad's
  plotter; package mode assembles Gerbers you exported.
- Not built: live LCSC lookup, silk clipping, zone refill, outline
  snapping beyond the v1 scope above.
- Benchmark evidence is a 24-case hand-authored synthetic corpus plus
  a 15-board real-board corpus — see the proof page for what each
  does and does not cover.
