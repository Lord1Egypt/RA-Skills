#!/usr/bin/env python3
"""Optional independent check: open the Gerber zip with gerbonara (a third-party parser) and
render the top and bottom to PNG, so you can compare them with preview-front/back.png.

  pip install gerbonara cairosvg
  python3 verify_gerbers.py out/name-gerbers.zip --out out/verify

Exit 0 when gerbonara opens every layer, 2 when gerbonara is missing, 1 on parse failure."""
from __future__ import annotations

import argparse
import os
import sys


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("zip", help="Gerber zip written by logo_to_pcb.py")
    ap.add_argument("--out", default=None, help="folder for top.png / bottom.png (default: next to the zip)")
    a = ap.parse_args(argv)
    try:
        from gerbonara import LayerStack
    except Exception:
        print("gerbonara is not installed: pip install gerbonara cairosvg", file=sys.stderr)
        return 2
    import tempfile
    import zipfile
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.zip)), "verify")
    os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        with zipfile.ZipFile(a.zip) as z:
            z.extractall(td)
        try:
            st = LayerStack.open(td)
        except Exception as e:
            print(f"gerbonara could not open the files: {e}", file=sys.stderr)
            return 1
        print(st)
        for (side, use), layer in sorted(st.graphic_layers.items()):
            bb = layer.bounding_box()
            print(f"  {side:6s} {use:10s} {len(layer.objects):7d} objects  bbox mm {[[round(v, 2) for v in p] for p in bb] if bb else None}")
        print("  drill layers:", [str(d) for d in st.drill_layers])
        for side in ("top", "bottom"):
            svg = str(st.to_pretty_svg(side=side))
            p = os.path.join(out, f"{side}.svg")
            with open(p, "w") as f:
                f.write(svg)
            try:
                if sys.platform == "darwin":
                    os.environ.setdefault("DYLD_FALLBACK_LIBRARY_PATH", "/opt/homebrew/lib")
                import cairosvg
                cairosvg.svg2png(bytestring=svg.encode(), write_to=os.path.join(out, f"{side}.png"), output_width=2400)
                print("  wrote", os.path.join(out, f"{side}.png"))
            except Exception as e:
                print(f"  wrote {p} (PNG needs cairosvg: {str(e).splitlines()[0][:80]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
