"""拆分 / 结构重排 / 标题重识别 / 顺序重排.

所有函数均为纯函数：输入 Book，输出新的 Book 或 Book 列表，不改写原对象
（章节对象会被浅拷贝复用；写回阶段才会重排 id）。

「续页」约定：Chapter.in_toc=False 的章节是原目录里没有的文件（calibre 的
_split_001、封面页等），拆分时永远跟随前一章，不会单独成卷/成书。
"""
from __future__ import annotations

import copy
import re
import uuid
from dataclasses import replace

from bs4 import BeautifulSoup, Comment, NavigableString, Tag

from ._util import HTML_PARSER
from .models import Book, Chapter

# 中文常见章节标题模式（可按需扩展 / 通过 CLI 覆盖）
DEFAULT_TITLE_PATTERNS = [
    r"^\s*第[0-9一二三四五六七八九十百千零〇两]+\s*[章节卷回部篇集].{0,40}$",
    r"^\s*(序章|序言|序|楔子|引子|前言|开端|尾声|终章|后记|番外篇?|外传)\b.{0,40}$",
    r"^\s*[Cc]hapter\s+\d+.{0,40}$",
    r"^\s*[0-9]{1,4}\s*[、.．]\s*\S.{0,40}$",
    r"^\s*卷[0-9一二三四五六七八九十]+\s*[-—:：].{0,40}$",
]
_HEADING_TAGS = ("h1", "h2", "h3", "h4", "h5", "h6")
_WRAPPERS = ("div", "section", "article", "main")


def _compile(patterns: list[str] | None) -> list[re.Pattern]:
    pats = patterns or DEFAULT_TITLE_PATTERNS
    return [re.compile(p) for p in pats]


# 网文标题常见杂质：前缀「正文/最新章节」、后缀营销括注「（求月票）」等
_NOISE_PREFIX = re.compile(r"^\s*(正文卷?|小说正文|最新章节|vip章节)\s*[:：.、]?\s*", re.I)
_NOISE_SUFFIX = re.compile(
    r"\s*[（(\[【][^）)\]】]{0,18}(求\w{0,4}票|月票|推荐票|求订阅|求收藏|加更|么么哒|祝大家\w{0,6})"
    r"[^）)\]】]{0,18}[）)\]】]\s*$")


def _clean_title(text: str) -> str:
    """净化标题：去「正文」等前缀杂质与「（求月票）」等营销后缀。"""
    t = (text or "").strip()
    t = _NOISE_PREFIX.sub("", t)
    t = _NOISE_SUFFIX.sub("", t)
    return t.strip()


def _is_title(text: str, regexes: list[re.Pattern], max_len: int = 60) -> bool:
    t = (text or "").strip()
    if not t or len(t) > max_len:
        return False
    cleaned = _clean_title(t)
    return any(r.search(t) or r.search(cleaned) for r in regexes)


def _clone_book_meta(book: Book, title: str | None = None) -> Book:
    nb = copy.copy(book)
    nb.chapters = []
    nb.title = title or book.title
    return nb


def _uniq(items):
    seen, out = set(), []
    for x in items:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


def derive_identifier(book: Book, salt: str) -> str:
    """为派生出的新书生成稳定且唯一的 identifier。

    分册若沿用原书 identifier，Apple Books / 部分阅读器会把多本当成同一本而互相覆盖。"""
    base = book.identifier or book.title or "epub-split"
    return f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_URL, f'{base}#{salt}')}"


def _finalize(book: Book, vols: list[Book]) -> list[Book]:
    for i, nb in enumerate(vols, start=1):
        nb.identifier = derive_identifier(book, f"vol{i}:{nb.title}")
    return vols


def _volume(book: Book, chapters: list[Chapter], name: str, level_fn) -> Book:
    nb = _clone_book_meta(book, title=f"{name} · {book.title}")
    nb.chapters = [replace(c, level=level_fn(c)) for c in chapters]
    return nb


def _first_toc(group: list[Chapter]) -> Chapter:
    return next((c for c in group if c.in_toc), group[0])


# ---------------------------------------------------------------------------
# 拆分
# ---------------------------------------------------------------------------

def split_by_chapter(book: Book) -> list[Book]:
    """每个（原目录里的）章节拆成一本独立 EPUB；续页跟随前一章，封面并入第一本。"""
    groups: list[list[Chapter]] = []
    for ch in book.chapters:
        if groups and (not ch.in_toc or not any(c.in_toc for c in groups[-1])):
            groups[-1].append(ch)
        else:
            groups.append([ch])
    # 卷名在前：长书名被截断时仍能分辨是哪一章
    return _finalize(book, [_volume(book, g, _first_toc(g).title, lambda c: 1) for g in groups])


def split_by_level(book: Book, level: int = 1) -> list[Book]:
    """按目录层级拆分：遇到 level<=指定层级的章即开新卷，其后更深章归入该卷。

    - 续页/封面不会开新卷；
    - level>=2 时，「第一部」这类比切分层级更浅的扉页并入其后第一卷，不再单独成 0 字卷。
    """
    groups: list[list[Chapter]] = []
    for ch in book.chapters:
        starts = ch.in_toc and ch.level <= level
        if not groups:
            groups.append([ch])
        elif starts and any(c.in_toc and c.level >= level for c in groups[-1]):
            groups.append([ch])
        else:
            groups[-1].append(ch)

    def name(g):
        return next((c for c in g if c.in_toc and c.level == level), _first_toc(g)).title

    return _finalize(book, [_volume(book, g, name(g), lambda c: max(1, c.level - level + 1))
                            for g in groups])


def split_by_size(book: Book, max_chars: int = 30000) -> list[Book]:
    """按字数均分：累积到阈值即在下一个章节边界开新卷（不切断单章、尽量不切断续页）。"""
    if max_chars <= 0:
        raise ValueError("max_chars 必须为正数")
    groups: list[list[Chapter]] = []
    acc = 0
    for ch in book.chapters:
        boundary = ch.in_toc or acc >= 2 * max_chars   # 原目录很粗时允许在续页处切
        if not groups or (acc >= max_chars and ch.char_count > 0 and boundary):
            groups.append([])
            acc = 0
        groups[-1].append(ch)
        acc += ch.char_count
    return _finalize(book, [_volume(book, g, f"第{i}卷", lambda c: 1)
                            for i, g in enumerate(groups, start=1)])


def split_by_pattern(book: Book, pattern: str, keep_level: bool = False,
                     name_mode: str = "auto", name_pattern: str | None = None,
                     volume_pattern: str | None = None) -> list[Book]:
    r"""按标题正则匹配的章作为新卷起点拆分。

    适合套装书/合订本按「册名 / 章节名 / 特定标记」拆分，例如：
        split_by_pattern(book, r"^目录$")            # 每遇「目录」开新卷（CFA 11 册合订本）
        split_by_pattern(book, r"^第[一二三四五六七八九十]+册")  # 按「第X册 书名」切
        split_by_pattern(book, r"^第[一二三四五六七八九十]+部分") # 按「第X部分」切

    参数与行为：
    - 首个匹配点之前的内容（如 titlepage）并入第一卷，不丢弃。
    - **name_pattern：卷名提取正则**。切分点常是无区分度的标志页（如都叫「目录」），
      真正的册名在卷内另一处。指定后取卷内第一个匹配该正则的标题作卷名。
    - 无 name_pattern 时：name_mode="auto" 若各切点标题互不相同则用其作卷名
      （取切点本身的标题，不会被第一卷前面的封面/part0000 污染），
      若重复（如都叫「目录」）则退化为「第N卷」；"index" 强制序号。
    - keep_level=False（默认）把卷内层级拍平为 L1。
    - volume_pattern：册名页正则，把落在切点之前的册名页移回本卷。
    - 若全书无匹配，返回原书单卷（不静默丢内容）。
    """
    if not pattern:
        raise ValueError("split_on 切点正则不能为空（空正则会匹配每一章）")
    rx = re.compile(pattern)
    name_rx = re.compile(name_pattern) if name_pattern else None

    groups: list[list[Chapter]] = []
    head: list[Chapter] = []
    for ch in book.chapters:
        if rx.search(ch.title or ""):
            groups.append([ch])
        elif groups:
            groups[-1].append(ch)
        else:
            head.append(ch)

    if not groups:                    # 无匹配：整本作为一卷，不丢内容
        nb = _clone_book_meta(book)
        nb.chapters = [replace(c, level=c.level if keep_level else 1) for c in head]
        return _finalize(book, [nb])

    starts = [_clean_title(g[0].title) for g in groups]   # 切点本身的标题
    if head:
        groups[0] = head + groups[0]

    if volume_pattern:
        vol_rx = re.compile(volume_pattern)
        for i in range(len(groups) - 1, 0, -1):
            prev_g = groups[i - 1]
            if len(prev_g) > 1 and vol_rx.search(prev_g[-1].title or ""):
                groups[i].insert(0, prev_g.pop())

    distinct = len(set(starts)) == len(groups)
    out: list[Book] = []
    for i, g in enumerate(groups, start=1):
        vname = None
        if name_rx:
            hit = next((c for c in g if name_rx.search(c.title or "")), None)
            if hit:
                vname = _clean_title(hit.title)
        if not vname:
            vname = (starts[i - 1] if name_mode != "index" and distinct else "") or f"第{i}卷"
        base = max(1, _first_toc(g).level)
        out.append(_volume(book, g, vname,
                           (lambda c, b=base: max(1, c.level - b + 1)) if keep_level
                           else (lambda c: 1)))
    return _finalize(book, out)


# ---------------------------------------------------------------------------
# 结构重排：层级修复 / 碎章合并 / 巨章切分 / 标题重识别
# ---------------------------------------------------------------------------

DEFAULT_CHAPTER_PATTERN = r"^\s*第[0-9一二三四五六七八九十百千零〇两]+\s*[章篇]"
DEFAULT_FRONT_PATTERN = (r"^\s*(copyright|版权信息|版权页|目录|目\s*录|序言|"
                         r"序|推荐序|译者序|译者简介|作者简介|关于作者|前言|引言|"
                         r"致谢|内容简介|内容提要|part\d+)\s*$")


def fix_chapter_levels(book: Book, chapter_pattern: str | None = None,
                       front_pattern: str | None = None,
                       base_level: int | None = None,
                       volume_pattern: str | None = None) -> Book:
    r"""修复「章被嵌成上一章子级、层级逐层加深」的错乱目录。

    - 章级（第N章 / 第N篇）→ 统一到同一层 base
    - 前置页（目录 / 译者序 / 前言 / 版权 / partN …）→ base
    - 首章之前的其他页（titlepage、册名页）→ base-1（册级）
    - 其余（小节 / 小结 / 练习题 …）→ base+1
    volume_pattern 匹配的标题一律提到册级 base-1。
    章级项 < 2 且无 volume_pattern 时原样返回。
    """
    ch_rx = re.compile(chapter_pattern or DEFAULT_CHAPTER_PATTERN)
    fr_rx = re.compile(front_pattern or DEFAULT_FRONT_PATTERN, re.I)
    vol_rx = re.compile(volume_pattern) if volume_pattern else None

    matched = [c.level for c in book.chapters if ch_rx.search(c.title or "")]
    if len(matched) < 2 and not vol_rx:
        nb = _clone_book_meta(book)
        nb.chapters = [replace(c) for c in book.chapters]
        return nb

    base = base_level or (min(matched) if matched else 2)
    nb = _clone_book_meta(book)
    seen_chapter = False
    for ch in book.chapters:
        t = (ch.title or "").strip()
        if vol_rx and vol_rx.search(t):
            nb.chapters.append(replace(ch, level=max(1, base - 1)))
        elif ch_rx.search(t):
            seen_chapter = True
            nb.chapters.append(replace(ch, level=base))
        elif fr_rx.search(t):
            nb.chapters.append(replace(ch, level=base))
        elif not seen_chapter:
            nb.chapters.append(replace(ch, level=max(1, base - 1)))
        else:
            nb.chapters.append(replace(ch, level=base + 1))
    return nb


def merge_small(book: Book, min_chars: int = 500,
                protect_pattern: str | None = None, protect_level: int = 0) -> Book:
    """把字数少于 min_chars 的碎章并入前一章（拼接正文、合并样式引用）。

    protect_pattern：匹配的章不参与合并（保护 0 字册名/扉页）。
    protect_level：层级 <= 该值的目录条目不参与合并（按层级拆分时保护卷首页）。
    非线性页（注释页 linear=no）不参与合并，也不接收合并。
    """
    rx = re.compile(protect_pattern) if protect_pattern else None
    nb = _clone_book_meta(book)
    for ch in book.chapters:
        protected = (bool(rx and rx.search(ch.title or "")) or not ch.linear
                     or (protect_level and ch.in_toc and ch.level <= protect_level))
        if (nb.chapters and ch.char_count < min_chars and not protected
                and nb.chapters[-1].linear):
            prev = nb.chapters[-1]
            nb.chapters[-1] = replace(
                prev,
                html=(prev.html or "") + "\n" + (ch.html or ""),
                text=(prev.text or "") + (ch.text or ""),   # 不插分隔符，保证字数守恒
                styles=_uniq(prev.styles + ch.styles),
                head_styles=_uniq(prev.head_styles + ch.head_styles),
                alias_hrefs=_uniq(prev.alias_hrefs + [ch.href] + ch.alias_hrefs),
            )
        else:
            nb.chapters.append(replace(ch))
    return nb


def _ser(node) -> str:
    if isinstance(node, Comment):
        return ""
    if isinstance(node, NavigableString):
        return node.output_ready()
    return str(node)


def _txt(node) -> str:
    if isinstance(node, Comment):
        return ""
    if isinstance(node, NavigableString):
        return str(node).strip()
    return node.get_text("", strip=True)


def _units(html: str) -> list:
    """取正文的顶层节点（标签与文字都保留，避免切分时丢掉裸文字/图片）；
    若整章被单个 div/section 包裹，则下钻一层再取。"""
    soup = BeautifulSoup(html or "", HTML_PARSER)
    root = soup.body or soup
    while True:
        kids = [k for k in root.children
                if not (isinstance(k, NavigableString) and not isinstance(k, Comment)
                        and not str(k).strip())]
        tags = [k for k in kids if isinstance(k, Tag)]
        if len(kids) == 1 and tags and tags[0].name in _WRAPPERS:
            root = tags[0]
            continue
        return kids


def _split_fragment_by_headings(ch: Chapter, regexes: list[re.Pattern],
                                max_chars: int | None = None) -> list[Chapter]:
    """按标题把一章切成多章；超过 max_chars 的部分再按字数二次切。"""
    units = _units(ch.html)
    groups: list[tuple[str, list, bool]] = []
    cur: list = []
    cur_title, cur_found = ch.title, False
    for u in units:
        is_heading = False
        if isinstance(u, Tag):
            text = u.get_text("", strip=True)
            is_heading = (u.name in _HEADING_TAGS or _is_title(text, regexes)
                          or (len(text) <= 60 and u.find(_HEADING_TAGS) is not None
                              and u.find(_HEADING_TAGS).get_text(strip=True) == text))
        if is_heading:
            if cur:
                groups.append((cur_title, cur, cur_found))
                cur = []
            cur_title, cur_found = _clean_title(text) or ch.title, True
        cur.append(u)
    if cur:
        groups.append((cur_title, cur, cur_found))

    if len(groups) >= 4 and not max_chars:
        sizes = sorted(sum(len(_txt(u)) for u in us) for _, us, _ in groups)
        if sizes[len(sizes) // 2] < 40:
            # 切出来几乎全是「只有一行标题」的碎块 = 书内印刷版目录页，不切
            return [replace(ch)]

    out: list[Chapter] = []
    for title, us, found in groups:
        sub = replace(ch, title=title.strip() or ch.title,
                      html="".join(_ser(u) for u in us),
                      text="".join(_txt(u) for u in us),
                      in_toc=ch.in_toc or found)
        if len(groups) == 1 and not (max_chars and sub.char_count > max_chars):
            # 只有一个标题块：保留原 html，仅据以纠正标题（如回退成文件名的章）
            sub = replace(ch, title=sub.title, in_toc=sub.in_toc)
        if max_chars and sub.char_count > max_chars:
            out.extend(_split_by_block_budget(sub, us, max_chars))
        else:
            out.append(sub)
    return out or [replace(ch)]


def _split_by_block_budget(ch: Chapter, units: list, max_chars: int) -> list[Chapter]:
    """按顶层节点累加到字数预算切分（无子标题的巨章也能切开）。"""
    out: list[Chapter] = []
    cur: list = []
    acc = 0
    part = 0
    for u in units:
        if acc >= max_chars and cur:
            part += 1
            out.append(_units_to_chapter(ch, cur, f"{ch.title}（{part}）", first=part == 1))
            cur, acc = [], 0
        cur.append(u)
        acc += len(_txt(u))
    if cur:
        part += 1
        suffix = f"（{part}）" if part > 1 else ""
        out.append(_units_to_chapter(ch, cur, f"{ch.title}{suffix}", first=part == 1))
    return out


def _units_to_chapter(ch: Chapter, units: list, title: str, first: bool) -> Chapter:
    return replace(ch, title=title, html="".join(_ser(u) for u in units),
                   text="".join(_txt(u) for u in units), in_toc=ch.in_toc)


def split_large(book: Book, max_chars: int = 30000,
                patterns: list[str] | None = None) -> Book:
    """把超过 max_chars 的巨章按子标题切小；没有子标题时按字数切。"""
    regexes = _compile(patterns)
    nb = _clone_book_meta(book)
    for ch in book.chapters:
        if ch.char_count > max_chars:
            nb.chapters.extend(_split_fragment_by_headings(ch, regexes, max_chars))
        else:
            nb.chapters.append(replace(ch))
    return nb


def redetect_titles(book: Book, patterns: list[str] | None = None,
                    min_chars: int = 0) -> Book:
    """对全书重新按标题正则切分章节（每章内部细分，标题取自匹配文本）。

    识别出标题的续页会被提升为正式章节（进目录），层级 = 所属原目录条目 + 1，
    这样按层级拆分时它们留在原来的卷内，同时分册目录变得完整。"""
    regexes = _compile(patterns)
    has_toc = bool(book.extra_meta.get("has_toc")) or any(not c.in_toc for c in book.chapters)
    nb = _clone_book_meta(book)
    parent_level = 0                     # 最近一个原目录条目的层级
    for ch in book.chapters:
        if ch.in_toc:
            parent_level = ch.level
        subs = _split_fragment_by_headings(ch, regexes)
        kept = [s for s in subs if s.char_count >= min_chars] or subs[:1]
        for k, s in enumerate(kept):
            if not ch.in_toc and s.in_toc:          # 续页被提升 → 挂到所属目录条目下
                s.level = parent_level + 1 if parent_level else max(1, ch.level)
            elif ch.in_toc and has_toc and k > 0:   # 原目录条目内切出的小节 → 下沉一级
                s.level = ch.level + 1
        nb.chapters.extend(kept)
    return nb


# ---------------------------------------------------------------------------
# 顺序重排（导出清单 / 应用清单）
# ---------------------------------------------------------------------------

def export_manifest(book: Book) -> dict:
    """导出章节清单（供人工编辑后用 apply_manifest 重排）。"""
    rows = []
    for i, ch in enumerate(book.chapters, start=1):
        row = {"index": i, "level": ch.level, "title": ch.title, "chars": ch.char_count}
        if not ch.in_toc:
            row["in_toc"] = False
        rows.append(row)
    return {"title": book.title, "chapters": rows}


def apply_manifest(book: Book, spec: dict) -> Book:
    """按清单重排：顺序=列表顺序；缺失的 index 被删除；可改 title/level/in_toc。

    每个列表项支持字段:
      index : 原书第几章(1基) —— 最可靠的定位方式
      title : 新标题（缺省沿用原标题；也可只用 title 匹配原章）
      level : 新层级
      in_toc: 是否进目录
    """
    items = spec.get("chapters", []) or []
    by_index = {i: ch for i, ch in enumerate(book.chapters, start=1)}
    used: set[int] = set()
    new_chapters: list[Chapter] = []

    def _norm(s: str) -> str:
        return re.sub(r"\s+", "", s or "")

    title_map: dict[str, int] = {}
    for i, ch in enumerate(book.chapters, start=1):
        title_map.setdefault(_norm(ch.title), i)

    for it in items:
        idx = None
        if isinstance(it, dict):
            idx = it.get("index")
            if idx is None and it.get("title"):
                idx = title_map.get(_norm(it["title"]))
        elif isinstance(it, str):
            idx = title_map.get(_norm(it))
        try:
            idx = int(idx) if idx is not None else None
        except (TypeError, ValueError):
            idx = None
        if idx is None or idx not in by_index or idx in used:
            continue
        used.add(idx)
        src = by_index[idx]
        d = it if isinstance(it, dict) else {}
        new_chapters.append(replace(src, title=d.get("title", src.title),
                                    level=int(d.get("level", src.level) or 1),
                                    in_toc=bool(d.get("in_toc", src.in_toc))))

    nb = _clone_book_meta(book, title=spec.get("title") or book.title)
    nb.chapters = new_chapters
    return nb