"""epub_forge — EPUB 拆分、重排与目录生成工具.

纯标准库(zipfile + xml) + beautifulsoup4（lxml 可选）实现，不依赖 ebooklib，
以便完整控制内部资源路径重写与 NCX/Nav 双目录生成。
"""

import warnings as _warnings

try:  # bs4 >= 4.11
    from bs4 import XMLParsedAsHTMLWarning as _XMLWarn
    # 刻意用 HTML 解析器宽容处理真实世界不规范的 XHTML，抑制其提示。
    _warnings.filterwarnings("ignore", category=_XMLWarn)
except ImportError:  # pragma: no cover
    pass

from .models import Book, Chapter
from .reader import DRMError, read_epub
from .writer import write_epub

__version__ = "1.1.0"
__all__ = ["Book", "Chapter", "DRMError", "read_epub", "write_epub", "__version__"]
