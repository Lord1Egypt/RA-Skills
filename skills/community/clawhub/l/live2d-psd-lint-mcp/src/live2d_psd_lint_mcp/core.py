"""Zero-dependency Live2D Cubism PSD layer manifest linter (pure Python port of live2d-psd-lint)."""

from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Any, Iterable

CANONICAL_GROUPS: tuple[str, ...] = (
    "head",
    "face",
    "eyes",
    "mouth",
    "hair",
    "body",
    "accessories",
)

MAX_NESTING_DEPTH: int = 4

_VALID_NAME_RE = re.compile(r"^[A-Za-z0-9_.\- ]+$")


@dataclass(frozen=True)
class LayerDescriptor:
    """Descriptor for a single PSD layer in a Live2D character manifest."""

    name: str
    group: str
    depth: int = 1
    width: int = 1024
    height: int = 1024
    opacity: float = 1.0

    def is_visible(self) -> bool:
        return (
            self.width > 0
            and self.height > 0
            and 0.0 < self.opacity <= 1.0
        )


def parse_layers_input(raw: Any) -> list[LayerDescriptor]:
    """Parse layer descriptors from a JSON string or list of dicts."""
    if isinstance(raw, str):
        data = json.loads(raw)
    else:
        data = raw
    if not isinstance(data, list):
        raise ValueError("layers must be a list of layer descriptor objects (or JSON array string)")
    layers: list[LayerDescriptor] = []
    for idx, item in enumerate(data):
        if not isinstance(item, dict):
            raise ValueError(f"Layer #{idx} must be a JSON object")
        layers.append(
            LayerDescriptor(
                name=str(item.get("name", "")),
                group=str(item.get("group", "")),
                depth=int(item.get("depth", 1)),
                width=int(item.get("width", 1024)),
                height=int(item.get("height", 1024)),
                opacity=float(item.get("opacity", 1.0)),
            )
        )
    return layers


def is_canonical_group(group: str) -> bool:
    return group.strip().lower() in CANONICAL_GROUPS


def is_valid_layer_name(name: str) -> bool:
    trimmed = name.strip()
    if not trimmed or len(trimmed) != len(name):
        return False
    return bool(_VALID_NAME_RE.match(name))


def find_unpaired_symmetry(layers: Iterable[LayerDescriptor]) -> list[str]:
    """Return sorted list of unpaired `_L` / `_R` anatomical layer names."""
    left_stems: set[str] = set()
    right_stems: set[str] = set()
    for layer in layers:
        trimmed = layer.name.strip()
        if trimmed.endswith("_L"):
            stem = trimmed[:-2]
            if stem:
                left_stems.add(stem)
        elif trimmed.endswith("_R"):
            stem = trimmed[:-2]
            if stem:
                right_stems.add(stem)
    unpaired = [f"{stem}_L" for stem in left_stems - right_stems]
    unpaired.extend(f"{stem}_R" for stem in right_stems - left_stems)
    unpaired.sort()
    return unpaired


def _contains_any(haystack: str, needles: tuple[str, ...]) -> bool:
    return any(n in haystack for n in needles)


def lint_manifest(layers: list[LayerDescriptor]) -> dict[str, Any]:
    """Validate a Live2D PSD layer manifest and return a structured report."""
    group_counts: dict[str, int] = {g: 0 for g in CANONICAL_GROUPS}
    errors: list[str] = []
    warnings: list[str] = []

    if not layers:
        errors.append("Layer manifest is empty")
        return {
            "valid": False,
            "score": 0,
            "errors": errors,
            "warnings": warnings,
            "group_counts": group_counts,
            "unpaired_symmetry": [],
        }

    seen_names: set[str] = set()
    duplicate_names: set[str] = set()
    hygiene_warning_count = 0

    has_face_base = False
    eye_layer_count = 0
    mouth_layer_count = 0
    hair_layer_count = 0
    has_hair_front = False
    has_hair_back = False
    body_layer_count = 0

    for idx, layer in enumerate(layers):
        trimmed_name = layer.name.strip()
        display_name = trimmed_name if trimmed_name else f"#{idx}"

        if not trimmed_name:
            errors.append(f"Layer #{idx} has an empty or whitespace-only name")
        else:
            if not is_valid_layer_name(layer.name):
                errors.append(
                    f'Layer "{display_name}" contains invalid characters or surrounding whitespace'
                )
            if trimmed_name in ("_L", "_R"):
                errors.append(
                    f'Symmetry layer "{trimmed_name}" is missing a base name before suffix'
                )
            if trimmed_name in seen_names:
                duplicate_names.add(trimmed_name)
            else:
                seen_names.add(trimmed_name)

        group_lc = layer.group.strip().lower()
        if not group_lc:
            errors.append(f'Layer "{display_name}" has an empty part group')
        else:
            group_counts[group_lc] = group_counts.get(group_lc, 0) + 1
            if group_lc not in CANONICAL_GROUPS:
                errors.append(f'Layer "{display_name}" uses unknown part group "{group_lc}"')

        if layer.depth > MAX_NESTING_DEPTH:
            warnings.append(
                f'Excessive nesting depth ({layer.depth} > {MAX_NESTING_DEPTH}) on layer "{display_name}"'
            )
            hygiene_warning_count += 1

        if not (0.0 <= layer.opacity <= 1.0):
            errors.append(
                f'Out-of-range opacity ({layer.opacity}) on layer "{display_name}" (expected 0.0..=1.0)'
            )
        elif layer.opacity == 0.0:
            warnings.append(f'Zero-opacity invisible layer: "{display_name}"')
            hygiene_warning_count += 1

        if layer.width <= 0 or layer.height <= 0:
            warnings.append(
                f'Zero-dimension layer ({layer.width}x{layer.height}): "{display_name}"'
            )
            hygiene_warning_count += 1

        if layer.is_visible() and trimmed_name:
            name_lc = trimmed_name.lower()
            if group_lc in ("face", "head") and _contains_any(name_lc, ("face", "skin", "head_base")):
                has_face_base = True
            if group_lc == "eyes" or _contains_any(name_lc, ("eye", "iris", "sclera", "pupil", "eyelash")):
                eye_layer_count += 1
            if group_lc == "mouth" or _contains_any(name_lc, ("mouth", "lip")):
                mouth_layer_count += 1
            if group_lc == "hair" or _contains_any(name_lc, ("hair", "bang", "ahoge", "ponytail")):
                hair_layer_count += 1
                if _contains_any(name_lc, ("front", "bang", "side", "fringe")):
                    has_hair_front = True
                if _contains_any(name_lc, ("back", "rear")):
                    has_hair_back = True
            if group_lc == "body" or _contains_any(
                name_lc, ("body", "torso", "neck", "chest", "outfit", "cloth")
            ):
                body_layer_count += 1

    for dup in sorted(duplicate_names):
        errors.append(f'Duplicate layer name: "{dup}"')

    unpaired = find_unpaired_symmetry(layers)
    for item in unpaired:
        if item.endswith("_L"):
            counterpart = f"{item[:-2]}_R"
        elif item.endswith("_R"):
            counterpart = f"{item[:-2]}_L"
        else:
            continue
        errors.append(
            f'Unpaired symmetry layer: "{item}" is missing matching "{counterpart}"'
        )

    coverage_score = 0
    if has_face_base:
        coverage_score += 20
    else:
        warnings.append("Missing essential rig layer: face base (face/head group)")

    if eye_layer_count == 0:
        warnings.append("Missing essential rig layers: eyes")
    elif eye_layer_count == 1:
        coverage_score += 10
        warnings.append("Incomplete eye rig: provide paired _L/_R or open/closed/iris eye layers")
    else:
        coverage_score += 20

    if mouth_layer_count == 0:
        warnings.append("Missing essential rig layers: mouth")
    elif mouth_layer_count == 1:
        coverage_score += 10
        warnings.append(
            "Incomplete mouth rig: separate open/closed or upper/lower mouth layers recommended"
        )
    else:
        coverage_score += 20

    if hair_layer_count == 0:
        warnings.append("Missing essential rig layers: hair")
    elif has_hair_front and has_hair_back:
        coverage_score += 20
    else:
        coverage_score += 10
        warnings.append(
            "Incomplete hair rig: include both front and back hair layers for head-turn parallax"
        )

    if body_layer_count > 0:
        coverage_score += 20
    else:
        warnings.append("Missing essential rig layer: body")

    raw_score = coverage_score - (len(errors) * 10) - (hygiene_warning_count * 3)
    score = max(0, min(100, raw_score))
    return {
        "valid": len(errors) == 0,
        "score": score,
        "errors": errors,
        "warnings": warnings,
        "group_counts": group_counts,
        "unpaired_symmetry": unpaired,
    }


def check_symmetry_pairs(layers: list[LayerDescriptor]) -> dict[str, Any]:
    """Check `_L` / `_R` anatomical layer pairing and return matched and unpaired pairs."""
    left_stems: set[str] = set()
    right_stems: set[str] = set()
    for layer in layers:
        trimmed = layer.name.strip()
        if trimmed.endswith("_L") and trimmed[:-2]:
            left_stems.add(trimmed[:-2])
        elif trimmed.endswith("_R") and trimmed[:-2]:
            right_stems.add(trimmed[:-2])
    matched = sorted(left_stems & right_stems)
    unpaired = find_unpaired_symmetry(layers)
    return {
        "symmetric": len(unpaired) == 0,
        "matched_pairs": [{"base": stem, "left": f"{stem}_L", "right": f"{stem}_R"} for stem in matched],
        "unpaired_symmetry": unpaired,
        "total_pairs_found": len(matched),
        "total_unpaired": len(unpaired),
    }


def score_rig_readiness(layers: list[LayerDescriptor]) -> dict[str, Any]:
    """Compute the deterministic 0-100 Live2D rig readiness score and breakdown."""
    report = lint_manifest(layers)
    score = report["score"]
    if score >= 90 and report["valid"]:
        tier = "ready"
    elif score >= 60:
        tier = "needs_cleanup"
    else:
        tier = "incomplete"
    return {
        "score": score,
        "tier": tier,
        "valid": report["valid"],
        "error_count": len(report["errors"]),
        "warning_count": len(report["warnings"]),
        "errors": report["errors"],
        "warnings": report["warnings"],
        "group_counts": report["group_counts"],
    }
