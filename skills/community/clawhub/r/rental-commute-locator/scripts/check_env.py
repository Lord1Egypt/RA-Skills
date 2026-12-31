#!/usr/bin/env python3
"""Check the Python and browser dependencies required by this skill."""

from __future__ import annotations

import importlib
import importlib.metadata
import sys
from pathlib import Path

from browser import find_chrome


REQUIRED_MODULES = [
    ("Pillow", "PIL"),
    ("shapely", "shapely"),
    ("websocket-client", "websocket"),
]

SKILL_ROOT = Path(__file__).resolve().parent.parent
OFFLINE_DIR = SKILL_ROOT / "assets" / "offline"
REQUIRED_ASSETS = [
    OFFLINE_DIR / "cities-index.json",
    OFFLINE_DIR / "map.html",
    OFFLINE_DIR / "vendor" / "maplibre-gl.js",
    OFFLINE_DIR / "vendor" / "maplibre-gl.css",
    OFFLINE_DIR / "vendor" / "pmtiles.js",
    OFFLINE_DIR / "vendor" / "basemaps.js",
]


def main() -> int:
    missing_python = []
    print("Python:", sys.version.split()[0])
    for distribution, module_name in REQUIRED_MODULES:
        try:
            module = importlib.import_module(module_name)
            version = importlib.metadata.version(distribution)
            print(f"OK   {distribution} {version} ({module_name})")
        except Exception as exc:
            missing_python.append(distribution)
            print(f"MISS {distribution}: {exc}")

    if missing_python:
        print("\nInstall missing Python packages in the skill directory:")
        print("  python -m pip install -r requirements.txt")
        return 1

    missing_assets = [path for path in REQUIRED_ASSETS if not path.is_file()]
    if missing_assets:
        print("\nMissing bundled offline-map assets:")
        for path in missing_assets:
            print(" ", path)
        return 3
    print("OK   bundled MapLibre/PMTiles assets and city index")

    browser = find_chrome()
    if browser is None:
        print("\nMISS Chrome/Edge: offline vector-map rendering needs a local browser.")
        print("Install Google Chrome or Microsoft Edge, or set CHROME_PATH to its executable.")
        print("The raster renderer scripts/render_map.py can still be used without a browser.")
        return 2
    print("OK   browser:", browser)
    print("\nEnvironment is ready for offline city-map rendering.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
