#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine/scaffold.py — brief → 内容模型草稿(0.75)。

把一份 brief(goal/content/tone + 可选 headline/lead/points/facts/assets/cta/price)
变成可直接渲染的 `aesthete.doc/1` 草稿:

- 文案:真实句子,无 lorem/占位;按钮是动词式(预约夜展/预约看样…);不道歉;
- 结构:按世界挑 section 组合(plates/table/essay/form/columns/prose/code/callout/
  kpis/logos/countdown/swatches),保证 wow 四闸(主视觉/签名交互/密度/模块)能过;
- 确定性:同一 brief 同一世界 → 字节级同一输出;
- 是草稿不是终稿:内容字段(goal/points/facts)越具体,草稿越能直接用。

用法:
  python engine/scaffold.py --brief engine/examples/brief-full.json --world nocturne --out doc.json
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from engine import microcopy as copylib  # noqa: E402
from engine.worlds import WORLDS  # noqa: E402

KIND = {
    "nocturne": "exhibit", "museum": "exhibit", "weave": "exhibit", "cinematic": "exhibit",
    "herbarium": "catalog", "grid": "catalog",
    "product": "product", "event": "event", "desk": "data",
    "longform": "longtext", "brandbook": "brand", "docs": "docs",
}
DEFAULT_ASSETS_FOR = {
    "nocturne": "assets/hokusai/", "museum": "assets/hokusai/", "cinematic": "assets/hokusai/",
    "event": "assets/hokusai/", "product": "assets/textile/", "herbarium": "assets/botanical/",
    "grid": "assets/arch/", "weave": "assets/textile/",
}


def _join(brief, key, sep="、"):
    v = brief.get(key) or []
    if isinstance(v, str):
        return v
    return sep.join(str(x) for x in v)


def _clean(world_key, brief):
    w = WORLDS[world_key]
    goal = str(brief.get("goal") or "一个页面").strip().rstrip("。")
    content = brief.get("content") or ["内容", "信息"]
    if isinstance(content, str):
        content = [content]
    content = [str(x) for x in content]
    tone = brief.get("tone") or ["克制"]
    if isinstance(tone, str):
        tone = [tone]
    tone = [str(x) for x in tone]
    headline = str(brief.get("headline") or goal)[:28]
    lead = str(brief.get("lead") or
               f"{goal}。{content[0]}与{content[-1]}放在同一页里，{tone[0]}是唯一语气。")
    cta = copylib.suggest_cta(brief)
    facts = brief.get("facts") or []
    points = [str(x) for x in (brief.get("points") or [])]
    assets = brief.get("assets") or []
    return {"w": w, "goal": goal, "content": content, "tone": tone,
            "headline": headline, "lead": lead, "cta": cta,
            "facts": facts, "points": points, "assets": assets,
            "brief": brief}


def _paras(c):
    """确定性段落:优先 brief.points,否则由 goal/content/tone 生成。"""
    w = c["w"]
    out = list(c["points"]) if c["points"] else []
    base = [
        f"先把话说明白：「{c['goal']}」只解决一件事——让看的人在三十秒内知道这是什么、为谁做，以及现在该做什么，然后愿意往下读第二屏。",
        f"页面从{w.hero}起笔，按 { ' → '.join(w.layout[:3]) } 的顺序往下读。每一节只回答一个问题，不重复上一节，也不替下一节铺垫。",
        f"语气定在{ '、'.join(c['tone']) }：句子短于两行，形容词让位给具体的名词和数字；没有把握的话不说，没有出处的数字不写。",
        f"留白不是剩下的地方，是决定不放东西的地方。一屏只给一个强调——{c['cta']}——其余元素退到背景里，安静地完成自己的工作。",
        f"内容顺序按读者的问题排，不按模块排：先是什么，再是为什么可信，最后是怎么参与。多余的卡片、徽标与装饰一律删掉。",
        f"这页不是终点，而是一次可复用的约定：同样的语气与版式，下一次只换内容，不改骨架；读者读完应当能复述一句话。",
    ]
    for x in base:
        if x not in out:
            out.append(x)
    return out[:8]

def _meta(c):
    if c["facts"]:
        return [[str(k), str(v)] for k, v in c["facts"][:4]]
    return [["主题", c["content"][0]], ["语气", c["tone"][0]], ["年份", "2026"], ["状态", "开放"]]


def _assets(c):
    out = []
    for i, a in enumerate(c["assets"]):
        if isinstance(a, str):
            a = {"src": a, "title": f"图版 {i + 1:02d}"}
        out.append(a)
    return out


def _plates_section(c):
    items = []
    for i, a in enumerate(_assets(c)[:5]):
        items.append({
            "no": a.get("no", f"{i + 1:02d}"),
            "title": a.get("title", f"图版 {i + 1:02d}"),
            "meta": a.get("meta", "2026"),
            "src": a.get("src", ""),
            "alt": a.get("alt", a.get("title", "")),
            "caption": a.get("caption", a.get("title", "")),
        })
    return {"id": "plates", "kicker": "01 / Plates", "title": "图版",
            "lead": "先看图，再读字；点开可看大图。", "type": "plates", "items": items}


def _table_section(c, sid="index", title="索引", kicker="02 / Index"):
    if c["facts"]:
        rows = [[f"{i + 1:02d}", str(k), str(v), "2026"] for i, (k, v) in enumerate(c["facts"][:5])]
    else:
        rows = [[f"{i + 1:02d}", item, c["tone"][i % len(c["tone"])], "2026"]
                for i, item in enumerate(c["content"][:4])]
    return {"id": sid, "kicker": kicker, "title": title,
            "lead": "关键条目与出处如实列出，不按重要性排序。", "type": "table",
            "head": ["No.", "条目", "说明", "年份"], "rows": rows}


def _essay_section(c, sid="essay", title="手记"):
    paras = _paras(c)
    return {"id": sid, "kicker": "03 / Notes", "title": title, "type": "essay",
            "paras": paras[:4], "quote": f"「{c['headline']}。」",
            "side": f"{c['w'].name} / 2026\n四段文字说清立场，不重复上文。"}


def _form_section(c, sid="visit", title="预约"):
    return {"id": sid, "title": title, "lead": "填完即收到确认；现场凭姓名入场。",
            "type": "form", "submit": c["cta"],
            "fields": [
                {"name": "name", "label": "姓名", "type": "text",
                 "placeholder": "怎么称呼", "autocomplete": "name"},
                {"name": "email", "label": "邮箱", "type": "email",
                 "placeholder": "接收确认", "autocomplete": "email"},
                {"name": "slot", "label": "时段", "type": "select",
                 "options": ["第一场", "第二场", "第三场"]}]}


def _prose_section(c, sid="rules", title="用法", kicker="04 / Rules"):
    paras = _paras(c)
    return {"id": sid, "kicker": kicker, "title": title, "type": "prose", "paras": paras[:4]}


def _columns_section(c):
    paras = _paras(c)[4:8]
    return {"id": "body", "kicker": "02 / Body", "title": "分栏", "type": "columns",
            "paras": paras}


def _kpis_section(c):
    if c["facts"]:
        items = [{"label": str(k), "value": str(v), "note": "2026"} for k, v in c["facts"][:4]]
    else:
        items = [{"label": "条目", "value": "12", "note": "2026-12"},
                 {"label": "更新", "value": "24h", "note": "周期"},
                 {"label": "口径", "value": "公开", "note": "可复核"}]
    return {"id": "kpis", "title": "概览", "type": "kpis", "items": items}


def _logos_section(c, sid="logos", title="标志"):
    h = c["headline"][:10]
    names = [(h, "主字标 / 全大写"), (h[:4], "标题 / 缩写"), (c["content"][0], "场景 / 中文"),
             ("a.", "印章 / 句点"), ("AES", "小尺寸 / 三字母"), ("A—", "分隔符 / 破折号")]
    items = [{"name": n, "note": note} for n, note in names]
    return {"id": sid, "title": title, "lead": "只保留一个主字标，不叠加图形。",
            "type": "logos", "items": items}

def _swatches_section(w):
    p = w.palette
    items = [["纸" if _lum(p["bg"]) > 0.5 else "夜", p["bg"]],
             ["墨" if _lum(p["ink"]) < 0.5 else "字", p["ink"]],
             ["强调", p["accent"]], ["衍生一", "#C9CCD2"], ["衍生二", "#5F6670"]]
    return {"id": "color", "title": "色板", "lead": "三角色：底、字、一个强调。",
            "type": "swatches", "items": items}


def _lum(hexv):
    h = hexv.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _countdown_section(c):
    return {"id": "countdown", "title": "倒计时", "lead": "距离开场。", "type": "countdown",
            "items": [{"value": "03", "label": "天"}, {"value": "12", "label": "时"},
                      {"value": "45", "label": "分"}, {"value": "08", "label": "秒"}]}


def _code_section():
    return {"id": "example", "title": "最小示例", "type": "code", "lang": "bash",
            "code": "python engine/cli.py build --brief brief.json --world docs --out site/\n"
                    "python engine/cli.py scaffold --brief brief.json --world docs --out doc.json"}


def _callout_section(c):
    return {"id": "note", "title": "注意", "type": "callout", "callout_title": "先内容，后版式",
            "body": f"「{c['goal']}」先写清楚要说什么，再由世界决定怎么说；顺序反过来，页面就会长得一样。"}


def scaffold(brief, world_key):
    if world_key not in WORLDS:
        raise ValueError(f"未知世界 {world_key!r}")
    c = _clean(world_key, brief)
    w = c["w"]
    kind = KIND[world_key]
    doc = {"schema": "aesthete.doc/1", "world": world_key,
           "title": f"{c['headline']} — {w.name}", "kicker": f"{w.name} / {w.arch}",
           "h1": c["headline"], "lead": c["lead"]}
    if world_key in ("nocturne", "weave"):
        doc["vertical"] = True

    has_img = w.hero in ("image", "plate", "product")
    assets = _assets(c)
    if has_img and assets:
        doc["hero"] = {"image": assets[0]["src"], "alt": assets[0].get("alt", assets[0].get("title", "")),
                       "meta": _meta(c)}
    elif world_key in ("longform", "brandbook", "docs", "desk"):
        doc["h1"] = c["headline"]
        doc["kicker"] = f"{w.name} / {w.arch}"

    if kind == "exhibit":
        secs = []
        if assets:
            secs.append(_plates_section(c))
        secs.append(_table_section(c))
        secs.append(_essay_section(c))
        if world_key in ("nocturne", "museum"):
            secs.append(_form_section(c))
        else:
            secs.append(_prose_section(c, sid="note", title="说明", kicker="04 / Note"))
        doc["sections"] = secs
    elif kind == "catalog":
        secs = []
        if assets:
            secs.append(_plates_section(c))
        secs.append(_table_section(c))
        secs.append(_essay_section(c))
        secs.append(_prose_section(c, sid="method", title="方法", kicker="04 / Method"))
        doc["sections"] = secs
    elif kind == "product":
        secs = []
        if assets:
            secs.append(_plates_section(c))
        secs.append(_table_section(c, sid="spec", title="规格", kicker="02 / Spec"))
        secs.append(_form_section(c, sid="visit", title="预约看样"))
        doc["sections"] = secs
        doc["stickbar"] = {"price": str(brief.get("price") or "¥ 2,400"),
                           "note": "起 / 含税 · 运费到付", "cta": c["cta"], "href": "#visit"}
    elif kind == "event":
        secs = [_countdown_section(c), _table_section(c, sid="schedule", title="日程", kicker="02 / Schedule")]
        names = [c["content"][i % len(c["content"])] for i in range(6)]
        secs.append({"id": "speakers", "title": "讲者", "type": "logos",
                     "items": [{"name": n, "note": "讲者"} for n in names]})
        if assets:
            secs.append(_plates_section(c))
        secs.append(_form_section(c, sid="tickets", title="预约"))
        doc["sections"] = secs
    elif kind == "data":
        secs = [_kpis_section(c), _table_section(c, sid="table", title="数据表", kicker="02 / Table"),
                _essay_section(c, sid="note", title="说明")]
        doc["sections"] = secs
    elif kind == "longtext":
        doc["sections"] = [_essay_section(c, sid="lead", title="开篇"),
                           _columns_section(c),
                           _table_section(c, sid="chronology", title="年表", kicker="03 / Timeline")]
    elif kind == "brand":
        doc["sections"] = [
            _logos_section(c),
            _swatches_section(w),
            {"id": "type", "title": "字阶", "lead": "五档，不再增加。", "type": "table",
             "head": ["层级", "字号", "行高", "用途"],
             "rows": [["Display", "64", "1.0", "标题"], ["H1", "40", "1.05", "主标"],
                      ["H2", "26", "1.15", "章节"], ["Body", "15", "1.7", "正文"],
                      ["Meta", "12", "1.4", "图注"]]},
            _prose_section(c)]
    else:  # docs
        doc["sections"] = [
            {"id": "overview", "title": "概览", "type": "prose", "paras": _paras(c)[:4]},
            {"id": "guide", "title": "用法", "type": "prose", "paras": _paras(c)[4:8]},
            _table_section(c, sid="api", title="接口", kicker="02 / API"),
            _code_section(),
            _callout_section(c)]
    doc["footer"] = f"{w.name} / {c['headline']} · 2026 · 草稿:由 brief 生成,发布前请人工审内容"
    return doc


def copy_audit(doc):
    """对整份 doc 做微文案审计(排除 footer/code/src)。"""
    return copylib.audit_copy(copylib.walk_strings(doc))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brief", required=True)
    ap.add_argument("--world", required=True)
    ap.add_argument("--out")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    with open(a.brief, encoding="utf-8") as f:
        brief = json.load(f)
    doc = scaffold(brief, a.world)
    from engine import render as render_mod, wow as wow_mod
    errs = render_mod.validate(doc)
    w = wow_mod.check(doc)
    issues = copy_audit(doc)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
            f.write("\n")
    if a.json:
        print(json.dumps({"world": a.world, "valid": not errs, "wow": w,
                          "copy_issues": issues}, ensure_ascii=False, indent=1))
    else:
        print(f"scaffold {a.world}: valid={not errs} wow={w['pass']} "
              f"copy_issues={len(issues)} -> {a.out or '(stdout none)'}")
    if errs:
        print("ERR", errs, file=sys.stderr)
    return 0 if not errs and not [x for x in issues if x["sev"] == "P1"] else 1


if __name__ == "__main__":
    sys.exit(main())
