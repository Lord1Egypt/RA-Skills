"""Make untrusted text safe to place in Obsidian Markdown."""
from __future__ import annotations

import re


def inert_markdown(text: str) -> str:
    # Escape backslashes first so external text cannot undo code/heading escapes.
    text = text.replace("\\", "\\\\")
    text = text.replace("<!-- BOOK_CAPTURE:", "&lt;!-- BOOK_CAPTURE:")
    text = re.sub(r"(?m)^([ \t]{0,3})(#{1,6})(?=\s|$)", lambda m: m[1] + "\\" + m[2], text)
    return text.replace(chr(96), chr(92) + chr(96)).replace("~", "\\~")


def inert_table_cell(text: str) -> str:
    return inert_markdown(text).replace("|", "\\|").replace("\n", " ")
