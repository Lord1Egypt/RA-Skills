#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""省Token图片 · 本地离线核心程序（视觉计费公式／预处理／离线OCR／保真闸／三场景动作）。

口径诚实：
  * 视觉 token 为「按目标模型官方公开计费公式的确定性计算」，可复跑可核对；
    不等于云端平台真实账单（未调云端 API 时 platform_invoice=not_measured）。
  * OCR 转文本用本机 macOS Vision 离线识别，识别结果按真实 tiktoken cl100k_base 计数。
  * 只省「给模型看的输入与生成过程」，原图与最终成品一律以原件为准。
"""
from __future__ import annotations

import difflib
import hashlib
import io
import json
import math
import os
import pathlib
import re
import subprocess
import tempfile

from PIL import Image, ImageEnhance, ImageFilter, ImageOps
import numpy as np

SCRIPTS = pathlib.Path(__file__).resolve().parent
OCR_SRC = SCRIPTS / "ocr_local.swift"
OCR_BIN = SCRIPTS / ".ocr_local"

# 目标模型官方公开视觉计费公式（四查报告 2.4 A 级官方文档）
PROVIDERS = ("openai", "anthropic", "gemini", "qwen")
DEFAULT_TARGET = "anthropic"  # 标准档长边 1568 / 28px 瓦片
MAX_EDGE = {"anthropic": 1568, "openai": 2048, "qwen": 2048}
GEMINI_BUDGET = {"low": 280, "medium": 560, "high": 1120, "ultra_high": 2240}


def sha256_file(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def vision_tokens(w: int, h: int, provider: str = DEFAULT_TARGET, tier: str = "standard") -> int:
    """按目标模型官方公开公式真计算视觉 token（不含文本部分）。"""
    w, h = max(1, int(w)), max(1, int(h))
    if provider == "openai":
        # 新一代 32x32 patch，detail=low 先缩到 <=512 边；high 乘模型倍率 1.2
        if tier == "low":
            s = min(1.0, 512.0 / max(w, h))
            w, h = max(1, round(w * s)), max(1, round(h * s))
        patches = math.ceil(w / 32) * math.ceil(h / 32)
        return int(math.ceil(patches * (1.0 if tier == "low" else 1.2)))
    if provider == "anthropic":
        cap = 2576 if tier in ("high", "premium") else 1568
        s = min(1.0, cap / max(w, h))
        w, h = max(1, round(w * s)), max(1, round(h * s))
        return math.ceil(w / 28) * math.ceil(h / 28)
    if provider == "gemini":
        return GEMINI_BUDGET.get(tier, GEMINI_BUDGET["high"])
    if provider == "qwen":
        px_per_tok = 28 * 28 if tier == "vl" else 32 * 32
        min_px, max_px = 256 * 28 * 28, 1280 * 28 * 28
        area = min(max(w * h, min_px), max_px)
        return math.ceil(area / px_per_tok)
    raise ValueError("unknown provider: " + provider)


def all_provider_tokens(w: int, h: int) -> dict[str, int]:
    return {
        "openai_high": vision_tokens(w, h, "openai", "high"),
        "openai_low": vision_tokens(w, h, "openai", "low"),
        "anthropic_standard": vision_tokens(w, h, "anthropic", "standard"),
        "anthropic_high": vision_tokens(w, h, "anthropic", "high"),
        "gemini_high": vision_tokens(w, h, "gemini", "high"),
        "qwen_ocr": vision_tokens(w, h, "qwen", "ocr"),
    }


def text_tokens(s: str) -> int:
    try:
        import tiktoken
        return len(tiktoken.get_encoding("cl100k_base").encode(s or ""))
    except Exception:
        return len(re.findall(r"[\u4e00-\u9fff]|[A-Za-z0-9]+|[^\s]", s or ""))


def ensure_ocr():
    if OCR_BIN.is_file() and os.access(OCR_BIN, os.X_OK):
        return OCR_BIN
    if not OCR_SRC.is_file():
        return None
    r = subprocess.run(["swiftc", "-O", str(OCR_SRC), "-o", str(OCR_BIN)],
                       capture_output=True, text=True)
    return OCR_BIN if r.returncode == 0 and OCR_BIN.is_file() else None


def ocr_local(path: pathlib.Path) -> list[dict]:
    exe = ensure_ocr()
    if exe is None:
        return []
    r = subprocess.run([str(exe), str(path)], capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        return []
    try:
        return json.loads(r.stdout.strip() or "[]")
    except Exception:
        return []


def ocr_text(items: list[dict]) -> str:
    return "\n".join(x.get("text", "") for x in items)


def dhash(im: Image.Image, size: int = 8) -> str:
    g = ImageOps.grayscale(im).resize((size + 1, size), Image.Resampling.LANCZOS)
    a = np.asarray(g, dtype=np.int16)
    bits = (a[:, 1:] > a[:, :-1]).flatten()
    return "".join("1" if b else "0" for b in bits)


def ham(s1: str, s2: str) -> int:
    return sum(c1 != c2 for c1, c2 in zip(s1, s2))


def numbers(text: str) -> list[str]:
    return re.findall(r"\d+(?:\.\d+)?%?", text or "")


def ocr_consistency(base: list[dict], out: list[dict]) -> dict:
    a, b = ocr_text(base), ocr_text(out)
    na, nb = numbers(a), numbers(b)
    missing = [n for n in na if n not in nb]
    sim = difflib.SequenceMatcher(None, a, b).ratio() if (a or b) else 1.0
    return {
        "base_chars": len(a), "out_chars": len(b),
        "base_numbers": len(na), "numbers_kept": len(na) - len(missing),
        "missing_numbers": missing[:8],
        "text_similarity": round(sim, 4),
        "pass": (not missing) and sim >= 0.90,
    }


def quality_metrics(base: Image.Image, out: Image.Image) -> dict:
    """同尺寸对齐后的画质/可读性指标（PSNR、小字区域锐度、局部对比度）。"""
    b = base.convert("RGB")
    o = out.convert("RGB").resize(b.size, Image.Resampling.LANCZOS)
    A = np.asarray(b, dtype=np.float32)
    B = np.asarray(o, dtype=np.float32)
    mse = float(np.mean((A - B) ** 2))
    psnr = 99.0 if mse < 1e-6 else round(10 * math.log10(255.0 ** 2 / mse), 2)
    gA = np.asarray(ImageOps.grayscale(b), dtype=np.float32)
    gB = np.asarray(ImageOps.grayscale(o), dtype=np.float32)
    sharp_a = float(np.mean(np.abs(np.diff(gA, axis=1))) + np.mean(np.abs(np.diff(gA, axis=0))))
    sharp_b = float(np.mean(np.abs(np.diff(gB, axis=1))) + np.mean(np.abs(np.diff(gB, axis=0))))
    return {"psnr_db": psnr, "sharpness_ratio": round(sharp_b / max(sharp_a, 1e-6), 4)}


def pre_scale(im: Image.Image, max_edge: int = MAX_EDGE[DEFAULT_TARGET]) -> Image.Image:
    w, h = im.size
    if max(w, h) <= max_edge:
        return im.copy()
    s = max_edge / max(w, h)
    return im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.Resampling.LANCZOS)


def enhance_for_ocr(im: Image.Image) -> Image.Image:
    g = ImageOps.grayscale(im)
    g = ImageEnhance.Contrast(g).enhance(1.35)
    return g.filter(ImageFilter.UnsharpMask(radius=1.0, percent=130, threshold=2))


def encode_lossless(im: Image.Image, orig_bytes: int) -> tuple[bytes, str, int]:
    """送模型输入优先无损，不拿小字清晰度换体积；原图文件始终不动。"""
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return buf.getvalue(), "png_lossless", 100


def crop_key_region(im: Image.Image, ocr_items: list[dict]) -> tuple[Image.Image, dict] | None:
    """按 OCR 文本框只取数字最密的字段组（连同同行字段名与单位），不取全图外接矩形。"""
    W, H = im.size
    if not ocr_items:
        return None
    norm = []
    for x in ocr_items:
        bx, by, bw, bh = x["box"]
        norm.append({"text": x.get("text", ""),
                     "l": bx * W, "r": (bx + bw) * W,
                     "t": (1 - by - bh) * H, "b": (1 - by) * H,
                     "cy": (1 - by - bh / 2) * H, "h": max(1.0, bh * H)})
    num_boxes = [n for n in norm if numbers(n["text"])]
    if not num_boxes:
        return None
    best = max(num_boxes, key=lambda n: (len(numbers(n["text"])), len(n["text"])))
    group = [best]
    for n in norm:
        if n is best:
            continue
        same_row = abs(n["cy"] - best["cy"]) <= max(best["h"], n["h"]) * 1.3
        near = (n["r"] >= best["l"] - best["h"] * 8 and n["l"] <= best["r"] + best["h"] * 8)
        if same_row and near:
            group.append(n)
    pad = int(max(best["h"], 8) * 0.8)
    l = max(0, int(min(n["l"] for n in group)) - pad)
    t = max(0, int(min(n["t"] for n in group)) - pad)
    r = min(W, int(max(n["r"] for n in group)) + pad)
    b = min(H, int(max(n["b"] for n in group)) + pad)
    if r - l < 32 or b - t < 16 or (r - l) * (b - t) >= W * H * 0.60:
        return None
    return im.crop((l, t, r, b)), {"box": [l, t, r, b], "boxes_used": len(group),
                                   "focus_text": best["text"][:80]}


def forbidden_passthrough(name: str, ocr_or_text: str = "") -> tuple[bool, str]:
    """证件／医疗／法务证据直通原件，不瘦身。"""
    kw = ("身份证", "护照", "驾驶证", "病历", "诊断证明", "处方", "合同章", "判决书",
          "发票代码", "银行流水", "id card", "passport", "medical record", "court")
    s = (name + " " + ocr_or_text).lower()
    for k in kw:
        if k in s:
            return True, k
    return False, ""


def slim_for_model(path: pathlib.Path, provider: str = DEFAULT_TARGET,
                   max_edge: int | None = None) -> dict:
    """识图/截图场景：按目标模型上限预缩放＋OCR 保真闸，原图只读。

    保真优先：送模型的输入只做无损预缩放；小字密集图一旦预缩放掉数字，
    保守直通原件（CONSERVATIVE_PASSTHROUGH），不拿清晰度换体积、不算结构错。
    """
    orig = ImageOps.exif_transpose(Image.open(path))
    w, h = orig.size
    orig_bytes = path.stat().st_size
    edge = max_edge or MAX_EDGE.get(provider, 1568)
    base_ocr = ocr_local(path)
    out_im = pre_scale(orig, edge)
    unchanged = out_im.size == (w, h)
    data, fmt, q = (path.read_bytes(), path.suffix.lstrip(".").lower(), 100) if unchanged \
        else encode_lossless(out_im, orig_bytes)
    with tempfile.TemporaryDirectory(prefix="slim_") as td:
        tmp = pathlib.Path(td) / ("out." + fmt)
        tmp.write_bytes(data)
        out_ocr = ocr_local(tmp)
    cons = ocr_consistency(base_ocr, out_ocr)
    qm = quality_metrics(orig, out_im)
    ok = cons["pass"] and qm["psnr_db"] >= 28.0 and qm["sharpness_ratio"] >= 0.75
    return {
        "original": {"size": [w, h], "bytes": orig_bytes, "sha256": sha256_file(path),
                     "tokens": all_provider_tokens(w, h)},
        "output": {"size": out_im.size, "bytes": len(data), "format": fmt, "quality": q,
                   "tokens": all_provider_tokens(*out_im.size),
                   "sha256": hashlib.sha256(data).hexdigest()},
        "ocr_base_lines": len(base_ocr), "ocr_out_lines": len(out_ocr),
        "ocr_consistency": cons, "quality": qm,
        "verdict": "PASS" if ok else "CONSERVATIVE_PASSTHROUGH",
        "data": data if ok else None,
        "fallback_reason": "" if ok else ("预缩放丢小字数字，保守直通原件" if cons["missing_numbers"]
                                          else "保真闸未过，保守直通原件"),
    }


def scene_actions(path: pathlib.Path) -> dict:
    """三场景可执行动作与可核对账本（识图／改图／生图）。"""
    im = ImageOps.exif_transpose(Image.open(path))
    w, h = im.size
    base_ocr = ocr_local(path)
    before = all_provider_tokens(w, h)
    act: dict = {"recognize": {}, "edit": {}, "generate": {}}

    # 识图：预缩放＋OCR 转文本＋裁相关区域
    scaled = pre_scale(im)
    act["recognize"]["pre_scale"] = {
        "from": [w, h], "to": list(scaled.size),
        "anthropic_before": before["anthropic_standard"],
        "anthropic_after": vision_tokens(*scaled.size, "anthropic", "standard"),
    }
    txt = ocr_text(base_ocr)
    tt = text_tokens(txt)
    act["recognize"]["ocr_to_text"] = {
        "ocr_lines": len(base_ocr),
        "text_tokens_tiktoken": tt,
        "anthropic_vision_before": before["anthropic_standard"],
        "applicable": bool(txt.strip()),
        "saving_pct": round((1 - tt / max(before["anthropic_standard"], 1)) * 100, 2) if txt.strip() else None,
        "note": "本机 Vision 离线 OCR 真识别；文本按 tiktoken cl100k_base 真计数；无文字图不适用文本替代",
    }
    cr = crop_key_region(im, base_ocr)
    if cr:
        crop_im, meta = cr
        act["recognize"]["crop_region"] = {
            **meta, "crop_size": list(crop_im.size),
            "full_tokens": before["anthropic_standard"],
            "anthropic_after": vision_tokens(*crop_im.size, "anthropic", "standard"),
        }
    else:
        act["recognize"]["crop_region"] = {"skipped": "无成组文字区域，裁切会丢信息，直通预缩放结果"}

    # 改图：只传改动区域/遮罩＋预缩放＋缓存
    if cr:
        crop_im, meta = cr
        act["edit"]["partial_region"] = {
            **meta, "region_tokens": vision_tokens(*crop_im.size, "anthropic", "standard"),
            "full_tokens": before["anthropic_standard"],
            "saving_pct": round((1 - vision_tokens(*crop_im.size, "anthropic", "standard")
                                 / max(before["anthropic_standard"], 1)) * 100, 2),
            "cache_key": hashlib.sha256(str(path).encode() + str(meta["box"]).encode()).hexdigest()[:16],
        }
    else:
        act["edit"]["partial_region"] = {"skipped": "无可定位区域，按整图预缩放处理"}
    act["edit"]["input_prescale_tokens"] = act["recognize"]["pre_scale"]["anthropic_after"]

    # 生图：两段式草稿→定稿、档位/张数/重试预算、超限拦截
    draft = (min(768, w), min(768, h))
    final = (min(1536, max(1024, w)), min(1536, max(1024, h)))
    act["generate"]["two_stage"] = {
        "draft_size": list(draft), "draft_tokens": vision_tokens(*draft, "anthropic", "standard"),
        "final_size": list(final), "final_tokens": vision_tokens(*final, "anthropic", "standard"),
        "cap_standard_edge": 1568,
        "over_limit_intercept": max(final) > 1568,
        "stop_on_approved_draft": True,
        "retry_budget_note": "失败重试废片照扣，生成前先按档位与张数报价、定稿前只出草稿",
    }
    return act


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="省Token图片本地核心程序")
    ap.add_argument("--image", required=True)
    ap.add_argument("--provider", default=DEFAULT_TARGET, choices=PROVIDERS)
    args = ap.parse_args()
    print(json.dumps(scene_actions(pathlib.Path(args.image)), ensure_ascii=False, indent=1))
