#!/usr/bin/env python3
"""Prepare a financial promotion for review: numbered segments, small-print marking, keyword flags,
triggered requirements, candidate evidence and exact-wording checks from the chosen checklist.

    python segment_doc.py ad.html --checklist references/checklists/<pack>.md [--out scan.json] [--segments segments.md]

Reads .txt, .md, .html/.htm, .eml, .docx (with footers and footnotes) and .pptx (with speaker notes). A segment
is a paragraph, heading, list item, table cell, slide text box or image alt text. Kinds: heading, body, small
(small or faint text, <small>/<sup>/<font size=1>, footnote or disclaimer classes, Word footers and footnotes,
lines starting with *, † or [^1]:, a plain-text signature block), hidden (display:none, visibility:hidden,
zero-size text, screen-reader-only), notes (speaker notes) and image_alt. Prominence matters: hidden and notes
are never seen by the customer.
Every flag is a prompt for review, not a finding. Standard library only.
"""
import argparse, email, html, json, os, re, sys, zipfile
from collections import Counter
from email import policy
from html.parser import HTMLParser
from xml.etree import ElementTree as ET

BLOCK = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "td", "th", "blockquote", "section", "article",
         "header", "footer", "caption", "figcaption", "dt", "dd", "button", "a", "span", "small", "label"}
HEAD = {"h1", "h2", "h3", "h4", "h5", "h6"}
SMALLCLS = re.compile(r"disclaimer|footnote|legal|fine-?print|small|terms|tcs|t-and-c|caption|text-(?:xs|2xs|3xs|\[(?:\d|1[01])px\])", re.I)
HIDECLS = re.compile(r"(?:^|\s)(?:sr-only|visually-hidden|screen-reader-text|hidden|d-none|invisible)(?:\s|$)", re.I)
HIDESTYLE = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden|mso-hide\s*:\s*all|(?<![-\w])(?:font-size|max-height)\s*:\s*0(?:px|pt|em)?\s*(?:;|$|!)", re.I)
SMALLSTYLE = re.compile(r"font-size\s*:\s*(\d+(?:\.\d+)?)\s*(px|pt|em|rem|%)", re.I)
FOOT = re.compile(r"^\s*(?:\*(?!\*)|†|‡|¹|²|³|\(\d\)|\[\d\]|\[\^[^\]]+\]:|footnote)")
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def tiny(m):
    v, u = float(m.group(1)), m.group(2).lower()
    return (u == "px" and v < 12) or (u == "pt" and v < 9) or (u in ("em", "rem") and v < 0.8) or (u == "%" and v < 80)


def faint(style):
    """Very light text colour (on a page with no dark background set): hard to read, so not prominent."""
    m = re.search(r"(?<![-\w])color\s*:\s*#([0-9a-f]{6}|[0-9a-f]{3})\b", style, re.I)
    if not m or re.search(r"background(?:-color)?\s*:\s*#(?:[0-3][0-9a-f]){3}\b", style, re.I):
        return False
    h = m.group(1) if len(m.group(1)) == 6 else "".join(c * 2 for c in m.group(1))
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.82


def css_small(html_text):
    """Class and id names that <style> rules give a small font size, e.g. .fine{font-size:9px}."""
    names = set()
    for sel, body in re.findall(r"([^{}]+)\{([^}]*)\}", " ".join(re.findall(r"(?is)<style[^>]*>(.*?)</style>", html_text))):
        m = SMALLSTYLE.search(body)
        if m and tiny(m):
            names.update(x.lower() for x in re.findall(r"[.#]([\w-]+)", sel))
    return names


class _HTML(HTMLParser):
    def __init__(self, small_names=()):
        super().__init__(convert_charrefs=True)
        self.segs, self.buf, self.stack, self.skip, self.small_names = [], [], [], 0, set(small_names)

    def _small(self, tag, a):
        if tag in ("small", "sup") or (tag == "font" and re.match(r"^\s*(?:[12]|-\d)\s*$", a.get("size", ""))):
            return True
        if faint(a.get("style", "")) or (tag == "font" and faint("color:" + a.get("color", ""))):
            return True
        names = (a.get("class", "") + " " + a.get("id", "")).lower()
        if SMALLCLS.search(names) or self.small_names & set(names.split()):
            return True
        m = SMALLSTYLE.search(a.get("style", ""))
        return bool(m and tiny(m))

    def flush(self):
        t = re.sub(r"\s+", " ", "".join(self.buf)).strip()
        if t:
            kind = next((k for k, _ in reversed(self.stack) if k in HEAD), None)
            small = [s for _, s in self.stack if s]
            self.segs.append({"text": t, "kind": "hidden" if "hidden" in small else "heading" if kind else "small" if small else "body"})
        self.buf = []

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag in ("script", "style", "head", "noscript"):
            self.skip += 1; return
        if tag == "img" and a.get("alt", "").strip():
            self.flush(); self.segs.append({"text": a["alt"].strip(), "kind": "image_alt"}); return
        if tag == "br":
            self.buf.append(" "); return
        small = "hidden" if HIDESTYLE.search(a.get("style", "")) or HIDECLS.search(a.get("class", "")) or "hidden" in a else self._small(tag, a)
        if (tag in BLOCK and tag not in ("a", "span", "small", "label")) or (small and not any(s for _, s in self.stack)):
            self.flush()
        if tag not in ("br", "img", "meta", "link", "input", "hr"):
            self.stack.append((tag, small))

    def handle_endtag(self, tag):
        if tag in ("script", "style", "head", "noscript"):
            self.skip = max(0, self.skip - 1); return
        if tag in BLOCK and tag not in ("a", "span", "small", "label"):
            self.flush()
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                if tag in ("small", "sup") or self.stack[i][1]:
                    self.flush()
                del self.stack[i:]; break

    def handle_data(self, d):
        if not self.skip:
            self.buf.append(d)


def from_html(s):
    p = _HTML(css_small(s)); p.feed(s); p.flush(); return p.segs


def from_text(s, md=False):
    segs = []
    s = s.replace("\r", "")
    sig = re.search(r"(?m)^-- ?$", s)  # plain-text signature block: below the sign-off, not prominent
    tail = s[sig.end():] if sig else ""
    s = s[:sig.start()] if sig else s
    for block in re.split(r"\n\s*\n", s) + [x for x in tail.split("\n") if x.strip()]:
        lines = [x.strip() for x in block.split("\n") if x.strip()]
        if not lines:
            continue
        if md and all(re.match(r"^(?:[-*+]|\d+[.)])\s+|^#{1,6}\s|^\|", x) for x in lines):
            items = lines
        else:
            items = [" ".join(lines)] if not md or not lines[0].startswith("#") else [lines[0], " ".join(lines[1:])]
        for t in items:
            if not t or re.fullmatch(r"\|?[\s:|-]+\|?", t):
                continue
            kind = "heading" if md and t.startswith("#") else "small" if FOOT.match(t) or re.search(r"</?small>", t) or (tail and t in tail) else "body"
            t = re.sub(r"</?small>|^#{1,6}\s+|^[-*+]\s+(?=\S)", "", t).strip() if md else t
            segs.append({"text": t, "kind": kind})
    return segs


def from_docx(path):
    with zipfile.ZipFile(path) as z:
        parts = [("word/document.xml", None)] + [(n, "small") for n in sorted(z.namelist())
                 if re.match(r"word/(?:footer\d*|footnotes|endnotes)\.xml$", n)] + [(n, None) for n in sorted(z.namelist()) if re.match(r"word/header\d*\.xml$", n)]
        roots = [(ET.fromstring(z.read(n)), k) for n, k in parts]
    paras, sizes = [], Counter()
    for p, where in ((p, k) for root, k in roots for p in root.iter(W + "p")):
        style = p.find(f"{W}pPr/{W}pStyle")
        style = style.get(W + "val", "") if style is not None else ""
        runs = []
        for r in p.iter(W + "r"):
            t = "".join(x.text or "" for x in r.iter(W + "t"))
            sz = r.find(f"{W}rPr/{W}sz")
            sz = int(sz.get(W + "val")) if sz is not None and sz.get(W + "val", "").isdigit() else None
            runs.append((t, sz)); sizes[sz] += len(t) if where is None else 0
        text = re.sub(r"\s+", " ", "".join(t for t, _ in runs)).strip()
        if text:
            paras.append((text, style, runs, where))
    body = max((s for s in sizes if s), key=lambda s: sizes[s], default=None)
    segs = []
    for text, style, runs, where in paras:
        rs = [s for t, s in runs if t.strip() and s]
        small = where == "small" or bool(body and rs and max(rs) < body * 0.85)
        kind = "heading" if re.match(r"(?i)heading|title", style) else "small" if small or FOOT.match(text) else "body"
        segs.append({"text": text, "kind": kind})
    return segs


def from_pptx(path):
    """Slides in order: titles (or 28pt+) are headings, text under 12pt is small, speaker notes are notes."""
    with zipfile.ZipFile(path) as z:
        num = lambda n: int(re.search(r"(\d+)\.xml$", n).group(1))
        slides = sorted((n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)), key=num)
        notes = {num(n): n for n in z.namelist() if re.match(r"ppt/notesSlides/notesSlide\d+\.xml$", n)}
        docs = [(ET.fromstring(z.read(n)), None, num(n)) for n in slides] + [(ET.fromstring(z.read(notes[k])), "notes", k) for k in sorted(notes)]
    items = []
    for root, where, k in docs:
        for sp in root.iter(P + "sp"):
            ph = sp.find(f".//{P}ph")
            title = ph is not None and ph.get("type", "") in ("title", "ctrTitle")
            if where and ph is not None and ph.get("type") in ("sldImg", "sldNum"):
                continue
            for para in sp.iter(A + "p"):
                t = re.sub(r"\s+", " ", "".join(x.text or "" for x in para.iter(A + "t"))).strip()
                szs = [int(r.get("sz")) for r in para.iter(A + "rPr") if (r.get("sz") or "").isdigit()]
                if t:
                    items.append((t, max(szs) if szs else None, title, where, k))
    return [{"text": t, "kind": "notes" if where else "heading" if title or (sz and sz >= 2800) else "small" if sz and sz < 1200 else "body",
             "slide": k} for t, sz, title, where, k in items]


def from_eml(path):
    msg = email.message_from_binary_file(open(path, "rb"), policy=policy.default)
    segs = [{"text": f"Subject: {msg['subject']}", "kind": "heading"}] if msg["subject"] else []
    part = msg.get_body(preferencelist=("html", "plain"))
    if part is None:
        return segs
    c = part.get_content()
    return segs + (from_html(c) if part.get_content_type() == "text/html" else from_text(c))


def load(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".docx":
        return from_docx(path)
    if ext == ".pptx":
        return from_pptx(path)
    if ext in (".pdf", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".doc", ".ppt"):
        sys.exit(f"{ext} can't be read directly: transcribe or extract the text into a .md file, one paragraph per block, "
                 "keeping footnotes separate and marking small print with <small>...</small> (see SKILL.md)")
    if ext == ".eml":
        return from_eml(path)
    s = open(path, encoding="utf-8", errors="replace").read()
    if ext in (".html", ".htm") or re.search(r"<(?:html|body|p|div)\b", s[:2000], re.I):
        return from_html(s)
    return from_text(s, md=ext in (".md", ".markdown"))


def norm(s):
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace(" ", " ")
    return re.sub(r"\s+", " ", s).strip().lower()


def load_checklist(path):
    txt = open(path, encoding="utf-8").read()
    ck = {"meta": dict(re.findall(r"^(id|outputs|applies_to):[ \t]*(.+?)[ \t]*$", txt, re.M)),
          "cats": [], "reqs": [], "prominent": [], "hints": [], "evidence": [], "triggers": [], "exact": []}
    sec, fence = "", False
    for ln in txt.splitlines():
        if ln.startswith("## "):
            sec, fence = ln[3:].strip().lower(), False; continue
        if ln.startswith("```"):
            fence = not fence; continue
        m = re.match(r"^\|\s*`([a-z0-9_]+)`\s*\|", ln)
        if m and not fence:
            if sec.startswith("must not"):
                ck["cats"].append(m.group(1))
            elif sec.startswith("must include"):
                ck["reqs"].append(m.group(1))
                if re.search(r"\|\s*prominent\s*\|?\s*$", ln, re.I):
                    ck["prominent"].append(m.group(1))
            continue
        if not fence or " | " not in ln:
            continue
        kind = next((k for k in ("keyword", "evidence", "trigger", "exact") if sec.startswith(k)), None)
        if not kind:
            continue
        parts = [x.strip() for x in ln.split(" | ", 2 if kind == "keyword" else 1)]
        if kind == "exact":
            if len(parts) == 2:
                ck["exact"].append((parts[0], parts[1]))
            continue
        try:
            rx = re.compile(parts[-1], re.I)
        except re.error as e:
            sys.exit(f"Bad regex in checklist line '{ln}': {e}")
        if kind == "keyword" and len(parts) == 3 and parts[1] in ("high", "medium", "low"):
            ck["hints"].append((parts[0], parts[1], rx))
        elif kind in ("evidence", "trigger") and len(parts) == 2:
            ck["evidence" if kind == "evidence" else "triggers"].append((parts[0], rx))
    return ck


def snippet(t, a, b, pad=50):
    return ("…" if a > pad else "") + t[max(0, a - pad):b + pad].strip() + ("…" if b + pad < len(t) else "")


def scan(segs, ck):
    flags, ev, trig = [], {r: [] for r in ck["reqs"]}, {}
    for i, s in enumerate(segs):
        t = s["text"]
        for cat, sev, rx in ck["hints"]:
            m = rx.search(t)
            if m and cat in ck["cats"] and not any(f["segment"] == i and f["category"] == cat for f in flags):
                flags.append({"rule": "hint:" + cat, "category": cat, "severity": sev, "segment": i, "kind": s["kind"],
                              "quote": snippet(t, m.start(), m.end())})
        for r, rx in ck["evidence"]:
            if r in ev and rx.search(t):
                ev[r].append(i)
        for r, rx in ck["triggers"]:
            m = rx.search(t)
            if m and r in ev:
                trig.setdefault(r, []).append({"segment": i, "quote": snippet(t, m.start(), m.end(), 30)})
    exact = {}
    for r, sentence in ck["exact"]:
        hit = [i for i, s in enumerate(segs) if norm(sentence) in norm(s["text"])]
        whole = norm(" ".join(s["text"] for s in segs))
        exact.setdefault(r, []).append({"text": sentence, "found_in": hit, "split_across_segments": not hit and norm(sentence) in whole})
    order = {"high": 0, "medium": 1, "low": 2}
    return {"checklist_id": ck["meta"].get("id"), "outputs": ck["meta"].get("outputs"), "required_items": ck["reqs"],
            "prominent_items": ck["prominent"], "segments_total": len(segs),
            "kinds": dict(Counter(s["kind"] for s in segs)),
            "flags": sorted(flags, key=lambda f: (order[f["severity"]], f["segment"])),
            "triggered": trig, "evidence_candidates": ev, "exact_text": exact}


def markdown(r):
    L = [f"## Promotion scan ({r['checklist_id']}): {len(r['flags'])} keyword flag(s), {r['segments_total']} segments "
         + ", ".join(f"{v} {k}" for k, v in r["kinds"].items()), ""]
    if r["flags"]:
        L += ["| Severity | Segment | Category | Quote |", "|---|---|---|---|"]
        L += [f"| {f['severity'].upper()} | {f['segment']} ({f['kind']}) | {f['category']} | {f['quote']} |" for f in r["flags"]]
    if r["triggered"]:
        L += ["", "**Triggered requirements** (the content makes these apply; confirm):"]
        L += [f"- {k}: " + "; ".join(f"seg {x['segment']} \"{x['quote']}\"" for x in v[:4]) for k, v in r["triggered"].items()]
    if r["required_items"]:
        L += ["", "**Candidate evidence** (read before relying on it): " + "; ".join(
            f"{k}: {', '.join(map(str, v)) or 'none found'}" for k, v in r["evidence_candidates"].items())]
    for k, v in r["exact_text"].items():
        hit = [x for x in v if x["found_in"] or x["split_across_segments"]]
        if hit:
            x = hit[0]
            L += [f"- Prescribed wording for {k}: " + (f"found in segment {x['found_in'][0]}" if x["found_in"] else "split across segments (check layout)")]
        elif k in r["triggered"]:
            L += [f"- Prescribed wording for {k}: NOT found (none of the {len(v)} accepted versions appears verbatim)"]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("document"); ap.add_argument("--checklist", required=True)
    ap.add_argument("--out", default="scan.json"); ap.add_argument("--segments", default="segments.md")
    a = ap.parse_args()
    if not os.path.exists(a.checklist):
        sys.exit(f"Checklist not found: {a.checklist}")
    segs = load(a.document)
    if not segs:
        sys.exit("No text found. For a PDF or image, extract the text first (keep headings, small print and footnotes).")
    r = scan(segs, load_checklist(a.checklist))
    r["checklist"] = os.path.abspath(a.checklist)
    r["document"] = os.path.basename(a.document)
    r["segments"] = segs
    json.dump(r, open(a.out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    with open(a.segments, "w", encoding="utf-8") as f:
        for i, s in enumerate(segs):
            f.write(f"[{i}] ({s['kind']}) {s['text']}\n")
    print(markdown(r)); print(f"\nFull scan: {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
