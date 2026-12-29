"""Order settings text + a rough price range. The price is an ESTIMATE, never a quote."""
from __future__ import annotations


def estimate_price(w_mm: float, h_mm: float, finish: str, mask: str, qty: int = 5):
    """Rough USD range for qty 2-layer 1.6 mm boards at a budget Chinese fab, shipping excluded.
    Built from public price pages (fabs change them often): treat as order-of-magnitude."""
    area = w_mm * h_mm / 100.0            # cm^2 per board
    over = max(0.0, area - 100.0)
    lo = 2.0 + 0.04 * over
    hi = 5.0 + 0.09 * over
    if finish == "enig":
        lo += 3.0 + 0.06 * area
        hi += 8.0 + 0.18 * area
    if mask != "green":
        hi += 8.0                          # colored mask can add a fee and a day or two
    if qty != 5:
        f = qty / 5.0
        lo, hi = lo * max(0.6, f ** .8), hi * max(0.6, f ** .8)
    return round(lo), round(hi)


def order_markdown(name, w_mm, h_mm, mask, finish, vias_exposed, qty, zip_name, fab_ready, drc_text,
                   warnings, price, thickness=1.6):
    lo, hi = price
    silk = "Black" if mask == "white" else "White"
    metal = "gold" if finish == "enig" else "silver"
    cover = f"Untented (vias show as little {metal} dots, as in the preview)" if vias_exposed else "Tented (vias hidden under mask)"
    fin = "ENIG (immersion gold, 1U\" is plenty)" if finish == "enig" else "HASL lead-free"
    out = [f"# Order settings: {name}", ""]
    if not fab_ready:
        out += ["> **NOT FAB-READY. DO NOT ORDER THIS FILE.** The design-rule check failed:", ">", ]
        out += [f"> {ln}" for ln in drc_text.splitlines()]
        out += [""]
    else:
        out += [f"Status: **fab-ready** by our checker ({drc_text.splitlines()[0].rstrip(".")}). Still check the fab's own online preview before you pay.", ""]
    out += [
        f"Upload: `{zip_name}` (Gerber + Excellon, one zip).",
        "",
        "## JLCPCB (pcb order page, after uploading the zip)",
        "- Base material: FR-4",
        "- Layers: **2**",
        f"- Dimensions: **{w_mm:g} x {h_mm:g} mm** (read from the file, check it matches)",
        f"- PCB qty: **{qty}**",
        "- Different design in panel: 1",
        f"- PCB thickness: **{thickness}**",
        f"- PCB color: **{mask.capitalize()}**",
        f"- Silkscreen: **{silk}**",
        "- Material type: FR4-Standard TG 130",
        "- Copper weight: 1 oz",
        f"- Surface finish: **{fin}**",
        f"- Via covering: **{cover}**",
        "- Min via hole size: 0.3 mm (default)",
        "- Board outline tolerance: +/-0.2 mm (regular)",
        "- Confirm production file: No (yes costs extra and adds a day)",
        "- Remove order number: **Remove Mark** (otherwise the fab prints a code on the board; "
        "this design has no clear spot reserved for it)",
        "- Flying probe test: Fully test (default)",
        "",
        "## PCBWay (equivalent)",
        f"- Layers 2, thickness {thickness} mm, FR-4 TG150 or TG130, 1 oz copper",
        f"- Solder mask {mask}, silkscreen {silk.lower()}",
        f"- Surface finish: {'Immersion gold (ENIG)' if finish == 'enig' else 'HASL lead-free'}",
        f"- Via process: {'None / open vias (exposed)' if vias_exposed else 'Tenting vias'}",
        "- Remove product no.: Yes",
        "",
        "## Estimated price (an estimate, not a quote)",
        f"About **${lo} to ${hi}** for {qty} boards, shipping and tax extra. Fabs change prices often "
        "and ENIG plus colored mask are the expensive options. The fab's instant quote is the real number.",
        "",
        "## Before you pay",
        "1. Open the fab's online Gerber viewer. Exposed-metal areas should match `preview-front.png` and `preview-back.png`.",
        "2. This is **art**, not a circuit. Nothing on the board has electrical function; do not use it as a working PCB.",
        "3. Check silkscreen text reads correctly on both sides, and that the board size above is what the fab reports.",
    ]
    if warnings:
        out += ["", "## Warnings from the generator"] + [f"- {w}" for w in warnings]
    return "\n".join(out) + "\n"
