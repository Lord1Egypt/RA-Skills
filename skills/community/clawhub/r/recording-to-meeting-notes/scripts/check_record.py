#!/usr/bin/env python3
"""Check a finished record before handing it over.

  check_record.py record.html --blueprint record-work/blueprint.md \
      --transcript record-work/transcript.json --assets record-work/assets/manifest.json \
      [--manuscript record-work/manuscript.md]

Works on the assembled record.html or on record.fragment.html. No model calls, string and tag
checks only, so it is cheap to run after every change.

要修 (must fix, exit code 1):
  - a blueprint chapter has no matching <h2> (matched by start time within 90 s, or by title)
  - a timestamp is later than the end of the recording
  - the page ends before </article>, a <svg> is left open, or many tags are unbalanced
  - an {{asset:…}} id that is not in manifest.json
  - something still loads from the network (remote src, url(), @import)
  - less than 70% of the manuscript's sentences made it onto the page
看一下 (have a look):
  - chapters in a different order than the blueprint
  - the last part of the recording is never referenced
  - charts without viewBox or <title>, a few unbalanced tags
  - photos from manifest.json that are not used
  - no data-mood, no stated direction, no colour overrides
  - how many things are still marked 待確認
Only the Python 3 standard library is required.
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import re
import sys
from pathlib import Path

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr", "param"}
TIME = re.compile(r"(?:(\d{1,2}):)?(\d{1,2}):(\d{2})")
MOODS = {"broadsheet", "nocturne", "lecture", "reading-room"}
TS_SPAN = re.compile(r"<span\b[^>]*class=[\"'][^\"']*\bts\b[^\"']*[\"'][^>]*>([\s\S]*?)</span>", re.I)


def clock(m: re.Match) -> int:
    return int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3))


def fmt(s: float) -> str:
    t = max(0, round(s))
    return f"{t // 3600}:{(t % 3600) // 60:02d}:{t % 60:02d}"


def text_of(h: str) -> str:
    h = re.sub(r"<(script|style)\b[\s\S]*?</\1>", " ", h, flags=re.I)
    return html.unescape(re.sub(r"<[^>]+>", " ", h))


def norm(s: str) -> str:
    return re.sub(r"[^\w]", "", s.lower())


def bigrams(s: str) -> set[str]:
    t = norm(s)
    return {t[i:i + 2] for i in range(len(t) - 1)}


def jaccard(a: str, b: str) -> float:
    x, y = bigrams(a), bigrams(b)
    if not x or not y:
        return 0.0
    n = len(x & y)
    return n / (len(x) + len(y) - n)


def blueprint_chapters(md: str) -> list[dict]:
    out = []
    pat = re.compile(r"^###\s+(.+?)\s*[｜|]\s*(?:(\d{1,2}):)?(\d{1,2}):(\d{2})\s*[–—-]\s*(?:(\d{1,2}):)?(\d{1,2}):(\d{2})\s*$")
    for line in md.split("\n"):
        m = pat.match(line.strip())
        if m:
            g = m.groups()
            out.append({"title": g[0].strip(),
                        "start": int(g[1] or 0) * 3600 + int(g[2]) * 60 + int(g[3]),
                        "end": int(g[4] or 0) * 3600 + int(g[5]) * 60 + int(g[6])})
    return out


def sections(article: str) -> list[dict]:
    heads = list(re.finditer(r"<h2\b[^>]*>([\s\S]*?)</h2>", article, re.I))
    out = []
    for i, h in enumerate(heads):
        at = h.start()
        kicker = article.rfind("ink-kicker", 0, at)
        frm = kicker if kicker >= 0 and at - kicker < 400 else at
        to = heads[i + 1].start() if i + 1 < len(heads) else len(article)
        ts = TS_SPAN.search(article[frm:to])
        t = TIME.search(ts.group(1)) if ts else None
        out.append({"title": text_of(h.group(1)).strip(), "start": clock(t) if t else None})
    return out


def tag_balance(h: str) -> tuple[int, int, list[str]]:
    body = re.sub(r"<!--[\s\S]*?-->", "", h)
    body = re.sub(r"<(script|style)\b[\s\S]*?</\1>", "", body, flags=re.I)
    stack: list[str] = []
    imbalance = 0
    for m in re.finditer(r"<(/?)([a-zA-Z][\w:-]*)\b[^>]*?(/?)>", body):
        name = m.group(2).lower()
        if m.group(3) == "/" or name in VOID:
            continue
        if not m.group(1):
            stack.append(name)
            continue
        if name not in stack:
            imbalance += 1
            continue
        idx = len(stack) - 1 - stack[::-1].index(name)
        imbalance += len(stack) - 1 - idx
        del stack[idx:]
    imbalance += len(stack)
    svgs = re.findall(r"<svg\b[\s\S]*?(?:</svg>|$)", body, flags=re.I)
    unclosed = max(0, len(re.findall(r"<svg\b", body, re.I)) - len(re.findall(r"</svg>", body, re.I)))
    return imbalance, unclosed, svgs


def prose_coverage(manuscript: str, article: str) -> float | None:
    prose = re.sub(r"<design_notes>[\s\S]*?</design_notes>", "", manuscript)
    prose = "\n".join(l for l in prose.split("\n") if l.strip() and not l.lstrip().startswith("#"))
    sents = [norm(s) for s in re.split(r"(?<=[。！？!?；;])|\n", prose)]
    sents = [s for s in sents if len(s) >= 12]
    if not sents:
        return None
    art = norm(text_of(article))
    have = {art[i:i + 8] for i in range(len(art) - 7)}
    total = covered = 0
    for s in sents:
        grams = [s[i:i + 8] for i in range(0, len(s) - 7, 2)]
        total += len(s)
        if grams and sum(g in have for g in grams) / len(grams) >= 0.6:
            covered += len(s)
    return covered / total if total else None


def duration_seconds(args) -> float | None:
    if args.duration:
        m = TIME.fullmatch(args.duration.strip())
        return clock(m) if m else None
    if args.transcript:
        data = json.loads(Path(args.transcript).read_text(encoding="utf-8"))
        ms = data.get("durationMs") or max((s.get("endMs", 0) for s in data.get("segments", [])), default=0)
        return ms / 1000 if ms else None
    return None


def main() -> None:
    ap = argparse.ArgumentParser(description="交件前檢查紀錄：漏章、時間戳、圖表、圖片、外部資源、撰稿內容有沒有放進版面。")
    ap.add_argument("record", help="record.html 或 record.fragment.html")
    ap.add_argument("--blueprint", help="blueprint.md（章節計畫用 ### 章名｜起–迄）")
    ap.add_argument("--transcript", help="transcript.json，用來知道錄音長度")
    ap.add_argument("--duration", help="錄音長度 H:MM:SS（沒有 transcript.json 時用）")
    ap.add_argument("--assets", help="manifest.json")
    ap.add_argument("--manuscript", help="manuscript.md，檢查撰稿內容有多少放進版面")
    args = ap.parse_args()

    src = Path(args.record).read_text(encoding="utf-8")
    must: list[str] = []
    look: list[str] = []
    info: list[str] = []

    body = re.sub(r"<(style|script|record-style|record-meta)\b[\s\S]*?</\1>", "", src, flags=re.I)
    m = re.search(r"<article\b[\s\S]*", body, re.I)
    if not m:
        print("要修：找不到 <article>。")
        sys.exit(1)
    article = m.group(0)
    if not re.search(r"</article>", article, re.I):
        must.append("頁面在 </article> 之前就結束了，後面的內容可能沒寫完。")
    article = re.split(r"</article>", article, flags=re.I)[0] + "</article>"
    styles = [s for s in re.findall(r"<(?:style|record-style)\b[^>]*>([\s\S]*?)</(?:style|record-style)>", src, re.I)
              if "base stylesheet for recording-to-meeting-notes" not in s]
    record_style = "\n".join(styles)

    # assets
    manifest = json.loads(Path(args.assets).read_text(encoding="utf-8")) if args.assets else {"assets": []}
    ids = {a["id"] for a in manifest.get("assets", [])}
    refs = set(re.findall(r"\{\{asset:([A-Za-z0-9_-]{1,40})\}\}", article))
    unknown = sorted(refs - ids) if args.assets else []
    if unknown:
        must.append(f"用了 manifest.json 裡沒有的圖片 id：{', '.join(unknown)}")
    used = set(refs)
    for a in manifest.get("assets", []):  # an assembled page has data URIs, match by content
        f = Path(args.assets).parent / a.get("file", "") if args.assets and a.get("file") else None
        if f and f.is_file():
            full = base64.b64encode(f.read_bytes()).decode()
            mid = len(full) // 2 - (len(full) // 2) % 4
            probe = full[mid:mid + 120]
            if probe and probe in src:
                used.add(a["id"])
    photos = [a["id"] for a in manifest.get("assets", []) if a.get("kind") == "photo"]
    unused = [p for p in photos if p not in used]
    if photos and len(unused) == len(photos):
        look.append(f"{len(photos)} 張現場照片一張都沒用到。")
    elif unused:
        look.append(f"{len(unused)} 張照片沒用到：{', '.join(unused)}")

    # remote resources
    remote = re.findall(r"\b(?:src|poster|srcset)\s*=\s*['\"]\s*(?:https?:)?//[^'\"]+", article, re.I)
    remote += [u for u in re.findall(r"url\(\s*['\"]?\s*((?:https?:)?//[^)'\"]+)", record_style + article, re.I)]
    remote += re.findall(r"@import[^;]+;", record_style, re.I)
    remote += re.findall(r"<(?:iframe|object|embed)\b", article, re.I)
    if remote:
        must.append(f"還有 {len(remote)} 個會從網路載入的資源，離線打不開，例如 {str(remote[0])[:80]}")

    # chapters and timestamps
    secs = sections(article)
    chapters = blueprint_chapters(Path(args.blueprint).read_text(encoding="utf-8")) if args.blueprint else []
    if args.blueprint and not chapters:
        look.append("blueprint.md 裡找不到 `### 章名｜起–迄` 格式的章節，漏章檢查沒有做。")
    matched: list[int] = []
    for ch in chapters:
        idx = next((i for i, s in enumerate(secs)
                    if (s["start"] is not None and abs(s["start"] - ch["start"]) <= 90) or jaccard(s["title"], ch["title"]) >= 0.5), None)
        if idx is None:
            must.append(f"少了一章：「{ch['title']}」（{fmt(ch['start'])}–{fmt(ch['end'])}）")
        else:
            matched.append(idx)
    if any(b < a for a, b in zip(matched, matched[1:])):
        look.append("章節順序和藍圖不一樣。")

    end = duration_seconds(args)
    times = [clock(t) for span in TS_SPAN.findall(article) for t in TIME.finditer(span)]
    if end:
        past = [t for t in times if t > end + 60]
        if past:
            must.append(f"{len(past)} 個時間戳超過錄音長度（{fmt(end)}），例如 {fmt(past[0])}")
        ok = [t for t in times if t <= end + 60]
        if ok and end - max(ok) > max(180, end / 10):
            look.append(f"錄音最後 {round((end - max(ok)) / 60)} 分鐘在紀錄裡沒有任何時間戳，確認結尾那段有沒有寫到。")
    elif times:
        info.append("沒有給 --transcript 或 --duration，時間戳是否超過錄音長度沒有檢查。")

    # structure
    imbalance, unclosed, svgs = tag_balance(article)
    if unclosed:
        must.append(f"{unclosed} 個 <svg> 圖表沒有關閉。")
    if imbalance > 5:
        must.append(f"{imbalance} 個 HTML 標籤沒有成對。")
    elif imbalance:
        look.append(f"{imbalance} 個 HTML 標籤沒有成對。")
    no_view = sum(1 for s in svgs if not re.search(r"<svg\b[^>]*\bviewBox=", s, re.I))
    no_title = sum(1 for s in svgs if not re.search(r"<title\b", s, re.I))
    if no_view:
        look.append(f"{no_view} 張圖表沒有 viewBox，手機上可能縮放不對。")
    if no_title:
        look.append(f"{no_title} 張圖表沒有 <title>，讀屏軟體讀不到圖在說什麼。")

    # manuscript
    if args.manuscript:
        man = Path(args.manuscript).read_text(encoding="utf-8")
        cov = prose_coverage(man, article)
        if cov is not None and cov < 0.7:
            must.append(f"撰稿內容只有 {cov:.0%} 放進版面，可能被刪減或改寫成摘要。")
        elif cov is not None and cov < 0.85:
            look.append(f"撰稿內容有 {cov:.0%} 放進版面。")
        m_len = len(norm(man))
        if m_len:
            ratio = len(norm(text_of(article))) / m_len
            if ratio < 0.6 or ratio > 2.5:
                look.append(f"版面文字量是撰稿的 {ratio:.1f} 倍。")

    # art direction
    mood = re.search(r"<article\b[^>]*\bdata-mood=\"([a-z-]+)\"", article)
    ad = []
    if not mood:
        ad.append("沒有 data-mood")
    elif mood.group(1) not in MOODS:
        ad.append(f"data-mood=\"{mood.group(1)}\" 不是四種風格之一")
    if not re.search(r"/\*\s*direction:", record_style, re.I):
        ad.append("樣式開頭沒有 /* direction: … */ 說明設計方向")
    if not re.search(r":root\s*\{", record_style):
        ad.append("沒有覆寫任何顏色或版面變數")
    if ad:
        look.append("版面看起來沒有針對這場活動設計：" + "、".join(ad) + "。")

    marks = re.findall(r"<mark\b[^>]*class=\"[^\"]*\bunsure\b[^>]*>[\s\S]*?</mark>", article, re.I)
    rest = re.sub(r"<mark\b[^>]*class=\"[^\"]*\bunsure\b[^>]*>[\s\S]*?</mark>", "", article, flags=re.I)
    unsure = len(marks) + text_of(rest).count("待確認")
    if unsure:
        info.append(f"紀錄裡有 {unsure} 處標成待確認，交件時跟對方說一聲。")
    if not re.search(r"<h1\b", article, re.I):
        look.append("沒有 <h1> 標題。")

    info.insert(0, f"{len(secs)} 個章節" + (f"，對上藍圖 {len(matched)}／{len(chapters)} 章" if chapters else "") + f"，{len(svgs)} 張圖表")
    for label, items in (("要修", must), ("看一下", look), ("備註", info)):
        for it in items:
            print(f"{label}：{it}")
    if not must and not look:
        print("通過：沒有要修或要看的項目。")
    sys.exit(1 if must else 0)


if __name__ == "__main__":
    main()
