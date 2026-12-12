"""目录结构导出：把章节树渲染为 Markdown / 纯文本 / HTML / JSON / YAML。

- `md` / `txt` / `html`：给人看（层级缩进 + 字数），HTML 为可打印的目录页。
- `json` / `yaml`：结构化数据，与 `export` 清单同结构，可直接回灌 `reorder`。
"""
from __future__ import annotations

import json
from datetime import datetime
from xml.sax.saxutils import escape

from .models import Book
from .writer import _build_tree as _build_tree_raw


def _build_tree(chapters) -> list[dict]:
    """展示用目录树：续页挂在其所属目录条目下作叶子，永远不当父节点。"""
    if all(c.in_toc for c in chapters):
        return _build_tree_raw(chapters)
    root: list[dict] = []
    stack: list[tuple[int, dict]] = []
    for ch in chapters:
        node = {"ch": ch, "children": []}
        if not ch.in_toc:
            (stack[-1][1]["children"] if stack else root).append(node)
            continue
        lvl = max(1, ch.level)
        while stack and stack[-1][0] >= lvl:
            stack.pop()
        (stack[-1][1]["children"] if stack else root).append(node)
        stack.append((lvl, node))
    return root

FORMATS = ("md", "txt", "html", "json", "yaml")
EXT = {"md": "md", "txt": "txt", "html": "html", "json": "json", "yaml": "yaml"}


def _t(ch) -> str:
    """标题 + 续页/非线性标记（让模型一眼看出哪些不是独立章节）。"""
    t = ch.title or "(无标题)"
    if not ch.in_toc:
        t += " 〔续页〕"
    if not ch.linear:
        t += " 〔非线性〕"
    return t


def _row(i: int, c) -> dict:
    row = {"index": i, "level": c.level, "title": c.title, "chars": c.char_count}
    if not c.in_toc:
        row["in_toc"] = False
    return row


def _fmt_num(n: int) -> str:
    return f"{n:,}"


def _disp_width(s: str) -> int:
    """近似显示宽度：CJK 记 2，其余记 1（用于纯文本对齐）。"""
    return sum(2 if ord(c) > 0x2E80 else 1 for c in s)


def _pairs(book: Book) -> list[tuple[int, str, int]]:
    """展平为 (深度, 标题, 字数) 列表，保持目录层级顺序。"""
    rows: list[tuple[int, str, int]] = []

    def walk(nodes, depth):
        for n in nodes:
            ch = n["ch"]
            rows.append((depth, _t(ch), ch.char_count))
            walk(n["children"], depth + 1)
    walk(_build_tree(book.chapters), 0)
    return rows


# ---------------------------------------------------------------------------
# Markdown / TXT / HTML
# ---------------------------------------------------------------------------

def _head(book: Book, note: str | None = None) -> str:
    parts = [f"共 {len(book.chapters)} 章 · {_fmt_num(book.total_chars)} 字"]
    if note:
        parts.append(note)
    parts.append(datetime.now().strftime("生成于 %Y-%m-%d %H:%M"))
    return " · ".join(parts)


def render_md(book: Book, note: str | None = None) -> str:
    lines = [f"# {book.title}", ""]
    if book.authors:
        lines.append(f"**作者**：{', '.join(book.authors)}")
        lines.append("")  # 空行分隔，避免引用块被上一行"懒延续"吞掉
    lines.append(f"> {_head(book, note)}")
    lines.append("")

    def walk(nodes, depth):
        out = []
        for n in nodes:
            ch = n["ch"]
            pad = "  " * depth
            title = _t(ch)
            text = f"**{title}**" if depth == 0 else title
            out.append(f"{pad}- {text}（{_fmt_num(ch.char_count)} 字）")
            out.extend(walk(n["children"], depth + 1))
        return out
    lines.extend(walk(_build_tree(book.chapters), 0))
    lines.append("")
    return "\n".join(lines)


def render_txt(book: Book, note: str | None = None) -> str:
    rows = _pairs(book)
    width = max((d * 2 + _disp_width(t) for d, t, _ in rows), default=10)
    lines = [book.title, "=" * _disp_width(book.title), ""]
    if book.authors:
        lines.append(f"作者：{', '.join(book.authors)}")
    lines.append(_head(book, note))
    lines.append("")
    for depth, title, chars in rows:
        pad = "　" * depth  # 全角空格缩进，中文对齐更自然
        lead = _disp_width(pad + title)
        lines.append(f"{pad}{title}" + " " * max(2, width - lead + 2) + f"{_fmt_num(chars)} 字")
    lines.append("")
    return "\n".join(lines)


def render_html(book: Book, note: str | None = None) -> str:
    def walk(nodes):
        out = ["<ol>"]
        for n in nodes:
            ch = n["ch"]
            out.append(
                f'<li><span class="t">{escape(_t(ch))}</span>'
                f'<span class="c">{_fmt_num(ch.char_count)} 字</span>')
            if n["children"]:
                out.extend(walk(n["children"]))
            out.append("</li>")
        out.append("</ol>")
        return out
    body = "\n".join(walk(_build_tree(book.chapters)))
    authors = f'<p class="meta">作者：{escape(", ".join(book.authors))}</p>' if book.authors else ""
    head = _head(book, note)
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"/>
<title>{escape(book.title)} · 目录结构</title>
<style>
  body{{font-family:Georgia,"Songti SC","SimSun",serif;max-width:44em;margin:0 auto;
       padding:36px 28px;color:#1f2430;line-height:1.8;background:#fdfdfe;}}
  h1{{font-size:1.6em;border-bottom:2px solid #1f2430;padding-bottom:10px;}}
  .meta{{color:#667; font-size:.92em; margin:6px 0;}}
  ol{{list-style:none; padding-left:1.4em; margin:.4em 0;}}
  ol:first-of-type{{padding-left:0;}}
  li{{display:flex; gap:10px; padding:3px 0; border-bottom:1px dotted #e3e6ec;}}
  li>ol{{border-top:1px dotted #e3e6ec; margin-top:4px; width:100%;}}
  .t{{flex:1;}}
  .c{{color:#889; font-size:.86em; white-space:nowrap;}}
  @media print{{ body{{padding:0;}} li{{border:none;}} }}
</style></head>
<body>
<h1>{escape(book.title)}</h1>
{authors}
<p class="meta">{escape(head)}</p>
{body}
</body></html>"""


# ---------------------------------------------------------------------------
# JSON / YAML（与 export 清单同结构，可回灌 reorder）
# ---------------------------------------------------------------------------

def render_json(book: Book, note: str | None = None) -> str:
    data = {
        "title": book.title,
        "chapter_count": len(book.chapters),
        "total_chars": book.total_chars,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "chapters": [_row(i, c) for i, c in enumerate(book.chapters, start=1)],
    }
    if note:
        data["note"] = note
    return json.dumps(data, ensure_ascii=False, indent=2)


def render_yaml(book: Book, note: str | None = None) -> str:
    import yaml
    spec = {
        "title": book.title,
        "chapters": [_row(i, c) for i, c in enumerate(book.chapters, start=1)],
    }
    header = ("# 目录结构 —— 编辑后可用于 `reorder` 重排\n"
              "# 调整 chapters 列表顺序=重排；删除某行=删除该章；改 title=重命名；改 level=调层级\n")
    if note:
        header += f"# {note}\n"
    return header + yaml.safe_dump(spec, allow_unicode=True, sort_keys=False)


def render_toc(book: Book, fmt: str = "md", note: str | None = None) -> str:
    """按指定格式渲染目录结构。fmt ∈ md|txt|html|json|yaml"""
    f = (fmt or "md").lower()
    if f == "md":
        return render_md(book, note)
    if f == "txt":
        return render_txt(book, note)
    if f == "html":
        return render_html(book, note)
    if f == "json":
        return render_json(book, note)
    if f == "yaml":
        return render_yaml(book, note)
    raise ValueError(f"不支持的格式: {fmt}（可选 {', '.join(FORMATS)}）")