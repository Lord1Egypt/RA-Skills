"""EPUB 数据模型.

所有内部资源引用（图片/样式/字体/章节间链接等）在读入阶段统一规范化为
「OPF 包根相对路径」(posix 形式，不带前导 ./ 或 /)，例如:
    images/pic1.jpg
    styles/main.css
    text/chapter2.xhtml#note1
章节正文 HTML 只保留 <body> 片段；样式表引用单独记录在 Chapter.styles。
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field


@dataclass
class Chapter:
    """一个章节（通常对应 spine 中的一个 XHTML 文档，或拆分/合并后的逻辑章节）。"""

    id: str                       # 包内唯一 id（写回时会重排为 chN）
    title: str                    # 章节标题（用于目录）
    html: str = ""                # <body> 片段（含标签）；资源引用为 OPF 相对路径
    text: str = ""                # 纯文本（用于字数统计与标题识别）
    level: int = 1                # 目录层级（1 = 顶层）
    href: str = ""                # 原始 OPF 相对路径（用于链接重定向）
    styles: list[str] = field(default_factory=list)       # OPF 相对的 css 引用
    head_styles: list[str] = field(default_factory=list)  # <head> 内联 <style>（url 已规范化）
    body_attrs: dict[str, str] = field(default_factory=dict)  # <body> 的 class/style 等
    in_toc: bool = True           # 是否出现在原书目录（False = 续页，如 calibre 的 _split_001）
    linear: bool = True           # spine linear 属性（False = 注释页等非线性内容）
    alias_hrefs: list[str] = field(default_factory=list)  # 被合并进来的其它源文件路径

    @property
    def char_count(self) -> int:
        return len(self.text or "")

    def summary(self, width: int = 40) -> str:
        t = (self.title or "(无标题)")[:width]
        return f"[L{self.level}] {t}  ({self.char_count}字)"


@dataclass
class Book:
    """一本书的内存模型：元数据 + 有序章节 + 资源。"""

    title: str = "未命名"
    language: str = "zh-CN"
    identifier: str = ""
    authors: list[str] = field(default_factory=list)
    publisher: str = ""
    chapters: list[Chapter] = field(default_factory=list)
    styles: dict[str, str] = field(default_factory=dict)   # css OPF 相对路径 -> css 文本
    # 二进制资源 OPF 相对路径 -> bytes。read_epub 填的是 LazyAssets（Mapping），
    # 真正访问时（写 EPUB）才从 zip 读字节——避免大书数百 MB 图片一次性占内存。
    assets: Mapping[str, bytes] = field(default_factory=dict)
    asset_types: dict[str, str] = field(default_factory=dict)  # 资源 -> 原 media-type
    cover: str = ""               # 封面图 OPF 相对路径（每个分册都会带上）
    extra_meta: dict[str, str] = field(default_factory=dict)

    @property
    def total_chars(self) -> int:
        return sum(c.char_count for c in self.chapters)

    def chapter_titles(self) -> list[str]:
        return [c.title for c in self.chapters]
