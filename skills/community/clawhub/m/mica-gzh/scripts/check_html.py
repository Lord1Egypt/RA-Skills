#!/usr/bin/env python3
"""微信兼容 HTML 检查：禁用标签/属性、内联 style 覆盖、图片来源、体积。

用法：python3 scripts/check_html.py <article.html>
只用标准库。全部通过退出码 0，有硬性问题退出码 1。
"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

NEED_STYLE = {"p", "h2", "h3", "blockquote", "ul", "ol", "li", "pre", "code", "hr", "img", "table", "td", "th", "section", "a"}
BANNED_TAGS = {"style", "script", "link", "iframe", "form"}


class Checker(HTMLParser):
    def __init__(self):
        super().__init__()
        self.problems = []
        self.missing_style = {}

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag in BANNED_TAGS:
            self.problems.append(f"禁用标签 <{tag}>，微信会清洗掉")
        if "class" in attr or "id" in attr:
            self.problems.append(f"<{tag}> 带 class/id，微信兼容排版只用内联 style")
        if tag in NEED_STYLE and "style" not in attr:
            self.missing_style[tag] = self.missing_style.get(tag, 0) + 1
        if tag == "h1":
            self.problems.append("正文里有 <h1>，首个一级标题不进正文，文中标题降级为 h2")
        if tag == "img":
            src = attr.get("src", "")
            if src and "mmbiz" not in src:
                self.problems.append(f"图片不是 mmbiz URL，会被微信过滤: {src[:80]}")


def main():
    if len(sys.argv) != 2:
        print("用法: python3 scripts/check_html.py <article.html>")
        return 2
    path = Path(sys.argv[1])
    if not path.is_file():
        print(f"找不到文件: {path}")
        return 2
    text = path.read_text(encoding="utf-8")
    checker = Checker()
    checker.feed(text)
    problems = checker.problems
    for tag, count in sorted(checker.missing_style.items()):
        problems.append(f"<{tag}> 有 {count} 个没写内联 style，不能指望容器继承")
    if re.search(r":(before|after)\b", text):
        problems.append("用了伪元素 :before/:after，微信不支持")
    if len(text) >= 20000:
        problems.append(f"正文 {len(text)} 字符，达到 add_draft 上限 2 万")
    if len(text.encode("utf-8")) >= 1024 * 1024:
        problems.append("正文达到 1MB 上限")

    print(f"HTML {len(text)} 字符 / {len(text.encode('utf-8'))} 字节")
    for p in problems:
        print(f"问题: {p}")
    print("检查通过" if not problems else f"检查未通过，共 {len(problems)} 个问题")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
