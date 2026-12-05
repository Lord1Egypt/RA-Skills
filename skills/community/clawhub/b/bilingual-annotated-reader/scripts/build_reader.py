#!/usr/bin/env python3
"""
Build a self-contained, classical-commentary-style bilingual HTML reader
from aligned original/translated paragraph JSON files and a commentary spec JSON.

Uses Python 3 standard library only (zero third-party dependencies).
"""

import argparse
import html
import json
import re
from pathlib import Path

DEFAULT_CATEGORIES = {
    "culture": {"label": "科普·时代", "color": "#2B5B6C"},
    "allusion": {"label": "典故·神思", "color": "#7A3E48"},
    "translation": {"label": "校勘·译笔", "color": "#8C5A1B"},
    "critique": {"label": "细读·文法", "color": "#3E5C46"},
    "original_note": {"label": "原书译注", "color": "#6A5B4B"},
}


def check_balanced_inline_tags(fragment: str, anno_id: str, lang: str):
    """Ensure <mark> does not split an <em>...</em> or <sup>...</sup> tag unevenly."""
    for tag in ("em", "sup"):
        opens = len(re.findall(rf"<{tag}\b[^>]*>", fragment, re.I))
        closes = len(re.findall(rf"</{tag}>", fragment, re.I))
        if opens != closes:
            raise ValueError(
                f"Annotation {anno_id} ({lang}) splits an <{tag}> tag unevenly: {fragment!r}. "
                f"Match either the full <{tag}>...</{tag}> span or plain text inside it."
            )


def apply_highlights(text: str, annos: list[dict], lang: str) -> str:
    field = "en_match" if lang == "en" else "zh_match"
    hits = []
    for a in annos:
        m = a.get(field)
        if not m:
            continue
        idx = text.find(m)
        if idx == -1:
            raise ValueError(
                f"Match not found in para {a['p']} ({lang}) for {a['id']}: {m!r}\nParagraph: {text!r}"
            )
        check_balanced_inline_tags(m, a["id"], lang)
        hits.append((idx, idx + len(m), a))

    hits.sort(key=lambda x: x[0])
    for i in range(len(hits) - 1):
        if hits[i][1] > hits[i + 1][0]:
            raise ValueError(
                f"Overlapping highlights in para {hits[i][2]['p']} ({lang}): "
                f"{hits[i][2]['id']} and {hits[i + 1][2]['id']}"
            )

    out = []
    cur = 0
    for start, end, a in hits:
        out.append(text[cur:start])
        num = str(a["num"])
        cat = a["cat"]
        phrase = text[start:end]
        out.append(
            f'<mark class="anno-ref cat-{cat}" data-anno="{a["id"]}" data-p="{a["p"]}" tabindex="0">'
            f'{phrase}<sup class="anno-badge">{num}</sup></mark>'
        )
        cur = end
    out.append(text[cur:])
    return "".join(out)


def render_preface_cards(cards: list[dict]) -> str:
    if not cards:
        return ""
    items = []
    for c in cards:
        items.append(
            f'<div class="tribe-card">'
            f'<strong>{html.escape(c.get("title", ""))}</strong>'
            f'<span>{c.get("body", "")}</span>'
            f"</div>"
        )
    return '<div class="tribes-grid">' + "".join(items) + "</div>"


def validate_inputs(en_paras: list[str], zh_paras: list[str], spec: dict, allow_unpaired: bool):
    if len(en_paras) != len(zh_paras):
        raise ValueError(
            f"Paragraph count mismatch: EN={len(en_paras)} vs ZH={len(zh_paras)}. "
            "Align paragraphs in en.json / zh.json before building."
        )
    for idx, zp in enumerate(zh_paras, 1):
        if "（原书译注" in zp or "(原书译注" in zp:
            raise ValueError(
                f"Detected synthetic marker '原书译注' injected into zh paragraph {idx}. "
                "Never modify extracted source text; anchor original_note to an exact phrase in the text instead."
            )
    for a in spec.get("annotations", []):
        if not a.get("en_term") or not a.get("zh_term"):
            raise ValueError(f"Annotation {a.get('id')} must define both non-empty 'en_term' and 'zh_term'.")
        if not allow_unpaired and (not a.get("en_match") or not a.get("zh_match")):
            raise ValueError(
                f"Annotation {a.get('id')} (p={a.get('p')}) is missing en_match or zh_match. "
                "Anchor every note to exact substrings in both languages so clicking highlights both sides "
                "(pass --allow-unpaired only for genuine single-language-only phrases)."
            )


def build_html(en_paras: list[str], zh_paras: list[str], spec: dict, allow_unpaired: bool = False) -> str:
    validate_inputs(en_paras, zh_paras, spec, allow_unpaired=allow_unpaired)

    categories = {**DEFAULT_CATEGORIES, **spec.get("categories", {})}
    sections = {int(k): v for k, v in spec.get("sections", {}).items()}
    raw_annos = spec.get("annotations", [])

    orig_lang = spec.get("orig_lang", "en")
    orig_label = spec.get("orig_label", "EN")
    trans_label = spec.get("trans_label", "ZH")
    orig_btn_label = spec.get("orig_btn_label", "仅原文")
    trans_btn_label = spec.get("trans_btn_label", "仅中文")

    annos = []
    for idx, a in enumerate(raw_annos, 1):
        cat = a["cat"]
        if cat not in categories:
            raise ValueError(f"Unknown category {cat!r} in annotation {a.get('id')}")
        annos.append(
            {
                **a,
                "num": idx,
                "cat_label": categories[cat]["label"],
                "cat_color": categories[cat]["color"],
            }
        )

    by_para: dict[int, list[dict]] = {}
    for a in annos:
        by_para.setdefault(int(a["p"]), []).append(a)

    rows_html = []
    sec_nav_links = []
    for i in range(1, len(en_paras) + 1):
        en_t = en_paras[i - 1]
        zh_t = zh_paras[i - 1]
        p_annos = by_para.get(i, [])
        en_rendered = apply_highlights(en_t, p_annos, "en")
        zh_rendered = apply_highlights(zh_t, p_annos, "zh")

        if i in sections:
            sec = sections[i]
            sec_nav_links.append(
                f'<a href="#sec-{i}">{html.escape(sec["num"])} · {html.escape(sec["title"])}</a>'
            )
            rows_html.append(
                f"""
                <div class="section-divider" id="sec-{i}">
                  <div class="sec-seal">{html.escape(sec["num"])}</div>
                  <div class="sec-titles">
                    <div class="sec-zh">{html.escape(sec["title"])}</div>
                    <div class="sec-en">{html.escape(sec.get("sub", ""))}</div>
                  </div>
                </div>
                """
            )

        anno_ids_attr = ",".join(a["id"] for a in p_annos)
        has_anno_cls = " has-anno" if p_annos else ""
        badges_inline = "".join(
            f'<button class="p-anno-pill cat-{a["cat"]}" data-anno="{a["id"]}" title="{html.escape(a["title"])}">'
            f'{a["num"]} · {html.escape(a["cat_label"])}</button>'
            for a in p_annos
        )

        rows_html.append(
            f"""
            <article class="para-row{has_anno_cls}" id="p-{i}" data-p="{i}" data-annos="{anno_ids_attr}">
              <div class="para-meta">
                <span class="para-num">§{i:02d}</span>
                <div class="para-pills">{badges_inline}</div>
              </div>
              <div class="para-grid">
                <div class="col-en" lang="{html.escape(orig_lang)}">
                  <p>{en_rendered}</p>
                </div>
                <div class="col-zh" lang="zh-CN">
                  <p>{zh_rendered}</p>
                </div>
              </div>
              <div class="inline-notes-slot" id="inline-slot-{i}"></div>
            </article>
            """
        )

    afterword_html = spec.get("afterword_html", "")
    if afterword_html:
        sec_nav_links.append('<a href="#afterword">卷末总跋</a>')

    meta_spans = "".join(f"<span>{html.escape(m)}</span>" for m in spec.get("meta", []))
    preface_html = spec.get("preface_html", "")
    preface_cards_html = render_preface_cards(spec.get("preface_cards", []))
    preface_title = spec.get("preface_title", "卷首题解 & 背景图谱（点击展开/收起）")

    filter_chips = ['<button class="filter-chip active" data-cat="all">全部</button>']
    for cat_key, cat_val in categories.items():
        if any(a["cat"] == cat_key for a in annos):
            filter_chips.append(
                f'<button class="filter-chip" data-cat="{html.escape(cat_key)}">{html.escape(cat_val["label"])}</button>'
            )

    cat_css_vars = "\n".join(
        f"    --cat-{k}: {v['color']};" for k, v in categories.items()
    )
    cat_mark_css = "\n".join(
        f"  mark.anno-ref.cat-{k} {{ border-bottom-color: var(--cat-{k}); }}\n"
        f"  mark.anno-ref.cat-{k} .anno-badge {{ color: var(--cat-{k}); }}"
        for k in categories
    )

    annos_json = json.dumps(annos, ensure_ascii=False).replace("</", "<\\/")
    orig_label_json = json.dumps(orig_label, ensure_ascii=False).replace("</", "<\\/")
    trans_label_json = json.dumps(trans_label, ensure_ascii=False).replace("</", "<\\/")
    seal_char = html.escape(spec.get("seal_char", "笺"))
    page_title = html.escape(spec.get("page_title", f"{spec.get('zh_title', '')}｜双语笺注精读本"))
    top_title = html.escape(spec.get("top_title", spec.get("zh_title", "")))
    top_sub = html.escape(spec.get("top_sub", spec.get("en_title", "")))
    kicker = html.escape(spec.get("kicker", "Annotated Bilingual Edition"))
    zh_title = html.escape(spec.get("zh_title", ""))
    en_title = html.escape(spec.get("en_title", ""))

    return f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="day" data-layout="side-by-side" data-size="md" data-highlights="on">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{page_title}</title>
<style>
  :root {{
    --bg: #F6F1E7;
    --bg-elev: #FCF9F2;
    --bg-subtle: #EDE5D6;
    --ink: #221D19;
    --ink-muted: #665D53;
    --ink-faint: #968B7E;
    --border: #DDD3C2;
    --border-strong: #C4B69F;
    --seal: #8E291C;
    --seal-soft: rgba(142, 41, 28, 0.10);
{cat_css_vars}
    --shadow: 0 6px 24px rgba(34, 29, 25, 0.06);
    --font-zh: "Songti SC", "Noto Serif SC", "Source Han Serif SC", "STSong", Georgia, serif;
    --font-en: "Georgia", "Palatino Linotype", "Book Antiqua", "Times New Roman", serif;
    --font-ui: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
    --text-size: 16.5px;
    --line-zh: 1.88;
    --line-en: 1.72;
  }}

  html[data-theme="night"] {{
    --bg: #171513;
    --bg-elev: #201D1A;
    --bg-subtle: #2A2521;
    --ink: #E6DED2;
    --ink-muted: #A99E90;
    --ink-faint: #756B60;
    --border: #36302A;
    --border-strong: #4F463D;
    --seal: #D46653;
    --seal-soft: rgba(212, 102, 83, 0.15);
    --cat-culture: #6AA7BC;
    --cat-allusion: #CA7C88;
    --cat-translation: #D69B4F;
    --cat-critique: #7CA887;
    --cat-original_note: #AD9A85;
    --shadow: 0 8px 28px rgba(0, 0, 0, 0.45);
  }}

  html[data-size="sm"] {{ --text-size: 15px; }}
  html[data-size="md"] {{ --text-size: 16.5px; }}
  html[data-size="lg"] {{ --text-size: 18.5px; }}

  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--ink);
    font-family: var(--font-ui);
    -webkit-font-smoothing: antialiased;
    transition: background .25s ease, color .25s ease;
  }}

  .topbar {{
    position: sticky;
    top: 0;
    z-index: 40;
    background: color-mix(in srgb, var(--bg-elev) 92%, transparent);
    backdrop-filter: blur(10px);
    border-bottom: 1px solid var(--border);
    padding: 10px 20px;
  }}
  .topbar-inner {{
    max-width: 1480px;
    margin: 0 auto;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
  }}
  .brand {{
    display: flex;
    align-items: center;
    gap: 10px;
    min-width: 0;
  }}
  .brand-seal {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 28px;
    height: 28px;
    border: 1.5px solid var(--seal);
    color: var(--seal);
    font-family: var(--font-zh);
    font-weight: 700;
    font-size: 14px;
    border-radius: 4px;
    flex-shrink: 0;
    text-decoration: none;
  }}
  .brand-title {{
    font-family: var(--font-zh);
    font-size: 15px;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .brand-sub {{
    color: var(--ink-muted);
    font-size: 12px;
    font-family: var(--font-en);
    font-style: italic;
  }}
  .controls {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
  }}
  .btn-group {{
    display: inline-flex;
    background: var(--bg-subtle);
    border: 1px solid var(--border);
    border-radius: 7px;
    padding: 2px;
  }}
  .ctrl-btn {{
    border: none;
    background: transparent;
    color: var(--ink-muted);
    font-size: 12.5px;
    padding: 4px 9px;
    border-radius: 5px;
    cursor: pointer;
    font-family: var(--font-ui);
    transition: all .15s;
  }}
  .ctrl-btn:hover {{ color: var(--ink); }}
  .ctrl-btn.active {{
    background: var(--bg-elev);
    color: var(--seal);
    font-weight: 600;
    box-shadow: 0 1px 3px rgba(0,0,0,.08);
  }}
  .progress-bar-wrap {{
    position: absolute;
    left: 0;
    right: 0;
    bottom: -1px;
    height: 2px;
    background: transparent;
  }}
  .progress-bar {{
    height: 100%;
    width: 0%;
    background: var(--seal);
    transition: width .1s linear;
  }}

  .shell {{
    max-width: 1480px;
    margin: 0 auto;
    padding: 24px 20px 64px;
    display: grid;
    grid-template-columns: minmax(0, 1fr) 390px;
    gap: 28px;
    align-items: start;
  }}

  .cover-card {{
    background: var(--bg-elev);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 32px 34px 26px;
    box-shadow: var(--shadow);
    margin-bottom: 24px;
    position: relative;
  }}
  .cover-kicker {{
    font-size: 12px;
    letter-spacing: .16em;
    color: var(--seal);
    text-transform: uppercase;
    font-weight: 600;
    margin-bottom: 10px;
  }}
  .cover-zh {{
    font-family: var(--font-zh);
    font-size: clamp(24px, 3vw, 32px);
    font-weight: 700;
    margin: 0 0 6px;
    line-height: 1.3;
  }}
  .cover-en {{
    font-family: var(--font-en);
    font-size: clamp(18px, 2vw, 22px);
    font-style: italic;
    color: var(--ink-muted);
    margin: 0 0 18px;
    font-weight: 400;
  }}
  .cover-meta {{
    display: flex;
    flex-wrap: wrap;
    gap: 10px 22px;
    font-size: 13px;
    color: var(--ink-muted);
    padding-bottom: 18px;
    border-bottom: 1px dashed var(--border);
  }}
  .preface-toggle {{ margin-top: 16px; }}
  .preface-toggle summary {{
    cursor: pointer;
    font-weight: 600;
    font-size: 14px;
    color: var(--seal);
    user-select: none;
    list-style: none;
    display: flex;
    align-items: center;
    gap: 8px;
  }}
  .preface-toggle summary::before {{
    content: "▸";
    display: inline-block;
    transition: transform .2s;
  }}
  .preface-toggle[open] summary::before {{ transform: rotate(90deg); }}
  .preface-body {{
    margin-top: 16px;
    font-size: 14.5px;
    line-height: 1.78;
    color: var(--ink);
  }}
  .preface-body p {{ margin: 0 0 12px; }}
  .tribes-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 10px;
    margin-top: 14px;
  }}
  .tribe-card {{
    background: var(--bg);
    border: 1px solid var(--border);
    border-left: 3px solid var(--seal);
    border-radius: 6px;
    padding: 10px 12px;
    font-size: 13px;
    line-height: 1.6;
  }}
  .tribe-card strong {{
    display: block;
    font-size: 13.5px;
    margin-bottom: 4px;
    color: var(--ink);
  }}
  .tribe-card span {{ color: var(--ink-muted); }}

  .section-divider {{
    display: flex;
    align-items: center;
    gap: 14px;
    margin: 34px 0 18px;
    padding: 12px 16px;
    background: var(--bg-subtle);
    border-radius: 8px;
    border-left: 4px solid var(--seal);
    scroll-margin-top: 76px;
  }}
  .section-divider:first-child {{ margin-top: 10px; }}
  .sec-seal {{
    font-family: var(--font-zh);
    font-size: 18px;
    font-weight: 700;
    color: var(--seal);
    width: 34px;
    height: 34px;
    border: 1px solid var(--seal);
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    background: var(--bg-elev);
  }}
  .sec-zh {{
    font-family: var(--font-zh);
    font-size: 17px;
    font-weight: 700;
  }}
  .sec-en {{
    font-family: var(--font-en);
    font-style: italic;
    font-size: 13px;
    color: var(--ink-muted);
  }}

  .reader-flow {{
    background: var(--bg-elev);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 18px 26px 32px;
    box-shadow: var(--shadow);
  }}
  .para-row {{
    padding: 14px 12px;
    border-bottom: 1px solid color-mix(in srgb, var(--border) 60%, transparent);
    border-radius: 8px;
    transition: background .18s ease, box-shadow .18s ease;
    scroll-margin-top: 76px;
  }}
  .para-row:last-child {{ border-bottom: none; }}
  .para-row:hover {{ background: color-mix(in srgb, var(--bg-subtle) 42%, transparent); }}
  .para-row.is-active {{
    background: var(--seal-soft);
    box-shadow: inset 3px 0 0 var(--seal);
  }}
  .para-meta {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
    margin-bottom: 8px;
  }}
  .para-num {{
    font-family: var(--font-en);
    font-size: 11.5px;
    color: var(--ink-faint);
    letter-spacing: .05em;
    margin-right: 4px;
  }}
  .p-anno-pill {{
    border: 1px solid var(--border);
    background: var(--bg);
    color: var(--ink-muted);
    font-size: 11.5px;
    padding: 2px 8px;
    border-radius: 999px;
    cursor: pointer;
    font-family: var(--font-ui);
    transition: all .15s;
  }}
  .p-anno-pill:hover, .p-anno-pill.active {{
    border-color: var(--seal);
    color: var(--seal);
    background: var(--bg-elev);
    font-weight: 600;
  }}

  .para-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 28px;
    align-items: start;
  }}
  .col-en p {{
    margin: 0;
    font-family: var(--font-en);
    font-size: var(--text-size);
    line-height: var(--line-en);
    text-align: left;
  }}
  .col-zh p {{
    margin: 0;
    font-family: var(--font-zh);
    font-size: var(--text-size);
    line-height: var(--line-zh);
    text-align: justify;
  }}

  html[data-layout="interlinear"] .para-grid {{
    grid-template-columns: 1fr;
    gap: 10px;
  }}
  html[data-layout="interlinear"] .col-en {{
    color: var(--ink-muted);
    padding-left: 10px;
    border-left: 2px solid var(--border);
  }}
  html[data-layout="en-only"] .para-grid {{ grid-template-columns: 1fr; }}
  html[data-layout="en-only"] .col-zh {{ display: none; }}
  html[data-layout="zh-only"] .para-grid {{ grid-template-columns: 1fr; }}
  html[data-layout="zh-only"] .col-en {{ display: none; }}

  mark.anno-ref {{
    background: transparent;
    color: inherit;
    border-bottom: 1.5px dashed var(--seal);
    padding: 0 1px;
    border-radius: 2px;
    cursor: pointer;
    transition: background .15s, color .15s;
  }}
{cat_mark_css}

  mark.anno-ref:hover,
  mark.anno-ref.active {{ background: var(--seal-soft); }}
  mark.anno-ref .anno-badge {{
    font-family: var(--font-ui);
    font-size: 10px;
    font-weight: 700;
    color: var(--seal);
    margin-left: 2px;
    vertical-align: super;
    line-height: 0;
  }}
  .orig-note-ref {{
    font-size: .65em;
    vertical-align: super;
    color: var(--cat-original_note);
    margin-left: 1px;
  }}
  html[data-highlights="off"] mark.anno-ref {{ border-bottom-color: transparent; }}
  html[data-highlights="off"] mark.anno-ref .anno-badge {{ display: none; }}

  .sidebar {{
    position: sticky;
    top: 70px;
    max-height: calc(100vh - 90px);
    display: flex;
    flex-direction: column;
    background: var(--bg-elev);
    border: 1px solid var(--border);
    border-radius: 12px;
    box-shadow: var(--shadow);
    overflow: hidden;
  }}
  .sidebar-head {{
    padding: 14px 16px 12px;
    border-bottom: 1px solid var(--border);
    background: var(--bg-subtle);
  }}
  .sidebar-title-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 10px;
  }}
  .sidebar-title {{
    font-family: var(--font-zh);
    font-size: 15.5px;
    font-weight: 700;
  }}
  .sidebar-nav {{
    display: flex;
    align-items: center;
    gap: 6px;
  }}
  .step-btn {{
    border: 1px solid var(--border);
    background: var(--bg-elev);
    color: var(--ink-muted);
    width: 22px;
    height: 22px;
    border-radius: 5px;
    cursor: pointer;
    font-size: 13px;
    line-height: 1;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }}
  .step-btn:hover {{
    border-color: var(--seal);
    color: var(--seal);
  }}
  .filter-bar {{
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
  }}
  .filter-chip {{
    border: 1px solid var(--border);
    background: var(--bg-elev);
    color: var(--ink-muted);
    font-size: 11.5px;
    padding: 3px 8px;
    border-radius: 999px;
    cursor: pointer;
    transition: all .15s;
  }}
  .filter-chip.active {{
    background: var(--seal);
    border-color: var(--seal);
    color: #fff;
  }}
  .sidebar-list {{
    padding: 14px 16px 20px;
    overflow-y: auto;
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }}
  .note-card {{
    background: var(--bg);
    border: 1px solid var(--border);
    border-radius: 9px;
    padding: 13px 14px;
    transition: border-color .18s, box-shadow .18s, transform .18s;
    cursor: pointer;
  }}
  .note-card:hover {{ border-color: var(--border-strong); }}
  .note-card.active {{
    border-color: var(--seal);
    box-shadow: 0 0 0 2px var(--seal-soft);
    background: var(--bg-elev);
  }}
  .note-card-head {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 6px;
  }}
  .note-badges-left {{
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
  }}
  .note-tag {{
    font-size: 11px;
    font-weight: 600;
    padding: 2px 7px;
    border-radius: 4px;
    color: #fff;
  }}
  .note-orig-badge {{
    font-size: 10.5px;
    color: var(--ink-muted);
    border: 1px solid var(--border);
    padding: 1px 6px;
    border-radius: 4px;
    background: var(--bg-elev);
  }}
  .note-loc {{
    font-size: 11.5px;
    color: var(--ink-faint);
    font-family: var(--font-en);
  }}
  .note-title {{
    font-family: var(--font-zh);
    font-size: 14.5px;
    font-weight: 700;
    margin: 0 0 6px;
    line-height: 1.4;
  }}
  .note-terms {{
    font-size: 12px;
    color: var(--ink-muted);
    background: var(--bg-subtle);
    padding: 5px 8px;
    border-radius: 5px;
    margin-bottom: 8px;
    font-family: var(--font-en);
    line-height: 1.45;
  }}
  .note-body {{
    font-size: 13.5px;
    line-height: 1.7;
    color: var(--ink);
  }}
  .note-body code {{
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 12px;
    background: var(--bg-subtle);
    padding: 1px 5px;
    border-radius: 3px;
  }}

  .afterword {{
    margin-top: 28px;
    background: var(--bg-elev);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 28px 32px;
    box-shadow: var(--shadow);
    scroll-margin-top: 76px;
  }}
  .afterword h2 {{
    font-family: var(--font-zh);
    font-size: 20px;
    margin: 0 0 14px;
    padding-bottom: 10px;
    border-bottom: 1px solid var(--border);
    color: var(--seal);
  }}
  .afterword h3 {{
    font-family: var(--font-zh);
    font-size: 16px;
    margin: 18px 0 8px;
  }}
  .afterword p, .afterword li {{
    font-size: 14.8px;
    line-height: 1.82;
    color: var(--ink);
  }}
  .afterword ul {{ padding-left: 20px; }}

  .inline-notes-slot {{ display: none; }}
  .sec-nav {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 16px;
  }}
  .sec-nav a {{
    text-decoration: none;
    font-size: 12.5px;
    color: var(--ink-muted);
    background: var(--bg);
    border: 1px solid var(--border);
    padding: 4px 10px;
    border-radius: 999px;
    transition: all .15s;
  }}
  .sec-nav a:hover {{
    border-color: var(--seal);
    color: var(--seal);
  }}

  @media (max-width: 1120px) {{
    .shell {{ grid-template-columns: 1fr; }}
    .sidebar {{ display: none; }}
    .inline-notes-slot {{ display: block; margin-top: 10px; }}
    .inline-notes-slot .note-card {{ margin-top: 8px; }}
  }}
  @media (max-width: 720px) {{
    .para-grid {{ grid-template-columns: 1fr; gap: 10px; }}
    .reader-flow, .cover-card, .afterword {{ padding: 18px 16px; }}
  }}
  @media print {{
    .topbar, .sidebar-head, .p-anno-pill {{ display: none !important; }}
    .shell {{ grid-template-columns: 1fr; padding: 0; }}
    .sidebar {{ position: static; max-height: none; margin-top: 24px; box-shadow: none; }}
    .cover-card, .reader-flow, .afterword {{ box-shadow: none; border-color: #ccc; }}
    body {{ background: #fff; color: #111; }}
  }}
</style>
</head>
<body>
<header class="topbar">
  <div class="topbar-inner">
    <div class="brand">
      <a class="brand-seal" href="#top" title="回到卷首">{seal_char}</a>
      <div>
        <div class="brand-title">{top_title}</div>
        <div class="brand-sub">{top_sub}</div>
      </div>
    </div>
    <div class="controls">
      <div class="btn-group" role="group" aria-label="版式切换">
        <button class="ctrl-btn active" data-set-layout="side-by-side">双栏对照</button>
        <button class="ctrl-btn" data-set-layout="interlinear">逐段交错</button>
        <button class="ctrl-btn" data-set-layout="en-only">{html.escape(orig_btn_label)}</button>
        <button class="ctrl-btn" data-set-layout="zh-only">{html.escape(trans_btn_label)}</button>
      </div>
      <div class="btn-group" role="group" aria-label="字号">
        <button class="ctrl-btn" data-set-size="sm">小</button>
        <button class="ctrl-btn active" data-set-size="md">中</button>
        <button class="ctrl-btn" data-set-size="lg">大</button>
      </div>
      <div class="btn-group" role="group" aria-label="批注与明暗">
        <button class="ctrl-btn active" id="toggle-highlights">批注标线</button>
        <button class="ctrl-btn" id="toggle-theme">灯下夜读</button>
      </div>
    </div>
  </div>
  <div class="progress-bar-wrap"><div class="progress-bar" id="progress-bar"></div></div>
</header>

<main class="shell" id="top">
  <div class="main-col">
    <section class="cover-card">
      <div class="cover-kicker">{kicker}</div>
      <h1 class="cover-zh">{zh_title}</h1>
      <h2 class="cover-en">{en_title}</h2>
      <div class="cover-meta">{meta_spans}</div>
      <div class="sec-nav">{"".join(sec_nav_links)}</div>
      <details class="preface-toggle" open>
        <summary>{html.escape(preface_title)}</summary>
        <div class="preface-body">
          {preface_html}
          {preface_cards_html}
        </div>
      </details>
    </section>

    <section class="reader-flow" id="reader-flow">
      {"".join(rows_html)}
    </section>

    {f'<section class="afterword" id="afterword">{afterword_html}</section>' if afterword_html else ''}
  </div>

  <aside class="sidebar" aria-label="笺注栏">
    <div class="sidebar-head">
      <div class="sidebar-title-row">
        <span class="sidebar-title">笺注与科普</span>
        <div class="sidebar-nav">
          <span class="note-loc" id="anno-count-label">共 {len(annos)} 条</span>
          <button class="step-btn" id="prev-anno" title="上一条批注 ([)">‹</button>
          <button class="step-btn" id="next-anno" title="下一条批注 (])">›</button>
        </div>
      </div>
      <div class="filter-bar" id="filter-bar">{"".join(filter_chips)}</div>
    </div>
    <div class="sidebar-list" id="sidebar-list"></div>
  </aside>
</main>

<script>
const ANNOS = {annos_json};
const ANNO_MAP = Object.fromEntries(ANNOS.map(a => [a.id, a]));
const ORIG_LABEL = {orig_label_json};
const TRANS_LABEL = {trans_label_json};

let activeCat = "all";
let activeAnnoId = null;

const sidebarList = document.getElementById("sidebar-list");
const annoCountLabel = document.getElementById("anno-count-label");

function getFilteredAnnos() {{
  return activeCat === "all" ? ANNOS : ANNOS.filter(a => a.cat === activeCat);
}}

function renderNoteCardHTML(a) {{
  const origBadge = a.orig_note ? `<span class="note-orig-badge">${{a.orig_note}}</span>` : "";
  return `
    <div class="note-card${{activeAnnoId === a.id ? ' active' : ''}}" data-anno-card="${{a.id}}" data-p="${{a.p}}">
      <div class="note-card-head">
        <div class="note-badges-left">
          <span class="note-tag" style="background:${{a.cat_color}}">${{a.num}} · ${{a.cat_label}}</span>
          ${{origBadge}}
        </div>
        <span class="note-loc">§${{String(a.p).padStart(2, '0')}}</span>
      </div>
      <h4 class="note-title">${{a.title}}</h4>
      <div class="note-terms">
        <div><strong>${{ORIG_LABEL}}:</strong> ${{a.en_term || ''}}</div>
        <div><strong>${{TRANS_LABEL}}:</strong> ${{a.zh_term || ''}}</div>
      </div>
      <div class="note-body">${{a.body}}</div>
    </div>
  `;
}}

function renderSidebar() {{
  const filtered = getFilteredAnnos();
  annoCountLabel.textContent = `显示 ${{filtered.length}} / ${{ANNOS.length}} 条`;
  sidebarList.innerHTML = filtered.map(a => renderNoteCardHTML(a)).join("");
  sidebarList.querySelectorAll("[data-anno-card]").forEach(card => {{
    card.addEventListener("click", () => {{
      const id = card.getAttribute("data-anno-card");
      const p = card.getAttribute("data-p");
      activateAnnotation(id, true);
      const row = document.getElementById(`p-${{p}}`);
      if (row) row.scrollIntoView({{ behavior: "smooth", block: "center" }});
    }});
  }});
}}

function clearActiveAnnotation() {{
  activeAnnoId = null;
  document.querySelectorAll("mark.anno-ref, .p-anno-pill, #sidebar-list .note-card").forEach(el => el.classList.remove("active"));
  document.querySelectorAll(".para-row").forEach(r => r.classList.remove("is-active"));
  document.querySelectorAll(".inline-notes-slot").forEach(slot => {{
    slot.innerHTML = "";
    slot.removeAttribute("data-open-id");
  }});
}}

function activateAnnotation(id, fromSidebar = false) {{
  activeAnnoId = id;
  const anno = ANNO_MAP[id];
  if (!anno) return;

  document.querySelectorAll("mark.anno-ref").forEach(m => {{
    m.classList.toggle("active", m.getAttribute("data-anno") === id);
  }});
  document.querySelectorAll(".para-row").forEach(r => {{
    r.classList.toggle("is-active", Number(r.getAttribute("data-p")) === anno.p);
  }});
  document.querySelectorAll(".p-anno-pill").forEach(pill => {{
    pill.classList.toggle("active", pill.getAttribute("data-anno") === id);
  }});

  if (activeCat !== "all" && anno.cat !== activeCat) {{
    activeCat = "all";
    document.querySelectorAll(".filter-chip").forEach(c => {{
      c.classList.toggle("active", c.getAttribute("data-cat") === "all");
    }});
    renderSidebar();
  }} else {{
    document.querySelectorAll("#sidebar-list .note-card").forEach(c => {{
      c.classList.toggle("active", c.getAttribute("data-anno-card") === id);
    }});
  }}

  if (!fromSidebar) {{
    const card = sidebarList.querySelector(`[data-anno-card="${{id}}"]`);
    if (card) card.scrollIntoView({{ behavior: "smooth", block: "nearest" }});
  }}

  document.querySelectorAll(".inline-notes-slot").forEach(slot => {{
    if (slot.id === `inline-slot-${{anno.p}}`) {{
      const isAlreadySame = slot.getAttribute("data-open-id") === id;
      if (isAlreadySame && !fromSidebar) {{
        slot.innerHTML = "";
        slot.removeAttribute("data-open-id");
      }} else {{
        slot.innerHTML = renderNoteCardHTML(anno);
        slot.setAttribute("data-open-id", id);
      }}
    }} else {{
      slot.innerHTML = "";
      slot.removeAttribute("data-open-id");
    }}
  }});
}}

function stepAnnotation(delta) {{
  const list = getFilteredAnnos();
  if (!list.length) return;
  let idx = list.findIndex(a => a.id === activeAnnoId);
  if (idx === -1) idx = delta > 0 ? 0 : list.length - 1;
  else idx = (idx + delta + list.length) % list.length;
  const target = list[idx];
  activateAnnotation(target.id, false);
  const row = document.getElementById(`p-${{target.p}}`);
  if (row) row.scrollIntoView({{ behavior: "smooth", block: "center" }});
}}

document.getElementById("prev-anno").addEventListener("click", () => stepAnnotation(-1));
document.getElementById("next-anno").addEventListener("click", () => stepAnnotation(1));

document.addEventListener("click", (e) => {{
  const mark = e.target.closest("mark.anno-ref");
  if (mark) {{ activateAnnotation(mark.getAttribute("data-anno")); return; }}
  const pill = e.target.closest(".p-anno-pill");
  if (pill) {{ activateAnnotation(pill.getAttribute("data-anno")); }}
}});

document.addEventListener("keydown", (e) => {{
  if (e.key === "Escape") {{ clearActiveAnnotation(); return; }}
  if (e.key === "[" && !e.metaKey && !e.ctrlKey) {{ stepAnnotation(-1); return; }}
  if (e.key === "]" && !e.metaKey && !e.ctrlKey) {{ stepAnnotation(1); return; }}
  if (e.key === "Enter" || e.key === " ") {{
    const mark = document.activeElement?.closest?.("mark.anno-ref");
    if (mark) {{ e.preventDefault(); activateAnnotation(mark.getAttribute("data-anno")); }}
  }}
}});

document.querySelectorAll(".filter-chip").forEach(chip => {{
  chip.addEventListener("click", () => {{
    activeCat = chip.getAttribute("data-cat");
    document.querySelectorAll(".filter-chip").forEach(c => c.classList.toggle("active", c === chip));
    renderSidebar();
  }});
}});

document.querySelectorAll("[data-set-layout]").forEach(btn => {{
  btn.addEventListener("click", () => {{
    document.documentElement.setAttribute("data-layout", btn.getAttribute("data-set-layout"));
    document.querySelectorAll("[data-set-layout]").forEach(b => b.classList.toggle("active", b === btn));
  }});
}});

document.querySelectorAll("[data-set-size]").forEach(btn => {{
  btn.addEventListener("click", () => {{
    document.documentElement.setAttribute("data-size", btn.getAttribute("data-set-size"));
    document.querySelectorAll("[data-set-size]").forEach(b => b.classList.toggle("active", b === btn));
  }});
}});

const hlBtn = document.getElementById("toggle-highlights");
hlBtn.addEventListener("click", () => {{
  const next = document.documentElement.getAttribute("data-highlights") === "on" ? "off" : "on";
  document.documentElement.setAttribute("data-highlights", next);
  hlBtn.classList.toggle("active", next === "on");
}});

const themeBtn = document.getElementById("toggle-theme");
themeBtn.addEventListener("click", () => {{
  const next = document.documentElement.getAttribute("data-theme") === "day" ? "night" : "day";
  document.documentElement.setAttribute("data-theme", next);
  themeBtn.classList.toggle("active", next === "night");
  themeBtn.textContent = next === "night" ? "素笺昼读" : "灯下夜读";
}});

const progressBar = document.getElementById("progress-bar");
window.addEventListener("scroll", () => {{
  const h = document.documentElement.scrollHeight - window.innerHeight;
  const pct = h > 0 ? Math.min(100, Math.max(0, (window.scrollY / h) * 100)) : 0;
  progressBar.style.width = pct.toFixed(1) + "%";
}}, {{ passive: true }});

renderSidebar();
</script>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description="Build annotated bilingual HTML reader.")
    parser.add_argument("--en", required=True, type=Path, help="JSON list of original-language paragraphs")
    parser.add_argument("--zh", required=True, type=Path, help="JSON list of translated-language paragraphs")
    parser.add_argument("--spec", required=True, type=Path, help="Commentary JSON spec")
    parser.add_argument("--out", required=True, type=Path, help="Output HTML file path")
    parser.add_argument(
        "--allow-unpaired",
        action="store_true",
        help="Allow annotations anchored in only one language (discouraged).",
    )
    args = parser.parse_args()

    en_paras = json.loads(args.en.read_text(encoding="utf-8"))
    zh_paras = json.loads(args.zh.read_text(encoding="utf-8"))
    spec = json.loads(args.spec.read_text(encoding="utf-8"))

    if args.out.is_symlink():
        raise ValueError(f"Refusing to write to symlink target: {args.out}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    rendered = build_html(en_paras, zh_paras, spec, allow_unpaired=args.allow_unpaired)
    args.out.write_text(rendered, encoding="utf-8")
    print(f"Built {args.out} ({len(rendered)} bytes, {len(en_paras)} paras, {len(spec.get('annotations', []))} annotations)")


if __name__ == "__main__":
    main()
