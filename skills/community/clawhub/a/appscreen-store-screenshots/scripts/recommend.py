"""Recommend AppScreen templates, render comparable previews, and save a choice."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import math
from pathlib import Path
import re
import struct
import subprocess
import tempfile

from appscreen import (
    PNG_SIGNATURE, RendererBusy, call_tool, image_data_url,
    json_bytes, read_json, render_with_retry, write_file,
)


SCORE_WEIGHTS = {
    "detail": (0.50, 0.25, 0.15, 0.10),
    "balanced": (0.37, 0.20, 0.13, 0.30),
    "visual": (0.27, 0.20, 0.08, 0.45),
}


def template_relevance(template, category, keywords):
    kind = template["category"].casefold()
    category_match = 2 if kind == category else int(kind == "multipurpose")
    label = f"{template['id']} {template['name']}".casefold()
    return category_match, sum(word in label for word in keywords)


def inspect_slide(slide, output_aspect, source_aspect):
    art = slide.get("layeredArt")
    if not art:
        return None
    layers = [layer for layer in art["layers"] if not layer.get("hidden") and layer.get("opacity", 1) > 0]
    devices = [layer for layer in layers if layer["kind"] == "device"]
    text = sorted((layer for layer in layers if layer["kind"] == "text" and layer["text"].strip()),
                  key=lambda layer: -layer["size"])
    if len(devices) != 1 or not text:
        return None

    width, height = art["width"], art["height"]
    view_width, view_height = min(width, height * output_aspect), min(height, width / output_aspect)
    x0, y0 = (width - view_width) / 2, (height - view_height) / 2
    x1, y1 = x0 + view_width, y0 + view_height
    if not (x0 < text[0]["x"] < x1 and y0 < text[0]["y"] < y1):
        return None

    device = devices[0]
    angle = abs((device.get("rotation", 0) + 180) % 360 - 180)
    if angle > 45:
        return None
    rad = math.radians(angle)
    w, h = device["width"], device["height"]
    dx = (w * math.cos(rad) + h * math.sin(rad)) / 2
    dy = (w * math.sin(rad) + h * math.cos(rad)) / 2
    x, y = device["x"], device["y"]
    overlap_x = max(0, min(x1, x + dx) - max(x0, x - dx))
    overlap_y = max(0, min(y1, y + dy) - max(y0, y - dy))
    visible = overlap_x * overlap_y / (4 * dx * dy)
    aspect = (w / h) / source_aspect
    fit = min(aspect, 1 / aspect)
    if visible < 0.45 or fit < 0.55:
        return None

    slot = {"templateSlide": slide["id"], "imageLayer": device["id"], "titleLayer": text[0]["id"]}
    if len(text) > 1:
        slot["subtitleLayer"] = text[1]["id"]
    overlays = [
        layer["id"] for layer in layers[layers.index(device) + 1:]
        if layer["kind"] == "image" and abs(layer["x"] - x) < dx + layer["width"] / 2
        and abs(layer["y"] - y) < dy + layer["height"] / 2
    ]
    if overlays:
        slot["hiddenLayers"] = overlays
    area = min(1, visible * w * h / (view_width * view_height))
    return slot, (visible, fit, 1 - angle / 45, area)


def choose_templates(catalog, load, spec, output_aspect):
    category = spec["category"].strip().casefold()
    keywords = {word.strip().casefold() for word in spec.get("keywords", []) if word.strip()}
    weights = SCORE_WEIGHTS[spec["content"]]
    relevance = {template["id"]: template_relevance(template, category, keywords) for template in catalog}
    candidates = sorted(
        (template for template in catalog if template.get("editableLayers")),
        key=lambda template: (*(-value for value in relevance[template["id"]]), template["id"]),
    )
    ranked = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        for offset in range(0, len(candidates), 8):
            batch = candidates[offset:offset + 8]
            for template, project in zip(batch, pool.map(load, batch)):
                slots = [
                    result for slide in project["slides"]
                    if (result := inspect_slide(slide, output_aspect, spec["sourceAspect"]))
                ]
                if project["device"] != spec["device"] or len(slots) < spec.get("minSlides", 1):
                    continue
                geometry = slots[0][1]
                score = sum(weight * value for weight, value in zip(weights, geometry))
                key = (*(-value for value in relevance[template["id"]]), -score, template["id"])
                ranked.append((key, template, project, [slot for slot, _ in slots], geometry))
            if len(ranked) >= 3:
                break
    if len(ranked) < 3:
        raise ValueError(f"Only {len(ranked)} templates fit this device, source image and slide count.")
    return sorted(ranked, key=lambda item: item[0])[:3]


def render_previews(slides, device, locale, dimensions):
    project = {"version": 1, "name": "AppScreen preview", "device": device, "locale": locale}
    # Each candidate is a cover, so render it as the first slide of its own project.
    images = [render_with_retry({**project, "slides": [slide]}, ".png") for slide in slides]
    if any(
        len(image) < 33 or not image.startswith(PNG_SIGNATURE) or image[25] != 2
        or struct.unpack(">II", image[16:24]) != dimensions for image in images
    ):
        raise ValueError("AppScreen returned incomplete or incorrectly sized preview images.")
    return images


def recommend(spec, source_dir, output):
    if output.exists():
        raise ValueError(f"Choose a new preview directory: {output}")
    if not spec["title"].strip() or not 0 < spec["sourceAspect"] or not 1 <= spec.get("minSlides", 1) <= 10:
        raise ValueError("Provide a headline, a positive source aspect ratio and 1 to 10 slides.")
    device = spec["device"]
    image = image_data_url(source_dir / spec["source"])
    preset = call_tool("get_screenshot_presets", {})["structuredContent"]["devices"][device]
    dimensions = (preset["width"], preset["height"])
    catalog = call_tool("list_templates", {})["structuredContent"]["templates"]

    def load(template):
        result = call_tool("get_template", {"id": template["id"], "device": device})
        return result["structuredContent"]["project"]

    recommendations = choose_templates(catalog, load, spec, dimensions[0] / dimensions[1])
    previews, entries = [], []
    for index, (_, template, project, slots, geometry) in enumerate(recommendations, 1):
        slot = slots[0]
        slide = deepcopy(next(slide for slide in project["slides"] if slide["id"] == slot["templateSlide"]))
        hidden = set(slot.get("hiddenLayers", []))
        for layer in slide["layeredArt"]["layers"]:
            if layer["id"] == slot["imageLayer"]:
                layer["image"] = image
            if layer["id"] in hidden:
                layer["hidden"] = True
            if layer["kind"] == "text":
                if layer["id"] == slot["titleLayer"]:
                    layer["text"] = spec["title"]
                else:
                    layer["hidden"] = True
        previews.append(slide)
        template_id = template["id"]
        if not re.fullmatch(r"[a-z0-9-]+", template_id):
            raise ValueError(f"Invalid template ID: {template_id}")
        entries.append({
            "templateId": template_id, "name": template["name"], "category": template["category"],
            "preview": f"{index:02}-{template_id}.png", "templateSlots": slots,
            "visibleFrame": round(geometry[0], 2), "sourceAspectFit": round(geometry[1], 2),
            "frameRotation": round(45 * (1 - geometry[2]), 1),
        })

    images = render_previews(previews, device, spec["locale"], dimensions)
    output.mkdir(parents=True)
    for candidate, data in zip(entries, images):
        write_file(output / candidate["preview"], data)
    write_file(output / "recommendations.json", json_bytes({"device": device, "candidates": entries}))


def save_choice(recommendations, index, config_path):
    choice = recommendations["candidates"][index - 1]
    config = read_json(config_path) if config_path.exists() else {}
    slots = choice["templateSlots"]
    if len(config.get("scenes", [])) > len(slots):
        raise ValueError("This template has fewer compatible slides than the configured scenes.")
    device = config.setdefault("devices", {}).setdefault(recommendations["device"], {})
    device.update(templateId=choice["templateId"], templateSlots=slots)
    with tempfile.NamedTemporaryFile(dir=config_path.parent, prefix=".appscreen-", delete=False) as output:
        pending = Path(output.name)
    try:
        pending.write_bytes(json_bytes(config))
        if config_path.exists():
            pending.chmod(config_path.stat().st_mode & 0o777)
        pending.replace(config_path)
    finally:
        pending.unlink(missing_ok=True)
    print(f"Saved {choice['templateId']} for {recommendations['device']} in {config_path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    suggest = commands.add_parser("recommend")
    suggest.add_argument("spec", type=Path)
    suggest.add_argument("output", type=Path)
    select = commands.add_parser("select")
    select.add_argument("recommendations", type=Path)
    select.add_argument("choice", type=int, choices=(1, 2, 3))
    select.add_argument("config", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "recommend":
            recommend(read_json(args.spec), args.spec.parent, args.output)
        else:
            save_choice(read_json(args.recommendations), args.choice, args.config)
    except (KeyError, ValueError, OSError, subprocess.CalledProcessError, RendererBusy) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
