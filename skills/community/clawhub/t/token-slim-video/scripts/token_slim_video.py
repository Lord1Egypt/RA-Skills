#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P-111 省Token视频核心组件（研发岗 dev-brain·T2 真跑用）。

纪律：
  - 原视频与成品只读不动；不调云端视频 API；不把公式推算冒充平台账单。
  - 主指标按目标模型官方公开视频计费公式确定性计算（Gemini / Qwen / OpenAI 32×32 patch 帧推算）。
  - 本机离线 OCR（macOS Vision）转文本后 tiktoken cl100k_base 真计数；无文字帧标 applicable=false。
  - 四层计量分列：formula_exact / text_token_exact / platform_invoice=not_measured / format_byte_saving。
  - 保真不过即 CONSERVATIVE_PASSTHROUGH，不进均值、不算结构错。
"""
from __future__ import annotations

import difflib
import hashlib
import json
import math
import os
import pathlib
import re
import subprocess
import sys

import cv2
import numpy as np
import tiktoken
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

HERE = pathlib.Path(__file__).resolve().parent
OCR_SRC = HERE / "ocr_local.swift"
OCR_BIN = HERE / "ocr_local"
ENC = tiktoken.get_encoding("cl100k_base")

# A 级官方文档参数表（来源见 results/市面技能竞品四查_P111_20261227.md §2.4；费率可配置，不写死已停用 API）
PROVIDERS = {
    "gemini": {
        "name": "Google Gemini Vertex AI 视频理解",
        "default_fps": 1.0,
        "token_per_frame": {"LOW": 70, "MEDIUM": 70, "UNSPECIFIED": 70, "HIGH": 280},
        "ts_token_lt1h": 5, "ts_token_gt1fps": 9,
        "note": "1FPS 默认采样；LOW/MEDIUM/UNSPECIFIED=70、HIGH=280 token/帧＋时间戳；音轨按秒编码，本轮公式未计入音频项（保守下界）",
    },
    "qwen": {
        "name": "阿里 DashScope Qwen 视频理解",
        "default_fps": 2.0, "fps_range": [0.1, 10.0],
        "patch": 32, "fixed": 2,
        "note": "官方估算 ceil(nframes/2)*ceil(h_bar/32)*ceil(w_bar/32)+2；nframes 受 fps 与 max_frames 限制，像素受 min/max/total_pixels 约束；响应可返 video_tokens",
    },
    "openai_patch": {
        "name": "OpenAI 32×32 patch 公式（帧序列确定性推算）",
        "default_fps": 1.0, "patch": 32,
        "note": "把官方图文 patch 公式逐帧套用做确定性推算，非 OpenAI 视频 API 官方账单",
    },
}
DEFAULT_TARGET = "gemini"
HIGH_TIER = "HIGH"
LOW_TIER = "LOW"
HIGH_FPS = 2.0
LOW_FPS = 1.0
MAX_PIXELS = 1280 * 732  # 送模型单帧像素预算上限（可配置）
NUM_RE = re.compile(r"\d+(?:\.\d+)?%?")


def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def video_info(path: pathlib.Path) -> dict:
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise RuntimeError("无法读取视频：" + str(path))
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
    frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    cap.release()
    dur = frames / max(fps, 1e-6)
    return {"width": w, "height": h, "fps": fps, "frames": frames,
            "duration_sec": round(dur, 3), "bytes": path.stat().st_size,
            "sha256": sha256(path)}


def frame_at(path: pathlib.Path, sec: float) -> np.ndarray | None:
    cap = cv2.VideoCapture(str(path))
    cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, sec) * 1000.0)
    ok, arr = cap.read()
    cap.release()
    return arr if ok else None


def scaled_wh(w: int, h: int, max_pixels: int = MAX_PIXELS) -> tuple[int, int]:
    s = min(1.0, math.sqrt(max_pixels / max(w * h, 1)))
    return max(1, round(w * s)), max(1, round(h * s))


def gemini_tokens(duration: float, fps: float, tier: str,
                  timestamp: bool = True, max_frames: int | None = None) -> dict:
    p = PROVIDERS["gemini"]
    n = int(math.ceil(duration * fps))
    if max_frames:
        n = min(n, int(max_frames))
    per = p["token_per_frame"][tier]
    ts = (p["ts_token_gt1fps"] if fps > 1.0 else p["ts_token_lt1h"]) if timestamp else 0
    total = n * (per + ts)
    return {"provider": "gemini", "tier": tier, "fps": fps, "sampled_frames": n,
            "token_per_frame": per, "timestamp_per_frame": ts, "tokens": total,
            "formula": "nframes*(token_per_frame+timestamp_per_frame)"}


def qwen_tokens(duration: float, fps: float, w: int, h: int,
                max_frames: int | None = None, max_pixels: int = MAX_PIXELS) -> dict:
    p = PROVIDERS["qwen"]
    n = int(math.ceil(duration * fps))
    if max_frames:
        n = min(n, int(max_frames))
    bw, bh = scaled_wh(w, h, max_pixels)
    patch = p["patch"]
    per = math.ceil(bh / patch) * math.ceil(bw / patch)
    total = math.ceil(n / 2) * per + p["fixed"]
    return {"provider": "qwen", "fps": fps, "sampled_frames": n, "scaled_wh": [bw, bh],
            "tokens": total, "formula": "ceil(nframes/2)*ceil(h_bar/32)*ceil(w_bar/32)+2"}


def openai_patch_tokens(duration: float, fps: float, w: int, h: int,
                        max_pixels: int = MAX_PIXELS) -> dict:
    p = PROVIDERS["openai_patch"]
    n = int(math.ceil(duration * fps))
    bw, bh = scaled_wh(w, h, max_pixels)
    patch = p["patch"]
    per = math.ceil(bw / patch) * math.ceil(bh / patch)
    return {"provider": "openai_patch", "fps": fps, "sampled_frames": n,
            "scaled_wh": [bw, bh], "tokens": n * per,
            "formula": "nframes*ceil(w/32)*ceil(h/32)"}


def provider_tokens(provider: str, duration: float, w: int, h: int,
                    fps: float = LOW_FPS, tier: str = LOW_TIER) -> dict:
    if provider == "gemini":
        return gemini_tokens(duration, fps, tier)
    if provider == "qwen":
        return qwen_tokens(duration, fps, w, h)
    if provider == "openai_patch":
        return openai_patch_tokens(duration, fps, w, h)
    raise ValueError("未知目标模型：" + provider)


def two_stage_route(info: dict, provider: str = DEFAULT_TARGET,
                    hit_ratio: float = 0.20) -> dict:
    """两段路由：整段高档直送 vs 低档全段粗筛＋命中时间窗高档精读（同厂同口径相加）。"""
    dur, w, h = info["duration_sec"], info["width"], info["height"]
    base = provider_tokens(provider, dur, w, h, fps=HIGH_FPS, tier=HIGH_TIER)
    low = provider_tokens(provider, dur, w, h, fps=LOW_FPS, tier=LOW_TIER)
    hi_hit = provider_tokens(provider, dur * hit_ratio, w, h, fps=HIGH_FPS, tier=HIGH_TIER)
    before, after = base["tokens"], low["tokens"] + hi_hit["tokens"]
    return {
        "provider": provider, "hit_ratio": hit_ratio,
        "single_stage_high": base, "stage1_low": low, "stage2_high_hit": hi_hit,
        "before_tokens": before, "after_tokens": after,
        "saving_pct": round((1 - after / max(before, 1)) * 100, 2),
    }


def representative_frames(path: pathlib.Path, budget: int,
                          diff_threshold: float = 2.0) -> dict:
    """帧差/场景变化选代表帧（替均匀死采），返回时间点、帧差峰值与命中段。"""
    cap = cv2.VideoCapture(str(path))
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 1.0)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    step = max(1, total // 60)
    diffs, stamps = [], []
    prev = None
    idx = 0
    while True:
        ok, arr = cap.read()
        if not ok:
            break
        if idx % step == 0:
            small = cv2.resize(arr, (160, 90))
            gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).astype(np.float32)
            d = 0.0 if prev is None else float(np.mean(np.abs(gray - prev)))
            diffs.append(d)
            stamps.append(idx / max(fps, 1e-6))
            prev = gray
        idx += 1
    cap.release()
    if not diffs:
        return {"selected_sec": [], "diff_mean": 0.0, "key_events": 0,
                "selected_count": 0, "uniform_count": budget}
    order = sorted(range(len(diffs)), key=lambda i: diffs[i], reverse=True)
    chosen = sorted(order[:max(1, min(budget, len(order)))])
    key_events = sum(1 for d in diffs if d >= diff_threshold)
    return {"selected_sec": [round(stamps[i], 3) for i in chosen],
            "diff_mean": round(float(np.mean(diffs)), 3),
            "key_events": key_events,
            "selected_count": len(chosen), "uniform_count": budget,
            "selected_ok": len(chosen) <= budget}


def ensure_ocr() -> pathlib.Path | None:
    if OCR_BIN.is_file() and os.access(OCR_BIN, os.X_OK):
        return OCR_BIN
    if not OCR_SRC.is_file():
        return None
    r = subprocess.run(["swiftc", "-O", str(OCR_SRC), "-o", str(OCR_BIN)],
                       capture_output=True, text=True)
    if r.returncode != 0 or not OCR_BIN.is_file():
        raise RuntimeError("本机 Vision OCR 编译失败（禁静默跳过）：" + (r.stderr or "")[:400])
    return OCR_BIN


def ocr_frame(arr: np.ndarray) -> list[dict]:
    exe = ensure_ocr()
    if exe is None or arr is None:
        return []
    ok, buf = cv2.imencode(".png", arr)
    if not ok:
        return []
    p = HERE / "_ocr_tmp_frame.png"
    p.write_bytes(buf.tobytes())
    try:
        r = subprocess.run([str(exe), str(p)], capture_output=True, text=True, timeout=60)
        return json.loads(r.stdout.strip() or "[]") if r.returncode == 0 else []
    except Exception:
        return []
    finally:
        if p.exists():
            p.unlink()


def ocr_text(items: list[dict]) -> str:
    return "\n".join(x.get("text", "") for x in items)


def text_tokens(text: str) -> int:
    return len(ENC.encode(text or ""))


def numbers(text: str) -> list[str]:
    return NUM_RE.findall(text or "")


def ocr_consistency(base: str, out: str) -> dict:
    na, nb = numbers(base), numbers(out)
    missing = [n for n in na if n not in nb]
    sim = difflib.SequenceMatcher(None, base, out).ratio() if (base or out) else 1.0
    return {"base_numbers": len(na), "numbers_kept": len(na) - len(missing),
            "missing_numbers": missing[:8], "text_similarity": round(sim, 4),
            "retention_pct": round(100.0 * (len(na) - len(missing)) / max(len(na), 1), 2),
            "pass": (not missing) and sim >= 0.90}


def frame_quality(base: np.ndarray, out: np.ndarray) -> dict:
    """同尺寸送模型帧相对原帧的画质指标；抽帧无重编码时恒等价。"""
    a = cv2.resize(base, (160, 90)).astype(np.float32)
    b = cv2.resize(out, (160, 90)).astype(np.float32)
    mse = float(np.mean((a - b) ** 2))
    psnr = 99.0 if mse < 1e-6 else round(10 * math.log10(255.0 ** 2 / mse), 2)
    ga = cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    gb = cv2.cvtColor(b.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    sa = float(np.mean(np.abs(np.diff(ga, axis=1))) + np.mean(np.abs(np.diff(ga, axis=0))))
    sb = float(np.mean(np.abs(np.diff(gb, axis=1))) + np.mean(np.abs(np.diff(gb, axis=0))))
    return {"psnr_db": psnr, "sharpness_ratio": round(sb / max(sa, 1e-6), 4)}


def dhash(arr: np.ndarray, size: int = 8) -> str:
    g = cv2.resize(cv2.cvtColor(arr, cv2.COLOR_BGR2GRAY), (size + 1, size))
    bits = (g[:, 1:] > g[:, :-1]).flatten()
    return "".join("1" if b else "0" for b in bits)


def ham(a: str, b: str) -> int:
    return sum(x != y for x, y in zip(a, b))


def batch_dedup(paths: list[pathlib.Path]) -> dict:
    """批量近重复视频去重（代表帧 dHash 距离≤3 视为近重复，仅送一份）。"""
    hashes, kept = [], []
    for p in paths:
        arr = frame_at(p, 0.0)
        if arr is None:
            continue
        h = dhash(arr)
        dup = any(ham(h, k) <= 3 for k in kept)
        hashes.append({"path": p.name, "dhash": h, "near_duplicate": dup})
        if not dup:
            kept.append(h)
    total, uniq = len(hashes), len(kept)
    return {"total": total, "unique": uniq, "dropped": total - uniq,
            "saving_pct": round((1 - uniq / max(total, 1)) * 100, 2), "items": hashes}


def generate_plan(draft_wh: tuple[int, int], final_wh: tuple[int, int],
                  draft_sec: int = 4, final_sec: int = 8,
                  tier_factor: float = 0.6, retries: int = 1) -> dict:
    """生视频输出侧预算：草稿→定稿＋档位/时长/张数/重试；确定性公式推算，不接管生成。"""
    dp = PROVIDERS["openai_patch"]["patch"]
    dw, dh = scaled_wh(*draft_wh)
    fw, fh = scaled_wh(*final_wh)
    per_d = math.ceil(dw / dp) * math.ceil(dh / dp)
    per_f = math.ceil(fw / dp) * math.ceil(fh / dp)
    draft_tokens = draft_sec * per_d
    final_tokens = final_sec * per_f
    naive = (final_tokens + draft_tokens) * (1 + retries)
    staged = final_tokens + draft_tokens * tier_factor * (1 + retries)
    return {"draft_size": [dw, dh], "draft_clips": draft_sec, "draft_tokens": draft_tokens,
            "final_size": [fw, fh], "final_clips": final_sec, "final_tokens": final_tokens,
            "tier_factor": tier_factor, "retry_budget": retries,
            "naive_tokens": round(naive), "staged_tokens": round(staged),
            "saving_pct": round((1 - staged / max(naive, 1)) * 100, 2),
            "formula": "openai_patch 逐帧逐片段确定性推算；仅预算与重试控制，不宣称平台实际扣费"}


def slim_for_model(path: pathlib.Path, provider: str = DEFAULT_TARGET,
                   hit_ratio: float = 0.20, budget: int = 8) -> dict:
    """单视频完整真跑：公式、代表帧、OCR 转文本、保真与保守回退。"""
    info = video_info(path)
    route = two_stage_route(info, provider, hit_ratio)
    rep = representative_frames(path, budget)
    # 命中时间窗选前 hit_ratio 段帧做 OCR 与保真核对
    dur = info["duration_sec"]
    ocr_base, ocr_out = [], []
    q = {"psnr_db": 99.0, "sharpness_ratio": 1.0}
    for sec in [round(dur * hit_ratio * (i + 0.5) / max(budget, 1), 3) for i in range(budget)]:
        arr = frame_at(path, sec)
        if arr is None:
            continue
        # 送模型输入走 PNG 无损编码；对比编码前后 OCR 关键数字/文字一致性
        ok, buf = cv2.imencode(".png", arr)
        arr2 = cv2.imdecode(buf, cv2.IMREAD_COLOR) if ok else arr
        ocr_base.extend(ocr_frame(arr))
        ocr_out.extend(ocr_frame(arr2))
        q_single = frame_quality(arr, arr2)
        q["psnr_db"] = min(q["psnr_db"], q_single["psnr_db"])
        q["sharpness_ratio"] = min(q["sharpness_ratio"], q_single["sharpness_ratio"])
    base_text, out_text = ocr_text(ocr_base), ocr_text(ocr_out)
    # 跨帧重复文字按行保序去重（同一静态图表只记一份，禁重复计费）；≥20 token 才认定真有可读文字
    lines = list(dict.fromkeys(x.strip() for x in base_text.splitlines() if x.strip()))
    uniq_text = "\n".join(lines)
    text_tok = text_tokens(uniq_text)
    base_tok = route["single_stage_high"]["tokens"]
    applicable = text_tok >= 20
    cons = ocr_consistency(base_text, out_text)
    # 关键事件若全丢（代表帧数为 0）则保守直通
    passthrough = (rep["selected_count"] == 0) or (not cons["pass"])
    return {"info": info, "route": route, "representative": rep,
            "ocr": {"applicable": applicable, "base_text": uniq_text[:400],
                    "text_tokens": text_tok, "baseline_visual_tokens": base_tok,
                    "saving_pct": round((1 - text_tok / max(base_tok, 1)) * 100, 2) if applicable else None},
            "quality": q, "consistency": cons,
            "verdict": "CONSERVATIVE_PASSTHROUGH" if passthrough else "PASS"}
