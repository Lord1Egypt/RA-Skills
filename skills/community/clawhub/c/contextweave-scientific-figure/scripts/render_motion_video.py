#!/usr/bin/env python3
"""
CW Motion Studio V5 turns a structured ContextWeave SVG and a
`cw-presentation-motion-v1` storyboard into:
  1. Offline interactive HTML player in English or Chinese
  2. Multi-aspect H.264 video, keyframes, covers and synchronized SubRip captions

Reads CW `final.svg` purely read-only and addresses nodes/edges solely by decoded CW IDs.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import html as html_lib
import http.client
import importlib.util
import io
import json
import math
import os
import re
import secrets
import shlex
import shutil
import struct
import subprocess
import sys
import tempfile
import textwrap
import urllib.error
import urllib.parse
import urllib.request
import wave
import xml.etree.ElementTree as ET
from array import array
from collections.abc import Iterator
from contextlib import contextmanager
from fractions import Fraction
from pathlib import Path
from typing import Any

DASHSCOPE_TTS_ENDPOINT = "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation"
DEFAULT_PLATFORM = "xhs-9x16"
PLATFORMS = {
    "xhs-9x16": ("portrait", 1080, 1920),
    "shorts-9x16": ("shorts", 1080, 1920),
    "reels-9x16": ("shorts", 1080, 1920),
    "tiktok-9x16": ("shorts", 1080, 1920),
    "x-16x9": ("landscape", 1920, 1080),
    "linkedin-16x9": ("landscape", 1920, 1080),
    "social-1x1": ("square", 1080, 1080),
}
COVER_SIZES = {"3:4": (1080, 1440), "16:9": (1280, 720), "9:16": (1080, 1920)}
TTS_DEFAULTS = {
    "dashscope": ("qwen3-tts-flash", "Neil", "DASHSCOPE_API_KEY"),
    "openai": ("gpt-4o-mini-tts", "onyx", "OPENAI_API_KEY"),
    "elevenlabs": ("eleven_multilingual_v2", "JBFqnCBsd6RMkjVDRZzb", "ELEVENLABS_API_KEY"),
    "edge-tts": ("edge-tts", "en-US-AndrewMultilingualNeural", None),
}
TTS_SPEEDS = {"zh": 1.22, "en": 1.08}
UI_LABELS = {
    "en": {
        "play": "Play", "pause": "Pause", "prev": "Prev", "next": "Next", "replay": "Replay",
        "mute": "Mute", "unmute": "Unmute", "progress": "Playback progress", "narration": "Narration",
        "brandFooter": "Made with ContextWeave", "watermarkSubtext": "Science Visualized",
        "promoTagline": "One diagram -> Animated breakdown", "coverBadge": "Animated Pathway Breakdown",
        "coverFooter": "Interactive Mechanism Diagram · Offline Ready",
    },
    "zh": {
        "play": "播放", "pause": "暂停", "prev": "上一幕", "next": "下一幕", "replay": "重播",
        "mute": "静音", "unmute": "开启声音", "progress": "播放进度", "narration": "配音",
        "brandFooter": "Made with ContextWeave", "watermarkSubtext": "",
        "promoTagline": "一张科学图，自动生成分镜动画", "coverBadge": "动态全通路拆解",
        "coverFooter": "全景结构机制图解 · 可离线交互",
    },
}
NARRATION_PRE_PAD = 0.14
NARRATION_SAMPLE_RATE = 48_000
PLATE_CROP = [0.06, 0.03, 0.53, 0.94]
BAR_SUFFIX = ".__cw_bar_false"
EDGE_ID = re.compile(r"(?:(.+)\.)?\((.+?) (<->|->|<-|--) (.+)\)\[\d+\]")


def decode_svg_class_id(class_attr: str) -> tuple[str, list[str]]:
    """Decode the URL-safe Base64 CW ID stored as the first token of a <g class='...'> attribute."""
    tokens = [t for t in (class_attr or "").strip().split() if t]
    if not tokens:
        return "", []
    first = tokens[0]
    if first in {"shape", "connection", "text", "appendix-icon", "blend"} or first.startswith("fill-") or first.startswith("stroke-"):
        return "", tokens
    try:
        b64 = first.replace("-", "+").replace("_", "/")
        pad = (-len(b64)) % 4
        if pad:
            b64 += "=" * pad
        raw = base64.b64decode(b64, validate=True).decode("utf-8")
        decoded = html_lib.unescape(raw)
        return decoded, tokens[1:]
    except (ValueError, UnicodeError):
        return "", tokens


def edge_endpoints(edge_id: str, node_ids: set[str]) -> tuple[str, str] | tuple[None, None]:
    match = EDGE_ID.fullmatch(edge_id)
    if not match:
        return None, None
    scope, source, direction, target = match.groups()
    if direction == "<-":
        source, target = target, source

    def qualify(endpoint: str) -> str:
        if scope and (f"{scope}.{endpoint}" in node_ids or endpoint not in node_ids):
            return f"{scope}.{endpoint}"
        return endpoint

    return qualify(source), qualify(target)


def inspect_svg(svg_path: Path) -> dict[str, Any]:
    """Parse decoded CW IDs, source labels, annotations and plate geometry without image data."""
    root = ET.parse(svg_path).getroot()
    if root.tag.rsplit("}", 1)[-1] != "svg":
        raise ValueError("Expected an SVG document")
    inner = next((el for el in root.iterfind(".//{*}svg") if "d2-svg" in el.get("class", "").split()), root)
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    bars: list[dict[str, Any]] = []
    specials: list[dict[str, Any]] = []
    appendices: list[dict[str, Any]] = []
    plate = None

    for elem in inner.iterfind(".//{*}g"):
        cls = elem.get("class", "")
        annotation = elem.find("{*}title")
        title = "".join(annotation.itertext()).strip() if annotation is not None else ""
        if "appendix-icon" in cls.split():
            appendices.append({
                "transform": elem.get("transform", ""),
                "title": title,
            })
            continue
        cw_id, extra = decode_svg_class_id(cls)
        if not cw_id:
            continue
        label = " ".join(part.strip() for el in elem.findall("{*}text") for part in el.itertext() if part.strip())
        paint = elem.find("{*}g[@data-label-paint]")
        if not label and paint is not None:
            label = paint.get("aria-label", "")
        entry = {"id": cw_id, "extra_classes": extra, "title": title, "label": label}
        if cw_id.endswith(BAR_SUFFIX):
            entry["edge_id"] = cw_id.removesuffix(BAR_SUFFIX)
            bars.append(entry)
        elif cw_id.startswith("__cw_"):
            specials.append(entry)
            if cw_id == "__cw_plate":
                image = elem.find(".//{*}image")
                plate = {"id": cw_id, "image_box": {
                    key: image.get(key, "0") for key in ("x", "y", "width", "height")
                } if image is not None else None}
        elif EDGE_ID.fullmatch(cw_id):
            edges.append(entry)
        else:
            nodes.append(entry)

    node_ids = {node["id"] for node in nodes}
    bar_ids = {bar["edge_id"]: bar["id"] for bar in bars}
    for edge in edges:
        edge["source"], edge["target"] = edge_endpoints(edge["id"], node_ids)
        edge["inhibit_bar_id"] = bar_ids.get(edge["id"])
        edge["is_inhibit"] = "cw_inhibit" in edge["extra_classes"] or edge["inhibit_bar_id"] is not None

    return {
        "svg_path": str(svg_path),
        "view_box": inner.get("viewBox", ""),
        "detected_lang": detect_svg_language(inner),
        "document_title": root.findtext("{*}title") or inner.findtext("{*}title") or "",
        "plate": plate,
        "specials": specials,
        "nodes": nodes,
        "edges": edges,
        "inhibit_bars": bars,
        "appendices": appendices,
    }


def detect_svg_language(svg: ET.Element) -> str:
    labels = ["".join(text.itertext()) for text in svg.iterfind(".//{*}text")]
    labels.extend(element.get("aria-label", "") for element in svg.iterfind(".//*[@data-label-paint]"))
    if not any(labels):
        labels.append(svg.findtext("{*}title") or "")
    return "zh" if re.search(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]", " ".join(labels)) else "en"


def tts_defaults(provider: str, lang: str) -> tuple[str, str]:
    model, voice, _ = TTS_DEFAULTS[provider]
    if provider == "edge-tts" and lang == "zh":
        voice = "zh-CN-YunxiNeural"
    return model, voice


def scaffold_storyboard(svg_path: Path, lang: str = "auto") -> dict[str, Any]:
    inventory = inspect_svg(svg_path)
    inventory.pop("svg_path")
    if lang == "auto":
        lang = inventory["detected_lang"]
    english = lang == "en"
    has_plate = inventory["plate"] is not None
    labels = {node["id"]: node["label"] or node["title"] for node in inventory["nodes"]}
    nodes = [node["id"] for node in inventory["nodes"] if ".__cw_" not in node["id"]]
    edges = inventory["edges"]
    node_ids = set(nodes)
    ancestors = {
        node: [node[:i] for i, char in enumerate(node) if char == "." and node[:i] in node_ids]
        for node in nodes
    }
    containers = {parent for parents in ancestors.values() for parent in parents}
    top_level = [node for node in nodes if not ancestors[node] and node not in containers]
    if has_plate and containers and top_level:
        anatomy = top_level
    else:
        incoming = {edge["target"] for edge in edges}
        candidates = top_level if has_plate and top_level else [node for node in nodes if node not in containers]
        roots = [node for node in candidates if node not in incoming]
        anatomy = (roots or candidates or nodes)[:3]

    grouped: dict[str, list[str]] = {}
    anatomy_ids = set(anatomy)
    for node in nodes:
        if node not in anatomy_ids and (has_plate or node not in containers):
            scope = ancestors[node][0] if ancestors[node] else node if node in containers else ""
            grouped.setdefault(scope, []).append(node)
    details = [group[i:i + 8] for group in grouped.values() for i in range(0, len(group), 8)]
    if len(details) > 5:
        details = details[:4] + [[node for group in details[4:] for node in group]]
    groups = [anatomy, *details]
    scene_for_node = {node: index for index, group in enumerate(groups) for node in group}
    scene_edges: list[list[dict[str, Any]]] = [[] for group in groups]
    for edge in edges:
        index = max(min(1, len(groups) - 1), scene_for_node.get(edge["source"], 0), scene_for_node.get(edge["target"], 0))
        scene_edges[index].append(edge)

    opening = {
        "id": "opening_overview", "duration": 4.0, "accent": "#0F4C5C",
        "short_label": "Overview" if english else "全景总览",
        "show_all": True, "ambient_flow": True, "camera_targets": ["@all_content"], "camera_pad": 0.01,
        "badge": "Full Mechanism" if english else "完整机制一览",
        "headline": "Explore the Full Mechanism" if english else "全图拆解",
        "caption": "", "narration": "", "beats": [],
    }
    if not has_plate:
        opening.update(badge="Workflow" if english else "流程总览",
                       headline="Explore the Workflow" if english else "查看完整流程")
    scenes = [opening]
    for index, (group, related_edges) in enumerate(zip(groups, scene_edges)):
        if not group and not related_edges:
            continue
        step = max(1, math.ceil(len(group) / 4))
        batches = [group[i:i + step] for i in range(0, len(group), step)] or [[]]
        beats = [{"at": round(0.45 + i * 0.70, 2), "nodes": batch} for i, batch in enumerate(batches)]
        beat_for_node = {node: i for i, batch in enumerate(batches) for node in batch}
        focus = dict.fromkeys(group)
        for edge in related_edges:
            endpoints = (edge["source"], edge["target"])
            beat_index = max(beat_for_node.get(node, 0) for node in endpoints)
            beats[beat_index].setdefault("edges", []).append(edge["id"])
            focus.update(dict.fromkeys(node for node in endpoints if node in node_ids))
        targets = [node for node in focus if node not in containers]
        if index == 0 and has_plate:
            targets.insert(0, "@plate_crop")
        if not has_plate:
            for beat in beats:
                beat["nodes"] = list(dict.fromkeys(
                    item for node in beat["nodes"] for item in (*ancestors[node], node)
                ))
        focus.update(dict.fromkeys(parent for node in list(focus) for parent in ancestors[node]))
        if index == 0:
            scene_id = "anatomy"
            label = "Anatomy" if english else "解剖定位"
            headline = "Locate the Starting Structures" if english else "标出图上的起点和主体结构"
            if not has_plate:
                scene_id = "starting_point"
                label = "Starting point" if english else "起点"
        else:
            scene_id = f"mechanism_{index:02d}"
            label = f"Pathway {index:02d}" if english else f"通路 {index:02d}"
            if not has_plate:
                scopes = {ancestors[node][0] for node in group if ancestors[node]}
                label = f"Stage {index}" if english else f"阶段 {index}"
                if len(scopes) == 1:
                    label = labels[scopes.pop()] or label
            headline = label
        source_labels = [labels[node] for node in group if labels[node] and node not in containers]
        if source_labels:
            headline = " → ".join(source_labels[:2])
        scenes.append({
            "id": scene_id, "duration": 4.2, "accent": "#C88A2E" if index == 0 else "#0D9488",
            "short_label": label, "badge": label, "headline": headline, "caption": "", "narration": "",
            "camera_targets": targets or ["@all_content"], "camera_pad": 0.03 if index == 0 else 0.06,
            "dim_previous": index != 0, "keep_focus_nodes": list(focus), "beats": beats,
        })

    scenes.append({
        **opening, "id": "finale_overview", "is_finale": True, "duration": 3.0,
        "short_label": "Summary" if english else "全景回顾",
        "badge": "Recap" if english else "全景总结",
        "headline": "Review the Complete Mechanism" if english else "完整机制一图回顾",
    })
    case_id = svg_path.parent.name if svg_path.stem == "final" else svg_path.stem
    static_ids = {item["id"]: item for item in inventory["specials"]}
    section_title = " · ".join(labels[node] for node in nodes if node in containers and labels[node])
    title = static_ids.get("__cw_plate_title", {}).get("label") or inventory["document_title"] or section_title or case_id
    model, voice = tts_defaults("edge-tts", lang)
    story = {
        "schema": "cw-presentation-motion-v1", "case_id": case_id, "lang": lang,
        "format": "9:16", "width": 1080, "height": 1920, "fps": 30,
        "eyebrow": "Mechanism Explained" if english else "科学机制图解",
        "title": title, "subtitle": "", "brand_footer": UI_LABELS[lang]["brandFooter"],
        "promo_cta": {"enabled": True, "brand": "ContextWeave", "tagline": UI_LABELS[lang]["promoTagline"]},
        "watermark": {
            "enabled": True, "mode": "diagonal-anti-theft", "text": "ContextWeave",
            "subtext": UI_LABELS[lang]["watermarkSubtext"] if english else "科学机制图解",
            "opacity": 0.18, "angle": -28, "drift": True, "corner_badge": True,
        },
        "tts": {"provider": "edge-tts", "model": model, "voice": voice, "speed": TTS_SPEEDS[lang]},
        "hide_svg_ids": [item for item in ("__cw_plate_title", "__cw_plate_rule") if item in static_ids],
        "scenes": scenes,
        "svg_inventory": inventory,
    }
    if has_plate:
        story["content_plate_crop"] = PLATE_CROP.copy()
    else:
        story["eyebrow"] = "Scientific Workflow" if english else "科研流程图解"
        story["cover"] = {"play_badge": "Workflow walkthrough" if english else "流程动画"}
        scenes[-1]["headline"] = "Review the Workflow" if english else "全流程回顾"
    return story


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="__HTML_LANG__">
<head>
<meta charset="utf-8" />
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'nonce-__PLAYER_NONCE__'; style-src 'unsafe-inline'; img-src data:; font-src data:; media-src data:; base-uri 'none'; form-action 'none'" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>__PAGE_TITLE__</title>
<style>
  :root {
    --stage-w: __STAGE_W__px;
    --stage-h: __STAGE_H__px;
    --masthead-h: 206px;
    --masthead-pad: 38px 44px 12px 44px;
    --viewport-top: 200px;
    --viewport-h: 1216px;
    --deck-pad: 28px 40px 306px 40px;
    --promo-reveal-pad: 18px;
    --accent: #C88A2E;
    --ink: #0F2330;
    --ink-sub: #546A78;
    --paper: #F7F9FC;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }

  html, body {
    width: 100%;
    height: 100%;
    overflow: hidden;
    font-family: "PingFang SC", "Microsoft YaHei", "Noto Sans SC", "Segoe UI", system-ui, sans-serif;
    -webkit-font-smoothing: antialiased;
    text-rendering: geometricPrecision;
  }

  /* Interactive preview shell */
  body {
    background: radial-gradient(circle at 20% 15%, #192633 0%, #0D151D 58%, #070C12 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    color: var(--ink);
  }

  body.lang-en {
    font-family: "Inter", "Segoe UI", "Helvetica Neue", Arial, system-ui, sans-serif;
  }

  body.preset-shorts {
    --masthead-h: 216px;
    --masthead-pad: 56px 44px 10px 44px;
    --viewport-top: 210px;
    --viewport-h: 1170px;
    --deck-pad: 22px 110px 350px 40px;
  }

  body.preset-landscape {
    --masthead-h: 138px;
    --masthead-pad: 18px 48px 10px 48px;
    --viewport-top: 132px;
    --viewport-h: 740px;
    --deck-pad: 12px 48px 28px 48px;
    --promo-reveal-pad: 6px;
  }

  body.preset-square {
    --masthead-h: 132px;
    --masthead-pad: 16px 36px 9px 36px;
    --viewport-top: 126px;
    --viewport-h: 742px;
    --deck-pad: 12px 36px 24px 36px;
    --promo-reveal-pad: 6px;
  }

  body.export-mode {
    background: #FFFFFF;
    display: block;
  }

  .studio-shell {
    position: relative;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 14px;
    width: 100%;
    height: 100%;
    padding: 14px 20px;
  }

  body.export-mode .studio-shell {
    display: block;
    width: var(--stage-w);
    height: var(--stage-h);
    padding: 0;
  }

  .phone-stage-slot {
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
    flex: 1 1 auto;
    min-height: 0;
    width: 100%;
  }

  body.export-mode .phone-stage-slot {
    display: block;
    width: var(--stage-w);
    height: var(--stage-h);
  }

  .phone-bezel {
    position: absolute;
    width: var(--stage-w);
    height: var(--stage-h);
    transform-origin: center center;
    border-radius: 36px;
    overflow: hidden;
    box-shadow: 0 32px 90px rgba(0, 0, 0, 0.58), 0 0 0 1px rgba(255, 255, 255, 0.14);
    background: #FFFFFF;
    flex-shrink: 0;
  }

  body.export-mode .phone-bezel {
    position: relative;
    border-radius: 0;
    box-shadow: none;
    transform: none !important;
  }

  /* Presentation canvas */
  .promo-stage {
    position: relative;
    width: var(--stage-w);
    height: var(--stage-h);
    background:
      radial-gradient(ellipse 920px 560px at 50% 44%, rgba(255, 255, 255, 1) 35%, rgba(246, 249, 252, 0.94) 100%);
    overflow: hidden;
  }

  /* Subtle ambient glow keyed to current scene accent */
  .stage-aura {
    position: absolute;
    inset: 0;
    pointer-events: none;
    background:
      radial-gradient(760px 440px at 78% 12%, color-mix(in srgb, var(--accent) 11%, transparent), transparent 72%),
      radial-gradient(880px 540px at 18% 82%, color-mix(in srgb, var(--accent) 8%, transparent), transparent 74%);
    z-index: 1;
  }

  /* Top Editorial Masthead */
  .masthead {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: var(--masthead-h);
    padding: var(--masthead-pad);
    z-index: 24;
    background: linear-gradient(180deg, rgba(255, 255, 255, 0.99) 0%, rgba(255, 255, 255, 0.96) 84%, rgba(255, 255, 255, 0) 100%);
    display: flex;
    flex-direction: column;
    justify-content: flex-start;
  }

  .masthead-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 8px;
  }

  .eyebrow-pill {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    padding: 6px 16px;
    border-radius: 999px;
    background: color-mix(in srgb, var(--accent) 12%, #FFFFFF);
    border: 1.5px solid color-mix(in srgb, var(--accent) 30%, transparent);
    font-size: 18px;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: var(--accent);
  }

  .eyebrow-dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: var(--accent);
    box-shadow: 0 0 12px var(--accent);
  }

  .chapter-counter {
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 0.06em;
    color: var(--ink);
    background: #F1F5F9;
    padding: 6px 16px;
    border-radius: 999px;
    border: 1px solid rgba(15, 35, 48, 0.08);
    font-variant-numeric: tabular-nums;
  }

  .masthead-title {
    font-size: 48px;
    font-weight: 900;
    line-height: 1.12;
    letter-spacing: -0.02em;
    color: #0E2230;
    margin-bottom: 4px;
  }

  .masthead-sub {
    font-size: 23px;
    font-weight: 600;
    color: #4D6575;
    letter-spacing: 0.02em;
    margin-bottom: 12px;
  }

  /* Segmented timeline */
  .timeline-track {
    display: grid;
    grid-template-columns: repeat(var(--scene-count, 6), 1fr);
    gap: 10px;
    width: 100%;
  }

  .tl-seg {
    height: 7px;
    border-radius: 999px;
    background: #E2E8F0;
    overflow: hidden;
    position: relative;
  }

  .tl-fill {
    position: absolute;
    left: 0;
    top: 0;
    bottom: 0;
    width: 0%;
    border-radius: 999px;
    background: var(--accent);
  }

  /* Central Diagram Viewport */
  .svg-viewport {
    position: absolute;
    left: 0;
    right: 0;
    top: var(--viewport-top);
    height: var(--viewport-h);
    overflow: hidden;
    z-index: 10;
  }

  .svg-viewport.has-watermark { --diagram-top: 0px; }

  .diagram-window {
    position: absolute;
    inset: var(--diagram-top, 0px) 0 0;
    overflow: hidden;
  }

  .cw-watermark {
    position: absolute;
    top: 14px;
    right: 38px;
    z-index: 18;
    pointer-events: none;
    opacity: 0.28;
    align-items: center;
    gap: 8px;
    color: #334155;
    font-size: 17px;
    font-weight: 600;
    letter-spacing: 0.05em;
    line-height: 24px;
    white-space: nowrap;
  }

  .cw-watermark:not([hidden]) { display: flex; }

  #cw-watermark-overlay {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    z-index: 16;
    pointer-events: none;
  }

  #cw-watermark-overlay[hidden] { display: none; }

  .svg-viewport::before,
  .svg-viewport::after {
    content: "";
    position: absolute;
    left: 0;
    right: 0;
    height: 36px;
    pointer-events: none;
    z-index: 15;
  }
  .svg-viewport::before {
    top: var(--diagram-top, 0px);
    background: linear-gradient(180deg, rgba(255, 255, 255, 0.96) 0%, rgba(255, 255, 255, 0) 100%);
  }
  .svg-viewport::after {
    bottom: 0;
    background: linear-gradient(0deg, rgba(244, 248, 252, 0.96) 0%, rgba(244, 248, 252, 0) 100%);
  }

  #camera-rig {
    position: absolute;
    left: 0;
    top: 0;
    transform-origin: 0 0;
    will-change: transform;
  }

  #camera-rig > svg {
    display: block;
    overflow: visible;
  }

  /* Caption deck with a platform-specific safe area */
  .caption-deck {
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    height: auto;
    padding: var(--deck-pad);
    z-index: 25;
    background: linear-gradient(180deg, rgba(248, 250, 253, 0) 0%, rgba(244, 248, 252, 0.96) 14%, #EBF1F6 100%);
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
    gap: 0;
  }

  .caption-card {
    position: relative;
    flex-shrink: 0;
    background: rgba(255, 255, 255, 0.98);
    border-radius: 28px;
    padding: 0;
    border: 1.5px solid rgba(15, 35, 48, 0.08);
    box-shadow:
      0 20px 48px rgba(15, 35, 48, 0.10),
      0 4px 12px rgba(15, 35, 48, 0.04);
    overflow: hidden;
  }

  .caption-accent-bar {
    position: absolute;
    left: 0;
    top: 0;
    right: 0;
    height: 6px;
    background: var(--accent);
  }

  .caption-card-inner {
    padding: 20px 30px 20px 30px;
  }

  .caption-badge-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 8px;
  }

  .scene-badge {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    padding: 6px 18px;
    border-radius: 11px;
    background: color-mix(in srgb, var(--accent) 13%, #FFFFFF);
    color: var(--accent);
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 0.03em;
  }

  .brand-micro-pill {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    font-size: 17px;
    font-weight: 700;
    color: #7C90A0;
    letter-spacing: 0.02em;
    white-space: nowrap;
  }

  .brand-micro-pill[hidden] {
    display: none;
  }

  .caption-headline {
    font-size: 36px;
    font-weight: 900;
    line-height: 1.22;
    color: #0D2230;
    margin-bottom: 6px;
    letter-spacing: -0.015em;
  }

  .caption-body {
    font-size: 24px;
    font-weight: 500;
    line-height: 1.44;
    color: #3D5566;
    min-height: 35px;
  }

  .finale-promo-bar {
    display: none;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    padding: 0 34px;
    max-height: 0;
    opacity: 0;
    overflow: hidden;
    background: linear-gradient(98deg, #071926 0%, #0E2F44 58%, #0A2233 100%);
    border-top: 1px solid rgba(251, 191, 36, 0.28);
    color: #F8FAFC;
  }

  .finale-promo-brand {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    font-size: 23px;
    font-weight: 900;
    line-height: 1.3;
    color: #FFFFFF;
    letter-spacing: 0.02em;
    white-space: nowrap;
  }

  .finale-promo-tag {
    font-size: 22px;
    font-weight: 700;
    line-height: 1.3;
    color: #FDE68A;
    letter-spacing: 0.02em;
    white-space: nowrap;
  }

  .lang-en .masthead-title {
    font-size: 40px;
    line-height: 1.12;
  }

  .lang-en .masthead-sub { font-size: 20px; }
  .lang-en .scene-badge { font-size: 18px; }
  .lang-en .caption-headline { font-size: 31px; overflow-wrap: break-word; }
  .lang-en .caption-body { font-size: 21px; line-height: 1.42; }

  .finale-promo-cta {
    margin-left: auto;
    max-width: 50%;
    padding: 5px 14px;
    border-radius: 999px;
    background: linear-gradient(105deg, #FEF3C7, #FBBF24);
    color: #352204;
    font-size: 17px;
    font-weight: 800;
    line-height: 1.25;
    overflow-wrap: anywhere;
    text-align: center;
  }

  .finale-promo-bar.has-cta .finale-promo-tag {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .finale-promo-bar.has-cta .finale-promo-brand > span {
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .finale-promo-bar.has-cta .finale-promo-brand { min-width: 0; max-width: 34%; }
  .finale-promo-brand > svg { flex-shrink: 0; }

  .preset-landscape .masthead {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(380px, 32%);
    grid-template-areas: "title chrome" "subtitle track";
    grid-template-rows: auto auto;
    column-gap: 32px;
    align-content: center;
    align-items: center;
  }

  .preset-landscape .masthead-top { grid-area: chrome; gap: 12px; margin: 0; }
  .preset-landscape .chapter-counter { flex-shrink: 0; white-space: nowrap; }
  .preset-landscape .eyebrow-dot { flex-shrink: 0; }
  .preset-landscape .masthead-title { grid-area: title; margin: 0; font-size: 40px; }
  .preset-landscape .masthead-sub { grid-area: subtitle; margin: 4px 0 0; }
  .preset-landscape .timeline-track { grid-area: track; }

  .preset-square .masthead-top { margin-bottom: 4px; }
  .preset-square .masthead-title { font-size: 33px; margin-bottom: 2px; }
  .preset-square .masthead-sub { font-size: 17px; margin-bottom: 7px; }

  :is(.preset-landscape, .preset-square) .eyebrow-pill,
  :is(.preset-landscape, .preset-square) .chapter-counter { font-size: 16px; padding-block: 4px; }
  :is(.preset-landscape, .preset-square) .tl-seg { height: 5px; }
  :is(.preset-landscape, .preset-square) .caption-card { border-radius: 20px; }
  :is(.preset-landscape, .preset-square) .caption-card-inner { padding: 10px 22px 9px; }
  :is(.preset-landscape, .preset-square) .caption-badge-row { margin-bottom: 4px; }
  :is(.preset-landscape, .preset-square) .scene-badge { padding: 3px 12px; font-size: 16px; }
  :is(.preset-landscape, .preset-square) .caption-headline { margin-bottom: 3px; }
  :is(.preset-landscape, .preset-square) .caption-body {
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    min-height: 0;
    overflow: hidden;
  }

  .preset-landscape .caption-headline { font-size: 33px; }
  .preset-landscape .caption-body { font-size: 21px; }
  .preset-square .caption-headline { font-size: 29px; }
  .preset-square .caption-body { font-size: 20px; }

  :is(.preset-landscape, .preset-square) .finale-promo-bar { padding-inline: 22px; }
  :is(.preset-landscape, .preset-square) .finale-promo-brand { font-size: 18px; }
  :is(.preset-landscape, .preset-square) .finale-promo-tag { font-size: 17px; }
  :is(.preset-landscape, .preset-square) .finale-promo-cta { padding-block: 3px; }

  .player-controls .chapter-strip {
    display: grid;
    grid-template-columns: repeat(var(--scene-count, 6), minmax(0, 1fr));
    gap: 6px;
    width: 100%;
  }

  .player-controls .chap-pill {
    min-width: 0;
    height: 30px;
    padding: 0 6px;
    border-radius: 9px;
    font-family: inherit;
    font-size: 12px;
    font-weight: 700;
    color: #94A3B8;
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.12);
    cursor: pointer;
    user-select: none;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .player-controls .chapter-strip.compact .chap-pill {
    font-size: 11px;
    padding-inline: 4px;
  }

  .player-controls .chap-pill.done {
    color: #E2E8F0;
    border-color: rgba(255, 255, 255, 0.22);
  }

  .player-controls .chap-pill.active {
    background: var(--accent);
    color: #FFFFFF;
    border-color: var(--accent);
  }

  /* Floating interactive controls (hidden in export-mode) */
  .player-controls {
    position: relative;
    z-index: 90;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-wrap: wrap;
    gap: 8px;
    width: min(100%, 600px);
    padding: 10px 16px;
    border-radius: 18px;
    background: rgba(13, 21, 29, 0.88);
    backdrop-filter: blur(14px);
    border: 1px solid rgba(255, 255, 255, 0.16);
    color: #F8FAFC;
    box-shadow: 0 18px 40px rgba(0, 0, 0, 0.45);
  }

  body.export-mode .player-controls {
    display: none !important;
  }

  .ctrl-seek {
    flex: 0 0 100%;
    min-width: 0;
    accent-color: var(--accent);
    cursor: pointer;
  }

  .ctrl-btn {
    border: 1px solid rgba(255, 255, 255, 0.18);
    background: rgba(255, 255, 255, 0.08);
    color: #FFFFFF;
    font-size: 14px;
    font-weight: 700;
    padding: 8px 12px;
    border-radius: 11px;
    cursor: pointer;
  }
  .ctrl-btn:hover {
    background: rgba(255, 255, 255, 0.18);
  }
  .ctrl-btn.primary {
    background: var(--accent);
    border-color: var(--accent);
  }
  .ctrl-readout {
    font-size: 13px;
    font-variant-numeric: tabular-nums;
    color: #CBD5E1;
    padding: 0 6px;
    min-width: 96px;
    text-align: center;
  }

  /* Deep-sea panorama covers (?cover=1) */
  body.cover-mode {
    --stage-w: __COVER_W__px;
    --stage-h: __COVER_H__px;
    background: #071724;
  }
  body.cover-mode .masthead,
  body.cover-mode .svg-viewport,
  body.cover-mode .caption-deck,
  body.cover-mode .stage-aura,
  body.cover-mode .player-controls {
    display: none !important;
  }
  .cover-stage {
    display: none;
    position: relative;
    width: var(--stage-w);
    height: var(--stage-h);
    background:
      radial-gradient(880px 520px at 85% 8%, rgba(245, 158, 11, 0.16), transparent 64%),
      radial-gradient(960px 640px at 14% 90%, rgba(20, 184, 166, 0.19), transparent 68%),
      linear-gradient(162deg, #061420 0%, #0C2639 52%, #071724 100%);
    flex-direction: column;
    justify-content: space-between;
    padding: 40px 30px 24px 30px;
    overflow: hidden;
  }
  body.cover-mode .cover-stage {
    display: flex;
  }

  body.cover-16x9 .cover-stage {
    display: grid;
    grid-template-columns: 440px minmax(0, 1fr);
    grid-template-rows: auto minmax(0, 1fr);
    column-gap: 24px;
    row-gap: 21px;
    padding: 28px 26px;
  }

  body.cover-9x16 .cover-stage { padding: 68px 30px 60px; }

  .cover-grid-bg {
    position: absolute;
    inset: 0;
    pointer-events: none;
    background-image: radial-gradient(rgba(148, 210, 224, 0.13) 1.4px, transparent 1.4px);
    background-size: 28px 28px;
    mask-image: linear-gradient(180deg, rgba(0, 0, 0, 0.85) 0%, rgba(0, 0, 0, 0.25) 45%, rgba(0, 0, 0, 0.75) 100%);
  }
  .cover-header {
    position: relative;
    z-index: 5;
    padding: 2px 12px 6px 12px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .cover-eyebrow {
    align-self: flex-start;
    display: inline-flex;
    align-items: center;
    gap: 10px;
    padding: 9px 22px;
    border-radius: 999px;
    background: rgba(245, 158, 11, 0.14);
    border: 1.5px solid rgba(251, 191, 36, 0.45);
    color: #FDE68A;
    font-size: 24px;
    font-weight: 800;
    letter-spacing: 0.05em;
  }
  .cover-eyebrow-dot {
    width: 11px;
    height: 11px;
    border-radius: 50%;
    background: #FBBF24;
    box-shadow: 0 0 12px #FBBF24;
  }
  .cover-headline-top {
    overflow-wrap: anywhere;
    font-size: 74px;
    font-weight: 900;
    line-height: 1.08;
    letter-spacing: -0.02em;
    color: #FFFFFF;
    text-shadow: 0 6px 24px rgba(0, 0, 0, 0.35);
  }
  .cover-headline-accent {
    font-size: 80px;
    font-weight: 900;
    line-height: 1.10;
    letter-spacing: -0.02em;
    background: linear-gradient(95deg, #FEF08A 0%, #FBBF24 50%, #F59E0B 100%);
    -webkit-background-clip: text;
    color: transparent;
    filter: drop-shadow(0 6px 22px rgba(245, 158, 11, 0.28));
  }
  .cover-card-slot {
    position: relative;
    z-index: 6;
    width: 1020px;
    height: 816px;
    border-radius: 30px;
    background: #FFFFFF;
    border: 1.5px solid rgba(255, 255, 255, 0.30);
    box-shadow: 0 30px 72px rgba(0, 0, 0, 0.55), 0 0 0 1px rgba(20, 184, 166, 0.25);
    overflow: hidden;
  }
  body.cover-mode .diagram-window {
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
  }
  body.cover-mode #cw-watermark-overlay {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    z-index: 20;
  }
  .cover-play-badge {
    position: absolute;
    right: 22px;
    bottom: 20px;
    z-index: 25;
    display: inline-flex;
    align-items: center;
    gap: 10px;
    padding: 11px 22px;
    border-radius: 999px;
    background: rgba(7, 23, 36, 0.88);
    border: 1.5px solid rgba(255, 255, 255, 0.24);
    color: #F8FAFC;
    font-size: 21px;
    font-weight: 800;
    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.36);
  }
  .cover-play-tri {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 28px;
    height: 28px;
    border-radius: 50%;
    background: #F59E0B;
    color: #071724;
    font-size: 14px;
    padding-left: 2px;
  }
  .cover-footer {
    position: relative;
    z-index: 5;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .cover-highlights {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 16px;
  }
  .cover-hl-card {
    position: relative;
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.16);
    border-radius: 20px;
    padding: 18px 20px 18px 20px;
    overflow: hidden;
    backdrop-filter: blur(8px);
  }
  .cover-hl-bar {
    position: absolute;
    left: 0;
    top: 0;
    right: 0;
    height: 5px;
    background: var(--hl-color, #14B8A6);
  }
  .cover-hl-head {
    display: flex;
    align-items: center;
    gap: 9px;
    margin-bottom: 6px;
  }
  .cover-hl-num {
    font-size: 18px;
    font-weight: 900;
    color: var(--hl-color, #14B8A6);
    letter-spacing: 0.04em;
  }
  .cover-hl-title {
    font-size: 27px;
    font-weight: 900;
    color: #FFFFFF;
    letter-spacing: -0.01em;
  }
  .cover-hl-sub {
    font-size: 19px;
    font-weight: 600;
    color: #CBD5E1;
    line-height: 1.32;
  }
  .cover-16x9 .cover-header { padding: 12px 6px 0; gap: 11px; }
  .cover-16x9 .cover-eyebrow { font-size: 16px; padding: 7px 13px; }
  .cover-16x9 .cover-eyebrow-dot { width: 8px; height: 8px; }
  .cover-16x9 .cover-headline-top { font-size: 43px; }
  .cover-16x9 .cover-headline-accent { font-size: 52px; }
  .cover-16x9 .cover-card-slot { grid-area: 1 / 2 / 3 / 3; width: 100%; height: 100%; }
  .cover-16x9 .cover-play-badge { font-size: 15px; padding: 7px 12px; right: 16px; bottom: 14px; }
  .cover-16x9 .cover-play-tri { width: 23px; height: 23px; font-size: 11px; }
  .cover-16x9 .cover-footer { justify-content: space-between; }
  .cover-16x9 .cover-highlights { grid-template-columns: minmax(0, 1fr); gap: 10px; }
  .cover-16x9 .cover-hl-card { padding: 11px 14px; border-radius: 14px; }
  .cover-16x9 .cover-hl-head { margin-bottom: 3px; }
  .cover-16x9 .cover-hl-num { font-size: 15px; }
  .cover-16x9 .cover-hl-title { font-size: 21px; }
  .cover-16x9 .cover-hl-sub { font-size: 17px; }
  .cover-16x9 .cover-brand-row {
    flex-direction: column;
    align-items: flex-start;
    gap: 5px;
    font-size: 14px;
  }

  .cover-9x16 .cover-header { padding-inline: 18px; gap: 19px; }
  .cover-9x16 .cover-headline-top { font-size: 88px; }
  .cover-9x16 .cover-headline-accent { font-size: 96px; }
  .cover-9x16 .cover-card-slot { width: 1020px; height: 920px; }
  .cover-9x16 .cover-footer { gap: 28px; }
  .cover-9x16 .cover-hl-card { padding-block: 24px; }

  .cover-brand-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 2px 6px 0 6px;
    font-size: 18px;
    font-weight: 600;
    color: rgba(203, 213, 225, 0.72);
  }
</style>
</head>
<body class="__BODY_CLASSES__">
<div class="studio-shell">
  <div class="phone-stage-slot">
  <div class="phone-bezel" id="phone-bezel">
    <div class="promo-stage" id="promo-stage">
      <div class="stage-aura"></div>

      <header class="masthead">
        <div class="masthead-top">
          <div class="eyebrow-pill"><span class="eyebrow-dot"></span><span id="ui-eyebrow"></span></div>
          <div class="chapter-counter" id="ui-counter"></div>
        </div>
        <h1 class="masthead-title" id="ui-title"></h1>
        <div class="masthead-sub" id="ui-subtitle"></div>
        <div class="timeline-track" id="ui-timeline"></div>
      </header>

      <main class="svg-viewport" id="svg-viewport">
        <div class="cw-watermark" id="cw-watermark" aria-hidden="true" hidden>
          <svg width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round">
            <path d="M2 6l7-4 7 4v6l-7 4-7-4zM2 6l7 4 7-4M2 12l7-4 7 4M9 2v14" />
          </svg>
          <span></span>
        </div>
        <div class="diagram-window" id="diagram-window">
          <div id="camera-rig">
            __EMBEDDED_SVG__
          </div>
        </div>
        <svg id="cw-watermark-overlay" aria-hidden="true" focusable="false" hidden>
          <defs>
            <g id="cw-watermark-mark">
              <path d="M0 -13l9-5 9 5v9l-9 5-9-5zM0 -13l9 5 9-5M0 -4l9-4 9 4M9-18v19"
                fill="none" stroke="var(--cw-wm-halo, rgba(255,255,255,0.48))" stroke-width="3.6" stroke-linejoin="round" />
              <path d="M0 -13l9-5 9 5v9l-9 5-9-5zM0 -13l9 5 9-5M0 -4l9-4 9 4M9-18v19"
                fill="none" stroke="var(--cw-wm-ink, rgba(15,35,48,0.17))" stroke-width="1.7" stroke-linejoin="round" />
              <text id="cw-watermark-label" x="28" font-size="22" font-weight="700"
                fill="var(--cw-wm-ink, rgba(15,35,48,0.17))" stroke="var(--cw-wm-halo, rgba(255,255,255,0.48))"
                stroke-width="3.6" paint-order="stroke" stroke-linejoin="round" />
            </g>
            <pattern id="cw-watermark-pattern" patternUnits="userSpaceOnUse" width="420" height="280">
              <use href="#cw-watermark-mark" x="20" y="78" />
              <use href="#cw-watermark-mark" x="230" y="218" />
              <use href="#cw-watermark-mark" x="-190" y="218" />
            </pattern>
          </defs>
          <rect width="100%" height="100%" fill="url(#cw-watermark-pattern)" opacity="0.88" />
          <text id="cw-watermark-stamp" text-anchor="middle" dominant-baseline="central" font-size="46" font-weight="700"
            fill="var(--cw-wm-stamp, rgba(15,35,48,0.10))" stroke="var(--cw-wm-stamp-halo, rgba(255,255,255,0.25))"
            stroke-width="1.5" paint-order="stroke" />
        </svg>
      </main>

      <footer class="caption-deck">
        <div class="caption-card" id="caption-card">
          <div class="caption-accent-bar"></div>
          <div class="caption-card-inner">
            <div class="caption-badge-row">
              <div class="scene-badge" id="ui-badge"></div>
              <div class="brand-micro-pill" id="ui-brand-pill">
                <svg width="16" height="16" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" aria-hidden="true">
                  <path d="M2 6l7-4 7 4v6l-7 4-7-4zM2 6l7 4 7-4M2 12l7-4 7 4M9 2v14" />
                </svg>
                <span id="ui-brand-footer"></span>
              </div>
            </div>
            <div class="caption-headline" id="ui-headline"></div>
            <div class="caption-body" id="ui-caption"></div>
          </div>
          <div class="finale-promo-bar" id="finale-promo-bar">
            <span class="finale-promo-brand">
              <svg width="20" height="20" viewBox="0 0 18 18" fill="none" stroke="#FBBF24" stroke-width="1.7" stroke-linejoin="round" aria-hidden="true">
                <path d="M2 6l7-4 7 4v6l-7 4-7-4zM2 6l7 4 7-4M2 12l7-4 7 4M9 2v14" />
              </svg>
              <span id="ui-promo-brand"></span>
            </span>
            <span class="finale-promo-tag" id="ui-promo-tag"></span>
            <span class="finale-promo-cta" id="ui-promo-cta" hidden></span>
          </div>
        </div>
      </footer>

      <section class="cover-stage" id="cover-stage">
        <div class="cover-grid-bg"></div>
        <div class="cover-header">
          <div class="cover-eyebrow"><span class="cover-eyebrow-dot"></span><span id="cover-eyebrow-text"></span></div>
          <div class="cover-headline-top" id="cover-headline-top"></div>
          <div class="cover-headline-accent" id="cover-headline-accent"></div>
        </div>
        <div class="cover-card-slot" id="cover-card-slot">
          <div class="cover-play-badge"><span class="cover-play-tri">&#9654;</span><span id="cover-play-text"></span></div>
        </div>
        <div class="cover-footer">
          <div class="cover-highlights" id="cover-highlights"></div>
          <div class="cover-brand-row">
            <span id="cover-brand-left"></span>
            <span id="cover-brand-right"></span>
          </div>
        </div>
      </section>
    </div>
  </div>
  </div>

  <div class="player-controls" id="player-controls">
    <input class="ctrl-seek" id="ctrl-seek" type="range" min="0" max="1" step="any" value="0" />
    <div class="chapter-strip" id="ui-chapters"></div>
    <button class="ctrl-btn primary" id="btn-play"></button>
    <button class="ctrl-btn" id="btn-prev"></button>
    <button class="ctrl-btn" id="btn-next"></button>
    <button class="ctrl-btn" id="btn-replay"></button>
    <button class="ctrl-btn" id="btn-speed">1.0x</button>
    <button class="ctrl-btn" id="btn-sound" aria-pressed="true" hidden></button>
    <span class="ctrl-readout" id="ctrl-readout">0.0 / 0.0s</span>
  </div>
</div>

__NARRATION_AUDIO__
<script nonce="__PLAYER_NONCE__">
(function() {
  const STORY = __STORYBOARD_JSON__;
  const UI = __UI_LABELS__;
  const FPS = STORY.fps || 30;
  const params = new URLSearchParams(window.location.search);
  const isCover = params.get("cover") === "1";
  const isExport = params.get("export") === "1" || isCover;
  const COVER = STORY.cover || {};
  const STAGE_W = isCover ? (COVER.width || 1080) : (STORY.width || 1080);
  const STAGE_H = isCover ? (COVER.height || 1440) : (STORY.height || 1920);
  const SVG_NS = "http://www.w3.org/2000/svg";
  if (isExport) {
    document.body.classList.add("export-mode");
  }
  if (isCover) {
    document.body.classList.add("cover-mode", "cover-" + COVER.aspect.replace(":", "x"));
  }

  function decodeB64Id(token) {
    if (!token || ["shape", "connection", "text", "appendix-icon", "blend"].includes(token) ||
        token.startsWith("fill-") || token.startsWith("stroke-")) {
      return "";
    }
    try {
      let b64 = token.replace(/-/g, "+").replace(/_/g, "/");
      while (b64.length % 4 !== 0) b64 += "=";
      const bin = atob(b64);
      const bytes = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      const utf8 = new TextDecoder("utf-8", { fatal: true }).decode(bytes);
      const txt = document.createElement("textarea");
      txt.innerHTML = utf8;
      return txt.value;
    } catch (e) {
      return "";
    }
  }

  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function easeOutCubic(t) { t = clamp(t, 0, 1); return 1 - Math.pow(1 - t, 3); }
  function easeInOutCubic(t) {
    t = clamp(t, 0, 1);
    return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  }
  function easeInOutQuart(t) {
    t = clamp(t, 0, 1);
    return t < 0.5 ? 8 * t * t * t * t : 1 - Math.pow(-2 * t + 2, 4) / 2;
  }

  const rig = document.getElementById("camera-rig");
  const viewport = document.getElementById("svg-viewport");
  const diagramWindow = document.getElementById("diagram-window");
  const wmOverlay = document.getElementById("cw-watermark-overlay");
  const coverSlot = document.getElementById("cover-card-slot");
  if (isCover) {
    coverSlot.insertBefore(diagramWindow, coverSlot.firstChild);
    coverSlot.appendChild(wmOverlay);
    document.getElementById("cover-eyebrow-text").textContent = COVER.eyebrow || STORY.eyebrow || "";
    document.getElementById("cover-headline-top").textContent = COVER.headline_top || STORY.title || "";
    document.getElementById("cover-headline-accent").textContent = COVER.headline_accent || STORY.subtitle || "";
    document.getElementById("cover-play-text").textContent = COVER.play_badge || UI.coverBadge;
    const coverBrandDefault = STORY.lang === "en" ? UI.brandFooter : "ContextWeave";
    document.getElementById("cover-brand-left").textContent = STORY.brand_footer ?? coverBrandDefault;
    document.getElementById("cover-brand-right").textContent = UI.coverFooter;
    const hlWrap = document.getElementById("cover-highlights");
    const defaultHls = (STORY.scenes || [])
      .filter(s => !s.show_all && s.short_label)
      .slice(0, 3)
      .map((s, idx) => ({ num: "0" + (idx + 1), title: s.short_label, sub: s.headline || "", color: s.accent || "#14B8A6" }));
    const hls = (Array.isArray(COVER.highlights) && COVER.highlights.length) ? COVER.highlights : defaultHls;
    for (const h of hls.filter(item => item && (item.title || item.sub))) {
      const card = document.createElement("div");
      card.className = "cover-hl-card";
      card.style.setProperty("--hl-color", h.color || "#14B8A6");
      const bar = document.createElement("div");
      bar.className = "cover-hl-bar";
      const head = document.createElement("div");
      head.className = "cover-hl-head";
      const num = document.createElement("span");
      num.className = "cover-hl-num";
      num.textContent = h.num || "";
      const ttl = document.createElement("span");
      ttl.className = "cover-hl-title";
      ttl.textContent = h.title || "";
      head.appendChild(num);
      head.appendChild(ttl);
      const sub = document.createElement("div");
      sub.className = "cover-hl-sub";
      sub.textContent = h.sub || "";
      card.appendChild(bar);
      card.appendChild(head);
      card.appendChild(sub);
      hlWrap.appendChild(card);
    }
  }
  const watermark = STORY.watermark;
  let driftingPattern = null;
  if (watermark?.enabled) {
    const diagonal = isCover || watermark.mode === "diagonal-anti-theft";
    const brand = watermark.text || "ContextWeave";
    const label = [brand, watermark.subtext ?? UI.watermarkSubtext].filter(Boolean).join(" · ");
    if (!isCover && !diagonal && watermark.corner_badge !== false) {
      const badge = document.getElementById("cw-watermark");
      viewport.classList.add("has-watermark");
      badge.querySelector("span").textContent = label;
      badge.style.opacity = String(clamp(watermark.opacity ?? 0.28, 0, 1));
      badge.hidden = false;
    }
    if (diagonal) {
      const overlay = wmOverlay;
      const pattern = document.getElementById("cw-watermark-pattern");
      const stamp = document.getElementById("cw-watermark-stamp");
      const wmW = isCover ? coverSlot.clientWidth : viewport.clientWidth;
      const wmH = isCover ? coverSlot.clientHeight : viewport.clientHeight;
      const angle = watermark.angle ?? -28;
      const opacity = isCover ? Math.min(watermark.opacity ?? 0.18, 0.14) : clamp(watermark.opacity ?? 0.18, 0, 1);
      const alpha = (base) => clamp(base * opacity / 0.18, 0, 1).toFixed(3);
      overlay.setAttribute("viewBox", "0 0 " + wmW + " " + wmH);
      overlay.style.setProperty("--cw-wm-ink", "rgba(15,35,48," + alpha(0.17) + ")");
      overlay.style.setProperty("--cw-wm-halo", "rgba(255,255,255," + alpha(0.48) + ")");
      overlay.style.setProperty("--cw-wm-stamp", "rgba(15,35,48," + alpha(0.10) + ")");
      overlay.style.setProperty("--cw-wm-stamp-halo", "rgba(255,255,255," + alpha(0.25) + ")");
      document.getElementById("cw-watermark-label").textContent = label;
      pattern.setAttribute("patternTransform", "rotate(" + angle + ")");
      stamp.setAttribute("x", String(wmW / 2));
      stamp.setAttribute("y", String(wmH / 2));
      stamp.setAttribute("transform", "rotate(" + angle + " " + wmW / 2 + " " + wmH / 2 + ")");
      stamp.textContent = brand;
      overlay.removeAttribute("hidden");
      if (watermark.drift) driftingPattern = pattern;
    }
  }
  const outerSvg = rig.querySelector("svg");
  const innerSvg = outerSvg.querySelector("svg.d2-svg") || outerSvg;

  // Enforce deterministic 1:1 coordinate CSS box matching viewBox so getBBox() maps directly
  const vb = innerSvg.viewBox.baseVal;
  const outerW = vb.width || parseFloat(innerSvg.getAttribute("width")) || 1640;
  const outerH = vb.height || parseFloat(innerSvg.getAttribute("height")) || 1009;
  outerSvg.setAttribute("width", String(outerW));
  outerSvg.setAttribute("height", String(outerH));
  outerSvg.style.width = outerW + "px";
  outerSvg.style.height = outerH + "px";
  rig.style.width = outerW + "px";
  rig.style.height = outerH + "px";

  const vbX = vb.x;
  const vbY = vb.y;

  const hideIds = new Set(STORY.hide_svg_ids || []);

  // Index every <g> in innerSvg by decoded CW ID BEFORE mutating visibility
  const nodeMap = new Map();       // id -> { g, bbox, title, cx, cy, isContainer }
  const edgeMap = new Map();       // id -> { g, path, totalLen, markerEnd, rects, texts, barG, barBBox, bbox, isInhibit }
  const appendixList = [];         // { g, bbox, title }
  const toInnerSvg = innerSvg.getCTM().inverse();

  function sceneBBox(g) {
    const box = g.getBBox();
    const transform = g.getCTM();
    if (!transform) return box;
    const m = toInnerSvg.multiply(transform);
    const points = [
      [box.x, box.y], [box.x + box.width, box.y],
      [box.x, box.y + box.height], [box.x + box.width, box.y + box.height]
    ].map(([x, y]) => new DOMPoint(x, y).matrixTransform(m));
    const xs = points.map(p => p.x);
    const ys = points.map(p => p.y);
    const x = Math.min(...xs);
    const y = Math.min(...ys);
    return { x, y, width: Math.max(...xs) - x, height: Math.max(...ys) - y };
  }

  const groups = Array.from(innerSvg.querySelectorAll("g[class]"));
  for (const g of groups) {
    if (g.closest("defs, symbol, marker, clipPath, mask, pattern") || getComputedStyle(g).visibility === "hidden") continue;
    const cls = (g.getAttribute("class") || "").trim();
    const parts = cls.split(/\s+/);
    if (parts.includes("appendix-icon")) {
      const tEl = g.querySelector("title");
      let bb = null;
      try { bb = sceneBBox(g); } catch (e) {}
      appendixList.push({ g, bbox: bb, title: tEl ? tEl.textContent.trim() : "" });
      continue;
    }
    const cwId = decodeB64Id(parts[0]);
    if (!cwId) continue;

    const companionAt = cwId.indexOf(".__cw_");
    const ownerId = companionAt < 0 ? cwId : cwId.slice(0, companionAt);
    if (hideIds.has(cwId) || hideIds.has(ownerId)) {
      g.style.display = "none";
      continue;
    }

    let bb = null;
    try { bb = sceneBBox(g); } catch (e) {}
    if (!bb || (!bb.width && !bb.height)) continue;

    if (cwId.endsWith(".__cw_bar_false")) {
      const parentEdgeId = cwId.slice(0, -".__cw_bar_false".length);
      const existing = edgeMap.get(parentEdgeId) || {};
      existing.barG = g;
      existing.barBBox = bb;
      edgeMap.set(parentEdgeId, existing);
      continue;
    }

    if (/\(.+? (?:<->|->|<-|--) .+\)\[\d+\]$/.test(cwId)) {
      const existing = edgeMap.get(cwId) || {};
      const pathEl = g.querySelector("path.connection") || g.querySelector("path");
      let totalLen = 0;
      if (pathEl && typeof pathEl.getTotalLength === "function") {
        try { totalLen = pathEl.getTotalLength(); } catch (e) {}
      }
      const markerAttr = pathEl ? (pathEl.getAttribute("marker-end") || "") : "";
      const rects = Array.from(g.querySelectorAll(":scope > rect"));
      const texts = Array.from(g.querySelectorAll(":scope > text"));
      edgeMap.set(cwId, {
        ...existing,
        id: cwId,
        g,
        path: pathEl,
        totalLen,
        markerEnd: markerAttr,
        dashArray: pathEl?.style.strokeDasharray || "",
        strokeWidth: pathEl?.style.strokeWidth || "",
        filter: g.style.filter,
        rects,
        texts,
        bbox: bb,
        isInhibit: parts.includes("cw_inhibit")
      });
      continue;
    }

    const titleEl = g.querySelector(":scope > title");
    const isContainer = Boolean(g.querySelector('[data-label-paint]'));
    nodeMap.set(cwId, {
      id: cwId,
      g,
      ownerId,
      transform: g.getAttribute("transform"),
      bbox: bb,
      cx: bb.x + bb.width / 2,
      cy: bb.y + bb.height / 2,
      title: titleEl ? titleEl.textContent.trim() : "",
      isContainer
    });
  }

  // Always hide tiny static (i) appendix icons because our motion engine renders a crisp animated callout pill instead
  for (const ap of appendixList) {
    ap.g.style.display = "none";
  }

  // Compute special geometric anchors: @plate_crop and @all_content
  const plateObj = nodeMap.get("__cw_plate");
  let plateCropBox = null;
  if (plateObj && plateObj.bbox) {
    const pb = plateObj.bbox;
    const c = STORY.content_plate_crop || [0.06, 0.03, 0.53, 0.94];
    plateCropBox = {
      x: pb.x + pb.width * c[0],
      y: pb.y + pb.height * c[1],
      width: pb.width * (c[2] - c[0]),
      height: pb.height * (c[3] - c[1])
    };
  }

  function unionBoxes(boxes) {
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    for (const b of boxes) {
      if (!b || (b.width <= 0 && b.height <= 0)) continue;
      if (b.x < minX) minX = b.x;
      if (b.y < minY) minY = b.y;
      if (b.x + b.width > maxX) maxX = b.x + b.width;
      if (b.y + b.height > maxY) maxY = b.y + b.height;
    }
    if (!isFinite(minX)) return { x: vbX, y: vbY, width: outerW, height: outerH };
    return { x: minX, y: minY, width: maxX - minX, height: maxY - minY };
  }

  function expandBox(box, left, right = left, top = left, bottom = top) {
    return { x: box.x - left, y: box.y - top, width: box.width + left + right, height: box.height + top + bottom };
  }

  function includeEdgeBoxes(boxes, edge) {
    // getBBox includes the label but excludes the marker and the stroke.
    if (edge?.bbox) boxes.push(expandBox(edge.bbox, 12));
    if (edge?.barBBox) boxes.push(expandBox(edge.barBBox, 2));
  }

  const allContentBoxes = plateCropBox ? [plateCropBox] : [];
  for (const [id, n] of nodeMap.entries()) {
    if (id === "__cw_plate") continue;
    allContentBoxes.push(n.bbox);
  }
  for (const e of edgeMap.values()) {
    includeEdgeBoxes(allContentBoxes, e);
  }
  const allContentBox = unionBoxes(allContentBoxes);

  // Build <defs> + FX overlay group inside innerSvg
  let defs = innerSvg.querySelector("defs");
  if (!defs) {
    defs = document.createElementNS(SVG_NS, "defs");
    innerSvg.insertBefore(defs, innerSvg.firstChild);
  }
  const grad = document.createElementNS(SVG_NS, "radialGradient");
  grad.setAttribute("id", "cw-thermal-grad");
  grad.innerHTML = '<stop offset="0%" stop-color="#F59E0B" stop-opacity="0.48"/><stop offset="55%" stop-color="#EA580C" stop-opacity="0.18"/><stop offset="100%" stop-color="#EA580C" stop-opacity="0"/>';
  defs.appendChild(grad);

  const fxLayer = document.createElementNS(SVG_NS, "g");
  fxLayer.setAttribute("id", "cw-fx-layer");
  fxLayer.style.pointerEvents = "none";
  innerSvg.appendChild(fxLayer);

  // Precompute scene timeline offsets and cumulative reveal windows
  const scenes = STORY.scenes || [];
  const frameAligned = scenes.every(sc => Number.isInteger(sc.duration_frames));
  let cursor = 0;
  const sceneTimeline = scenes.map((sc, idx) => {
    const start = frameAligned ? cursor / FPS : cursor;
    cursor += frameAligned ? sc.duration_frames : sc.duration;
    const end = frameAligned ? cursor / FPS : cursor;
    const ambientBeats = (sc.beats || []).filter(beat => beat.ambient_flow);
    const ambientFrom = sc.ambient_flow || (sc.show_all && ambientBeats.length)
      ? 0 : Math.min(...ambientBeats.map(beat => beat.at || 0));
    const focusNodes = new Set(sc.keep_focus_nodes || []);
    const sceneEdges = new Set((sc.beats || []).flatMap(beat => beat.edges || []));
    return { ...sc, index: idx, start, end, ambientFrom, focusNodes, sceneEdges };
  });
  const TOTAL_DURATION = frameAligned ? cursor / FPS : cursor;
  const scrubber = document.getElementById("ctrl-seek");
  const readout = document.getElementById("ctrl-readout");
  scrubber.setAttribute("aria-label", UI.progress);
  for (const action of ["prev", "next", "replay"]) {
    document.getElementById("btn-" + action).textContent = UI[action];
  }

  // Map every node & edge -> first reveal time & duration
  const nodeReveal = new Map(); // id -> { start, dur }
  const edgeReveal = new Map(); // id -> { start, dur }
  const pulses = [];            // { nodeId, t0, dur, color }
  const thermalWindows = [];
  const thermalTextAttrs = {
    "text-anchor": "middle", "font-size": "16", "font-weight": "700", fill: "#92400E"
  };
  const calloutWidths = new Map();
  function measureThermalCallout(text) {
    if (!calloutWidths.has(text)) {
      const txt = addEl(fxLayer, "text", { ...thermalTextAttrs, visibility: "hidden" });
      txt.textContent = text;
      const textLen = txt.getComputedTextLength();
      calloutWidths.set(text, Math.max(212, Math.ceil(textLen + 36)));
      txt.remove();
    }
    return calloutWidths.get(text);
  }

  for (const sc of sceneTimeline) {
    for (const beat of (sc.beats || [])) {
      const tAbs = sc.start + (beat.at || 0);
      for (const nid of (beat.nodes || [])) {
        if (!nodeReveal.has(nid)) {
          nodeReveal.set(nid, { start: tAbs, dur: beat.node_dur || 0.42 });
        }
      }
      for (const eid of (beat.edges || [])) {
        if (!edgeReveal.has(eid)) {
          edgeReveal.set(eid, { start: tAbs, dur: beat.edge_dur || 0.80 });
        }
      }
      for (const pid of (beat.pulse || [])) {
        pulses.push({ nodeId: pid, t0: tAbs, dur: 1.35, color: sc.accent });
      }
      if (beat.thermal_glow) {
        const titleId = beat.callout_from_title === true ? beat.thermal_glow : beat.callout_from_title;
        const text = nodeMap.get(titleId)?.title || "";
        thermalWindows.push({
          sceneIndex: sc.index, nodeId: beat.thermal_glow, t0: tAbs + 0.15, tEnd: sc.end,
          text, pillW: text ? measureThermalCallout(text) : 0
        });
      }
    }
  }
  thermalWindows.sort((a, b) => a.t0 - b.t0);

  function resolveSceneFramingBox(sc) {
    const overview = isCover || sc.show_all;
    const targets = sc.camera_targets || [];
    const boxes = [];
    for (const key of overview ? ["@all_content", ...targets] : targets) {
      if (key === "@plate_crop") {
        boxes.push(plateCropBox || allContentBox);
      } else if (key === "@all_content") {
        boxes.push(allContentBox);
      } else if (nodeMap.has(key)) {
        boxes.push(nodeMap.get(key).bbox);
      } else {
        includeEdgeBoxes(boxes, edgeMap.get(key));
      }
    }

    if (!overview && sc.camera_auto_include_edges !== false) {
      for (const id of sc.sceneEdges) includeEdgeBoxes(boxes, edgeMap.get(id));
      const sceneNodes = new Set((sc.beats || []).flatMap(beat => beat.nodes || []));
      if (sc.dim_previous) {
        for (const id of sc.focusNodes) sceneNodes.add(id);
      }
      for (const id of sceneNodes) {
        const node = nodeMap.get(id);
        if (node && !node.isContainer) boxes.push(node.bbox);
      }
      for (const thermal of thermalWindows) {
        if (thermal.sceneIndex !== sc.index) continue;
        const node = nodeMap.get(thermal.nodeId);
        if (!node) continue;
        boxes.push(expandBox(node.bbox, 90, 90, 0, 58));
        boxes.push({ x: node.cx - 104, y: node.cy - 106, width: 208, height: 208 });
        if (thermal.pillW) {
          boxes.push({
            x: node.cx - 33.2 - thermal.pillW / 2, y: node.bbox.y + node.bbox.height + 6,
            width: thermal.pillW + 2.4, height: 54
          });
        }
      }
    }

    let box = boxes.length ? unionBoxes(boxes) : allContentBox;
    if (!overview && sc.camera_auto_include_edges !== false && sc.dim_previous) box = expandBox(box, 10);
    const pad = isCover ? (COVER.camera_pad ?? 0.025) : (sc.camera_pad ?? 0.05);
    return expandBox(box, box.width * pad, box.width * pad, box.height * pad);
  }

  const cameraMargins = {
    portrait: { close: [48, 56, 32, 32], overview: [34, 42, 24, 24] },
    shorts: { close: [48, 86, 32, 32], overview: [34, 54, 24, 24] },
    landscape: { close: [60, 60, 24, 24], overview: [44, 44, 20, 20] },
    square: { close: [44, 44, 22, 22], overview: [32, 32, 18, 18] }
  };

  function boxToCamera(box, isOverview) {
    const vpW = diagramWindow.clientWidth;
    const vpH = diagramWindow.clientHeight;
    const margins = cameraMargins[__LAYOUT_JSON__];
    const [safeLeft, safeRight, safeTop, safeBottom] = isCover ? [24, 24, 20, 24]
      : margins[isOverview ? "overview" : "close"];
    const driftFactor = isCover || isOverview ? 1.0 : 1.016;
    const safeW = Math.max(1, vpW - safeLeft - safeRight);
    const safeH = Math.max(1, vpH - safeTop - safeBottom);
    const usableW = safeW / driftFactor;
    const usableH = safeH / driftFactor;
    return {
      cx: box.x + box.width / 2 - vbX,
      cy: box.y + box.height / 2 - vbY,
      scale: Math.min(usableW / Math.max(box.width, 1), usableH / Math.max(box.height, 1), STORY.max_camera_scale ?? 1.85),
      safeCenterX: safeLeft + safeW / 2,
      safeCenterY: safeTop + safeH / 2
    };
  }

  const sceneCameras = sceneTimeline.map(sc => boxToCamera(resolveSceneFramingBox(sc), sc.show_all));

  // Populate static & dynamic UI chrome
  document.getElementById("ui-eyebrow").textContent = STORY.eyebrow || "";
  document.getElementById("ui-title").textContent = STORY.title || "";
  document.getElementById("ui-subtitle").textContent = STORY.subtitle || "";
  const brandText = STORY.brand_footer ?? UI.brandFooter;
  document.getElementById("ui-brand-footer").textContent = brandText;
  const brandPill = document.getElementById("ui-brand-pill");
  brandPill.hidden = !brandText;

  const promoCfg = STORY.promo_cta;
  const promoEnabled = promoCfg === undefined ? true : (promoCfg && promoCfg.enabled !== false);
  const promoBrand = (promoCfg && promoCfg.brand) || (STORY.watermark && STORY.watermark.text) || "ContextWeave";
  const promoTag = promoCfg?.tagline ?? UI.promoTagline;
  const promoCta = promoCfg?.cta_hint || promoCfg?.url || "";
  const promoEl = document.getElementById("finale-promo-bar");
  const promoTagEl = document.getElementById("ui-promo-tag");
  const promoCtaEl = document.getElementById("ui-promo-cta");
  promoEl.classList.toggle("has-cta", Boolean(promoCta));
  promoTagEl.hidden = !promoTag;
  promoTagEl.title = promoTag;
  promoCtaEl.textContent = promoCta;
  promoCtaEl.hidden = !promoCta;
  const promoRevealPad = parseFloat(getComputedStyle(document.body).getPropertyValue("--promo-reveal-pad"));
  document.getElementById("ui-promo-brand").textContent = promoBrand;
  promoTagEl.textContent = promoTag;

  const tlEl = document.getElementById("ui-timeline");
  const chapEl = document.getElementById("ui-chapters");
  const sceneCount = sceneTimeline.length;
  document.getElementById("promo-stage").style.setProperty("--scene-count", String(sceneCount));
  chapEl.classList.toggle("compact", sceneCount >= 7);
  const tlFills = [];
  const chapPills = [];

  sceneTimeline.forEach((sc, idx) => {
    const seg = document.createElement("div");
    seg.className = "tl-seg";
    const fill = document.createElement("div");
    fill.className = "tl-fill";
    seg.appendChild(fill);
    tlEl.appendChild(seg);
    tlFills.push(fill);

    const pill = document.createElement("button");
    pill.type = "button";
    pill.className = "chap-pill";
    pill.textContent = sc.short_label;
    pill.title = sc.short_label;
    pill.addEventListener("click", () => {
      const offset = narration ? 0 : Math.min(sc.duration * 0.72, sc.duration - 0.15);
      seek(sc.start + offset);
    });
    chapEl.appendChild(pill);
    chapPills.push(pill);
  });

  // Responsive bezel scaling in interactive browser mode
  const bezel = document.getElementById("phone-bezel");
  const stageSlot = document.querySelector(".phone-stage-slot");
  function fitInteractivePhone() {
    const maxScale = STAGE_W > STAGE_H ? 0.88 : 0.56;
    const s = Math.min(stageSlot.clientWidth / STAGE_W, stageSlot.clientHeight / STAGE_H, maxScale);
    bezel.style.transform = "scale(" + s.toFixed(4) + ")";
  }

  function addEl(parent, tag, attrs) {
    const el = document.createElementNS(SVG_NS, tag);
    for (const k in attrs) el.setAttribute(k, String(attrs[k]));
    parent.appendChild(el);
    return el;
  }

  let activeSceneLast = -1;

  function renderAt(tSec) {
    const time = clamp(tSec, 0, TOTAL_DURATION);

    // Determine active scene
    let sc = sceneTimeline[sceneTimeline.length - 1];
    for (const s of sceneTimeline) {
      if (time >= s.start && time < s.end) { sc = s; break; }
    }
    const t = Math.min(time, sc.start + (sc.hold_at ?? sc.duration));
    const localT = t - sc.start;
    const sceneProg = clamp(localT / sc.duration, 0, 1);
    const prevScene = sceneTimeline[sc.index - 1];
    const showAll = isCover || sc.show_all === true;
    const collapse = !showAll && prevScene?.show_all ? 1 - easeInOutCubic(localT / 0.38) : 0;
    const ambientT = isCover ? Math.max(0.45, time) : (time - sc.start - sc.ambientFrom);
    if (driftingPattern) {
      driftingPattern.setAttribute("x", String((time * 18) % 420));
      driftingPattern.setAttribute("y", String((time * 10) % 280));
    }

    // Update theme accent & editorial UI
    document.documentElement.style.setProperty("--accent", sc.accent);
    document.getElementById("ui-counter").textContent =
      String(sc.index + 1).padStart(2, "0") + " / " + String(sceneTimeline.length).padStart(2, "0");
    document.getElementById("ui-badge").textContent = sc.badge;
    document.getElementById("ui-headline").textContent = sc.headline;
    document.getElementById("ui-caption").textContent = sc.caption;

    const showPromo = Boolean(sc.is_finale && promoEnabled);
    const promoProg = showPromo ? easeOutCubic(clamp((localT - 0.25) / 0.42, 0, 1)) : 0;
    promoEl.style.display = showPromo ? "flex" : "none";
    promoEl.style.opacity = promoProg.toFixed(3);
    promoEl.style.maxHeight = (promoProg * 120).toFixed(2) + "px";
    promoEl.style.paddingBlock = (promoProg * promoRevealPad).toFixed(2) + "px";
    brandPill.style.opacity = (1 - promoProg).toFixed(3);

    if (activeSceneLast !== sc.index) {
      // A narrow finale can give the CTA the full space beside the wordmark.
      promoTagEl.hidden = !promoTag;
      if (showPromo && promoCta && promoTagEl.scrollWidth > promoTagEl.clientWidth) {
        promoTagEl.hidden = true;
      }
      activeSceneLast = sc.index;
    }

    // Subtle caption card entrance during the first 0.35s of each scene
    const cardReveal = sc.index === 0 ? 1 : easeOutCubic(clamp(localT / 0.32, 0, 1));
    const cardEl = document.getElementById("caption-card");
    cardEl.style.opacity = String(0.76 + 0.24 * cardReveal);
    cardEl.style.transform = "translateY(" + ((1 - cardReveal) * 10).toFixed(2) + "px)";

    for (let i = 0; i < sceneTimeline.length; i++) {
      const s = sceneTimeline[i];
      let pct = 0;
      if (time >= s.end) pct = 100;
      else if (time > s.start) pct = ((time - s.start) / s.duration) * 100;
      tlFills[i].style.width = pct.toFixed(2) + "%";
      tlFills[i].style.background = sc.accent;
      chapPills[i].classList.toggle("active", i === sc.index);
      chapPills[i].classList.toggle("done", i < sc.index);
    }

    // Start from the previous scene's final framing, including its zoom drift.
    const curCam = sceneCameras[sc.index];
    const prevCam = prevScene ? sceneCameras[sc.index - 1] : curCam;
    const moveDur = Math.min(0.50, sc.duration * 0.18);
    const camMix = prevScene && !showAll ? easeInOutQuart(localT / moveDur) : 1;
    const camCx = lerp(prevCam.cx, curCam.cx, camMix);
    const camCy = lerp(prevCam.cy, curCam.cy, camMix);
    const prevProg = prevScene && !prevScene.show_all ? (prevScene.hold_at ?? prevScene.duration) / prevScene.duration : 0;
    const camScale = lerp(prevCam.scale * (1 + 0.016 * prevProg), curCam.scale * (1 + (showAll ? 0 : 0.016 * sceneProg)), camMix);
    const tx = curCam.safeCenterX - camCx * camScale;
    const ty = curCam.safeCenterY - camCy * camScale;
    rig.style.transform = "translate3d(" + tx.toFixed(2) + "px," + ty.toFixed(2) + "px,0) scale(" + camScale.toFixed(5) + ")";

    // Clear FX overlay
    while (fxLayer.firstChild) fxLayer.removeChild(fxLayer.firstChild);

    // Plate always visible & crisp
    if (plateObj) {
      plateObj.g.style.opacity = "1";
    }

    // 1. Update Nodes
    for (const [id, n] of nodeMap.entries()) {
      if (id.startsWith("__cw_")) continue;
      const rev = nodeReveal.get(id) || nodeReveal.get(n.ownerId);
      const p = rev ? clamp((t - rev.start) / rev.dur, 0, 1) : 0;
      const ep = easeOutCubic(p);

      let targetOp = ep;
      const isFocused = !sc.dim_previous || sc.focusNodes.has(id) || sc.focusNodes.has(n.ownerId);
      if (p >= 1 && sc.dim_previous && !isFocused) {
        const dimT = clamp(localT / 0.45, 0, 1);
        targetOp = lerp(1.0, n.isContainer ? 0.0 : 0.14, easeOutCubic(dimT));
      }
      n.g.style.opacity = (showAll ? 1 : lerp(targetOp, 1, collapse)).toFixed(3);

      // Use the same center for a node and its generated picture and label.
      const owner = nodeMap.get(n.ownerId) || n;
      if (!showAll && !owner.isContainer && p > 0 && p < 1) {
        const s = lerp(0.86, 1.0, lerp(ep, 1, collapse));
        n.g.setAttribute(
          "transform",
          "translate(" + owner.cx + " " + owner.cy + ") scale(" + s.toFixed(4) + ") translate(" + (-owner.cx) + " " + (-owner.cy) + ") " + (n.transform || "")
        );
      } else if (n.transform !== null) {
        n.g.setAttribute("transform", n.transform);
      } else {
        n.g.removeAttribute("transform");
      }

      // Active highlight ring + soft halo when newly revealed or currently focused leaf in step
      if (!showAll && sc.dim_previous && !n.isContainer && id === n.ownerId && isFocused && rev && t - rev.start >= 0.04) {
        const ringAlpha = p < 1 ? ep * 0.90 : 0.68;
        const padR = 4.5;
        addEl(fxLayer, "rect", {
          x: (n.bbox.x - padR - 2).toFixed(1),
          y: (n.bbox.y - padR - 2).toFixed(1),
          width: (n.bbox.width + (padR + 2) * 2).toFixed(1),
          height: (n.bbox.height + (padR + 2) * 2).toFixed(1),
          rx: "16",
          fill: "none",
          stroke: sc.accent,
          "stroke-width": "7",
          opacity: (ringAlpha * 0.20).toFixed(3)
        });
        addEl(fxLayer, "rect", {
          x: (n.bbox.x - padR).toFixed(1),
          y: (n.bbox.y - padR).toFixed(1),
          width: (n.bbox.width + padR * 2).toFixed(1),
          height: (n.bbox.height + padR * 2).toFixed(1),
          rx: "14",
          fill: "none",
          stroke: sc.accent,
          "stroke-width": "2.6",
          opacity: ringAlpha.toFixed(3)
        });
      }
    }

    // 2. Thermal glow and optional callout below the annotated node.
    const thermalWindow = thermalWindows.findLast(window => window.t0 <= t);
    if (thermalWindow) {
      const n = nodeMap.get(thermalWindow.nodeId);
      if (n) {
        const active = t < thermalWindow.tEnd;
        const fadeIn = easeOutCubic(clamp((t - thermalWindow.t0) / 0.35, 0, 1));
        const breathe = 0.88 + 0.12 * Math.sin((t - thermalWindow.t0) * 5.0);
        const radius = (active ? 104 : 68) * breathe;
        const glowOp = (active ? 0.95 : (showAll || sc.id === "overview" ? 0.55 : 0.16)) * fadeIn;
        addEl(fxLayer, "circle", {
          cx: n.cx.toFixed(1),
          cy: (n.cy - 2).toFixed(1),
          r: radius.toFixed(1),
          fill: "url(#cw-thermal-grad)",
          opacity: glowOp.toFixed(3)
        });

        if (active && thermalWindow.text) {
          const pillCx = n.cx - 32;
          const pillY = n.bbox.y + n.bbox.height + 14 + (1 - fadeIn) * 8;
          const pillW = thermalWindow.pillW;
          const pillH = 34;
          const pillX = pillCx - pillW / 2;
          const grp = addEl(fxLayer, "g", { opacity: fadeIn.toFixed(3) });
          addEl(grp, "polygon", {
            points: (pillCx - 7).toFixed(1) + "," + (pillY + 1).toFixed(1) + " " + pillCx.toFixed(1) + "," + (pillY - 8).toFixed(1) + " " + (pillCx + 7).toFixed(1) + "," + (pillY + 1).toFixed(1),
            fill: "#D97706"
          });
          addEl(grp, "rect", {
            x: (pillX + 1).toFixed(1), y: (pillY + 3).toFixed(1), width: pillW, height: pillH, rx: 17,
            fill: "rgba(180,83,9,0.16)"
          });
          addEl(grp, "rect", {
            x: pillX.toFixed(1), y: pillY.toFixed(1), width: pillW, height: pillH, rx: 17,
            fill: "#FFFBEB", stroke: "#D97706", "stroke-width": "2.2"
          });
          const txt = addEl(grp, "text", {
            x: pillCx.toFixed(1), y: (pillY + 22.5).toFixed(1), ...thermalTextAttrs
          });
          txt.textContent = thermalWindow.text;
        }
      }
    }

    // 3. Expanding radar pulses on key nodes
    for (const pInfo of pulses) {
      if (t < pInfo.t0 || t > pInfo.t0 + pInfo.dur) continue;
      const n = nodeMap.get(pInfo.nodeId);
      if (!n) continue;
      const u = clamp((t - pInfo.t0) / pInfo.dur, 0, 1);
      const expand = easeOutCubic(u) * 26;
      const alpha = (1 - u) * 0.82;
      addEl(fxLayer, "rect", {
        x: (n.bbox.x - expand).toFixed(1),
        y: (n.bbox.y - expand * 0.72).toFixed(1),
        width: (n.bbox.width + expand * 2).toFixed(1),
        height: (n.bbox.height + expand * 1.44).toFixed(1),
        rx: (12 + expand * 0.5).toFixed(1),
        fill: "none",
        stroke: pInfo.color,
        "stroke-width": (3.2 * (1 - u * 0.5)).toFixed(2),
        opacity: alpha.toFixed(3)
      });
    }

    // 4. Update Edges + Draw-in Comets + Edge Labels + Inhibition T-bars
    let edgeOrdinal = 0;
    for (const [eid, e] of edgeMap.entries()) {
      const phaseOffset = (edgeOrdinal++ * 0.23 + 0.1) % 1;
      const rev = edgeReveal.get(eid);
      const revealed = rev && t >= rev.start;
      if (!showAll && !revealed && collapse === 0) {
        if (e.g) e.g.style.opacity = "0";
        if (e.barG) e.barG.style.opacity = "0";
        continue;
      }

      const rawP = showAll || !revealed ? 1 : clamp((t - rev.start) / rev.dur, 0, 1);
      const p = easeInOutCubic(rawP);
      const highlight = !showAll && revealed && sc.dim_previous && sc.sceneEdges.has(eid);

      let groupOpacity = showAll || revealed ? 1 : collapse;
      if (revealed && rawP >= 1 && !showAll && sc.dim_previous && !highlight) {
        groupOpacity = lerp(1, 0.12, easeOutCubic(localT / 0.45));
      }
      if (e.g) {
        e.g.style.opacity = groupOpacity.toFixed(3);
        e.g.style.filter = highlight
          ? "drop-shadow(0 0 4px " + (e.isInhibit ? "rgba(220,38,38,0.48)" : "rgba(15,76,92,0.34)") + ")"
          : e.filter;
      }

      if (e.path) {
        // Use the source dash pattern again once the full stroke is visible.
        const drawing = rawP < 1 && e.totalLen > 1;
        e.path.style.strokeDasharray = drawing
          ? (e.totalLen + 8).toFixed(1) + " " + (e.totalLen + 40).toFixed(1) : e.dashArray;
        e.path.style.strokeDashoffset = drawing ? (e.totalLen * (1 - p)).toFixed(2) : "0";
        e.path.style.strokeWidth = highlight ? (e.isInhibit ? "2.8" : "2.7") : e.strokeWidth;

        if (e.markerEnd) {
          if (p >= 0.88) e.path.setAttribute("marker-end", e.markerEnd);
          else e.path.removeAttribute("marker-end");
        }
      }

      // Smooth fade-in for inline edge label (<rect> + <text>)
      const lblOp = easeOutCubic(clamp((rawP - 0.25) / 0.40, 0, 1));
      for (const r of (e.rects || [])) r.style.opacity = lblOp.toFixed(3);
      for (const tx of (e.texts || [])) tx.style.opacity = lblOp.toFixed(3);

      // Luminous leading comet along drawing path
      if (rawP > 0.01 && rawP < 0.99 && e.totalLen > 2) {
        try {
          const tip = e.path.getPointAtLength(e.totalLen * p);
          const color = e.isInhibit ? "#DC2626" : sc.accent;
          addEl(fxLayer, "circle", { cx: tip.x.toFixed(1), cy: tip.y.toFixed(1), r: "11", fill: color, opacity: "0.24" });
          addEl(fxLayer, "circle", { cx: tip.x.toFixed(1), cy: tip.y.toFixed(1), r: "5.5", fill: color, opacity: "0.85" });
          addEl(fxLayer, "circle", { cx: tip.x.toFixed(1), cy: tip.y.toFixed(1), r: "2.4", fill: "#FFFFFF", opacity: "1" });
        } catch (err) {}
      } else if (rawP >= 0.99 && highlight && ambientT < 0 && e.totalLen > 20) {
        // Living signal bead gliding along finished active pathway edges
        try {
          const phase = (Math.max(0, t - rev.start - rev.dur) * 0.72) % 1.0;
          const pt = e.path.getPointAtLength(e.totalLen * phase);
          const dotColor = e.isInhibit ? "#DC2626" : sc.accent;
          addEl(fxLayer, "circle", { cx: pt.x.toFixed(1), cy: pt.y.toFixed(1), r: "8.5", fill: dotColor, opacity: "0.22" });
          addEl(fxLayer, "circle", { cx: pt.x.toFixed(1), cy: pt.y.toFixed(1), r: "4.6", fill: dotColor, opacity: "0.90" });
          addEl(fxLayer, "circle", { cx: pt.x.toFixed(1), cy: pt.y.toFixed(1), r: "2.0", fill: "#FFFFFF", opacity: "1" });
        } catch (err) {}
      }

      // Per-scene ambient flow also runs on edges without authored reveal beats.
      if (ambientT >= 0 && rawP >= 1 && (showAll || revealed) && e.totalLen > 20) {
        try {
          const phase = (ambientT * 0.68 + phaseOffset) % 1.0;
          const pt = e.path.getPointAtLength(e.totalLen * phase);
          const dotColor = e.isInhibit ? "#C23B3B" : "#0D9488";
          addEl(fxLayer, "circle", { cx: pt.x.toFixed(1), cy: pt.y.toFixed(1), r: "4.6", fill: dotColor, opacity: 0.78 * groupOpacity });
          addEl(fxLayer, "circle", { cx: pt.x.toFixed(1), cy: pt.y.toFixed(1), r: "2.0", fill: "#FFFFFF", opacity: 0.95 * groupOpacity });
        } catch (err) {}
      }

      // Inhibition T-bar snap + crimson impact ring
      if (e.barG) {
        if (rawP < 0.84) {
          e.barG.style.opacity = "0";
        } else {
          const barPop = easeOutCubic(clamp((rawP - 0.84) / 0.16, 0, 1));
          e.barG.style.opacity = (barPop * groupOpacity).toFixed(3);
          const impactAge = !showAll && revealed ? t - (rev.start + rev.dur * 0.86) : -1;
          if (impactAge >= 0 && impactAge <= 0.85 && e.barBBox) {
            const iu = impactAge / 0.85;
            const bx = e.barBBox.x + e.barBBox.width / 2;
            const by = e.barBBox.y + e.barBBox.height / 2;
            addEl(fxLayer, "circle", {
              cx: bx.toFixed(1),
              cy: by.toFixed(1),
              r: (5 + easeOutCubic(iu) * 20).toFixed(1),
              fill: "none",
              stroke: "#DC2626",
              "stroke-width": (2.8 * (1 - iu)).toFixed(2),
              opacity: ((1 - iu) * 0.88).toFixed(3)
            });
          }
        }
      }
    }

    if (!isExport) {
      scrubber.value = String(time);
      readout.textContent = time.toFixed(1) + " / " + TOTAL_DURATION.toFixed(1) + "s";
    }
  }

  // Playback controller + Deterministic Export API
  const narration = isExport ? null : document.getElementById("cw-narration-audio");
  const playBtn = document.getElementById("btn-play");
  const soundBtn = document.getElementById("btn-sound");
  playBtn.textContent = isExport ? UI.play : UI.pause;
  soundBtn.setAttribute("aria-label", UI.narration);
  soundBtn.textContent = UI.mute;
  let currentTime = 0;
  let isPlaying = !isExport;
  let playbackSpeed = 1.0;
  let lastRafTs = null;
  let scrubbing = false;
  let hasAudioClock = false;
  let autoplayBlocked = false;
  let playRequest = 0;

  function alignNarration() {
    if (!narration) return;
    const end = Number.isFinite(narration.duration) ? narration.duration : TOTAL_DURATION;
    narration.currentTime = Math.min(currentTime, end);
  }

  function seek(tSec) {
    currentTime = clamp(tSec, 0, TOTAL_DURATION);
    alignNarration();
    renderAt(currentTime);
  }

  function syncSoundButton() {
    soundBtn.textContent = narration.muted ? UI.unmute : UI.mute;
    soundBtn.setAttribute("aria-pressed", String(!narration.muted));
  }

  function playNarration(unblock = false) {
    if (!narration) return;
    if (unblock && autoplayBlocked) {
      narration.muted = false;
      autoplayBlocked = false;
      syncSoundButton();
    }
    const request = ++playRequest;
    alignNarration();
    narration.play().then(() => {
      if (request !== playRequest) return;
      if (Math.abs(narration.currentTime - currentTime) > 1 / FPS) alignNarration();
      hasAudioClock = true;
    }).catch(() => {
      if (request !== playRequest) return;
      hasAudioClock = false;
      autoplayBlocked = autoplayBlocked || !narration.muted;
      narration.muted = true;
      alignNarration();
      syncSoundButton();
    });
  }

  function pauseNarration() {
    if (!narration) return;
    ++playRequest;
    hasAudioClock = false;
    narration.pause();
    alignNarration();
  }

  function setPlaying(playing) {
    isPlaying = playing;
    playBtn.textContent = isPlaying ? UI.pause : UI.play;
    if (isPlaying) {
      if (currentTime >= TOTAL_DURATION) seek(0);
      playNarration(true);
    } else {
      pauseNarration();
    }
  }

  function tick(ts) {
    if (lastRafTs === null) lastRafTs = ts;
    const dt = Math.min(0.05, (ts - lastRafTs) / 1000) * playbackSpeed;
    lastRafTs = ts;
    if (isPlaying && !scrubbing) {
      const audioEnded = hasAudioClock && narration.ended;
      if (hasAudioClock && !narration.paused) {
        if (!narration.seeking) currentTime = narration.currentTime;
      } else {
        currentTime += dt;
      }
      if (currentTime >= TOTAL_DURATION || audioEnded) {
        seek(0);
        if (audioEnded) playNarration();
      } else {
        renderAt(currentTime);
      }
    }
    requestAnimationFrame(tick);
  }

  if (!isExport) {
    const speedBtn = document.getElementById("btn-speed");
    scrubber.max = String(TOTAL_DURATION);
    scrubber.addEventListener("input", () => seek(scrubber.valueAsNumber));
    scrubber.addEventListener("pointerdown", () => {
      scrubbing = true;
      pauseNarration();
    });
    function endScrub() {
      if (!scrubbing) return;
      scrubbing = false;
      if (isPlaying) playNarration();
    }
    window.addEventListener("pointerup", endScrub);
    window.addEventListener("pointercancel", endScrub);

    playBtn.addEventListener("click", () => setPlaying(!isPlaying));
    document.getElementById("btn-prev").addEventListener("click", () => {
      const idx = Math.max(0, activeSceneLast - 1);
      seek(sceneTimeline[idx].start);
    });
    document.getElementById("btn-next").addEventListener("click", () => {
      const idx = Math.min(sceneTimeline.length - 1, activeSceneLast + 1);
      seek(sceneTimeline[idx].start);
    });
    document.getElementById("btn-replay").addEventListener("click", () => {
      seek(0);
      setPlaying(true);
    });
    speedBtn.addEventListener("click", () => {
      const speeds = [1.0, 1.25, 1.5, 0.75];
      playbackSpeed = speeds[(speeds.indexOf(playbackSpeed) + 1) % speeds.length];
      speedBtn.textContent = playbackSpeed.toFixed(playbackSpeed % 1 === 0 ? 1 : 2) + "x";
      if (narration) {
        narration.playbackRate = playbackSpeed;
        if (!hasAudioClock) alignNarration();
      }
    });
    if (narration) {
      soundBtn.hidden = false;
      soundBtn.addEventListener("click", () => {
        narration.muted = !narration.muted;
        autoplayBlocked = false;
        syncSoundButton();
        if (!narration.muted) setPlaying(true);
      });
      playNarration();
    }
    new ResizeObserver(fitInteractivePhone).observe(stageSlot);
    fitInteractivePhone();
    requestAnimationFrame(tick);
  }

  // Initial deterministic render
  renderAt(0);

  window.CWPlayer = {
    ready: true,
    totalDuration: () => TOTAL_DURATION,
    fps: () => FPS,
    scenes: () => sceneTimeline.map(s => ({ id: s.id, start: s.start, end: s.end, duration: s.duration, short_label: s.short_label })),
    currentTime: () => currentTime,
    seek: (t) => { seek(t); return currentTime; },
    stats: () => ({ nodes: nodeMap.size, edges: edgeMap.size })
  };
})();
</script>
</body>
</html>
"""


@contextmanager
def pending_output(path: Path) -> Iterator[Path]:
    """Publish a finished file atomically from a temporary file on the same volume."""
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f".{path.stem}-", suffix=path.suffix, delete=False) as handle:
        pending = Path(handle.name)
    try:
        yield pending
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


class NarrationError(RuntimeError):
    """An audio generation or validation error safe to show in the CLI."""


def read_tts_key(env_name: str, key_file: Path | None) -> str:
    key = (os.environ.get(env_name) or "").strip()
    if key:
        return key
    if key_file is not None:
        try:
            lines = key_file.read_text(encoding="utf-8-sig").splitlines()
        except (OSError, UnicodeError):
            lines = []
        for line in lines:
            match = re.fullmatch(
                rf"""\s*(?:export\s+)?(?:{re.escape(env_name)}|api_key)\s*[:=]\s*(?:"([^"]+)"|'([^']+)'|([^#\s]+))\s*(?:#.*)?""",
                line,
            )
            if match:
                key = next(value for value in match.groups() if value is not None).strip()
                if key:
                    return key
    raise NarrationError(f"Set {env_name} or give --tts-key-file with a readable {env_name} or api_key entry.")


def finalize_dashscope_wav(data: bytes) -> bytes:
    """Fill DashScope's streaming RIFF length placeholders once the response is complete."""
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        return data
    (riff_size,) = struct.unpack_from("<I", data, 4)
    if riff_size not in {0x7FFFFFBF, 0xFFFFFFFF}:
        return data
    offset = 12
    while offset + 8 <= len(data):
        chunk_id, chunk_size = struct.unpack_from("<4sI", data, offset)
        if chunk_id == b"data" and chunk_size in {0x7FFFFF9B, 0xFFFFFFFF}:
            riff_length = struct.pack("<I", len(data) - 8)
            pcm_length = struct.pack("<I", len(data) - offset - 8)
            return data[:4] + riff_length + data[8:offset + 4] + pcm_length + data[offset + 8:]
        offset += 8 + chunk_size + (chunk_size & 1)
    return data


def speech_request(url: str, payload: dict[str, Any], header: str, credential: str) -> urllib.request.Request:
    request = urllib.request.Request(
        url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST",
    )
    request.add_unredirected_header(header, credential)
    return request


def fetch_dashscope_narration(text: str, model: str, voice: str, key: str, scene_id: str, lang: str) -> bytes:
    language_type = "English" if lang == "en" else "Chinese"
    payload = {"model": model, "input": {"text": text, "voice": voice, "language_type": language_type}}
    request = speech_request(DASHSCOPE_TTS_ENDPOINT, payload, "Authorization", f"Bearer {key}")
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            audio_url = json.load(response)["output"]["audio"]["url"]
        location = urllib.parse.urlsplit(audio_url)
        if location.scheme not in {"http", "https"} or not location.hostname or location.username or location.password:
            raise ValueError("Invalid audio URL")
        # The provider can return an OSS URL with an HTTP scheme. Keep its signed query on TLS.
        audio_url = location._replace(scheme="https").geturl()
    except urllib.error.HTTPError as exc:
        arrearage = False
        with exc:
            try:
                arrearage = json.load(exc).get("code") == "Arrearage"
            except (OSError, http.client.HTTPException, ValueError, AttributeError):
                pass
        reason = " (Arrearage)" if arrearage else ""
        raise NarrationError(f"{scene_id}: DashScope synthesis returned HTTP {exc.code}{reason}.") from None
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, AttributeError):
        raise NarrationError(f"{scene_id}: DashScope synthesis did not return a usable audio URL.") from None

    try:
        with urllib.request.urlopen(audio_url, timeout=90) as response:
            return finalize_dashscope_wav(response.read())
    except urllib.error.HTTPError as exc:
        exc.close()
        raise NarrationError(f"{scene_id}: WAV download returned HTTP {exc.code}.") from None
    except (OSError, http.client.HTTPException, ValueError):
        raise NarrationError(f"{scene_id}: WAV download failed.") from None


def fetch_narration(
    provider: str, text: str, model: str, voice: str, key: str, scene_id: str, lang: str, audio_dir: Path,
) -> bytes:
    if provider == "dashscope":
        return fetch_dashscope_narration(text, model, voice, key, scene_id, lang)
    if provider == "edge-tts":
        try:
            import edge_tts
        except ImportError:
            raise NarrationError("Install edge-tts with python -m pip install edge-tts.") from None
        try:
            with tempfile.TemporaryDirectory(dir=audio_dir, prefix=".edge-tts-") as scratch:
                path = Path(scratch) / "speech.mp3"
                communicate = edge_tts.Communicate(text, voice)
                asyncio.run(asyncio.wait_for(communicate.save(str(path)), timeout=45))
                return path.read_bytes()
        except Exception as exc:
            raise NarrationError(f"{scene_id}: edge-tts synthesis failed ({type(exc).__name__}).") from None

    if provider == "openai":
        request = speech_request(
            "https://api.openai.com/v1/audio/speech",
            {"model": model, "voice": voice, "input": text, "response_format": "wav"},
            "Authorization", f"Bearer {key}",
        )
    else:
        voice_id = urllib.parse.quote(voice, safe="")
        request = speech_request(
            f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
            {"model_id": model, "text": text}, "xi-api-key", key,
        )
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        exc.close()
        raise NarrationError(f"{scene_id}: {provider} synthesis returned HTTP {exc.code}.") from None
    except (OSError, http.client.HTTPException, ValueError):
        raise NarrationError(f"{scene_id}: {provider} synthesis download failed.") from None


def normalize_narration(data: bytes, out_path: Path) -> str:
    """Decode provider WAV or MP3 to a verified 48 kHz mono PCM WAV."""
    with pending_output(out_path) as pending:
        try:
            subprocess.run([
                resolve_ffmpeg_executable(), "-y", "-hide_banner", "-loglevel", "error", "-nostdin", "-i", "pipe:0",
                "-map", "0:a:0", "-ar", str(NARRATION_SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le", str(pending),
            ], input=data, check=True, capture_output=True)
        except (OSError, subprocess.CalledProcessError):
            raise NarrationError("FFmpeg could not normalize the narration to PCM WAV.") from None
        data = pending.read_bytes()
        inspect_narration(data)
        return hashlib.sha256(data).hexdigest()


def inspect_narration(data: bytes) -> tuple[float, float]:
    """Measure the duration and unweighted RMS in signed 16-bit sample units."""
    try:
        with wave.open(io.BytesIO(data), "rb") as wav:
            frames = wav.getnframes()
            duration = frames / wav.getframerate()
            if wav.getsampwidth() != 2 or duration < 0.9:
                raise NarrationError("expected a 16-bit PCM WAV at least 0.9 seconds long.")
            pcm = wav.readframes(frames + 1)
            if len(pcm) != frames * wav.getnchannels() * 2:
                raise NarrationError("WAV sample data is truncated.")
    except (wave.Error, EOFError):
        raise NarrationError("invalid PCM WAV.") from None

    samples = array("h", pcm)
    if sys.byteorder != "little":
        samples.byteswap()
    rms = math.sqrt(sum(sample * sample for sample in samples) / len(samples))
    if rms <= 80:
        raise NarrationError(f"WAV is below the RMS threshold ({rms:.2f} <= 80).")
    return duration, rms


def tts_speed(value: Any) -> float:
    try:
        speed = float(value) if not isinstance(value, bool) else math.nan
    except (TypeError, ValueError, OverflowError):
        speed = math.nan
    if not 0.75 <= speed <= 1.60:
        raise argparse.ArgumentTypeError("TTS speed must be between 0.75 and 1.60.")
    return speed


def pace_narration(wav_path: Path, paced_path: Path, speed: float) -> tuple[float, float]:
    with pending_output(paced_path) as pending:
        if speed == 1:
            pending.write_bytes(wav_path.read_bytes())
        else:
            try:
                subprocess.run([
                    resolve_ffmpeg_executable(), "-y", "-hide_banner", "-loglevel", "error", "-nostdin",
                    "-i", str(wav_path), "-af", f"atempo={speed}", "-c:a", "pcm_s16le", str(pending),
                ], check=True, capture_output=True)
            except (OSError, subprocess.CalledProcessError):
                raise NarrationError("FFmpeg could not pace the WAV with atempo.") from None
        return inspect_narration(pending.read_bytes())


def retime_scene(scene: dict[str, Any], wav_duration: float, fps: int, index: int) -> int:
    finale = scene.get("is_finale") or scene["id"] in {"overview", "finale_overview"}
    post_pad = 0.85 if finale else 0.22 if index == 0 and scene.get("show_all") else 0.28
    padded_duration = NARRATION_PRE_PAD + wav_duration + post_pad
    duration = max(scene["duration"], padded_duration)
    frame_count = math.ceil(duration * fps - 1e-9)
    scene["duration_frames"] = frame_count
    scene["duration"] = frame_count / fps
    beats = scene.get("beats", [])
    draws = [(beat.get("node_dur", 0.42) if beat.get("nodes") else 0,
              beat.get("edge_dur", 0.80) if beat.get("edges") else 0) for beat in beats]
    # Stretch the authored animation through its last reveal, preserving all relative offsets and draws.
    source_end = max((beat.get("at", 0) + max(draw) for beat, draw in zip(beats, draws)), default=0)
    window_start = 0.22
    window_end = scene["duration"] - 0.50
    scale = (window_end - window_start) / source_end if source_end else 1
    for beat, (node_dur, edge_dur) in zip(beats, draws):
        beat["at"] = round(window_start + beat.get("at", 0) * scale, 9)
        if node_dur:
            beat["node_dur"] = round(node_dur * scale, 9)
        if edge_dur:
            beat["edge_dur"] = round(edge_dur * scale, 9)
    return frame_count


def mix_narration(clips: list[tuple[Path, int]], total_samples: int, audio_dir: Path) -> tuple[Path, Path]:
    ffmpeg = [resolve_ffmpeg_executable(), "-y", "-hide_banner", "-loglevel", "error", "-nostdin"]
    inputs = []
    filters = []
    tracks = []
    rate = NARRATION_SAMPLE_RATE
    for idx, (path, offset_samples) in enumerate(clips):
        inputs.extend(["-i", str(path)])
        track = f"[scene{idx}]"
        tracks.append(track)
        filters.append(f"[{idx}:a]aresample={rate},aformat=channel_layouts=stereo,adelay={offset_samples}S:all=1{track}")
    length = f"apad=whole_len={total_samples},atrim=end_sample={total_samples}"
    filters.append(
        f"{''.join(tracks)}amix=inputs={len(tracks)}:normalize=0,{length},"
        f"loudnorm=I=-16:TP=-1.5:LRA=9,aresample={rate},{length}[master]"
    )

    master_wav = audio_dir / "narration_master.wav"
    master_mp3 = audio_dir / "narration_master.mp3"
    with pending_output(master_wav) as mixed_wav, pending_output(master_mp3) as mixed_mp3:
        subprocess.run([
            *ffmpeg, *inputs, "-filter_complex", ";".join(filters), "-map", "[master]",
            "-c:a", "pcm_s16le", "-ar", str(rate), "-ac", "2", str(mixed_wav),
        ], check=True)
        with wave.open(str(mixed_wav), "rb") as wav:
            if wav.getnframes() != total_samples:
                raise NarrationError("master WAV sample count differs from the video timeline.")
        subprocess.run([
            *ffmpeg, "-i", str(mixed_wav), "-c:a", "libmp3lame", "-b:a", "128k", str(mixed_mp3),
        ], check=True)
    return master_wav, master_mp3


def synthesize_tech_pulse_bgm(duration_sec: float, sample_rate: int, out_wav: Path, bpm: float = 108.0) -> Path | None:
    """Synthesize a warm, copyright-free minimal tech-ambient stereo bed (48 kHz 16-bit PCM)."""
    try:
        import numpy as np
        from scipy.signal import butter, sosfilt
    except (ImportError, OSError):
        print("[BGM] tech-pulse requires numpy and scipy. Continuing without BGM. "
              "Install with: python -m pip install numpy scipy", file=sys.stderr)
        return None

    n_samples = max(int(round(duration_sec * sample_rate)), sample_rate)
    t = np.arange(n_samples, dtype=np.float64) / sample_rate
    beat_sec = 60.0 / max(60.0, min(140.0, float(bpm)))
    eighth = beat_sec / 2.0
    bar_sec = beat_sec * 4.0

    # D minor / F major modern scientific progression (Dm9 -> BbMaj7 -> Fmaj7 -> Cadd9)
    chords = [
        {
            "bass": 73.42,
            "pad": [146.83, 220.00, 329.63, 349.23],
            "arp": [293.66, 349.23, 440.00, 659.25, 523.25, 440.00, 349.23, 329.63],
        },
        {
            "bass": 58.27,
            "pad": [116.54, 174.61, 293.66, 440.00],
            "arp": [293.66, 349.23, 440.00, 587.33, 523.25, 440.00, 349.23, 293.66],
        },
        {
            "bass": 87.31,
            "pad": [174.61, 261.63, 440.00, 659.25],
            "arp": [261.63, 329.63, 440.00, 523.25, 392.00, 329.63, 440.00, 523.25],
        },
        {
            "bass": 65.41,
            "pad": [130.81, 196.00, 293.66, 329.63],
            "arp": [196.00, 293.66, 329.63, 392.00, 493.88, 392.00, 293.66, 329.63],
        },
    ]

    pad_l = np.zeros(n_samples, dtype=np.float64)
    pad_r = np.zeros(n_samples, dtype=np.float64)
    pluck_l = np.zeros(n_samples, dtype=np.float64)
    pluck_r = np.zeros(n_samples, dtype=np.float64)
    bass_mono = np.zeros(n_samples, dtype=np.float64)
    tick_l = np.zeros(n_samples, dtype=np.float64)
    tick_r = np.zeros(n_samples, dtype=np.float64)

    total_bars = int(math.ceil(duration_sec / bar_sec)) + 1
    detune_up = 2.0 ** (3.5 / 1200.0)
    detune_dn = 2.0 ** (-3.5 / 1200.0)

    for bar_idx in range(total_bars):
        t0 = bar_idx * bar_sec
        if t0 >= duration_sec:
            break
        chord = chords[bar_idx % len(chords)]
        i0 = int(round(t0 * sample_rate))
        i1 = min(n_samples, int(round((t0 + bar_sec) * sample_rate)))
        if i1 <= i0:
            continue
        seg_t = (np.arange(i1 - i0, dtype=np.float64) / sample_rate)
        # Smooth bell-shaped chord swell inside each bar
        fade_n = min(len(seg_t) // 4, int(0.32 * sample_rate))
        env = np.ones_like(seg_t)
        if fade_n > 0:
            ramp = 0.5 - 0.5 * np.cos(np.pi * np.arange(fade_n) / fade_n)
            env[:fade_n] *= ramp
            env[-fade_n:] *= ramp[::-1]
        for freq in chord["pad"]:
            pad_l[i0:i1] += env * np.sin(2 * np.pi * freq * detune_up * seg_t) * 0.14
            pad_r[i0:i1] += env * np.sin(2 * np.pi * freq * detune_dn * seg_t) * 0.14

        # Warm sub-bass pulse on beats 1 and 3
        for beat_off in (0.0, beat_sec * 2.0):
            bt = t0 + beat_off
            if bt >= duration_sec:
                continue
            bi0 = int(round(bt * sample_rate))
            bi1 = min(n_samples, bi0 + int(0.65 * sample_rate))
            if bi1 <= bi0:
                continue
            bt_arr = np.arange(bi1 - bi0, dtype=np.float64) / sample_rate
            att = np.minimum(1.0, bt_arr / 0.018)
            dec = np.exp(-bt_arr / 0.24)
            f0 = chord["bass"]
            sig = att * dec * (0.85 * np.sin(2 * np.pi * f0 * bt_arr) + 0.15 * np.sin(2 * np.pi * 2 * f0 * bt_arr))
            bass_mono[bi0:bi1] += sig * 0.34

        # Syncopated minimal felt-marimba / tech pluck arpeggio (skip beat 7 for breathing space)
        for step_idx, note_freq in enumerate(chord["arp"]):
            if step_idx == 6:
                continue
            st = t0 + step_idx * eighth
            if st >= duration_sec:
                continue
            si0 = int(round(st * sample_rate))
            si1 = min(n_samples, si0 + int(0.42 * sample_rate))
            if si1 <= si0:
                continue
            nt = np.arange(si1 - si0, dtype=np.float64) / sample_rate
            att = np.minimum(1.0, nt / 0.007)
            dec = np.exp(-nt / (0.14 if step_idx % 2 == 0 else 0.10))
            tone = att * dec * (0.80 * np.sin(2 * np.pi * note_freq * nt) + 0.20 * np.sin(2 * np.pi * 2 * note_freq * nt))
            vel = 0.25 if step_idx in (0, 3, 5) else 0.17
            pan = 0.38 if step_idx % 2 == 0 else 0.62
            pluck_l[si0:si1] += tone * vel * (1.0 - pan * 0.5)
            pluck_r[si0:si1] += tone * vel * (0.5 + pan * 0.5)

    # Whisper-soft micro air ticks on off-beats
    rng = np.random.default_rng(20261130)
    total_eighths = int(math.ceil(duration_sec / eighth))
    for e_idx in range(1, total_eighths, 2):
        ti0 = int(round(e_idx * eighth * sample_rate))
        ti1 = min(n_samples, ti0 + int(0.032 * sample_rate))
        if ti1 <= ti0:
            continue
        nt = np.arange(ti1 - ti0, dtype=np.float64) / sample_rate
        noise = rng.standard_normal(ti1 - ti0) * np.exp(-nt / 0.009) * 0.045
        if (e_idx // 2) % 2 == 0:
            tick_l[ti0:ti1] += noise * 0.85
            tick_r[ti0:ti1] += noise * 0.55
        else:
            tick_l[ti0:ti1] += noise * 0.55
            tick_r[ti0:ti1] += noise * 0.85

    # Warm filtering & cross-fed subtle stereo diffusion reverb
    sos_pad = butter(2, 1450.0, btype="low", fs=sample_rate, output="sos")
    sos_pluck = butter(2, 1650.0, btype="low", fs=sample_rate, output="sos")
    sos_bass = butter(2, 165.0, btype="low", fs=sample_rate, output="sos")
    sos_tick = butter(2, [4200.0, 8200.0], btype="bandpass", fs=sample_rate, output="sos")

    dry_l = sosfilt(sos_pad, pad_l) + sosfilt(sos_pluck, pluck_l) + sosfilt(sos_bass, bass_mono) + sosfilt(sos_tick, tick_l)
    dry_r = sosfilt(sos_pad, pad_r) + sosfilt(sos_pluck, pluck_r) + sosfilt(sos_bass, bass_mono) + sosfilt(sos_tick, tick_r)

    wet_l = dry_l.copy()
    wet_r = dry_r.copy()
    for ms, gain_same, gain_cross in ((29, 0.14, 0.10), (53, 0.10, 0.08), (89, 0.07, 0.05)):
        d = int(round(ms * sample_rate / 1000.0))
        if d < n_samples:
            wet_l[d:] += dry_l[:-d] * gain_same + dry_r[:-d] * gain_cross
            wet_r[d:] += dry_r[:-d] * gain_same + dry_l[:-d] * gain_cross

    # Master fade-in / fade-out and safe peak normalization
    in_n = min(n_samples, int(round(0.60 * sample_rate)))
    out_n = min(n_samples, int(round(1.80 * sample_rate)))
    master_env = np.ones(n_samples, dtype=np.float64)
    if in_n > 0:
        master_env[:in_n] *= np.linspace(0.0, 1.0, in_n)
    if out_n > 0:
        master_env[-out_n:] *= np.linspace(1.0, 0.0, out_n) ** 1.6
    wet_l *= master_env
    wet_r *= master_env

    peak = float(max(np.max(np.abs(wet_l)), np.max(np.abs(wet_r)), 1e-9))
    scale = 0.72 / peak
    stereo = np.stack([wet_l * scale, wet_r * scale], axis=1)
    pcm16 = np.clip(np.round(stereo * 32767.0), -32768, 32767).astype("<i2")

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with pending_output(out_wav) as pending:
        with wave.open(str(pending), "wb") as wav:
            wav.setnchannels(2)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            wav.writeframes(pcm16.tobytes())
    return out_wav


def mix_bgm_with_narration(
    narration_wav: Path | None, bgm_audio: Path, total_samples: int, audio_dir: Path, duck_db: float = -18.0,
) -> tuple[Path, Path]:
    ffmpeg = [resolve_ffmpeg_executable(), "-y", "-hide_banner", "-loglevel", "error", "-nostdin"]
    rate = NARRATION_SAMPLE_RATE
    length = f"apad=whole_len={total_samples},atrim=end_sample={total_samples}"
    filter_complex = (
        f"[1:a]aresample={rate},aformat=channel_layouts=stereo,{length},"
        f"highpass=f=45,lowpass=f=10500,equalizer=f=320:t=q:w=1.4:g=-3,equalizer=f=1250:t=q:w=1.2:g=-5,"
        f"volume={float(duck_db):.1f}dB[bgm_eq];"
        f"[0:a]aresample={rate},aformat=channel_layouts=stereo,{length},asplit=2[v_main][v_sc];"
        "[bgm_eq][v_sc]sidechaincompress=threshold=0.02:ratio=4.5:attack=35:release=320:makeup=1[bgm_duck];"
        f"[v_main][bgm_duck]amix=inputs=2:normalize=0,loudnorm=I=-15.5:TP=-1.5:LRA=8,aresample={rate},{length}[master]"
    )

    inputs = ["-stream_loop", "-1", "-i", str(bgm_audio)]
    if narration_wav:
        inputs = ["-i", str(narration_wav), *inputs]
    else:
        filter_complex = f"[0:a]aresample={rate},aformat=channel_layouts=stereo,{length},volume={float(duck_db):.1f}dB[master]"
    audio_dir.mkdir(parents=True, exist_ok=True)
    master_wav = audio_dir / "narration_bgm_master.wav"
    master_mp3 = audio_dir / "narration_bgm_master.mp3"
    with pending_output(master_wav) as mixed_wav, pending_output(master_mp3) as mixed_mp3:
        subprocess.run([
            *ffmpeg, *inputs,
            "-filter_complex", filter_complex, "-map", "[master]",
            "-c:a", "pcm_s16le", "-ar", str(rate), "-ac", "2", str(mixed_wav),
        ], check=True)
        with wave.open(str(mixed_wav), "rb") as wav:
            if wav.getnframes() != total_samples:
                raise NarrationError("BGM-mixed master WAV sample count differs from timeline.")
        subprocess.run([
            *ffmpeg, "-i", str(mixed_wav), "-c:a", "libmp3lame", "-b:a", "128k", str(mixed_mp3),
        ], check=True)
    return master_wav, master_mp3


def probe_video(mp4_path: Path) -> dict[str, Any]:
    """Read encoded stream information even when the host has FFmpeg but no ffprobe."""
    proc = subprocess.run([resolve_ffmpeg_executable(), "-hide_banner", "-i", str(mp4_path)],
                          capture_output=True, encoding="utf-8", errors="replace")
    result = {"streams": []}
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr or "")
    if m:
        result["duration_seconds"] = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
    for kind, codec, detail in re.findall(r"Stream #\S+.*?: (Video|Audio): (\w+)([^\n]*)", proc.stderr):
        stream = {"type": kind.lower(), "codec": codec}
        if kind == "Video":
            size = re.search(r",\s*(\d+)x(\d+)\b", detail)
            rate = re.search(r"([\d.]+) fps\b", detail)
            if size:
                stream.update(width=int(size[1]), height=int(size[2]))
            if rate:
                stream["fps"] = float(rate[1])
        result["streams"].append(stream)
    return result


def cached_narration(path: Path, entry: Any) -> bytes | None:
    if not isinstance(entry, dict):
        return None
    try:
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() == entry.get("wav_sha256"):
            inspect_narration(data)
            return data
    except (OSError, NarrationError):
        pass
    return None


def read_narration_cache(audio_dir: Path) -> dict[str, Any]:
    try:
        cache = json.loads((audio_dir / "cache.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return cache if isinstance(cache, dict) else {}


def narration_digest(*parts: str) -> str:
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode("utf-8")).hexdigest()


def prepare_narration(
    story: dict[str, Any], audio_dir: Path, cache_source: Path, provider: str,
    model: str, voice: str, speed: float, key_file: Path | None,
) -> tuple[tuple[Path, Path], int, list[tuple[Fraction, Fraction]]]:
    scenes = story.get("scenes", [])
    fps = int(story.get("fps", 30))
    if not scenes or fps <= 0:
        raise NarrationError("TTS requires scenes and a positive frame rate.")
    for idx, scene in enumerate(scenes, 1):
        scene_id, narration = scene.get("id"), scene.get("narration")
        if not isinstance(scene_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", scene_id) or not isinstance(narration, str) or not narration.strip():
            raise NarrationError(f"Scene {idx} needs a valid ID and narration text.")

    raw_dir = audio_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    cache_path = audio_dir / "cache.json"
    cache = read_narration_cache(audio_dir)
    sources = [(audio_dir, cache)]
    if cache_source.resolve() != audio_dir.resolve():
        sources.append((cache_source, read_narration_cache(cache_source)))

    legacy_files = {}
    if provider == "dashscope":
        for directory, entries in sources:
            for filename, entry in entries.items():
                if (re.fullmatch(r"scene_[0-9]+_[A-Za-z0-9_-]+[.]wav", filename)
                        and isinstance(entry, dict) and isinstance(entry.get("request_sha256"), str)):
                    legacy_files.setdefault(entry["request_sha256"], []).append((directory / filename, entry))

    env_name = TTS_DEFAULTS[provider][2]
    key = ""
    next_frame = 0
    clips = []
    subtitles = []
    for idx, scene in enumerate(scenes, 1):
        scene_id = scene["id"]
        text = scene["narration"]
        request_id = narration_digest(provider, text, model, voice)
        wav_path = raw_dir / f"{request_id}.wav"
        paced_path = audio_dir / f"scene_{idx:02d}_{scene_id}_paced.wav"
        source = "cache"
        if cached_narration(wav_path, cache.get(request_id)) is None:
            candidates = [(directory / "raw" / f"{request_id}.wav", entries.get(request_id))
                          for directory, entries in sources[1:]]
            if provider == "dashscope":
                legacy_id = narration_digest(text, model, voice)
                candidates += [(directory / "raw" / f"{legacy_id}.wav", entries.get(legacy_id))
                               for directory, entries in sources]
                candidates += legacy_files.get(legacy_id, [])
            data = next((clip for path, entry in candidates if (clip := cached_narration(path, entry)) is not None), None)
            try:
                if data is None:
                    if env_name and not key:
                        key = read_tts_key(env_name, key_file)
                    print(f"[TTS] {scene_id}: requesting {provider}", flush=True, file=sys.stderr)
                    data = fetch_narration(provider, text, model, voice, key, scene_id, story["lang"], audio_dir)
                    source = "synthesized"
                wav_sha = normalize_narration(data, wav_path)
            except NarrationError as exc:
                prefix = "" if str(exc).startswith(f"{scene_id}: ") else f"{scene_id}: "
                raise NarrationError(prefix + str(exc)) from None
            cache[request_id] = {"file": f"raw/{request_id}.wav", "wav_sha256": wav_sha}
            with pending_output(cache_path) as pending:
                pending.write_text(json.dumps(cache, indent=2) + "\n", encoding="utf-8")

        try:
            wav_duration, rms = pace_narration(wav_path, paced_path, speed)
        except NarrationError as exc:
            raise NarrationError(f"{scene_id}: {exc}") from None
        frame_count = retime_scene(scene, wav_duration, fps, idx - 1)
        end_frame = next_frame + frame_count
        offset = Fraction(next_frame, fps) + Fraction(str(NARRATION_PRE_PAD))
        clip_length = Fraction(wav_duration).limit_denominator(NARRATION_SAMPLE_RATE)
        subtitle_end = min(Fraction(end_frame, fps) - Fraction("0.04"), offset + clip_length + Fraction("0.12"))
        subtitles.append((offset, subtitle_end))
        clips.append((paced_path, round(offset * NARRATION_SAMPLE_RATE)))
        print(
            f"[TTS] {scene_id}: {source}, paced WAV {wav_duration:.9f}s, RMS {rms:.2f} at {speed:g}x, "
            f"frames [{next_frame}, {end_frame}), narration at {float(offset):.6f}s",
            flush=True, file=sys.stderr,
        )
        next_frame = end_frame

    total_samples = round(Fraction(next_frame * NARRATION_SAMPLE_RATE, fps))
    return mix_narration(clips, total_samples, audio_dir), total_samples, subtitles


def align_silent_timeline(scenes: list[dict[str, Any]], fps: int) -> tuple[int, list[tuple[Fraction, Fraction]]]:
    """Use the authored frame counts, or snap each authored transition to its first video frame."""
    explicit_frames = all(type(scene.get("duration_frames")) is int for scene in scenes)
    authored_end = Fraction(0)
    next_frame = 0
    subtitles = []
    for scene in scenes:
        if explicit_frames:
            frame_count = scene["duration_frames"]
        else:
            duration = Fraction(str(scene.get("duration", 4)))
            if duration <= 0:
                raise ValueError("scene durations must be positive")
            authored_end += duration
            frame_count = max(1, math.ceil(authored_end * fps) - next_frame)
        if frame_count <= 0:
            raise ValueError("scene frame counts must be positive")
        end_frame = next_frame + frame_count
        scene["duration_frames"] = frame_count
        scene["duration"] = frame_count / fps
        subtitles.append((Fraction(next_frame, fps), Fraction(end_frame, fps) - Fraction("0.04")))
        next_frame = end_frame
    return round(Fraction(next_frame * NARRATION_SAMPLE_RATE, fps)), subtitles


def srt_time(milliseconds: int) -> str:
    hours, rest = divmod(milliseconds, 3_600_000)
    minutes, rest = divmod(rest, 60_000)
    seconds, millis = divmod(rest, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"


def write_subtitles(
    out_srt: Path, scenes: list[dict[str, Any]], windows: list[tuple[Fraction, Fraction]],
) -> None:
    cues = []
    for scene, (start, end) in zip(scenes, windows):
        text = scene.get("srt_text") or scene.get("narration") or "\n".join(
            scene.get(field, "") for field in ("headline", "caption")
        )
        lines = [line for paragraph in text.splitlines()
                 for line in textwrap.wrap(paragraph, width=42, break_on_hyphens=False)]
        pairs = [lines[index:index + 2] for index in range(0, len(lines), 2)]
        weights = [sum(map(len, pair)) for pair in pairs]
        total_weight = sum(weights)
        if not total_weight or end <= start:
            continue
        position = 0
        for pair, weight in zip(pairs, weights):
            begin_ms = round((start + (end - start) * position / total_weight) * 1000)
            position += weight
            end_ms = round((start + (end - start) * position / total_weight) * 1000)
            if end_ms > begin_ms:
                cues.append("\n".join([str(len(cues) + 1), f"{srt_time(begin_ms)} --> {srt_time(end_ms)}", *pair]))
    out_srt.parent.mkdir(parents=True, exist_ok=True)
    with pending_output(out_srt) as pending:
        pending.write_text("\n\n".join(cues) + "\n", encoding="utf-8", newline="\n")


def apply_story_options(
    story: dict[str, Any], *, lang: str | None = None, platform: str | None = None, cover_aspect: str | None = None,
) -> None:
    lang = lang or story.get("lang", "zh")
    if lang not in UI_LABELS:
        raise ValueError("storyboard lang must be en or zh")
    story["lang"] = lang

    chosen_platform = platform or story.get("platform_preset")
    platform = chosen_platform or DEFAULT_PLATFORM
    if platform not in PLATFORMS:
        raise ValueError("unknown storyboard platform_preset")
    layout, width, height = PLATFORMS[platform]
    story["platform_preset"] = platform
    if chosen_platform:
        story.update(width=width, height=height, format={"landscape": "16:9", "square": "1:1"}.get(layout, "9:16"))
    else:
        story.setdefault("width", width)
        story.setdefault("height", height)

    cover = story.get("cover")
    if not isinstance(cover, dict):
        cover = {}
        story["cover"] = cover
    chosen_aspect = cover_aspect or cover.get("aspect")
    aspect = chosen_aspect or "3:4"
    if aspect not in COVER_SIZES:
        raise ValueError("storyboard cover.aspect must be 3:4, 16:9 or 9:16")
    cover["aspect"] = aspect
    width, height = COVER_SIZES[aspect]
    if chosen_aspect:
        cover.update(width=width, height=height)
    else:
        cover.setdefault("width", width)
        cover.setdefault("height", height)

    max_scale = story.get("max_camera_scale")
    if max_scale is not None and (
        not isinstance(max_scale, (int, float)) or isinstance(max_scale, bool)
        or not math.isfinite(max_scale) or max_scale <= 0
    ):
        raise ValueError("storyboard max_camera_scale must be a positive number")


def build_html(
    svg_path: Path,
    storyboard_path: Path,
    out_html: Path,
    *,
    story: dict[str, Any] | None = None,
    narration_mp3: Path | None = None,
) -> dict[str, Any]:
    """Compile raw final.svg + storyboard JSON into a self-contained offline interactive HTML file."""
    svg_raw = svg_path.read_text(encoding="utf-8")
    # Strip leading XML declaration so the <svg> embeds cleanly in HTML5
    svg_clean = re.sub(r"^\s*<\?xml[^>]*\?>\s*", "", svg_raw, count=1)

    if story is None:
        story = json.loads(storyboard_path.read_text(encoding="utf-8-sig"))
        lang = story.get("lang", "auto")
        apply_story_options(story, lang=inspect_svg(svg_path)["detected_lang"] if lang == "auto" else lang)
    lang = story["lang"]
    layout = PLATFORMS[story["platform_preset"]][0]
    classes = ["preset-portrait", "preset-shorts"] if layout == "shorts" else ["preset-" + layout]
    if lang == "en":
        classes.append("lang-en")
    story_json = json.dumps(story, ensure_ascii=False).replace("<", "\\u003c")
    narration_audio = ""
    if narration_mp3:
        mp3_base64 = base64.b64encode(narration_mp3.read_bytes()).decode("ascii")
        narration_audio = f'<audio id="cw-narration-audio" src="data:audio/mpeg;base64,{mp3_base64}" preload="metadata"></audio>'

    cover_cfg = story.get("cover") if isinstance(story.get("cover"), dict) else {}
    html_out = HTML_TEMPLATE.replace("__PLAYER_NONCE__", secrets.token_urlsafe(24))
    html_out = html_out.replace("__HTML_LANG__", "en" if lang == "en" else "zh-CN")
    html_out = html_out.replace("__BODY_CLASSES__", " ".join(classes))
    html_out = html_out.replace("__LAYOUT_JSON__", json.dumps(layout))
    html_out = html_out.replace("__UI_LABELS__", json.dumps(UI_LABELS[lang], ensure_ascii=False))
    html_out = html_out.replace("__PAGE_TITLE__", html_lib.escape(story.get("title", "CW Motion Studio")))
    html_out = html_out.replace("__STAGE_W__", str(int(story.get("width", 1080))))
    html_out = html_out.replace("__STAGE_H__", str(int(story.get("height", 1920))))
    html_out = html_out.replace("__COVER_W__", str(int(cover_cfg.get("width", 1080))))
    html_out = html_out.replace("__COVER_H__", str(int(cover_cfg.get("height", 1440))))
    html_out = html_out.replace("__STORYBOARD_JSON__", story_json)
    html_out = html_out.replace("__NARRATION_AUDIO__", narration_audio)
    html_out = html_out.replace("__EMBEDDED_SVG__", svg_clean)

    out_html.parent.mkdir(parents=True, exist_ok=True)
    with pending_output(out_html) as pending:
        pending.write_text(html_out, encoding="utf-8")
    return story


def resolve_browser_executable() -> str | None:
    override = os.environ.get("CW_BROWSER_PATH")
    if override and Path(override).is_file():
        return override
    candidates = []
    if sys.platform == "darwin":
        for app in ("Google Chrome", "Microsoft Edge", "Chromium"):
            candidates.append(Path("/Applications") / f"{app}.app" / "Contents/MacOS" / app)
    elif sys.platform == "win32":
        roots = [os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                 os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("LOCALAPPDATA")]
        for root in filter(None, roots):
            candidates += [Path(root) / "Microsoft/Edge/Application/msedge.exe",
                           Path(root) / "Google/Chrome/Application/chrome.exe"]
    else:
        for command in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge"):
            executable = shutil.which(command)
            if executable:
                return executable
    return next((str(path) for path in candidates if path.is_file()), None)


def resolve_ffmpeg_executable() -> str | None:
    override = os.environ.get("CW_FFMPEG_PATH")
    if override and Path(override).is_file():
        return override
    executable = shutil.which("ffmpeg")
    if executable:
        return executable
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, RuntimeError, OSError):
        return None


def check_environment() -> dict[str, Any]:
    packages = {"playwright": "playwright", "pillow": "PIL", "imageio_ffmpeg": "imageio_ffmpeg",
                "edge_tts": "edge_tts", "numpy": "numpy", "scipy": "scipy"}
    modules = {name: importlib.util.find_spec(module) is not None for name, module in packages.items()}
    python_ok = sys.version_info >= (3, 10)
    browser = resolve_browser_executable()
    ffmpeg = resolve_ffmpeg_executable()
    executable_ok = False
    if ffmpeg:
        try:
            probe = subprocess.run([ffmpeg, "-version"], capture_output=True, timeout=5)
            executable_ok = probe.returncode == 0 and b"ffmpeg version" in probe.stdout
        except (OSError, subprocess.TimeoutExpired):
            pass
    requirements = {"python>=3.10": python_ok, "playwright": modules["playwright"],
                    "pillow": modules["pillow"], "ffmpeg": executable_ok}
    missing = [name for name, available in requirements.items() if not available]
    python = ("& '" + sys.executable.replace("'", "''") + "'" if sys.platform == "win32"
              else shlex.quote(sys.executable))
    pip_packages = [name for name in ("playwright", "pillow") if name in missing]
    if not executable_ok:
        pip_packages.append("imageio-ffmpeg")
    commands = [f"{python} -m pip install {' '.join(pip_packages)}"] if pip_packages else []
    if not browser:
        commands.append(f"{python} -m playwright install chromium")
    return {
        "python_version": ".".join(map(str, sys.version_info[:3])), "python_executable": sys.executable,
        "python_ok": python_ok, "browser_executable": browser, "ffmpeg_executable": ffmpeg,
        "modules": modules, "can_render_html": python_ok, "can_render_mp4": not missing,
        "missing_for_mp4": missing, "install_commands": commands,
    }


def make_contact_sheet(image_items: list[tuple[str, Path]], out_path: Path) -> None:
    """Use three columns for up to six frames, and four columns for larger sets."""
    from PIL import Image, ImageDraw, ImageFont

    if not image_items:
        return
    cols = 4 if len(image_items) > 6 else 3
    rows = max(2, math.ceil(len(image_items) / cols))
    with Image.open(image_items[0][1]) as first_frame:
        width, height = first_frame.size
    limit = 640 if width > height else 768 if height > width else 520
    scale = min(1, limit / max(width, height))
    cell_w, cell_h = round(width * scale), round(height * scale)
    pad = 28
    label_h = 46
    canvas_w = pad + cols * (cell_w + pad)
    canvas_h = pad + rows * (cell_h + label_h + pad)
    sheet = Image.new("RGB", (canvas_w, canvas_h), (18, 25, 34))
    draw = ImageDraw.Draw(sheet)

    font_dir = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    linux_fonts = [Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
                   Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")]
    if any(re.search(r"[\u3400-\u9fff]", label) for label, _ in image_items):
        linux_fonts.reverse()
    candidates = [font_dir / "msyhbd.ttc", font_dir / "segoeui.ttf",
                  Path("/System/Library/Fonts/PingFang.ttc"), Path("/System/Library/Fonts/Helvetica.ttc"), *linux_fonts]
    for candidate in candidates:
        try:
            font = ImageFont.truetype(str(candidate), 22)
            break
        except OSError:
            continue
    else:
        font = ImageFont.load_default()

    for idx, (label, path) in enumerate(image_items):
        r = idx // cols
        c = idx % cols
        x0 = pad + c * (cell_w + pad)
        y0 = pad + r * (cell_h + label_h + pad)
        try:
            draw.text((x0 + 4, y0 + 8), label, fill=(235, 242, 248), font=font)
        except UnicodeEncodeError:
            # Older Pillow bitmap defaults only have Latin glyphs.
            draw.text((x0 + 4, y0 + 8), f"Scene {idx + 1}", fill=(235, 242, 248), font=font)
        with Image.open(path) as im:
            thumb = im.convert("RGB").resize((cell_w, cell_h), Image.Resampling.LANCZOS)
            sheet.paste(thumb, (x0, y0 + label_h))
        draw.rectangle([x0 - 1, y0 + label_h - 1, x0 + cell_w, y0 + label_h + cell_h], outline=(62, 78, 96), width=2)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with pending_output(out_path) as pending:
        sheet.save(pending)


def render_cover(out_html: Path, story: dict[str, Any], out_cover: Path) -> None:
    """Render the panorama cover PNG at the configured size via headless browser (?cover=1)."""
    from playwright.sync_api import sync_playwright

    cover_cfg = story.get("cover") if isinstance(story.get("cover"), dict) else {}
    cw = int(cover_cfg.get("width", 1080))
    ch = int(cover_cfg.get("height", 1440))
    browser_exe = resolve_browser_executable()
    url = out_html.resolve().as_uri() + "?cover=1"
    out_cover.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=browser_exe,
            headless=True,
            args=["--disable-gpu-vsync"],
        )
        context = browser.new_context(viewport={"width": cw, "height": ch}, device_scale_factor=1, offline=True)
        page = context.new_page()
        page.goto(url, wait_until="load")
        page.evaluate("() => document.fonts.ready")
        page.wait_for_function("() => window.CWPlayer && window.CWPlayer.ready")
        page.evaluate("() => window.CWPlayer.seek(0.45)")
        page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        with pending_output(out_cover) as pending:
            page.screenshot(path=str(pending), type="png")
        browser.close()
    print(f"[Cover] Saved {out_cover} ({cw}x{ch}, {out_cover.stat().st_size:,} bytes)", file=sys.stderr)


def remux_reused_video(reuse_mp4: Path, audio_wav: Path | None, out_mp4: Path, expected_dur: float,
                       story: dict[str, Any]) -> None:
    """Bit-exact video stream copy muxed with updated mixed audio track."""
    media = probe_video(reuse_mp4)
    actual_dur = media.get("duration_seconds")
    if actual_dur is None:
        raise RuntimeError(f"Could not read duration from --reuse-video: {reuse_mp4}")
    if expected_dur > 0 and abs(actual_dur - expected_dur) > 0.25:
        raise RuntimeError(f"--reuse-video duration ({actual_dur:.2f}s) differs from timeline ({expected_dur:.2f}s)")
    video = next((stream for stream in media["streams"] if stream["type"] == "video"), {})
    if (video.get("width"), video.get("height")) != (story["width"], story["height"]):
        raise ValueError("--reuse-video dimensions differ from the storyboard layout")
    if "fps" in video and not math.isclose(video["fps"], story.get("fps", 30), abs_tol=0.01):
        raise ValueError("--reuse-video frame rate differs from the storyboard")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [resolve_ffmpeg_executable(), "-y", "-hide_banner", "-loglevel", "error", "-nostdin", "-i", str(reuse_mp4)]
    if audio_wav:
        cmd.extend(["-i", str(audio_wav), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest"])
    else:
        cmd.extend(["-map", "0:v:0", "-c:v", "copy"])
    cmd.extend(["-movflags", "+faststart"])
    with pending_output(out_mp4) as pending:
        subprocess.run([*cmd, str(pending)], check=True)
    print(f"[Video Remux] Saved {out_mp4} ({out_mp4.stat().st_size:,} bytes) from {reuse_mp4.name}", file=sys.stderr)


def render_keyframes_and_video(
    out_html: Path,
    story: dict[str, Any],
    keyframes_dir: Path,
    out_contact: Path | None,
    out_mp4: Path | None,
    keyframes_only: bool,
    narration_wav: Path | None = None,
) -> None:
    """Drive local Chromium via Playwright and stream deterministic frames to FFmpeg."""
    from playwright.sync_api import sync_playwright

    browser_exe = resolve_browser_executable()
    width = int(story.get("width", 1080))
    height = int(story.get("height", 1920))
    fps = int(story.get("fps", 30))

    url = out_html.resolve().as_uri() + "?export=1"
    keyframes_dir.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=browser_exe,
            headless=True,
            args=["--disable-gpu-vsync"],
        )
        context = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1, offline=True)
        page = context.new_page()
        page.goto(url, wait_until="load")
        page.evaluate("() => document.fonts.ready")
        page.wait_for_function("() => window.CWPlayer && window.CWPlayer.ready")
        meta = page.evaluate("() => ({ total: window.CWPlayer.totalDuration(), scenes: window.CWPlayer.scenes(), stats: window.CWPlayer.stats() })")
        print(f"[CW Motion Studio] Indexed stats: {meta['stats']} | Total duration: {meta['total']:.2f}s @ {fps}fps", file=sys.stderr)

        # 1. Capture peak keyframe for each scene
        key_items: list[tuple[str, Path]] = []
        for idx, sc in enumerate(meta["scenes"]):
            if idx == 0 and story["scenes"][0].get("show_all"):
                t_key = 0.0
            elif narration_wav:
                # Capture a video frame after the retimed reveals have settled.
                t_key = (round(sc["end"] * fps) - max(1, round(0.15 * fps))) / fps
            else:
                t_key = sc["start"] + min(sc["duration"] * 0.84, max(0.2, sc["duration"] - 0.15))
            page.evaluate("(t) => window.CWPlayer.seek(t)", t_key)
            page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
            kf_path = keyframes_dir / f"scene_{idx + 1:02d}_{sc['id']}.png"
            with pending_output(kf_path) as pending:
                page.screenshot(path=str(pending), type="png")
            key_items.append((f"{idx + 1:02d} {sc['short_label']} ({t_key:.1f}s)", kf_path))
            print(f"[Keyframe] Saved {kf_path}", file=sys.stderr)

        if out_contact:
            make_contact_sheet(key_items, out_contact)
            print(f"[Contact Sheet] Saved {out_contact}", file=sys.stderr)

        # 2. Full 30fps deterministic frame stream -> FFmpeg libx264 MP4
        if out_mp4 and not keyframes_only:
            ffmpeg_exe = resolve_ffmpeg_executable()
            total_frames = int(round(meta["total"] * fps))
            out_mp4.parent.mkdir(parents=True, exist_ok=True)
            cmd = [
                ffmpeg_exe, "-y", "-hide_banner", "-loglevel", "error", "-nostdin",
                "-f", "image2pipe", "-c:v", "png", "-framerate", str(fps), "-i", "pipe:0",
            ]
            if narration_wav:
                cmd.extend(["-i", str(narration_wav), "-map", "0:v:0", "-map", "1:a:0"])
            cmd.extend(["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "medium"])
            if narration_wav:
                cmd.extend(["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest"])
            cmd.extend(["-movflags", "+faststart"])

            print(f"[Video Export] Streaming {total_frames} frames @ {fps}fps to {out_mp4} ...", flush=True, file=sys.stderr)
            page.bring_to_front()
            cdp = context.new_cdp_session(page)
            screenshot_options = {
                "format": "png", "optimizeForSpeed": True, "captureBeyondViewport": False,
                "clip": {"x": 0, "y": 0, "width": width, "height": height, "scale": 1},
            }
            with pending_output(out_mp4) as pending, tempfile.TemporaryFile(dir=out_mp4.parent) as error_log:
                with subprocess.Popen([*cmd, str(pending)], stdin=subprocess.PIPE, stderr=error_log) as proc:
                    assert proc.stdin is not None
                    pipe_closed = False
                    try:
                        for f_idx in range(total_frames):
                            page.evaluate("(t) => window.CWPlayer.seek(t)", f_idx / fps)
                            screenshot = cdp.send("Page.captureScreenshot", screenshot_options)
                            proc.stdin.write(base64.b64decode(screenshot["data"]))
                            if (f_idx + 1) % 120 == 0 or f_idx + 1 == total_frames:
                                print(f"  rendered frame {f_idx + 1}/{total_frames}", flush=True, file=sys.stderr)
                    except BrokenPipeError:
                        pipe_closed = True
                    finally:
                        try:
                            proc.stdin.close()
                        except BrokenPipeError:
                            pipe_closed = True
                    rc = proc.wait()
                    if rc != 0 or pipe_closed:
                        error_log.seek(0)
                        detail = error_log.read().decode("utf-8", errors="replace")
                        raise RuntimeError(f"FFmpeg stopped during video export (exit {rc}):\n{detail}")
            print(f"[Video Export] Done: {out_mp4} ({out_mp4.stat().st_size:,} bytes)", file=sys.stderr)

        # 3. Resize for the interactive check after the video frame capture is complete.
        if not keyframes_only:
            page.set_viewport_size({"width": 1280, "height": 860})
            page.goto(out_html.resolve().as_uri(), wait_until="load")
            page.evaluate("() => document.fonts.ready")
            page.wait_for_function("() => window.CWPlayer && window.CWPlayer.ready")
            page.evaluate("(time) => window.CWPlayer.seek(time)", min(6.8, meta["total"]))
            inter_shot = keyframes_dir / "interactive_preview_check.png"
            page.screenshot(path=str(inter_shot), type="png")
            print(f"[Interactive Check] Saved {inter_shot}", file=sys.stderr)

        browser.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="CW Motion Studio V5: multilingual, multi-aspect explainers from CW SVGs")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check-env", action="store_true", help="Report optional local video capabilities as JSON")
    modes.add_argument("--inspect-svg", type=Path, help="Decode and print CW SVG IDs and annotations")
    modes.add_argument("--scaffold-storyboard", action="store_true", help="Build an editable storyboard from --svg")
    parser.add_argument("--svg", type=Path, help="Input final.svg path")
    parser.add_argument("--out", type=Path, help="Draft JSON path for --scaffold-storyboard")
    parser.add_argument("--storyboard", type=Path, help="Input storyboard JSON path")
    parser.add_argument("--out-html", type=Path, help="Output playable HTML path")
    parser.add_argument("--out-mp4", type=Path, help="Output MP4 path")
    parser.add_argument("--out-cover", type=Path, help="Output panorama cover PNG path")
    parser.add_argument("--out-srt", type=Path, help="Output synchronized UTF-8 SubRip captions")
    parser.add_argument("--lang", choices=("auto", *UI_LABELS), help="Detect SVG label language, or use en/zh")
    parser.add_argument("--platform-preset", choices=tuple(PLATFORMS), help="Platform layout override (default: xhs-9x16)")
    parser.add_argument("--cover-aspect", choices=tuple(COVER_SIZES), help="Cover aspect override (default: 3:4)")
    parser.add_argument("--out-contact", type=Path, help="Output labeled keyframe contact sheet path")
    parser.add_argument("--keyframes-dir", type=Path, help="Directory for scene keyframe PNGs")
    parser.add_argument("--keyframes-only", action="store_true", help="Capture keyframes and contact sheet without encoding full MP4")
    parser.add_argument("--reuse-video", type=Path, help="Existing matching MP4 video stream to bit-copy and mux with updated audio")
    parser.add_argument("--tts", action="store_true", help="Synthesize and mix narration")
    parser.add_argument("--tts-provider", choices=tuple(TTS_DEFAULTS), help="TTS provider override (scaffold default: edge-tts)")
    parser.add_argument("--tts-voice", help="Override the selected provider's voice")
    parser.add_argument("--tts-model", help="Override the selected provider's model")
    parser.add_argument("--tts-speed", type=tts_speed, help="Pitch-preserving tempo override (0.75–1.60)")
    parser.add_argument("--tts-key-file", type=Path, help="Read-only key file used if the provider key environment variable is unset")
    parser.add_argument("--audio-dir", type=Path, help="WAV cache and audio output directory (default: beside HTML under audio)")
    parser.add_argument("--audio-output-dir", type=Path, help="Write audio here and use --audio-dir as a read-only cache source")
    parser.add_argument("--bgm-style", choices=("none", "tech-pulse"), help="Optional royalty-free synthesized BGM style")
    parser.add_argument("--bgm", type=Path, help="Optional custom BGM audio file (loops cleanly and ducks under voice)")
    args = parser.parse_args()

    if args.check_env:
        print(json.dumps(check_environment(), ensure_ascii=False, indent=2))
        return 0

    if args.inspect_svg:
        info = inspect_svg(args.inspect_svg)
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return 0

    if args.scaffold_storyboard:
        if not (args.svg and args.out) or args.svg.resolve() == args.out.resolve():
            parser.error("--scaffold-storyboard requires --svg and a distinct --out path")
        story = scaffold_storyboard(args.svg, args.lang or "auto")
        provider = args.tts_provider or "edge-tts"
        model, voice = tts_defaults(provider, story["lang"])
        story["tts"].update(provider=provider, model=args.tts_model or model, voice=args.tts_voice or voice)
        apply_story_options(story, platform=args.platform_preset, cover_aspect=args.cover_aspect)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with pending_output(args.out) as pending:
            pending.write_text(json.dumps(story, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"storyboard_file": str(args.out), "scene_count": len(story["scenes"]), "lang": story["lang"]}))
        return 0

    if not (args.svg and args.storyboard and args.out_html):
        parser.error("rendering requires --svg, --storyboard, and --out-html")
    inputs = {args.svg.resolve(), args.storyboard.resolve()}
    outputs = [path.resolve() for path in (args.out_html, args.out_mp4, args.out_contact, args.out_cover, args.out_srt) if path]
    if inputs.intersection(outputs) or len(set(outputs)) != len(outputs):
        parser.error("use distinct paths for the inputs and render outputs")

    story = json.loads(args.storyboard.read_text(encoding="utf-8-sig"))
    if not isinstance(story, dict) or not story.get("scenes"):
        parser.error("the storyboard needs at least one scene")
    ids = [scene.get("id") if isinstance(scene, dict) else None for scene in story["scenes"]]
    if not all(isinstance(i, str) and re.fullmatch(r"[A-Za-z0-9_-]+", i) for i in ids) or len(set(ids)) != len(ids):
        parser.error("scene IDs must be unique ASCII letters, digits, hyphens or underscores")
    try:
        lang = args.lang or story.get("lang", "auto")
        if lang == "auto":
            lang = inspect_svg(args.svg)["detected_lang"]
        apply_story_options(story, lang=lang, platform=args.platform_preset, cover_aspect=args.cover_aspect)
        fps = int(story.get("fps", 30))
        if fps <= 0:
            raise ValueError("fps must be positive")
    except (TypeError, ValueError) as exc:
        parser.error(str(exc))

    cache_source = args.audio_dir or args.out_html.parent / "audio"
    audio_dir = args.audio_output_dir or cache_source
    master_wav = master_mp3 = None
    if args.tts:
        config = story.get("tts", {})
        if not isinstance(config, dict):
            parser.error("storyboard tts must be an object")
        try:
            speed = args.tts_speed if args.tts_speed is not None else tts_speed(config.get("speed", TTS_SPEEDS[story["lang"]]))
        except argparse.ArgumentTypeError as exc:
            parser.error(str(exc))
        configured_provider = config.get("provider", "edge-tts")
        provider = args.tts_provider or configured_provider
        if not isinstance(provider, str) or provider not in TTS_DEFAULTS:
            parser.error("unknown storyboard tts.provider")
        default_model, default_voice = tts_defaults(provider, story["lang"])
        backend_config = config if provider == configured_provider else {}
        model = args.tts_model or backend_config.get("model", default_model)
        voice = args.tts_voice or backend_config.get("voice", default_voice)
        if not all(isinstance(value, str) and value.strip() for value in (model, voice)):
            parser.error("TTS model and voice must be nonempty strings")
        try:
            (master_wav, master_mp3), total_samples, subtitles = prepare_narration(
                story, audio_dir, cache_source, provider, model, voice, speed, args.tts_key_file,
            )
        except NarrationError as exc:
            parser.exit(1, f"[TTS] {exc}\n")
    else:
        try:
            total_samples, subtitles = align_silent_timeline(story["scenes"], fps)
        except (ValueError, ZeroDivisionError) as exc:
            parser.error(str(exc))
    if args.out_srt:
        write_subtitles(args.out_srt, story["scenes"], subtitles)
        print(f"[Subtitles] Saved {args.out_srt}", file=sys.stderr)

    # Optional BGM synthesis / mixing with automatic sidechain ducking under narration
    bgm_cfg = story.get("bgm") if isinstance(story.get("bgm"), dict) else {}
    bgm_style = args.bgm_style or (bgm_cfg.get("style", "none") if args.tts and bgm_cfg.get("enabled") else "none")
    bgm_source: Path | None = args.bgm
    if bgm_source is None and bgm_style == "tech-pulse":
        bgm_wav_path = audio_dir / "bgm_tech_pulse.wav"
        bpm = float(bgm_cfg.get("bpm", 108.0))
        bgm_source = synthesize_tech_pulse_bgm(total_samples / NARRATION_SAMPLE_RATE, NARRATION_SAMPLE_RATE, bgm_wav_path, bpm=bpm)
    if bgm_source is not None:
        if not resolve_ffmpeg_executable():
            parser.error("Background audio requires FFmpeg on PATH or python -m pip install imageio-ffmpeg")
        duck_db = float(bgm_cfg.get("duck_db", -18.0))
        master_wav, master_mp3 = mix_bgm_with_narration(master_wav, bgm_source, total_samples, audio_dir, duck_db=duck_db)
        print(f"[BGM] Mixed master audio: {master_wav} ({duck_db:g} dB)", file=sys.stderr)

    story = build_html(args.svg, args.storyboard, args.out_html, story=story, narration_mp3=master_mp3)
    print(f"[HTML] Built {args.out_html} ({args.out_html.stat().st_size:,} bytes)", file=sys.stderr)

    if args.out_cover:
        render_cover(args.out_html, story, args.out_cover)

    kf_dir = args.keyframes_dir or (args.out_html.parent / "keyframes")
    if args.reuse_video and args.out_mp4 and not args.keyframes_only:
        remux_reused_video(args.reuse_video, master_wav, args.out_mp4, total_samples / NARRATION_SAMPLE_RATE, story)
        if args.out_contact:
            render_keyframes_and_video(
                out_html=args.out_html, story=story, keyframes_dir=kf_dir,
                out_contact=args.out_contact, out_mp4=None, keyframes_only=True, narration_wav=master_wav,
            )
    elif args.keyframes_only or args.out_mp4 or args.out_contact:
        render_keyframes_and_video(
            out_html=args.out_html,
            story=story,
            keyframes_dir=kf_dir,
            out_contact=args.out_contact,
            out_mp4=args.out_mp4,
            keyframes_only=args.keyframes_only,
            narration_wav=master_wav,
        )
    frame_count = sum(scene["duration_frames"] for scene in story["scenes"])
    metadata = {"duration_seconds": frame_count / fps, "frame_count": frame_count, "fps": fps,
                "width": story["width"], "height": story["height"], "lang": story["lang"], "scene_count": len(ids)}
    if master_wav and master_mp3:
        metadata["audio_files"] = {"wav": str(master_wav), "mp3": str(master_mp3)}
    if args.out_mp4 and not args.keyframes_only:
        metadata.update(probe_video(args.out_mp4))
    print(json.dumps(metadata, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
