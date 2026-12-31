#!/usr/bin/env python3
"""Build a self-contained static website preview from a local JSON brief."""

import argparse
import html
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

VERSION = "2.0.0"
TEMPLATES = {
    "service": "本地服务/工作室：暖色编辑风，适合单页服务官网",
    "product": "产品/外贸：清爽 B2B 风，适合产品展示和询盘",
    "creator": "个人/创作者：强排版作品集风，适合个人主页和接单",
}
SECTION_TYPES = ("features", "products", "stats", "about", "gallery", "faq", "contact", "cta")
ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,40}$")
LANG_RE = re.compile(r"^[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$")
UX_SPACE_RE = re.compile(r"\s+")
NAV_LABELS_ZH = {
    "features": "服务",
    "products": "产品",
    "stats": "数据",
    "about": "关于",
    "gallery": "作品",
    "faq": "问答",
    "contact": "联系",
}
NAV_LABELS_EN = {
    "features": "Services",
    "products": "Products",
    "stats": "Numbers",
    "about": "About",
    "gallery": "Work",
    "faq": "FAQ",
    "contact": "Contact",
}


class SiteError(ValueError):
    """Invalid input or an unsafe link/image value."""


def esc(value):
    return html.escape(str(value), quote=True)


def clip(value, limit):
    text = UX_SPACE_RE.sub(" ", str(value)).strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def require_text(value, path):
    if value is None:
        raise SiteError(f"{path} 缺失")
    if not isinstance(value, str):
        raise SiteError(f"{path} 必须是字符串")
    text = value.strip()
    if not text:
        raise SiteError(f"{path} 不能为空")
    if "\x00" in text:
        raise SiteError(f"{path} 包含非法字符")
    return text


def optional_text(value, path):
    if value is None:
        return ""
    if not isinstance(value, str):
        raise SiteError(f"{path} 必须是字符串")
    return value.strip()


def require_dict(value, path):
    if not isinstance(value, dict):
        raise SiteError(f"{path} 必须是对象")
    return value


def require_list(value, path, allow_empty=False):
    if not isinstance(value, list):
        raise SiteError(f"{path} 必须是数组")
    if not value and not allow_empty:
        raise SiteError(f"{path} 至少需要一项")
    return value


def safe_href(value, path):
    link = require_text(value, path)
    if any(ch.isspace() for ch in link):
        raise SiteError(f"{path} 链接不能包含空白字符")
    if link.startswith("#"):
        anchor = link[1:]
        if not ID_RE.fullmatch(anchor):
            raise SiteError(f"{path} 锚点格式无效：{link}")
        return link, anchor
    lower = link.lower()
    if lower.startswith(("http://", "https://")):
        if not urlsplit(link).netloc:
            raise SiteError(f"{path} 网址缺少域名：{link}")
        return link, None
    if lower.startswith(("mailto:", "tel:")):
        if not link.split(":", 1)[1].strip():
            raise SiteError(f"{path} 链接内容为空：{link}")
        return link, None
    if link.startswith("//"):
        raise SiteError(f"{path} 不允许协议相对链接：{link}")
    if link.startswith(("/", "./", "../")):
        return link, None
    raise SiteError(f"{path} 链接需以 #、/、./、../、http://、https://、mailto: 或 tel: 开头")


def safe_image_src(value, path):
    src = require_text(value, path)
    if any(ch.isspace() for ch in src):
        raise SiteError(f"{path} 图片地址不能包含空白字符")
    lower = src.lower()
    if lower.startswith("data:image/"):
        if re.fullmatch(r"data:image/(png|jpeg|jpg|webp|gif);base64,[A-Za-z0-9+/=]+", src):
            return src
        raise SiteError(f"{path} 仅支持 png/jpeg/webp/gif 的 base64 data URL")
    if lower.startswith(("http://", "https://")):
        if not urlsplit(src).netloc:
            raise SiteError(f"{path} 图片网址缺少域名：{src}")
        return src
    if src.startswith("//"):
        raise SiteError(f"{path} 不允许协议相对图片地址：{src}")
    first = src.split("/", 1)[0]
    if ":" in first:
        raise SiteError(f"{path} 不支持的图片地址协议：{src}")
    return src


def normalize_image(value, path):
    if value is None:
        return None
    if isinstance(value, str):
        return {"src": safe_image_src(value, path), "alt": ""}
    data = require_dict(value, path)
    return {
        "src": safe_image_src(data.get("src"), f"{path}.src"),
        "alt": optional_text(data.get("alt"), f"{path}.alt"),
    }


def normalize_button(value, path, anchors):
    data = require_dict(value, path)
    label = require_text(data.get("label"), f"{path}.label")
    href, anchor = safe_href(data.get("href"), f"{path}.href")
    if anchor and anchor not in anchors:
        raise SiteError(f"{path}.href 指向不存在的锚点 #{anchor}")
    return {"label": label, "href": href}


def prepare_sections(raw, used_ids):
    raw_sections = require_list(raw.get("sections"), "sections")
    prepared = []
    for index, item in enumerate(raw_sections):
        path = f"sections[{index}]"
        data = require_dict(item, path)
        section_type = require_text(data.get("type"), f"{path}.type")
        if section_type not in SECTION_TYPES:
            raise SiteError(f"{path}.type 不支持：{section_type}；可选 {', '.join(SECTION_TYPES)}")
        raw_id = data.get("id")
        if raw_id is None or raw_id == "":
            section_id = section_type
            suffix = 2
            while section_id in used_ids:
                section_id = f"{section_type}-{suffix}"
                suffix += 1
        else:
            section_id = require_text(raw_id, f"{path}.id")
            if not ID_RE.fullmatch(section_id):
                raise SiteError(f"{path}.id 只能使用字母开头，加字母、数字、下划线或连字符")
            if section_id in used_ids:
                raise SiteError(f"{path}.id 重复：{section_id}")
        used_ids.add(section_id)
        prepared.append({"type": section_type, "id": section_id, "raw": data, "path": path})

    if not any(item["type"] == "contact" for item in prepared) and raw.get("contact") is not None:
        contact_raw = require_dict(raw.get("contact"), "contact")
        section_id = "contact"
        suffix = 2
        while section_id in used_ids:
            section_id = f"contact-{suffix}"
            suffix += 1
        used_ids.add(section_id)
        merged = dict(contact_raw)
        merged["type"] = "contact"
        prepared.append({"type": "contact", "id": section_id, "raw": merged, "path": "contact"})
    return prepared


def normalize_section(item, anchors):
    section_type = item["type"]
    section_id = item["id"]
    raw = item["raw"]
    path = item["path"]
    base = {
        "type": section_type,
        "id": section_id,
        "eyebrow": optional_text(raw.get("eyebrow"), f"{path}.eyebrow"),
        "title": optional_text(raw.get("title"), f"{path}.title"),
        "lead": optional_text(raw.get("lead"), f"{path}.lead"),
        "navLabel": optional_text(raw.get("navLabel"), f"{path}.navLabel"),
    }

    if section_type == "features":
        items = []
        for index, entry in enumerate(require_list(raw.get("items"), f"{path}.items")):
            item_path = f"{path}.items[{index}]"
            data = require_dict(entry, item_path)
            items.append(
                {
                    "title": require_text(data.get("title"), f"{item_path}.title"),
                    "text": require_text(data.get("text"), f"{item_path}.text"),
                }
            )
        base["items"] = items
    elif section_type == "products":
        items = []
        for index, entry in enumerate(require_list(raw.get("items"), f"{path}.items")):
            item_path = f"{path}.items[{index}]"
            data = require_dict(entry, item_path)
            points = []
            if data.get("points") is not None:
                for point_index, point in enumerate(require_list(data.get("points"), f"{item_path}.points")):
                    points.append(require_text(point, f"{item_path}.points[{point_index}]"))
            items.append(
                {
                    "name": require_text(data.get("name"), f"{item_path}.name"),
                    "summary": require_text(data.get("summary"), f"{item_path}.summary"),
                    "price": optional_text(data.get("price"), f"{item_path}.price"),
                    "tag": optional_text(data.get("tag"), f"{item_path}.tag"),
                    "points": points,
                    "image": normalize_image(data.get("image"), f"{item_path}.image"),
                }
            )
        base["items"] = items
    elif section_type == "stats":
        items = []
        for index, entry in enumerate(require_list(raw.get("items"), f"{path}.items")):
            item_path = f"{path}.items[{index}]"
            data = require_dict(entry, item_path)
            items.append(
                {
                    "value": require_text(data.get("value"), f"{item_path}.value"),
                    "label": require_text(data.get("label"), f"{item_path}.label"),
                }
            )
        base["items"] = items
    elif section_type == "about":
        if raw.get("text") is not None:
            paragraphs = [require_text(raw.get("text"), f"{path}.text")]
        else:
            paragraphs = [
                require_text(value, f"{path}.paragraphs[{index}]")
                for index, value in enumerate(require_list(raw.get("paragraphs"), f"{path}.paragraphs"))
            ]
        facts = []
        if raw.get("facts") is not None:
            for index, entry in enumerate(require_list(raw.get("facts"), f"{path}.facts")):
                item_path = f"{path}.facts[{index}]"
                data = require_dict(entry, item_path)
                facts.append(
                    {
                        "label": require_text(data.get("label"), f"{item_path}.label"),
                        "value": require_text(data.get("value"), f"{item_path}.value"),
                    }
                )
        base["paragraphs"] = paragraphs
        base["facts"] = facts
    elif section_type == "gallery":
        items = []
        for index, entry in enumerate(require_list(raw.get("items"), f"{path}.items")):
            item_path = f"{path}.items[{index}]"
            data = require_dict(entry, item_path)
            image = normalize_image({k: data[k] for k in ("src", "alt") if k in data} or None, item_path)
            caption = optional_text(data.get("caption"), f"{item_path}.caption")
            if image and not image["alt"]:
                raise SiteError(f"{item_path}.alt 缺失：有图片时请填写替代文字")
            if not image and not caption:
                raise SiteError(f"{item_path} 至少需要 src 或 caption")
            items.append({"image": image, "caption": caption})
        base["items"] = items
    elif section_type == "faq":
        items = []
        for index, entry in enumerate(require_list(raw.get("items"), f"{path}.items")):
            item_path = f"{path}.items[{index}]"
            data = require_dict(entry, item_path)
            items.append(
                {
                    "q": require_text(data.get("q"), f"{item_path}.q"),
                    "a": require_text(data.get("a"), f"{item_path}.a"),
                }
            )
        base["items"] = items
    elif section_type == "contact":
        items = []
        for index, entry in enumerate(require_list(raw.get("items"), f"{path}.items")):
            item_path = f"{path}.items[{index}]"
            data = require_dict(entry, item_path)
            label = require_text(data.get("label"), f"{item_path}.label")
            href = ""
            if data.get("href") is not None:
                href, anchor = safe_href(data.get("href"), f"{item_path}.href")
                if anchor and anchor not in anchors:
                    raise SiteError(f"{item_path}.href 指向不存在的锚点 #{anchor}")
            value = optional_text(data.get("value"), f"{item_path}.value")
            if not value and not href:
                raise SiteError(f"{item_path} 至少需要 value 或 href")
            items.append({"label": label, "value": value or href, "href": href})
        base["items"] = items
        base["text"] = optional_text(raw.get("text"), f"{path}.text")
    elif section_type == "cta":
        base["title"] = require_text(raw.get("title"), f"{path}.title")
        base["text"] = optional_text(raw.get("text"), f"{path}.text")
        base["button"] = normalize_button(raw.get("button"), f"{path}.button", anchors)
    return base


def normalize_site(raw, template_override=None):
    if not isinstance(raw, dict):
        raise SiteError("site.json 顶层必须是对象")

    name = require_text(raw.get("name"), "name")
    template = template_override or optional_text(raw.get("template"), "template") or "service"
    if template not in TEMPLATES:
        raise SiteError(f"template 不支持：{template}；可选 {', '.join(TEMPLATES)}")

    language = optional_text(raw.get("language"), "language") or "zh-CN"
    if not LANG_RE.fullmatch(language):
        raise SiteError("language 需为合法语言代码，例如 zh-CN 或 en")
    is_zh = language.lower().startswith("zh")

    used_ids = set()
    prepared = prepare_sections(raw, used_ids)
    anchors = {"top"} | used_ids
    sections = [normalize_section(item, anchors) for item in prepared]

    hero_raw = require_dict(raw.get("hero"), "hero")
    hero_title = require_text(hero_raw.get("title"), "hero.title")
    hero_lead = require_text(hero_raw.get("lead"), "hero.lead")
    primary = None
    if hero_raw.get("primary") is not None:
        primary = normalize_button(hero_raw.get("primary"), "hero.primary", anchors)
    secondary = None
    if hero_raw.get("secondary") is not None:
        secondary = normalize_button(hero_raw.get("secondary"), "hero.secondary", anchors)
    highlights = []
    if hero_raw.get("highlights") is not None:
        highlights = [
            require_text(value, f"hero.highlights[{index}]")
            for index, value in enumerate(require_list(hero_raw.get("highlights"), "hero.highlights"))
        ]
    hero = {
        "eyebrow": optional_text(hero_raw.get("eyebrow"), "hero.eyebrow"),
        "title": hero_title,
        "lead": hero_lead,
        "primary": primary,
        "secondary": secondary,
        "highlights": highlights,
        "image": normalize_image(hero_raw.get("image"), "hero.image"),
    }

    brand_raw = raw.get("brand") if raw.get("brand") is not None else {}
    brand_raw = require_dict(brand_raw, "brand")
    brand_name = optional_text(brand_raw.get("name"), "brand.name") or name
    brand_tagline = optional_text(brand_raw.get("tagline"), "brand.tagline")

    nav_raw = raw.get("nav")
    nav = []
    if nav_raw is None:
        labels = NAV_LABELS_ZH if is_zh else NAV_LABELS_EN
        nav.append({"label": "首页" if is_zh else "Home", "href": "#top"})
        for section in sections:
            if section["type"] == "cta":
                continue
            if primary and primary["href"] == f"#{section['id']}":
                continue
            nav.append(
                {
                    "label": section["navLabel"] or labels[section["type"]],
                    "href": f"#{section['id']}",
                }
            )
    else:
        for index, entry in enumerate(require_list(nav_raw, "nav", allow_empty=True)):
            item_path = f"nav[{index}]"
            data = require_dict(entry, item_path)
            label = require_text(data.get("label"), f"{item_path}.label")
            href, anchor = safe_href(data.get("href"), f"{item_path}.href")
            if anchor and anchor not in anchors:
                raise SiteError(f"{item_path}.href 指向不存在的锚点 #{anchor}")
            nav.append({"label": label, "href": href})

    title = optional_text(raw.get("title"), "title") or f"{name} · {hero_title}"
    description = optional_text(raw.get("description"), "description") or clip(hero_lead, 150)
    footer = optional_text(raw.get("footer"), "footer")
    year = raw.get("year") if isinstance(raw.get("year"), int) else datetime.now(timezone.utc).year
    if not 1970 <= year <= 2200:
        raise SiteError("year 需在 1970–2200 之间")

    mark_source = brand_name.strip() or name
    brand_mark = mark_source[0].upper()

    return {
        "name": name,
        "brand_name": brand_name,
        "brand_tagline": brand_tagline,
        "brand_mark": brand_mark,
        "template": template,
        "language": language,
        "is_zh": is_zh,
        "title": title,
        "description": description,
        "hero": hero,
        "sections": sections,
        "nav": nav,
        "footer": footer,
        "year": year,
    }


def render_image(image, css_class, eager=False):
    if not image:
        return ""
    loading = "eager" if eager else "lazy"
    return (
        f'<img class="{esc(css_class)}" src="{esc(image["src"])}" '
        f'alt="{esc(image["alt"])}" loading="{loading}" decoding="async">'
    )


def render_button(button, classes):
    if not button:
        return ""
    return f'<a class="btn {esc(classes)}" href="{esc(button["href"])}">{esc(button["label"])}</a>'


def render_section_head(section):
    parts = []
    if section.get("eyebrow"):
        parts.append(f'<p class="eyebrow">{esc(section["eyebrow"])}</p>')
    if section.get("title"):
        parts.append(f'<h2>{esc(section["title"])}</h2>')
    if section.get("lead"):
        parts.append(f'<p class="section-lead">{esc(section["lead"])}</p>')
    if not parts:
        return ""
    return '<header class="section-head">' + "".join(parts) + "</header>"


def render_contact_items(items):
    rows = []
    for item in items:
        if item["href"]:
            value = (
                f'<a class="contact-value" href="{esc(item["href"])}">'
                f'{esc(item["value"])}</a>'
            )
        else:
            value = f'<span class="contact-value">{esc(item["value"])}</span>'
        rows.append(
            '<li class="contact-item">'
            f'<span class="contact-label">{esc(item["label"])}</span>{value}</li>'
        )
    return '<ul class="contact-list">' + "".join(rows) + "</ul>"


def render_section(section, index):
    section_type = section["type"]
    classes = f"section section-{section_type}"
    if index % 2 == 1:
        classes += " section--alt"
    section_id = esc(section["id"])

    if section_type == "cta":
        return (
            f'<section class="{classes}" id="{section_id}"><div class="wrap">'
            '<div class="cta-band">'
            '<div class="cta-copy">'
            f'<h2>{esc(section["title"])}</h2>'
            + (f'<p>{esc(section["text"])}</p>' if section["text"] else "")
            + "</div>"
            + render_button(section["button"], "btn-secondary")
            + "</div></div></section>"
        )

    body = []
    if section_type == "features":
        cards = []
        for number, item in enumerate(section["items"], 1):
            cards.append(
                '<article class="card">'
                f'<span class="card-index">{number:02d}</span>'
                f'<h3>{esc(item["title"])}</h3>'
                f'<p>{esc(item["text"])}</p>'
                "</article>"
            )
        body.append('<div class="cards">' + "".join(cards) + "</div>")
    elif section_type == "products":
        cards = []
        for item in section["items"]:
            media = (
                f'<div class="product-media">{render_image(item["image"], "product-image")}</div>'
                if item["image"]
                else ""
            )
            tag = f'<span class="tag">{esc(item["tag"])}</span>' if item["tag"] else ""
            points = ""
            if item["points"]:
                points = (
                    '<ul class="product-points">'
                    + "".join(f"<li>{esc(point)}</li>" for point in item["points"])
                    + "</ul>"
                )
            price = (
                f'<div class="product-foot"><span class="price">{esc(item["price"])}</span></div>'
                if item["price"]
                else ""
            )
            cards.append(
                '<article class="product-card">'
                + media
                + tag
                + f'<h3>{esc(item["name"])}</h3>'
                + f'<p>{esc(item["summary"])}</p>'
                + points
                + price
                + "</article>"
            )
        body.append('<div class="product-grid">' + "".join(cards) + "</div>")
    elif section_type == "stats":
        stats = []
        for item in section["items"]:
            stats.append(
                '<div class="stat">'
                f'<strong>{esc(item["value"])}</strong>'
                f'<span>{esc(item["label"])}</span>'
                "</div>"
            )
        body.append('<div class="stats">' + "".join(stats) + "</div>")
    elif section_type == "about":
        paragraphs = "".join(f"<p>{esc(text)}</p>" for text in section["paragraphs"])
        body.append(f'<div class="about-grid"><div class="prose">{paragraphs}</div>')
        if section["facts"]:
            facts = "".join(
                f'<div class="fact"><dt>{esc(item["label"])}</dt><dd>{esc(item["value"])}</dd></div>'
                for item in section["facts"]
            )
            body.append(f'<dl class="facts">{facts}</dl>')
        body.append("</div>")
    elif section_type == "gallery":
        figures = []
        for item in section["items"]:
            if item["image"]:
                media = render_image(item["image"], "gallery-image")
            else:
                media = (
                    '<div class="gallery-placeholder">'
                    f'<span>{esc(item["caption"])}</span></div>'
                )
            caption = (
                f"<figcaption>{esc(item['caption'])}</figcaption>"
                if item["image"] and item["caption"]
                else ""
            )
            figures.append(f'<figure class="gallery-item">{media}{caption}</figure>')
        body.append('<div class="gallery">' + "".join(figures) + "</div>")
    elif section_type == "faq":
        items = "".join(
            f"<details><summary>{esc(item['q'])}</summary>"
            f'<p class="faq-answer">{esc(item["a"])}</p></details>'
            for item in section["items"]
        )
        body.append(f'<div class="faq-list">{items}</div>')
    elif section_type == "contact":
        text_html = (
            f'<p class="contact-text">{esc(section["text"])}</p>'
            if section["text"]
            else ""
        )
        card_class = "contact-card contact-card--single" if not text_html else "contact-card"
        body.append(
            f'<div class="{card_class}">{text_html}'
            + render_contact_items(section["items"])
            + "</div>"
        )

    return (
        f'<section class="{classes}" id="{section_id}"><div class="wrap">'
        + render_section_head(section)
        + "".join(body)
        + "</div></section>"
    )


def render_document(site, css):
    hero = site["hero"]
    brand_name = site["brand_name"]
    brand_tagline = site["brand_tagline"]
    is_zh = site["is_zh"]
    nav_label = "主导航" if is_zh else "Main navigation"
    skip_label = "跳到主要内容" if is_zh else "Skip to main content"

    brand_parts = [
        f'<span class="brand-mark" aria-hidden="true">{esc(site["brand_mark"])}</span>',
        '<span class="brand-copy">'
        f"<strong>{esc(brand_name)}</strong>"
        + (f"<small>{esc(brand_tagline)}</small>" if brand_tagline else "")
        + "</span>",
    ]
    nav_links = [
        f'<a href="{esc(item["href"])}">{esc(item["label"])}</a>'
        for item in site["nav"]
    ]
    if hero["primary"] and not any(item["href"] == hero["primary"]["href"] for item in site["nav"]):
        nav_links.append(render_button(hero["primary"], "btn-primary btn-small nav-cta"))

    hero_parts = []
    if hero["eyebrow"]:
        hero_parts.append(f'<p class="eyebrow">{esc(hero["eyebrow"])}</p>')
    hero_parts.append(f'<h1>{esc(hero["title"])}</h1>')
    hero_parts.append(f'<p class="lead">{esc(hero["lead"])}</p>')
    if hero["primary"] or hero["secondary"]:
        actions = render_button(hero["primary"], "btn-primary") + render_button(
            hero["secondary"], "btn-secondary"
        )
        hero_parts.append(f'<div class="hero-actions">{actions}</div>')
    if hero["highlights"]:
        points = "".join(f"<li>{esc(point)}</li>" for point in hero["highlights"])
        hero_parts.append(f'<ul class="hero-points">{points}</ul>')

    if hero["image"]:
        visual = render_image(hero["image"], "hero-image", eager=True)
    else:
        caption = brand_tagline or brand_name
        visual = (
            '<div class="monogram-panel">'
            f'<span class="monogram" aria-hidden="true">{esc(site["brand_mark"])}</span>'
            f'<span class="panel-caption">{esc(caption)}</span>'
            "</div>"
        )

    sections_html = "".join(
        render_section(section, index) for index, section in enumerate(site["sections"])
    )

    footer_brand = (
        f"<strong>{esc(brand_name)}</strong>"
        + (f"<p>{esc(site['footer'])}</p>" if site["footer"] else "")
    )
    footer_copyright = f"© {site['year']} {esc(site['name'])}"

    ld_type = "Person" if site["template"] == "creator" else "Organization"
    ld_data = {
        "@context": "https://schema.org",
        "@type": ld_type,
        "name": brand_name,
        "description": site["description"],
    }
    if brand_name != site["name"]:
        ld_data["alternateName"] = site["name"]
    ld_json = json.dumps(ld_data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")

    og_image = ""
    if hero["image"] and hero["image"]["src"].lower().startswith(("http://", "https://")):
        og_image = f'<meta property="og:image" content="{esc(hero["image"]["src"])}">'

    return f"""<!doctype html>
<html lang="{esc(site["language"])}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(site["title"])}</title>
<meta name="description" content="{esc(site["description"])}">
<meta name="generator" content="Qname ai-website-builder {VERSION}">
<meta property="og:type" content="website">
<meta property="og:title" content="{esc(site["title"])}">
<meta property="og:description" content="{esc(site["description"])}">
{og_image}
<meta name="twitter:card" content="summary">
<style>
{css}
</style>
</head>
<body data-template="{esc(site["template"])}">
<a class="skip-link" href="#main">{esc(skip_label)}</a>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="#top" aria-label="{esc(brand_name)}">{''.join(brand_parts)}</a>
    <nav class="site-nav" aria-label="{esc(nav_label)}">{''.join(nav_links)}</nav>
  </div>
</header>
<main id="main">
<section class="hero" id="top">
  <div class="wrap hero-grid">
    <div class="hero-copy">{''.join(hero_parts)}</div>
    <div class="hero-visual">{visual}</div>
  </div>
</section>
{sections_html}
</main>
<footer class="site-footer">
  <div class="wrap footer-inner">
    <div class="footer-brand">{footer_brand}</div>
    <p class="copyright">{footer_copyright}</p>
  </div>
</footer>
<script type="application/ld+json">{ld_json}</script>
</body>
</html>
"""


def build_document(raw, template_override=None):
    site = normalize_site(raw, template_override)
    css_path = Path(__file__).resolve().parent.parent / "templates" / "site.css"
    css = css_path.read_text(encoding="utf-8")
    return site, render_document(site, css)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="根据本地 site.json 生成单文件、可离线打开的网站预览（index.html）。"
    )
    parser.add_argument("--input", type=Path, help="site.json 路径")
    parser.add_argument("--out", type=Path, help="输出目录，生成 index.html")
    parser.add_argument("--template", choices=tuple(TEMPLATES), help="覆盖 site.json 中的模板")
    parser.add_argument("--check", action="store_true", help="只校验，不写入文件")
    parser.add_argument("--list-templates", action="store_true", help="列出内置模板")
    parser.add_argument("--version", action="version", version=f"ai-website-builder {VERSION}")
    args = parser.parse_args(argv)

    if args.list_templates:
        for name, description in TEMPLATES.items():
            print(f"{name}: {description}")
        return 0
    if not args.input:
        parser.error("需要 --input site.json")
    if not args.check and not args.out:
        parser.error("需要 --out 输出目录，或使用 --check")

    try:
        raw = json.loads(args.input.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"Error: 找不到输入文件 {args.input}", file=sys.stderr)
        return 2
    except json.JSONDecodeError as exc:
        print(f"Error: {args.input} 不是有效 JSON：{exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"Error: 无法读取 {args.input}：{exc}", file=sys.stderr)
        return 2

    try:
        site, document = build_document(raw, args.template)
    except SiteError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"Error: 读取模板样式失败：{exc}", file=sys.stderr)
        return 2

    byte_count = len(document.encode("utf-8"))
    if args.check:
        print(
            json.dumps(
                {
                    "ok": True,
                    "checked": True,
                    "template": site["template"],
                    "name": site["name"],
                    "sections": len(site["sections"]),
                    "bytes": byte_count,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    try:
        args.out.mkdir(parents=True, exist_ok=True)
        destination = args.out / "index.html"
        destination.write_text(document, encoding="utf-8")
    except OSError as exc:
        print(f"Error: 无法写入 {args.out}：{exc}", file=sys.stderr)
        return 2

    print(
        json.dumps(
            {
                "ok": True,
                "output": str(destination.resolve()),
                "previewUrl": destination.resolve().as_uri(),
                "template": site["template"],
                "name": site["name"],
                "sections": len(site["sections"]),
                "bytes": destination.stat().st_size,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
