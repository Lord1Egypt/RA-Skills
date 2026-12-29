#!/usr/bin/env python3
"""Build the single-file estimator page.

Usage: python3 scripts/build.py household.json estimator.html

Inlines assets/engine.js and the household data into assets/template.html.
The result is one HTML file with no network calls: open it in a browser or show it as an artifact.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit("usage: build.py household.json out.html")
    data = json.loads(Path(sys.argv[1]).read_text())
    for section in ("meta", "current"):
        if section not in data:
            sys.exit(f"household.json is missing '{section}' (see references/data-schema.md)")
    engine = (HERE / "assets" / "engine.js").read_text()
    page = (HERE / "assets" / "template.html").read_text()
    # </script> inside data would end the tag early; JSON-escape the slash.
    blob = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    page = page.replace("/*__ENGINE__*/", engine).replace("/*__DATA__*/", blob)
    Path(sys.argv[2]).write_text(page)
    print(f"wrote {sys.argv[2]} ({len(page):,} bytes)")


if __name__ == "__main__":
    main()
