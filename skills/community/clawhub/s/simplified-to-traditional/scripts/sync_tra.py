#!/usr/bin/env python3
"""Sync a Simplified-Chinese article to its Traditional-Chinese twin.
Each repository maintains its own edition-specific corrections.

Source of truth : docs/<YYMMDD-slug>-zh-hans.md
Generated twin  : docs/<YYMMDD-slug>-zh-hant.md

What it does:
  * injects / refreshes the permanent cross-link under the H1 in BOTH files
  * converts the body with OpenCC (s2twp)
  * writes the -zh-hant twin

Usage:
    python3 sync_tra.py docs/<slug>-zh-hans.md            # write / update the twin
    python3 sync_tra.py docs/<slug>-zh-hans.md --check    # exit 1 if the pair is stale
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

def github_base(src: Path) -> str:
    """j3ffyang/<repo>/blob/main/docs/ — docs/ sits at the repo root, so the
    repo name is the parent directory of src's directory. Covers ai-thoughts
    and history without hardcoding either."""
    return f"https://github.com/j3ffyang/{src.resolve().parent.parent.name}/blob/main/docs/"
LINK_RE = re.compile(r"^>\s*(?:繁體版|簡體版|繁体版|简体版)\s*[：:]")
H1_RE = re.compile(r"^#\s+(\S.*\S|\S)\s*$")
OPENCC = ["opencc", "-c", "s2twp.json"]

# Post-OpenCC pins: OpenCC's phrase dictionary renders some terms inconsistently
# between occurrences. Each (from, to) pair is applied in order to the converted
# Traditional text. Keep this list small and specific; it survives every re-sync.
OVERRIDES = [
    ("隻能", "只能"),
    ("嵇喜來吊", "嵇喜來弔"),
    ("注莊", "註莊"),
    ("舊注", "舊註"),
    ("未注完", "未註完"),
    ("注《莊子》", "註《莊子》"),
    ("作者自雲", "作者自云"),
    ("幹血之症", "乾血之症"),
    ("亂鬨鬨", "亂哄哄"),
    ("揹著", "背著"),
    ("都雲作者痴", "都云作者痴"),
    ("又自雲", "又自云"),
    ("若雲必因", "若云必因"),
    ("空雲似桂如蘭", "空云似桂如蘭"),
    ("哭幹了眼淚", "哭乾了眼淚"),
    ("曬幹研末", "曬乾研末"),
    ("生髮出", "生發出"),
    ("掛珠釵", "挂珠釵"),
    ("裙邊繫著豆綠宮絛", "裙邊系著豆綠宮絛"),
    ("片金裡大紅猩猩氈", "片金里大紅猩猩氈"),
    ("他裡頭穿著", "他里頭穿著"),
    ("裡面短短的一件水", "里面短短的一件水"),
    ("腰裡緊緊束著", "腰里緊緊束著"),
    ("並無避雪之衣", "并無避雪之衣"),
    ("簪於鬢上", "簪于鬢上"),
    ("拖在泥裡", "拖在泥里"),
    ("花甕一甕", "花瓮一瓮"),
    ("總捨不得吃", "總舍不得吃"),
    ("高階織法", "高級織法"),
    ("么四", "幺四"),
    ("曬幹", "曬乾"),
    ("制醋柴胡", "製醋柴胡"),
    ("剋制", "克制"),
    ("方里", "方裡"),
    ("寫明瞭", "寫明了"),
    ("醋制", "醋製"),
    # 261020-hlm-tiekan-mantou: 布施 = the Buddhist term, not 佈施.
    ("地畝佈施", "地畝布施"),
    # 261020-hlm-tiekan-mantou: 裊娜 = the cited 第五回 form, not 嫋娜.
    ("嫋娜纖巧", "裊娜纖巧"),
    ("製表符", "制表符"),  # ai-thoughts: tab character (制表符), not 製 (manufacture)
    ("里加", "裡加"),  # ai-thoughts: 里 = "inside" (…里加), not the unit 里 after Latin text
    ("幹淨", "乾淨"),  # ai-thoughts: 干 = dry/clean (干净), not 幹
    ("AI 乾的嗎", "AI 幹的嗎"),  # 幹 means to do the work.
    ("可擴充套件性", "可擴充性"),  # ai-thoughts: 拡展性 → 擴充性; s2twp leaks 套件
    ("介面連線", "介面連接"),  # ai-thoughts: 连接 = "connected by", not 連線
    ("介面與實現", "介面與實作"),  # ai-thoughts: 实现 = implementation → 實作
    ("沒有隻向", "沒有只向"),  # ai-thoughts: 只 = "only", not the classifier 隻
    ("還是隻看到", "還是只看到"),  # ai-thoughts: 只 = "only" (還是只看到), not 隻
    ("餘則深知", "余則深知"),
    ("餘閱", "余閱"),
    ("薛姨媽雲", "薛姨媽云"),
    ("麵皮", "面皮"),
    # 261022-hlm-bei-jing-wang: 庚辰本眉批 uses 閑筆, not 閒筆.
    ("忙中閒筆", "忙中閑筆"),
    # 261119-backup-opencode-sqlite-sessions: database tables, not old watches.
    ("舊錶 `session`", "舊表 `session`"),
    ("這也是舊錶仍然值得關注", "這也是舊表仍然值得關注"),
    # 261114-pi: 匯校本里 = "in the collated edition" (裡), not the unit 里.
    ("匯校本里", "匯校本裡"),
    # 261114-pi: 並不 = "not at all" (並), not 併 (merge).
    ("併不需要", "並不需要"),
]

# One-Simplified-to-many-Traditional forms where OpenCC can pick the wrong
# variant for a rare/literary/technical term (e.g. 云→雲, 干→幹). We never
# auto-fix these; after each sync we print every occurrence so a reviewer can
# verify it against the cited edition (or the intended meaning) and, if wrong,
# pin a fix in OVERRIDES. Kept to forms whose wrong pick is plausible and
# costly; common correct forms (與/後/裡/為/著…) are deliberately excluded so
# the lint stays low-noise.
HOT_LIST = "雲幹髮複隻係繫錶製鬥穀餘鬆瀋鍾劃衝儘麵臺噁鬱鹹纖兇僕"

# Keep edition-specific readings local to the article that cites them.
ARTICLE_OVERRIDES = {}


def lint_traditional(text: str) -> list[str]:
    """Return one warning per risky Traditional form found, with context."""
    warnings: list[str] = []
    for i, line in enumerate(text.split("\n"), 1):
        for j, ch in enumerate(line):
            if ch in HOT_LIST:
                lo, hi = max(0, j - 6), min(len(line), j + 7)
                warnings.append(f"line {i}: {ch}  …{line[lo:hi]}…")
    return warnings


def apply_overrides(text: str, filename: str) -> str:
    for rules in (OVERRIDES, ARTICLE_OVERRIDES.get(filename, ())):
        for src, dst in rules:
            text = text.replace(src, dst)
    return text


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def h1_title(text: str) -> str:
    for line in text.split("\n"):
        m = H1_RE.match(line)
        if m:
            return m.group(1).strip()
    return ""


def strip_link_lines(text: str) -> str:
    return "\n".join(ln for ln in text.split("\n") if not LINK_RE.match(ln))


def with_link(text: str, link: str) -> str:
    """Remove any existing cross-link lines, then put `link` directly under the H1."""
    lines = strip_link_lines(text).split("\n")
    out: list[str] = []
    inserted = False
    for line in lines:
        out.append(line)
        if not inserted and H1_RE.match(line):
            out.append("")
            out.append(link)
            inserted = True
    if not inserted:
        out = [link, ""] + out
    text = "\n".join(out)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.rstrip("\n") + "\n"


def to_traditional(text: str) -> str:
    proc = subprocess.run(
        OPENCC, input=text.encode("utf-8"), stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    if proc.returncode != 0:
        sys.exit(f"opencc failed: {proc.stderr.decode('utf-8', 'replace').strip()}")
    return proc.stdout.decode("utf-8")


# Markdown inline links, reference definitions, autolinks, and standalone URLs.
# Protect the entire destination, including Chinese paths, queries, and fragments.
DESTINATION = re.compile(
    r"(?P<prefix>\]\([ \t]*|^ {0,3}\[[^\]\n]+\]:[ \t]*|(?:<|(?<!\S))(?=https?://))"
    r"(?P<target><[^>\n]+>|(?:[^\s()<>\\]|\\.|\([^\s()]*\))+)",
    re.MULTILINE,
)
WIKISOURCE = re.compile(r"^(https?://zh\.wikisource\.org/)zh-hans/")


def convert_markdown(body: str, filename: str) -> str:
    """Convert the visible text. Restore destinations after all spelling fixes."""
    targets = []
    marker = "\ue000"
    while marker in body:
        marker += "\ue000"

    def protect(match: re.Match) -> str:
        target = match["target"]
        wrapped = target.startswith("<")
        url = target[1:-1] if wrapped else target
        url = WIKISOURCE.sub(r"\1zh-hant/", url)
        targets.append(f"<{url}>" if wrapped else url)
        return f"{match['prefix']}{marker}{len(targets) - 1}{marker}"

    masked = DESTINATION.sub(protect, body)
    text = apply_overrides(to_traditional(masked), filename)
    return re.sub(marker + r"(\d+)" + marker, lambda m: targets[int(m[1])], text)


def boundary_warnings(source: str, twin: str, filename: str) -> list[str]:
    """Compare rendered phrases with a second conversion without inline markup."""
    def visible(line: str) -> str:
        line = re.sub(r"!?\[([^\]\n]+)\]\([^\n)]*\)", r"\1", line)
        return re.sub(r"(\*{1,3}|_{1,3})([^\n*_]+?)\1", r"\2", line)

    candidates = []
    for number, (original, converted) in enumerate(
        zip(source.splitlines(), twin.splitlines()), 1
    ):
        if LINK_RE.match(original):
            continue
        plain = visible(original)
        if plain != original:
            candidates.append((number, plain, visible(converted)))
    if not candidates:
        return []

    # Batch the second pass into one OpenCC call. Never rewrite from this view.
    plain_text = "\n".join(line for _, line, _ in candidates)
    expected = convert_markdown(plain_text, filename).split("\n")
    warnings = []
    for (number, _, actual), other in zip(candidates, expected):
        if actual != other:
            warnings.append(f"line {number}: Markdown may change the reading; compare with plain text")
    return warnings


def twin_path(src: Path) -> Path:
    name = src.name
    if name.endswith("-zh-hans.md"):
        return src.with_name(name[: -len("-zh-hans.md")] + "-zh-hant.md")
    sys.exit(f"unrecognized source filename: {name} (expected <YYMMDD-slug>-zh-hans.md)")


def build(src: Path) -> tuple[str, str, Path, str]:
    """Return (src_text, src_with_link, twin_path, twin_text)."""
    src_text = read(src)
    twin = twin_path(src)

    src_title = h1_title(src_text)
    base = github_base(src)
    src_link = f"> 繁体版：[{src_title}]({base}{twin.name})"
    src_out = with_link(src_text, src_link)

    body = strip_link_lines(src_text)
    tra_body = convert_markdown(body, src.name)
    tra_title = h1_title(tra_body)
    tra_link = f"> 簡體版：[{tra_title}]({base}{src.name})"
    twin_out = with_link(tra_body, tra_link)

    return src_text, src_out, twin, twin_out


def report_lint(warnings: list[str]) -> None:
    if not warnings:
        return
    print(f"⚠ {len(warnings)} items to review in context (not sync failures):")
    for w in warnings:
        print("  -", w)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("source", help="path to the Simplified article ending in -zh-hans.md")
    ap.add_argument("--check", action="store_true", help="check both cross-links and the Traditional file without writing")
    args = ap.parse_args()

    src = Path(args.source)
    if not src.is_file():
        sys.exit(f"source not found: {src}")

    src_text, src_out, twin, twin_out = build(src)
    lint = lint_traditional(twin_out)
    lint.extend(boundary_warnings(src_out, twin_out, src.name))

    if args.check:
        problems: list[str] = []
        if read(src) != src_out:
            problems.append(f"{src.name}: cross-link missing, stale, or needs normalizing")
        if not twin.is_file():
            problems.append(f"{twin.name}: missing")
        elif read(twin) != twin_out:
            problems.append(f"{twin.name}: out of sync with {src.name}")
        if problems:
            print("FAIL: not in sync")
            for p in problems:
                print("  -", p)
            report_lint(lint)
            return 1
        print(f"OK: {src.name} and {twin.name} are in sync")
        report_lint(lint)
        return 0

    wrote: list[str] = []
    if read(src) != src_out:
        src.write_text(src_out, encoding="utf-8")
        wrote.append(src.name)
    twin.write_text(twin_out, encoding="utf-8")
    wrote.append(twin.name)
    print("wrote:", ", ".join(wrote))
    report_lint(lint)
    return 0


if __name__ == "__main__":
    sys.exit(main())
