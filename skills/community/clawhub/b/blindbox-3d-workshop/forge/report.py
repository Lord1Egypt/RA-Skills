# -*- coding: utf-8 -*-
"""盲盒开箱展示页渲染：Three.js 3D 查看器 + 角色卡 + 自我介绍语音。

对应云端版的 box.html 体验，但输出为单文件 HTML 报告：
- 3D 模型 GLB / 语音 WAV 以相对路径引用，整目录可拷贝分享；
- 内置"开箱"动画（盒盖弹开 -> 模型旋转亮相）；
- 稀有度对应不同的边框光效颜色。
"""

from __future__ import annotations

import os

_RARITY_COLORS = {
    "N": "#9aa0a6", "R": "#4285f4", "SR": "#a142f4",
    "SSR": "#f4b400", "UR": "#ff6d00",
}

_TEMPLATE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates", "showcase.html")


def render_showcase(record: dict, out_html: str) -> str:
    """把开盒记录渲染成 showcase HTML。GLB/WAV 用相对路径引用。"""
    with open(_TEMPLATE_PATH, "r", encoding="utf-8") as f:
        tpl = f.read()

    html = tpl.replace("{{NAME}}", record.get("name", "未知角色"))
    html = html.replace("{{RARITY}}", record.get("rarity", "N"))
    html = html.replace("{{RARITY_TITLE}}", record.get("rarity_title", "普通级"))
    html = html.replace("{{THEME}}", record.get("theme_label", ""))
    html = html.replace("{{PERSONALITY}}", record.get("personality", ""))
    html = html.replace("{{STORY}}", record.get("story", ""))
    html = html.replace("{{INTRO}}", record.get("intro", ""))
    html = html.replace("{{PROMPT}}", record.get("prompt", ""))
    html = html.replace("{{VOICE}}", record.get("voice", "zf_xiaobei"))
    html = html.replace("{{SEED}}", str(record.get("seed", 0)))
    html = html.replace("{{GLB}}", record.get("glb_name", "model.glb"))
    html = html.replace("{{AUDIO}}", record.get("audio_name", "intro.wav"))
    html = html.replace("{{RARITY_COLOR}}", _RARITY_COLORS.get(record.get("rarity", "N"), "#9aa0a6"))
    html = html.replace("{{GEN_TIME}}", record.get("elapsed_text", "-"))

    os.makedirs(os.path.dirname(out_html), exist_ok=True)
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(html)
    return out_html
