from __future__ import annotations

"""Low-risk fallback workflow selection.

This module provides a minimal, conservative selector intended for CLI/default usage when no explicit
workflow has been chosen. Agents should remain the primary decision-maker and explicitly specify
`--workflow` when appropriate.
"""

import re
from collections.abc import Mapping, Sequence

from comfyui.services.workflow_config import WorkflowConfig


def select_generation_workflow_id(
    prompt: str,
    *,
    images: Sequence[str],
    videos: Sequence[str],
    registry: Mapping[str, WorkflowConfig],
    default_workflow_id: str,
) -> str:
    """Infer simple media requests. Leave ambiguous motion and specialty tasks to the agent."""
    roles = {arg.split("=", 1)[0] for arg in images if "=" in arg}
    video_request = re.search(
        r"文生视频|图生视频|生成(?:一段|一个)?视频|做(?:一段|个)?视频|让.{0,10}动起来|"
        r"\b(?:(?:text|image)[ -]to[ -]video|(?:generate|create|make) (?:a )?video|t2v|i2v|r2v|fl2v)\b",
        prompt, re.I,
    )
    if videos:
        candidate = "minimax_h3_tela_v2v"
    elif roles & {"first_frame", "last_frame"} or re.search(r"首尾帧|\bfl2v\b", prompt, re.I):
        candidate = "minimax_h3_tela_fl2v"
    elif video_request:
        if len(images) > 1 or re.search(r"参考图|<Picture \d+>|\br2v\b", prompt, re.I):
            candidate = "minimax_h3_tela_r2v"
        elif images or re.search(r"图生视频|image[ -]to[ -]video|\bi2v\b", prompt, re.I):
            candidate = "minimax_h3_tela_i2v"
        else:
            candidate = "minimax_h3_tela_t2v"
    elif images:
        reference = len(images) > 1 or re.search(r"参考图|参考生图|reference image", prompt, re.I)
        candidate = "minimax_h3_image_ref" if reference else "minimax_h3_image_edit"
    else:
        return select_text_to_image_workflow_id(
            prompt, registry=registry, default_workflow_id=default_workflow_id,
        )
    return candidate if candidate in registry else default_workflow_id


def select_text_to_image_workflow_id(
    prompt: str,
    *,
    registry: Mapping[str, WorkflowConfig],
    default_workflow_id: str,
) -> str:
    prompt_l = (prompt or "").strip().lower()
    if not prompt_l:
        return default_workflow_id

    best_id = default_workflow_id
    best_score = -1

    for workflow_id, cfg in registry.items():
        categories = cfg.intent_categories or ([cfg.capability] if cfg.capability else [])
        if "text_to_image" not in categories:
            continue
        if cfg.output_kind != "image":
            continue
        modes = cfg.input_modes or ["text"]
        if "text" not in modes:
            continue

        keywords = [k for k in (cfg.keywords_any or []) if isinstance(k, str) and k.strip()]
        hits = sum(1 for k in keywords if k.lower() in prompt_l)
        if hits <= 0:
            continue

        score = int(getattr(cfg, "priority", 0) or 0) + hits * 10
        if score > best_score:
            best_score = score
            best_id = workflow_id

    # Keep ordinary people photography on Z-Image, including short prompts
    # such as "一位女士" that never mention a portrait or a camera.
    if best_score < 0 and "z_image_turbo" in registry:
        portrait = re.search(
            r"人像|人物|肖像|写真|证件照|自拍|半身照|全身照|合影|男女|"
            r"[男女](?:人|生|孩|士|性|模|子|青年)|美女|帅哥|姑娘|老人|一个人|一位|一名|"
            r"\b(?:portraits?|headshots?|selfies?|people|persons?|woman|women|man|men|girls?|boys?)\b",
            prompt_l,
        )
        if portrait:
            return "z_image_turbo"
    return best_id
