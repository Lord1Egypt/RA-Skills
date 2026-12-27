#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine/worlds.py — 视觉世界注册表(0.63 引擎地基)。

每个世界声明:色彩架构、字体语气、版式原语、组件、动效、密度、主视觉类型。
status: built(已有成品页)/ planned(待做)。
"""
from dataclasses import dataclass, field

@dataclass
class World:
    key: str
    name: str
    status: str
    palette: dict
    arch: str            # paper-ink / color-field / swiss / duotone / data / cinematic
    type_voice: str      # serif-vertical / serif-editorial / sans-grotesk / sans-ui / serif-display
    layout: list
    components: list
    motion: str
    density: str         # low / medium / high / very-high
    hero: str            # image / plate / type / data / product
    use_for: list = field(default_factory=list)
    avoid: list = field(default_factory=list)


WORLDS = {
    "nocturne": World(
        "nocturne", "夜与花 / 夜间展览", "built",
        {"bg": "#0B1620", "ink": "#EDE4D3", "accent": "#E0673F"}, "color-field",
        "serif-vertical",
        ["rail", "hero-split", "plate-strip", "index-table", "essay-2col", "visit-form"],
        ["lightbox", "form", "table", "figure", "plate", "seal"],
        "reveal+lightbox", "medium", "image",
        ["展览", "夜间", "艺术", "仪式感"], ["长文", "数据密集"]),
    "herbarium": World(
        "herbarium", "植物档案 / 目录", "built",
        {"bg": "#F4F0E6", "ink": "#1F2A22", "accent": "#7A2E2A"}, "paper-ink",
        "serif-editorial",
        ["header-search", "hero-split", "catalog-grid", "notes-list", "table", "swatches"],
        ["search", "filter", "plate", "table", "lightbox", "swatch"],
        "filter+lightbox", "high", "plate",
        ["档案", "目录", "标本", "图谱", "检索"], ["强动效", "大色块"]),
    "grid": World(
        "grid", "建筑档案 / 瑞士网格", "built",
        {"bg": "#F2F2EE", "ink": "#101214", "accent": "#1F3FBF"}, "swiss",
        "sans-grotesk",
        ["mast", "hero-type", "plate-strip", "index-table", "ratio-diagram", "gallery-grid"],
        ["figure", "table", "lightbox", "diagram", "gallery"],
        "hover-color+lightbox", "high", "type",
        ["建筑", "摄影", "现代主义", "网格", "比例"], ["手写感", "装饰"]),
    "weave": World(
        "weave", "织造档案 / 纹样", "built",
        {"bg": "#2B1A2A", "ink": "#E8DCC6", "accent": "#D99A2B"}, "duotone",
        "serif-vertical",
        ["header", "hero-split", "pattern-wall", "spec-table", "essay-2col", "swatches"],
        ["figure", "table", "lightbox", "swatch"],
        "reveal+lightbox", "high", "image",
        ["织物", "纹样", "工艺", "材质"], ["明亮", "轻快"]),
    "museum": World(
        "museum", "展览页 / 纸墨", "built",
        {"bg": "#F1E8D8", "ink": "#1C1A17", "accent": "#963426"}, "paper-ink",
        "serif-editorial",
        ["header", "hero-split", "works-grid", "essay-2col", "chapters", "visit", "events", "booking"],
        ["figure", "table", "lightbox", "form", "timeline", "card"],
        "reveal+lightbox", "high", "image",
        ["展览", "美术馆", "导览", "票务"], ["数据密集"]),
    "desk": World(
        "desk", "循证前沿 / 数据台", "built",
        {"bg": "#F4F0E8", "ink": "#17201D", "accent": "#A84632"}, "data",
        "sans-ui",
        ["sidebar", "topbar", "hero-data", "kpi-row", "chart", "table", "rail", "tabs"],
        ["kpi", "sparkline", "chart", "table", "badge", "tabs", "search", "filter", "timeline", "thumb"],
        "tabs+filter+lightbox", "very-high", "data",
        ["数据", "研究", "仪表盘", "控制台", "报告"], ["抒情", "大图"]),
    # —— 计划中的世界(0.69) ——
    "cinematic": World(
        "cinematic", "电影感 / 影像叙事", "planned",
        {"bg": "#0A0A0C", "ink": "#F2EEE6", "accent": "#E8A33D"}, "cinematic",
        "serif-display",
        ["fullbleed-hero", "scene-stack", "credits", "caption-rail", "ticket"],
        ["scene", "caption", "lightbox", "marquee"],
        "scroll-scene+parallax", "low", "image",
        ["品牌片", "发布", "影像", "叙事"], ["高密度", "表格"]),
    "product": World(
        "product", "产品 / 电商", "planned",
        {"bg": "#F5F1EA", "ink": "#1B1A18", "accent": "#B4472F"}, "paper-ink",
        "sans-ui",
        ["header-cart", "hero-product", "gallery", "variants", "spec-table", "reviews", "sticky-buy"],
        ["gallery", "swatch", "variant", "table", "review", "sticky-bar", "form"],
        "gallery+sticky", "high", "product",
        ["产品", "电商", "转化", "规格"], ["纯叙事"]),
    "longform": World(
        "longform", "长文 / 杂志", "planned",
        {"bg": "#F3EFE6", "ink": "#1A1816", "accent": "#A63A2B"}, "paper-ink",
        "serif-editorial",
        ["masthead", "lead", "columns", "pullquote", "footnotes", "toc-rail", "related"],
        ["figure", "footnote", "toc", "related", "pullquote", "byline"],
        "reveal+toc", "very-high", "type",
        ["长文", "杂志", "深度", "评论"], ["强动效"]),
    "brandbook": World(
        "brandbook", "品牌手册", "planned",
        {"bg": "#F2F0EA", "ink": "#141414", "accent": "#1F3FBF"}, "swiss",
        "sans-grotesk",
        ["cover", "logo-grid", "color-system", "type-specimen", "do-dont", "usage"],
        ["specimen", "swatch", "grid", "figure", "table"],
        "reveal", "high", "type",
        ["品牌", "规范", "VI", "手册"], ["叙事"]),
    "docs": World(
        "docs", "文档 / 知识库", "planned",
        {"bg": "#F6F5F1", "ink": "#1A1C1E", "accent": "#2F6F4E"}, "paper-ink",
        "sans-ui",
        ["sidebar-nav", "topbar-search", "toc", "article", "code", "callout", "pager"],
        ["toc", "code", "callout", "table", "search", "breadcrumb"],
        "toc+search", "very-high", "type",
        ["文档", "知识库", "API", "教程"], ["大图"]),
    "event": World(
        "event", "活动 / 会议", "planned",
        {"bg": "#12151C", "ink": "#ECE7DC", "accent": "#E0673F"}, "color-field",
        "sans-grotesk",
        ["hero-countdown", "schedule", "speakers", "venue-map", "tickets", "faq"],
        ["countdown", "schedule", "speaker", "map", "form", "faq"],
        "countdown+reveal", "high", "image",
        ["会议", "活动", "报名", "日程"], ["长文"]),
}

BUILT = [w for w in WORLDS.values() if w.status == "built"]
PLANNED = [w for w in WORLDS.values() if w.status == "planned"]


def get(key):
    return WORLDS[key]
