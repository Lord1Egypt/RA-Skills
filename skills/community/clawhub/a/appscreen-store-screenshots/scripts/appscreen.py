"""Prepare and export AppScreen projects from local screenshot files."""

import argparse
import base64
import io
import json
from pathlib import Path
import struct
import subprocess
import time
import zipfile


ORIGIN = "https://appscreen-studio.liuguolin-20083177.workers.dev"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class RendererBusy(Exception):
    pass


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def post(path, payload, accept):
    command = [
        "curl", "-sS", "--connect-timeout", "8", "--max-time", "60",
        "-H", "Content-Type: application/json", "-H", f"Accept: {accept}",
        "--data-binary", "@-", "--write-out", "\n%{http_code}", ORIGIN + path,
    ]
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    try:
        response = subprocess.check_output(command, input=body)
    except subprocess.CalledProcessError as error:
        if error.returncode not in {7, 28, 35, 52, 56}:
            raise
        response = subprocess.check_output(command, input=body)
    body, _, status = response.rpartition(b"\n")
    if status == b"429":
        raise RendererBusy("AppScreen renderer is busy.")
    if not status.startswith(b"2"):
        detail = body[:400].decode("utf-8", errors="replace")
        raise ValueError(f"AppScreen HTTP {status.decode()}: {detail}")
    return body


def call_tool(name, arguments):
    # AppScreen accepts standalone tools/call requests over its stateless MCP endpoint.
    reply = json.loads(post("/api/mcp", {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments},
    }, "application/json, text/event-stream"))
    if "error" in reply:
        raise ValueError(reply["error"]["message"])
    result = reply["result"]
    if result.get("isError"):
        message = result["content"][0]["text"]
        if "Retry in 20 seconds" in message:
            raise RendererBusy(message)
        raise ValueError(message)
    return result


def image_data_url(path):
    mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
    if path.suffix.lower() not in mime:
        raise ValueError(f"Use a PNG or JPEG screenshot: {path}")
    if path.stat().st_size > 6 * 1024 * 1024:
        raise ValueError(f"Screenshot exceeds 6 MiB: {path}")
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime[path.suffix.lower()]};base64,{encoded}"


def fill_slide(slide, entry, source_dir, locale):
    art = slide.get("layeredArt")
    if art:
        if {"image", "title", "subtitle"} & entry.keys():
            raise ValueError(f"Use image and text layer IDs for {slide['id']}.")
        layers = {layer["id"]: layer for layer in art["layers"]}
        for layer_id in entry.get("hiddenLayers", []):
            layers[layer_id]["hidden"] = True
        for layer_id, path in entry.get("images", {}).items():
            layer = layers.get(layer_id, {})
            if layer.get("kind") not in {"image", "device"}:
                raise ValueError(f"No image or device layer {layer_id} in {slide['id']}.")
            layer["image"] = image_data_url(source_dir / path)
        for layer_id, text in entry.get("text", {}).items():
            layer = layers.get(layer_id, {})
            if layer.get("kind") != "text":
                raise ValueError(f"No text layer {layer_id} in {slide['id']}.")
            layer["text"] = text
        return

    if {"images", "text", "hiddenLayers"} & entry.keys():
        raise ValueError(f"Slide {slide['id']} uses image, title and subtitle fields.")
    if "image" in entry:
        slide["image"] = image_data_url(source_dir / entry["image"])
    if {"title", "subtitle"} & entry.keys():
        if slide.get("sourceArtwork"):
            raise ValueError(f"Slide {slide['id']} has flattened artwork. Choose an editable template.")
        translations = slide.setdefault("translations", {})
        current = translations.get(locale, slide)
        translations[locale] = {
            field: entry.get(field, current[field]) for field in ("title", "subtitle")
        }


def prepare(project, recipe, source_dir):
    locale = recipe["locale"]
    entries = recipe["slides"]
    ids = [entry["id"] for entry in entries]
    if not 1 <= len(ids) <= 10 or len(ids) != len(set(ids)):
        raise ValueError("Select 1 to 10 unique slide IDs.")
    slides = {slide["id"]: slide for slide in project["slides"]}
    for entry in entries:
        fill_slide(slides[entry["id"]], entry, source_dir, locale)
    return {**project, "name": recipe.get("name", project["name"]),
            "locale": locale, "slides": [slides[slide_id] for slide_id in ids]}


def render(project, suffix, slide_id):
    if suffix == ".zip":
        payload = {"project": project, "format": "zip"}
        if slide_id:
            payload["slides"] = [slide_id]
        data = post("/api/render", payload, "application/zip")
        if not zipfile.is_zipfile(io.BytesIO(data)):
            raise ValueError("AppScreen returned an invalid ZIP.")
        return data

    slide_id = slide_id or project["slides"][0]["id"]
    slides = [slide for slide in project["slides"] if slide["id"] == slide_id]
    if not slides:
        raise ValueError(f"Slide ID does not exist: {slide_id}")
    if slide_id != project["slides"][0]["id"]:
        slides = [{**slides[0], "coverTypography": False}]
    result = call_tool("render_screenshot", {"project": {**project, "slides": slides}})
    image = next((item for item in result["content"] if item["type"] == "image"), None)
    if image is None or image.get("mimeType") != "image/png":
        raise ValueError("MCP render did not return a PNG.")
    data = base64.b64decode(image["data"], validate=True)
    info = result["structuredContent"]
    if (len(data) < 33 or not data.startswith(PNG_SIGNATURE) or data[25] != 2
            or struct.unpack(">II", data[16:24]) != (info["width"], info["height"])):
        raise ValueError("MCP render did not return an RGB PNG of the declared size.")
    return data


def render_with_retry(project, suffix, slide_id=None):
    try:
        return render(project, suffix, slide_id)
    except RendererBusy:
        time.sleep(20)
        return render(project, suffix, slide_id)


def write_file(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    print(path)


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="List available AppScreen templates")
    template = commands.add_parser("template", help="Download an editable template project")
    template.add_argument("id")
    template.add_argument("device")
    template.add_argument("output", type=Path)
    compose = commands.add_parser("prepare", help="Fill an AppScreen project with local images and copy")
    compose.add_argument("template", type=Path)
    compose.add_argument("recipe", type=Path)
    compose.add_argument("output", type=Path)
    output = commands.add_parser("export", help="Render a PNG or ZIP from a prepared project")
    output.add_argument("project", type=Path)
    output.add_argument("output", type=Path)
    output.add_argument("--slide")
    args = parser.parse_args()

    try:
        if args.command == "list":
            print(json_bytes(call_tool("list_templates", {})["structuredContent"]).decode(), end="")
        elif args.command == "template":
            result = call_tool("get_template", {"id": args.id, "device": args.device})
            write_file(args.output, json_bytes(result["structuredContent"]["project"]))
        elif args.command == "prepare":
            project = prepare(read_json(args.template), read_json(args.recipe), args.recipe.parent)
            write_file(args.output, json_bytes(project))
        else:
            suffix = args.output.suffix.lower()
            if suffix not in {".png", ".zip"}:
                raise ValueError("Use a .png or .zip output path.")
            project = read_json(args.project)
            write_file(args.output, render_with_retry(project, suffix, args.slide))
    except (KeyError, ValueError, OSError, subprocess.CalledProcessError, RendererBusy) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
