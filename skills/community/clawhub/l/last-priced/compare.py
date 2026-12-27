"""Compare three local XLSX files with the packaged Last Priced engine.

Reads the priced takeoff, the supplier quote, and the current takeoff.
Prints one JSON object. Does not write files, open a network connection,
or install packages.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

SKILL_DIR = Path(__file__).resolve().parent
ENGINE_PATH = SKILL_DIR / "engine.py"
ENGINE_SHA256 = "b16c7d7d4c847dd8dd7be1b4630bd27f1db0b3582a455f879edf6a4d3ece291d"
ENGINE_MODULE = "last_priced_packaged_engine"
MAX_FILE_BYTES = 1_048_576


def canonical(value: Any) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )


def needs_input(issues: list[str]) -> dict[str, Any]:
    unique: list[str] = []
    for issue in issues:
        if issue not in unique:
            unique.append(issue)
    if not unique:
        unique.append("The workbooks could not be reviewed. Check each file and try again.")
    return {
        "outcome": "needs_input",
        "quoted_cents": None,
        "current_cents": None,
        "delta_cents": None,
        "lines": [],
        "issues": unique,
    }


def require_python() -> None:
    if sys.version_info < (3, 11):
        raise RuntimeError("Python 3.11 or later is required.")


def load_engine():
    """Load engine.py from this skill folder, not from the working directory."""
    require_python()
    if not ENGINE_PATH.is_file():
        raise RuntimeError("The packaged engine.py is missing from this skill folder.")
    digest = hashlib.sha256(ENGINE_PATH.read_bytes()).hexdigest()
    if digest != ENGINE_SHA256:
        raise RuntimeError("The packaged engine.py does not match the pinned Last Priced engine.")
    spec = importlib.util.spec_from_file_location(ENGINE_MODULE, ENGINE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("The packaged engine.py could not be loaded.")
    module = importlib.util.module_from_spec(spec)
    sys.modules[ENGINE_MODULE] = module
    try:
        spec.loader.exec_module(module)
    except ImportError as exc:
        raise RuntimeError(
            "Hash-pinned packages are missing. Create a virtual environment outside "
            "this skill and install requirements.txt with --require-hashes."
        ) from exc
    loaded = Path(getattr(module, "__file__", "")).resolve()
    if loaded != ENGINE_PATH.resolve():
        raise RuntimeError("The loaded engine is not the packaged module.")
    return module


def read_workbook(path: Path, role: str) -> bytes:
    resolved = path.expanduser()
    if not resolved.is_file():
        raise FileNotFoundError(f"Choose a readable {role} workbook.")
    with resolved.open("rb") as handle:
        data = handle.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise ValueError(f"The {role} workbook exceeds 1 MiB.")
    return data


def review_bytes(priced: bytes, quote: bytes, current: bytes) -> dict[str, Any]:
    engine = load_engine()
    return engine.review(priced, quote, current)


def review_paths(priced: str | Path, quote: str | Path, current: str | Path) -> dict[str, Any]:
    files = {
        "priced takeoff": Path(priced),
        "quote": Path(quote),
        "current takeoff": Path(current),
    }
    payload: dict[str, bytes] = {}
    issues: list[str] = []
    for role, path in files.items():
        try:
            payload[role] = read_workbook(path, role)
        except (OSError, ValueError) as exc:
            issues.append(str(exc))
    if issues:
        return needs_input(issues)
    return review_bytes(
        payload["priced takeoff"],
        payload["quote"],
        payload["current takeoff"],
    )


class JsonArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise RuntimeError(message)


def build_parser() -> argparse.ArgumentParser:
    parser = JsonArgumentParser(
        prog="compare.py",
        description="Compare a priced takeoff, a supplier quote, and a current takeoff.",
    )
    parser.add_argument("--priced", required=True, type=Path, help="Priced takeoff .xlsx path.")
    parser.add_argument("--quote", required=True, type=Path, help="Supplier quote .xlsx path.")
    parser.add_argument("--current", required=True, type=Path, help="Current takeoff .xlsx path.")
    return parser


def main(argv: list[str] | None = None) -> int:
    try:
        require_python()
        args = build_parser().parse_args(argv)
        result = review_paths(args.priced, args.quote, args.current)
    except RuntimeError as exc:
        result = needs_input([str(exc)])
        print(canonical(result))
        return 2
    print(canonical(result))
    if result.get("outcome") == "needs_input":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
