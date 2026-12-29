"""Model Context Protocol (MCP) stdio server for Live2D PSD layer manifest checks."""

from __future__ import annotations

import json
from typing import Any

from mcp.server.fastmcp import FastMCP

from .core import (
    check_symmetry_pairs as _check_symmetry_pairs,
    lint_manifest as _lint_manifest,
    parse_layers_input,
    score_rig_readiness as _score_rig_readiness,
)

mcp = FastMCP("live2d-psd-lint-mcp")


@mcp.tool()
def lint_live2d_manifest(layers: list[dict[str, Any]]) -> str:
    """Validate a Live2D Cubism PSD layer manifest.

    Checks canonical 7-part groups (head, face, eyes, mouth, hair, body,
    accessories), safe layer naming, duplicate names, folder nesting depth
    (<= 4), opacity/dimensions hygiene, and _L/_R symmetry pairing.
    """
    parsed = parse_layers_input(layers)
    return json.dumps(_lint_manifest(parsed), indent=2)


@mcp.tool()
def check_symmetry_pairs(layers: list[dict[str, Any]]) -> str:
    """Verify anatomical _L / _R symmetry pairs in a Live2D layer list."""
    parsed = parse_layers_input(layers)
    return json.dumps(_check_symmetry_pairs(parsed), indent=2)


@mcp.tool()
def score_rig_readiness(layers: list[dict[str, Any]]) -> str:
    """Compute a deterministic 0-100 Live2D rig readiness score and tier."""
    parsed = parse_layers_input(layers)
    return json.dumps(_score_rig_readiness(parsed), indent=2)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
