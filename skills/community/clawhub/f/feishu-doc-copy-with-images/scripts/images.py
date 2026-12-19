"""Transform and compare Lark DocxXML fragments locally."""
import argparse
import json
import math
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET


def normalize(xml):
    if not xml.strip() or re.search(r"<!DOCTYPE|<!ENTITY", xml, re.I):
        raise ValueError("Empty or unsupported XML")
    root = ET.fromstring("<doc>" + xml + "</doc>")
    sizes = []
    for node in root.iter():
        node.attrib.pop("id", None)
        if any(attr in node.attrib for attr in ("path", "href")) and node.tag != "a":
            raise ValueError("External media not supported")
        if node.tag != "img":
            continue
        if not re.fullmatch(r"[A-Za-z0-9_-]+", node.get("src", "")):
            raise ValueError("Expected an accessible image token")
        scale = float(node.attrib.pop("scale", "1"))
        pair = []
        for attr in ("width", "height"):
            number = float(node.get(attr, "0"))
            if not (0 < scale and 0 < number and math.isfinite(number * scale)):
                raise ValueError("Missing or invalid image dimensions")
            pair.append(max(1, round(number * scale)))
            node.set(attr, str(pair[-1]))
        sizes.append(pair)
    text = " ".join("".join(root.itertext()).split())
    if not sizes and not text:
        raise ValueError("No supported content")
    return "".join(ET.tostring(n, encoding="unicode") for n in root), sizes, text


def read(path):
    if not path.exists():
        raise SystemExit(
            f"找不到文件：{path}。请先运行 lark-cli docs +fetch --doc <文档链接或 token> "
            f"--doc-format xml --detail with-ids --as user > {path.name} 后再重试。"
        )
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise SystemExit(f"{path} 不是有效的 JSON：请确认它是 lark-cli docs +fetch 的输出。")
    if "data" not in obj or "document" not in obj.get("data", {}) or "content" not in obj["data"]["document"]:
        raise SystemExit(f"{path} 里没有 data.document.content：请确认 docs +fetch 带了 --doc-format xml。")
    try:
        return normalize(obj["data"]["document"]["content"])
    except (ValueError, ET.ParseError) as exc:
        raise SystemExit(f"{path} 的文档 XML 无法处理（{exc}）：请确认文档有正文或图片，且不是空文档。")


def main():
    for stream in (sys.stderr, sys.stdout):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["prepare", "verify"])
    parser.add_argument("source", type=Path)
    parser.add_argument("other", type=Path)
    args = parser.parse_args()
    xml, sizes, text = read(args.source)
    if args.mode == "prepare":
        if args.other.exists():
            raise SystemExit(f"输出文件已存在：{args.other}。请换一个文件名（如 copy2.xml），本工具不覆盖已有文件。")
        with args.other.open("x", encoding="utf-8") as stream:
            stream.write(xml)
    else:
        _, actual, body = read(args.other)
        if sizes != actual or body != text:
            raise SystemExit(
                f"核对失败：图片显示尺寸或正文与源文档不一致（源 {len(sizes)} 张图，副本 {len(actual)} 张图）。"
                "请重新复制并检查副本图片宽高。"
            )
    print(args.mode, "OK, images:", len(sizes))


if __name__ == "__main__":
    main()
