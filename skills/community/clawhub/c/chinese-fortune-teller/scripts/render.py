#!/usr/bin/env python3
"""Draw the chart, and the reading you wrote, as one self-contained HTML page (no scripts, no network)."""
import argparse
import base64
import json
from datetime import datetime
from html import escape
from pathlib import Path

from reading import build

# Luo Shu square, south on top.
BOARD = ("巽", "離", "坤", "震", "中", "兌", "艮", "坎", "乾")

LABELS = {
    "en": {"title": "Chinese Fortune Teller", "asked": "Question", "chart": "Chart", "reading": "Reading",
           "next": "Ask next", "pillars": "Four pillars", "year": "Year", "month": "Month", "day": "Day",
           "hour": "Hour", "board": "Nine palaces", "tap": "Tap a palace for its pattern notes.",
           "directions": "Directions", "direction": "Direction", "score": "Score", "signs": "Door · Star · Spirit",
           "notes": "Pattern notes", "none": "No pattern notes.", "waiting": "The reading is being written.",
           "hexagram": "Hexagrams", "base": "Now", "changed": "Becoming", "moving": "Moving line",
           "cycles": "Luck cycles", "ages": "Ages", "pillar": "Pillar", "stem": "Stem palace",
           "branch": "Branch palace", "path": "Nine-palace path", "yearly": "Year by year", "horse": "Horse star 馬星", "partner": "Partner", "copy": "Click to select, then paste into the chat.",
           "disclaimer": "For reflection and entertainment, not medical, legal or financial advice."},
    "zh": {"title": "奇門算命師", "asked": "提問", "chart": "命盤", "reading": "解讀", "next": "接著問",
           "pillars": "四柱", "year": "年柱", "month": "月柱", "day": "日柱", "hour": "時柱", "board": "九宮盤",
           "tap": "點按宮位查看格局註記。", "directions": "方位", "direction": "方位", "score": "評分",
           "signs": "門 · 星 · 神", "notes": "格局註記", "none": "沒有格局註記。", "waiting": "解讀撰寫中。",
           "hexagram": "卦象", "base": "本卦", "changed": "變卦", "moving": "動爻", "cycles": "大運流年", "ages": "歲數", "pillar": "干支", "stem": "天干宮", "branch": "地支宮",
           "path": "九宮行運", "yearly": "逐年對照", "horse": "馬星",
           "partner": "對方", "copy": "點按全選，再貼到對話中。", "disclaimer": "僅供反思和娛樂，並非醫療、法律或財務意見。",
           "N": "北", "NE": "東北", "E": "東", "SE": "東南", "S": "南", "SW": "西南", "W": "西", "NW": "西北",
           "Center": "中"},
}

CSS = """
:root{--bg:#12172a;--card:#1b2140;--line:#3a3f63;--ink:#edeff7;--muted:#b4b9d0;--jade:#b8e9d6;--amber:#f3c88f;--red:#ff9b9b}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,"PingFang TC","Noto Sans CJK TC",sans-serif;overflow-wrap:anywhere}
main{max-width:760px;margin:0 auto;padding:16px}
h1{font-size:1.7rem;line-height:1.2}h2{font-size:1.1rem;margin:28px 0 10px;color:var(--jade)}
.muted{color:var(--muted);font-size:.875rem}
.hero{display:block;width:100%;height:180px;object-fit:cover;border-radius:16px;margin-bottom:14px}
.steps{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;list-style:none;margin-top:16px}
.steps a{display:block;text-decoration:none;color:var(--muted);border-top:4px solid var(--line);padding-top:6px;font-size:.8rem}
.steps .done a{border-color:var(--jade);color:var(--ink)}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px;margin-bottom:10px}
.card h3{font-size:1rem;margin-bottom:6px}.card p+p,.card ul{margin-top:8px}.card ul{padding-left:20px}
.good{border-left:5px solid var(--jade)}.caution{border-left:5px solid var(--amber)}.avoid{border-left:5px solid var(--red)}
.pillars{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;text-align:center}
.pillars div{background:var(--card);border-radius:12px;padding:8px 2px}
.pillars b{display:block;font-size:1.5rem;color:var(--amber)}
.board{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}
.cell{background:var(--card);border:2px solid var(--line);border-radius:12px;padding:8px;min-height:108px}
.cell.good{border:2px solid var(--jade)}.cell.avoid{border:2px solid var(--red)}.cell.caution{border:2px solid var(--amber)}
.cell summary{list-style:none;cursor:pointer}.cell summary::-webkit-details-marker{display:none}
.door{display:block;font-size:1.3rem;color:var(--amber)}
.score{font-weight:700;color:var(--jade)}.avoid .score{color:var(--red)}
.cell p{font-size:.78rem;margin-top:6px;color:var(--muted)}
.centre{display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
table{width:100%;border-collapse:collapse;font-size:.875rem}
th,td{text-align:left;padding:7px 6px;border-bottom:1px solid var(--line);vertical-align:top}
.bar{height:6px;border-radius:3px;background:var(--jade);margin-top:3px}.avoid .bar{background:var(--red)}.caution .bar{background:var(--amber)}
pre{white-space:pre-wrap;font:inherit;font-size:.875rem}
.prompt{display:block;user-select:all;cursor:copy}
a:focus-visible,summary:focus-visible{outline:2px solid var(--amber);outline-offset:2px}
@media(max-width:420px){.door{font-size:1.05rem}.cell{padding:6px;font-size:.8rem}.pillars b{font-size:1.2rem}}
"""


def tone(palace: dict) -> str:
    """A high score never overrides a bad pattern: 極凶 is avoid; 四害, 逃走 and 妖嬌 are at most caution."""
    notes = " ".join(palace["patterns"])
    if "極凶" in notes:
        return "avoid"
    if palace["score"] <= 45 or palace.get("harms") or any(word in notes for word in ("入墓", "逃走", "妖嬌")):
        return "caution"
    return "good" if palace["score"] >= 70 else ""


def paragraphs(body: str) -> str:
    """Plain text to HTML: blank lines split paragraphs, lines starting with '- ' become bullets."""
    out = []
    for block in str(body).split("\n\n"):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        text = [escape(line) for line in lines if not line.startswith("- ")]
        items = [f"<li>{escape(line[2:])}</li>" for line in lines if line.startswith("- ")]
        out.append((f"<p>{'<br>'.join(text)}</p>" if text else "") + (f"<ul>{''.join(items)}</ul>" if items else ""))
    return "".join(out)


def art(name: str) -> str:
    """The card picture, embedded. Not every install ships docs/, so a missing file just means no picture."""
    path = Path(__file__).resolve().parent.parent / "docs" / f"card-{name}.jpg"
    if name not in ("today", "decision", "match", "dream") or not path.is_file():
        return ""
    return f'<img class="hero" alt="" src="data:image/jpeg;base64,{base64.b64encode(path.read_bytes()).decode()}">'


def pillars(chart: dict, t: dict) -> str:
    values = [part.split("〔")[1].split("〕")[0] for part in chart["bazi"].split("、")]
    cells = "".join(f'<div><span class="muted">{escape(t[k])}</span><b>{escape(v)}</b></div>'
                    for k, v in zip(("year", "month", "day", "hour"), values))
    return f'<div class="pillars">{cells}</div>'


def board(chart: dict, t: dict) -> str:
    palaces = {p["palace"]: p for p in chart["palace_scores"]}
    cells = []
    for name in BOARD:
        p = palaces[name]
        if name == "中":
            cells.append(f'<div class="cell centre">{escape(chart["pan_summary"])}</div>')
            continue
        extra = p["harms"] + ([t["horse"]] if p["horse"] else [])
        notes = "".join(f"<p>{escape(n)}</p>" for n in extra + p["patterns"]) or f"<p>{escape(t['none'])}</p>"
        flag = " ⚠" if p["patterns"] or p["harms"] else ""
        cells.append(
            f'<details class="cell {tone(p)}"><summary><span class="muted">{escape(t.get(p["direction"], p["direction"]))}'
            f' {name}{flag}</span><span class="door">{escape(p["door"] or "")}</span>'
            f'{escape(p["star"] or "")} · {escape(p["god"] or "")}<br><span class="score">{p["score"]}</span>'
            f"</summary>{notes}</details>")
    return f'<div class="board">{"".join(cells)}</div><p class="muted">{escape(t["tap"])}</p>'


def table(chart: dict, t: dict) -> str:
    rows = []
    for p in sorted(chart["palace_scores"], key=lambda p: (tone(p) == "avoid", -p["score"])):
        if p["palace"] == "中":
            continue
        signs = " · ".join(escape(p[k] or "") for k in ("door", "star", "god"))
        notes = "; ".join(escape(n.split(":")[0]) for n in p["harms"] + p["patterns"])
        rows.append(
            f'<tr class="{tone(p)}"><td>{escape(t.get(p["direction"], p["direction"]))} {p["palace"]}</td>'
            f'<td>{p["score"]}<div class="bar" style="width:{int(p["score"])}%"></div></td>'
            f"<td>{signs}</td><td>{notes}</td></tr>")
    head = "".join(f'<th scope="col">{escape(t[k])}</th>' for k in ("direction", "score", "signs", "notes"))
    return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table>"


def cycles(chart: dict, t: dict) -> str:
    """The 月柱大運 palaces, with the nine-palace path beside them."""
    def cell(palace: str, harms: list) -> str:
        return f"<td>{palace}{' ⚠' if harms else ''}<br><span class='muted'>{escape('; '.join(harms))}</span></td>"

    rows = "".join(
        f"<tr><td>{c['ages']}<br><span class='muted'>{c['years']}</span></td><td>{c['pillar']}</td>"
        f"{cell(c['stem_palace'], c['stem_harms'])}{cell(c['branch_palace'], c['branch_harms'])}"
        f"{cell(c['path_palace'], c['path_harms'])}</tr>" for c in chart["luck_pillars"])
    head = "".join(f'<th scope="col">{escape(t[k])}</th>' for k in ("ages", "pillar", "stem", "branch", "path"))
    return (f"<table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>"
            f'<details class="card"><summary>{escape(t["yearly"])}</summary><pre>{escape(chart["year_mapping"])}</pre></details>')


def page(chart: dict, reading: dict, lang: str, partner: dict | None = None) -> str:
    t = {**LABELS["zh" if lang.startswith("zh") else "en"], **reading.get("labels", {})}
    cards = "".join(
        f'<article class="card {escape(str(c.get("tone", "")))}"><h3>{escape(str(c.get("title", "")))}</h3>'
        f'{paragraphs(c.get("body", ""))}</article>' for c in reading.get("cards", []))
    prompts = "".join(f'<span class="card prompt" tabindex="0">{escape(str(q))}</span>' for q in reading.get("next", []))
    question = reading.get("question")
    done = (bool(question), True, bool(cards), bool(prompts))
    steps = "".join(
        f'<li class="{"done" if ok else ""}"><a href="#{key}">{i}. {escape(t[key])}</a></li>'
        for i, (key, ok) in enumerate(zip(("asked", "chart", "reading", "next"), done), 1))

    def section(anchor: str, heading: str, body: str) -> str:
        return f'<section id="{anchor}"><h2>{escape(t[heading])}</h2>{body}</section>'

    parts = [
        art(reading.get("art", "")),
        f"<h1>{escape(str(reading.get('title') or t['title']))}</h1>",
        f'<p class="muted">{escape(chart["time"])} · {escape(chart["pan_summary"])}</p>',
        f"<nav><ol class='steps'>{steps}</ol></nav>",
        section("asked", "asked", f'<div class="card">{escape(str(question))}</div>') if question else "",
        section("chart", "pillars", pillars(chart, t)),
        section("palaces", "board", board(chart, t)),
        section("reading", "reading", cards or f'<p class="muted">{escape(t["waiting"])}</p>'),
    ]
    if partner:
        parts.append(section("partner", "partner", pillars(partner, t) + board(partner, t)))
    if reading.get("art") == "dream":
        h = chart["hexagrams"]
        rows = "".join(f"<p><b>{escape(t[label])}</b> {escape(str(h[key]))}</p>" for label, key in
                       (("base", "base_hexagram"), ("changed", "changed_hexagram"), ("moving", "moving_yao")))
        parts.append(section("hexagram", "hexagram", f'<div class="card">{rows}</div>'))
    parts.append(section("directions", "directions", table(chart, t)))
    if chart.get("year_mapping"):
        parts.append(section("cycles", "cycles", cycles(chart, t)))
    if prompts:
        parts.append(section("next", "next", f'<p class="muted">{escape(t["copy"])}</p>{prompts}'))
    parts.append(f'<p class="muted">{escape(t["disclaimer"])}</p>')
    return (f'<!doctype html><html lang="{escape(lang)}"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; '
            'img-src data:">'
            f"<title>{escape(str(reading.get('title') or t['title']))}</title><style>{CSS}</style></head>"
            f"<body><main>{''.join(parts)}</main></body></html>")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, help="Where to write the HTML page.")
    parser.add_argument("--at", help='"YYYY-MM-DD HH:MM", the same moment or birth time you read. Default: now.')
    parser.add_argument("--gender", choices=("male", "female"), help="Adds the luck cycles.")
    parser.add_argument("--partner-at", help="Compatibility: the other person's birth date and time.")
    parser.add_argument("--reading", help="JSON file with your reading. Leave out to show the chart alone.")
    parser.add_argument("--lang", help="Language tag such as en, zh-TW or ja. Default: the reading's, else en.")
    args = parser.parse_args()
    try:
        reading = json.loads(Path(args.reading).read_text(encoding="utf-8")) if args.reading else {}
        at = datetime.strptime(args.at, "%Y-%m-%d %H:%M") if args.at else datetime.now()
        partner_at = args.partner_at and datetime.strptime(args.partner_at, "%Y-%m-%d %H:%M")
    except (OSError, ValueError) as error:
        parser.error(str(error))
    lang = args.lang or reading.get("lang") or "en"
    engine_lang = "zh" if lang.startswith("zh") else "en"
    partner = build(partner_at, None, engine_lang) if partner_at else None
    Path(args.out).write_text(page(build(at, args.gender, engine_lang), reading, lang, partner), encoding="utf-8")
    print(Path(args.out).resolve())


if __name__ == "__main__":
    main()
