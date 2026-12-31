#!/usr/bin/env python3
"""公众号原稿包预检：字段长度、正文字数、外链与外链图片。

用法：python3 scripts/check_draft.py <article.md>
只用标准库。全部通过退出码 0，有硬性问题退出码 1。
"""
import re
import sys
from pathlib import Path

LIMITS = {"title": 32, "author": 16, "digest": 120}
BODY_MAX_CHARS = 20000
BODY_MAX_BYTES = 1024 * 1024


def parse_frontmatter(text):
    meta = {}
    if not text.startswith("---"):
        return meta, text
    end = text.find("\n---", 3)
    if end == -1:
        return meta, text
    for line in text[3:end].splitlines():
        m = re.match(r"^(\w+):\s*(.*)$", line)
        if m:
            meta[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return meta, text[end + 4:]


def main():
    if len(sys.argv) != 2:
        print("用法: python3 scripts/check_draft.py <article.md>")
        return 2
    path = Path(sys.argv[1])
    if not path.is_file():
        print(f"找不到文件: {path}")
        return 2
    text = path.read_text(encoding="utf-8")
    meta, body = parse_frontmatter(text)
    problems, warnings = [], []

    for field, limit in LIMITS.items():
        value = meta.get(field, "")
        if field == "title" and not value:
            problems.append("缺 title（frontmatter 里写 title: ...）")
        elif len(value) > limit:
            problems.append(f"{field} {len(value)} 字，超过上限 {limit} 字：{value}")
    if not meta.get("digest"):
        warnings.append("没写 digest，微信会截正文前 54 字当摘要，通常不如自己写")
    extra = [k for k in meta if k not in {"title", "author", "digest", "theme"}]
    if extra:
        warnings.append("frontmatter 含服务端不认的字段 " + ", ".join(extra) + "，传 content_markdown 前剥掉整段 frontmatter，标题等改走工具参数")
    if not meta.get("cover"):
        warnings.append("没写 cover 封面需求，add_draft 的 thumb_media_id 必填")

    chars = len(body)
    size = len(body.encode("utf-8"))
    if chars >= BODY_MAX_CHARS:
        problems.append(f"正文 {chars} 字符，达到上限 {BODY_MAX_CHARS}，先拆系列")
    if size >= BODY_MAX_BYTES:
        problems.append(f"正文 {size} 字节，达到上限 1MB")

    for url in re.findall(r"!\[[^\]]*\]\((https?://[^)]+)\)", body):
        if "mmbiz" not in url:
            problems.append(f"外链图片会被微信过滤，先直传换 mmbiz URL: {url}")
    links = [u for u in re.findall(r"(?<!!)\[[^\]]*\]\((https?://[^)]+)\)", body)]
    if links:
        warnings.append(f"正文有 {len(links)} 个外链，发布时转文末「参考链接」: " + ", ".join(links[:5]))

    print(f"标题 {len(meta.get('title',''))}/32 字 · 摘要 {len(meta.get('digest',''))}/120 字 · 正文 {chars} 字符 / {size} 字节")
    for w in warnings:
        print(f"提醒: {w}")
    for p in problems:
        print(f"问题: {p}")
    print("预检通过" if not problems else f"预检未通过，共 {len(problems)} 个问题")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
