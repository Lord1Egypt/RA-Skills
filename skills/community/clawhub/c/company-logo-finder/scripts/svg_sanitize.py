#!/usr/bin/env python3
"""Clean an SVG so it is safe to inline in a web page or open in a browser.

Rebuilds the file from an allowlist: only drawing elements and attributes are copied. Scripts, event handlers,
foreignObject, links to other files (href, src and xlink:href pointing anywhere but #fragment, plus PNG, JPEG, GIF or
WebP pictures embedded as data: in <image>), CSS @import, url() to anything but #id, image-set() and the other functions
that load a picture, CSS escapes (a backslash, in a style sheet, a style attribute or any other value, as an escape can
spell any of them), expression(), javascript: and behaviors, and animation that rewrites a link or a handler are all
removed, in style attributes and presentation attributes as in <style>. A DTD or entities make the file refused. Text
inside the file is kept as drawing data only; a title or a description is kept as its text alone, with no element
inside it (a page reads what stands there as HTML). Custom properties (--brand: #e11d48) are kept, their values
checked as any other value is.

The file's own style sheet styles the file's own drawing, also inlined in a page beside other logos: every class and
id of the file is renamed with a suffix from a hash of the clean file (.st0 is .st0-ps-<10 hex digits>, in its
attributes, its references and its rules alike), a rule that styles by type, id or attribute is held to the file's
root and what it holds, :root means that root, and @keyframes names carry the same suffix. So `.st0`, `path` or `body`
in one logo never reaches the page or another logo beside it. Declarations that would lift the logo's box out of its
place in the page (fixed or sticky position, absolute, z-index) or join the page's counters, anchors or view
transitions by name are removed; relative and static position keep their offsets, as the logo draws on its own.
Absolute stays on one root only, a hidden sprite sheet (a root that gives itself no size), and that root is then held
to it by the cleaner's own declarations (SPRITE_PIN), whatever its style sheet says: no size, nothing shown.

find_logo.py and svg_recolor.py use this module; it also runs on its own:

  python3 svg_sanitize.py logo.svg logo.clean.svg

Python 3.9+ standard library only. Reads and writes local files only.
"""
import argparse
import base64
import collections
import functools
import hashlib
import html
import math
import re
import sys
import time
import xml.etree.ElementTree as ET

VERSION = "1.0.10"
SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
XML_NS = "http://www.w3.org/XML/1998/namespace"
MAX_BYTES = 10 * 1024 * 1024
MAX_DEPTH = 128  # elements inside one another; a logo nests a few dozen at most

EPILOG = """exit codes:
  0  the clean SVG was written
  1  unexpected error
  2  the input is not a usable SVG (it does not parse, is not an SVG, has a DTD or entities, or nests elements
     more than 128 deep)

example:
  python3 svg_sanitize.py public/logos/stripe.com.svg public/logos/stripe.com.clean.svg
"""

ELEMENTS = (
    "svg", "g", "defs", "symbol", "use", "title", "desc", "switch", "a", "style",
    "path", "rect", "circle", "ellipse", "line", "polyline", "polygon", "text", "tspan", "textPath", "image",
    "linearGradient", "radialGradient", "stop", "clipPath", "mask", "pattern", "marker",
    "filter", "feBlend", "feColorMatrix", "feComponentTransfer", "feComposite", "feConvolveMatrix",
    "feDiffuseLighting", "feDisplacementMap", "feDistantLight", "feDropShadow", "feFlood", "feFuncA", "feFuncB",
    "feFuncG", "feFuncR", "feGaussianBlur", "feImage", "feMerge", "feMergeNode", "feMorphology", "feOffset",
    "fePointLight", "feSpecularLighting", "feSpotLight", "feTile", "feTurbulence",
    "animate", "animateMotion", "animateTransform", "set", "mpath",
)
ELEMENT_MAP = {name.lower(): name for name in ELEMENTS}
# elements that run code or pull in other content: removing one counts as removing something unsafe
UNSAFE_ELEMENTS = {"script", "foreignobject", "iframe", "embed", "object", "handler", "listener", "cursor", "font-face-uri",
                   "font-face-src", "tref", "altglyph", "altglyphdef", "glyphref", "color-profile", "html", "body", "link",
                   "meta", "base", "audio", "video", "canvas", "discard"}
ANIMATIONS = {"animate", "animateMotion", "animateTransform", "set"}
# elements whose href may point at a #fragment (image may also hold an embedded raster picture)
LINKING = {"a", "use", "image", "feImage", "textPath", "mpath", "linearGradient", "radialGradient", "pattern", "filter",
           "animate", "animateMotion", "animateTransform", "set"}
NOT_DRAWN = {"defs", "clipPath", "mask", "symbol", "marker", "pattern", "linearGradient", "radialGradient", "filter",
             "title", "desc", "style"}

ATTRIBUTES = (
    # core and structure
    "id", "class", "style", "lang", "role", "focusable", "version", "baseProfile", "x", "y", "width", "height",
    "viewBox", "preserveAspectRatio", "transform", "requiredFeatures", "requiredExtensions", "systemLanguage",
    # presentation
    "alignment-baseline", "baseline-shift", "clip", "clip-path", "clip-rule", "color", "color-interpolation",
    "color-interpolation-filters", "color-rendering", "direction", "display", "dominant-baseline", "enable-background",
    "fill", "fill-opacity", "fill-rule", "filter", "flood-color", "flood-opacity", "font", "font-family", "font-size",
    "font-size-adjust", "font-stretch", "font-style", "font-variant", "font-weight", "glyph-orientation-horizontal",
    "glyph-orientation-vertical", "image-rendering", "isolation", "letter-spacing", "lighting-color", "marker",
    "marker-end", "marker-mid", "marker-start", "mask", "mask-type", "mix-blend-mode", "opacity", "overflow",
    "paint-order", "pointer-events", "shape-rendering", "stop-color", "stop-opacity", "stroke", "stroke-dasharray",
    "stroke-dashoffset", "stroke-linecap", "stroke-linejoin", "stroke-miterlimit", "stroke-opacity", "stroke-width",
    "text-anchor", "text-decoration", "text-rendering", "transform-origin", "transform-box", "unicode-bidi",
    "vector-effect", "visibility", "word-spacing", "writing-mode",
    # geometry and text
    "cx", "cy", "r", "rx", "ry", "x1", "y1", "x2", "y2", "d", "points", "pathLength", "fx", "fy", "fr", "dx", "dy",
    "rotate", "textLength", "lengthAdjust", "startOffset", "method", "spacing", "side",
    # paint servers, clips, masks and markers
    "gradientUnits", "gradientTransform", "spreadMethod", "offset", "patternUnits", "patternContentUnits",
    "patternTransform", "clipPathUnits", "maskUnits", "maskContentUnits", "markerWidth", "markerHeight", "markerUnits",
    "refX", "refY", "orient",
    # filters
    "filterUnits", "primitiveUnits", "filterRes", "in", "in2", "result", "stdDeviation", "edgeMode", "mode", "type",
    "values", "operator", "k1", "k2", "k3", "k4", "radius", "scale", "xChannelSelector", "yChannelSelector",
    "baseFrequency", "numOctaves", "seed", "stitchTiles", "tableValues", "slope", "intercept", "amplitude", "exponent",
    "kernelMatrix", "kernelUnitLength", "order", "divisor", "bias", "targetX", "targetY", "preserveAlpha",
    "surfaceScale", "specularConstant", "specularExponent", "diffuseConstant", "azimuth", "elevation", "z",
    "pointsAtX", "pointsAtY", "pointsAtZ", "limitingConeAngle",
    # animation
    "attributeName", "attributeType", "begin", "dur", "end", "min", "max", "restart", "repeatCount", "repeatDur",
    "calcMode", "keyTimes", "keySplines", "keyPoints", "from", "to", "by", "additive", "accumulate", "path",
)
ATTRIBUTE_MAP = {name.lower(): name for name in ATTRIBUTES}
OPEN_ATTRIBUTE_RE = re.compile(r"^(?:data|aria)-[a-z0-9][a-z0-9_.-]*$")
# what an animation may change: shapes, paint, opacity and transforms, never a link, a handler or a style
ANIMATABLE = {"opacity", "fill", "fill-opacity", "stroke", "stroke-opacity", "stroke-width", "stroke-dasharray",
              "stroke-dashoffset", "stop-color", "stop-opacity", "transform", "x", "y", "x1", "y1", "x2", "y2", "cx",
              "cy", "r", "rx", "ry", "width", "height", "d", "points", "offset", "visibility", "display", "color",
              "flood-color", "flood-opacity", "stddeviation", "dx", "dy", "pathlength", "gradienttransform",
              "patterntransform", "startoffset", "font-size", "letter-spacing", "viewbox", "rotate"}
CSS_FUNCTIONS = {"rgb", "rgba", "hsl", "hsla", "hwb", "lab", "lch", "oklab", "oklch", "color", "color-mix", "url", "calc",
                 "min", "max", "clamp", "var", "translate", "translatex", "translatey", "translate3d", "rotate",
                 "rotatex", "rotatey", "rotatez", "scale", "scalex", "scaley", "scale3d", "matrix", "matrix3d", "skew",
                 "skewx", "skewy", "perspective", "cubic-bezier", "steps", "linear", "blur", "brightness", "contrast",
                 "drop-shadow", "grayscale", "hue-rotate", "invert", "opacity", "saturate", "sepia"}
CSS_KEEP_AT = {"media", "supports"}
CSS_KEYFRAMES = {"keyframes", "-webkit-keyframes"}
# what would lift an inlined logo out of its place in the page, over the page's own text and controls (a stacking
# order), and the page-wide names an element takes part in by name, whatever selected it: counters (the page's
# numbered headings and lists), anchors, view transitions and scroll and view timelines. No SVG shape is drawn by any
# of them. position keeps relative and static (offsets with them, as the logo draws on its own); absolute only in a
# file whose root gives itself no size (a hidden sprite sheet, _of_no_size), and that root is then held to no size
# and no paint by the cleaner (SPRITE_PIN): nothing to lay over the page; fixed and sticky never. `all` is every one
# of them in one word: all:inherit gives the root the position, the stacking order and the names of the element of the
# page it was placed in (a fixed header, say), so it goes too, whatever its value.
PAGE_LAYOUT = {"z-index", "counter-reset", "counter-increment", "counter-set", "anchor-name", "anchor-scope",
               "view-transition-name", "view-transition-class", "scroll-timeline", "scroll-timeline-name",
               "view-timeline", "view-timeline-name", "timeline-scope", "all"}
KEPT_POSITIONS = ("relative", "static")
# display takes plain keywords and never list-item: a logo drawn as a list item counts in the page's own numbered
# list (Firefox numbers the next item one higher), and var() or an escape could spell the same word
_PLAIN_DISPLAY_RE = re.compile(r"[a-z-]+", re.A)
_INVISIBLE_RE = re.compile("[\\x00-\\x20\\x7f-\\x9f\\u00ad\\u200b-\\u200f\\u2028\\u2029\\u2060\\ufeff]+")
_SCRIPTY_RE = re.compile(r"(?:java|vb|live)script:|data:(?!image/(?:png|jpe?g|gif|webp)[;,])|expression\(|@import|"
                         r"-moz-binding|behavior:|binding:")
_RASTER_DATA_RE = re.compile(r"data:image/(?:png|jpe?g|gif|webp);base64,[A-Za-z0-9+/=\s]*", re.I)
# a number is read one way only (digits, then a dot and digits): a pattern that could split a run of digits two ways
# would try every split before it fails, quadratic in the length
# (the digits 0 to 9 only: a browser reads no other digit as a number, and float() reads them all)
_NUMBER_RE = re.compile(r"^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?$")
_LENGTH_RE = re.compile(r"^([+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?)\s*(px|pt|pc|mm|cm|in)?$", re.I)
MAX_NUMBER_CHARS = 64  # a number or length longer than this is not one a drawing writes, and is not read
_UNIT_PX = {None: 1.0, "px": 1.0, "pt": 4.0 / 3.0, "pc": 16.0, "mm": 96.0 / 25.4, "cm": 96.0 / 2.54, "in": 96.0}


class SvgError(ValueError):
    """The input is not a usable SVG; the message says why in plain words."""


class SvgTimeLimit(SvgError):
    """The run's time limit came before the SVG was checked."""


TIME_CHECK_EVERY = 256  # elements copied, selectors matched or drawing steps taken between looks at the clock


def _in_time(deadline):
    if deadline is not None and time.monotonic() > deadline:
        raise SvgTimeLimit("reached the time limit (--time-limit) before it was checked")


def _split(name):
    if isinstance(name, str) and name.startswith("{"):
        ns, local = name[1:].split("}", 1)
        return ns, local
    return "", name if isinstance(name, str) else ""


def norm_text(value):
    """A value as a browser reads it: entities decoded (twice, for double-escaped ones), every space, tab, line break
    and control or invisible character removed, lowercase."""
    text = str(value or "")
    for _ in range(2):
        text = html.unescape(text)
    return _INVISIBLE_RE.sub("", text).lower()


def escaped(value):
    """Whether the value holds a backslash as written or once its entities are decoded (once or twice, as norm_text
    reads it). A backslash is a CSS escape: a browser reads ur\\6c ( or \\75 rl( as url(, so no value or style sheet
    that holds one is kept, whichever function, property or attribute it would spell."""
    text = str(value or "")
    for _ in range(3):
        if "\\" in text:
            return True
        text = html.unescape(text)
    return False


# CSS functions besides url() that load a picture from an address, which they may take as a string
# (image-set("https://...") is read in a presentation attribute such as mask as in a style sheet), matched in a value
# read as norm_text reads it
_LOADING_RE = re.compile(r"(?<![a-z0-9_-])(?:-[a-z]+-)?(?:image-set|image|image-rect|cross-fade|element|src)\(")


def _urls_are_fragments(normalized):
    """Every url(...) in an already normalized value points at #id in this file."""
    for m in re.finditer(r"url\(", normalized):
        at = m.end()
        while at < len(normalized) and normalized[at] in "'\"":
            at += 1
        if not normalized.startswith("#", at):
            return False
    return True


def safe_value(value):
    """An attribute value that loads nothing and runs nothing: no backslash escapes, no script schemes, no data: but
    raster pictures, no url() but #id, no other function that loads a picture (image-set() and the like)."""
    if escaped(value):
        return False
    text = norm_text(value)
    return not _SCRIPTY_RE.search(text) and not _LOADING_RE.search(text) and _urls_are_fragments(text)


def is_fragment(value):
    raw = str(value or "").strip()
    return raw.startswith("#") and norm_text(raw).startswith("#") and safe_value(raw)


def is_raster_data(value):
    return bool(_RASTER_DATA_RE.fullmatch(str(value or "").strip()))


# ---------------------------------------------------------------- CSS

def _split_top(text, sep):
    """Split on sep outside quotes and brackets."""
    parts, depth, quote, start = [], 0, None, 0
    for i, ch in enumerate(text):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
        elif ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        elif ch == sep and depth == 0:
            parts.append(text[start:i])
            start = i + 1
    parts.append(text[start:])
    return parts


_CSS_SPACE = " \t\n\r\f"


def class_tokens(value):
    """The classes of a class attribute as browsers read it: split at ASCII whitespace only (a no-break space, U+0085 or
    an ideographic space is part of a class)."""
    return [c for c in re.split("[ \t\n\r\f]+", value or "") if c]


def _plain_urls(value):
    """Every url( in the value, as written, is a quoted string or a plain address up to its ")": a quote, a bracket or
    a brace inside an unquoted url(), or a space before more of it, makes a browser read the rest of the sheet another
    way than this cleaner does, so such a value is not kept. (Found in the value's ASCII lower case, which is as long
    as the value: lower() writes a capital dotted I as two characters, and every url( after one was then looked at a
    character late, its "#" passed over and the quote behind it taken for the start of a string.)"""
    low, at = value.translate(_ASCII_LOWER), 0
    while True:
        at = low.find("url(", at)
        if at < 0:
            return True
        at += 4
        while at < len(value) and value[at] in _CSS_SPACE:
            at += 1
        if at < len(value) and value[at] in "'\"":
            continue  # a string: read as one by both (it holds no line break, see sanitize_stylesheet)
        end = value.find(")", at)
        inner = value[at:] if end < 0 else value[at:end]
        if end < 0 or any(ch in "'\"({}" for ch in inner) or inner.strip(_CSS_SPACE) != inner.rstrip(_CSS_SPACE) or \
                any(ch in _CSS_SPACE for ch in inner.strip(_CSS_SPACE)):
            return False
        at = end + 1


def _nests(text):
    """Every ( and [ outside quotes is closed by its own ) or ], in order, and every quote is closed: what a browser
    reads as one block this cleaner reads as one too (":is(a,.x]b)" or "rgb(" alone are read another way)."""
    stack, quote = [], None
    for ch in text:
        if quote:
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
        elif ch in "([":
            stack.append(")" if ch == "(" else "]")
        elif ch in ")]":
            if not stack or stack.pop() != ch:
                return False
    return not stack and quote is None


def _safe_css_value(value):
    # (a style attribute's value too: an escape spells a function name the checks below would not see, see escaped)
    if (escaped(value) or "{" in str(value or "") or "}" in str(value or "") or not _plain_urls(str(value or ""))
            or not _nests(str(value or ""))):
        return False
    text = norm_text(value)
    if _SCRIPTY_RE.search(text) or not _urls_are_fragments(text):
        return False
    # a CSS function name touches its "(": spaces stay here so "and (min-width: 1px)" is no function, while
    # invisible characters go so "image-set\u200b(" still counts as one
    spaced = str(value or "")
    for _ in range(2):
        spaced = html.unescape(spaced)
    spaced = re.sub("[\\x00-\\x08\\x0e-\\x1f\\x7f-\\x9f\\u00ad\\u200b-\\u200f\\u2060\\ufeff]+", "", spaced).lower()
    for m in re.finditer(r"(?<![a-z0-9_-])(?=([a-z0-9_-]+))\1\(", spaced):
        name = m.group(1).lstrip("0123456789")  # a name starts with a letter, _ or -
        if name and name not in CSS_FUNCTIONS:
            return False
    return True


_CUSTOM_PROPERTY_RE = re.compile(r"--[A-Za-z0-9_-]{1,200}")


class _Absolute:
    """position:absolute is kept (the file's root is a hidden sprite sheet, see PAGE_LAYOUT); kept counts the
    declarations that were, so the root is held to no size (SPRITE_PIN) wherever one stands."""

    def __init__(self):
        self.kept = 0


_DECLARATION_MARK_RE = re.compile(r"\\.|/\*|[\"'()\[\]{};]", re.S)
_STRING_MARK_RE = {'"': re.compile(r'''\\.|["\n\r\f]''', re.S), "'": re.compile(r"""\\.|['\n\r\f]""", re.S)}
_CLOSERS = {")": "(", "]": "[", "}": "{"}


def _plain_display(value):
    """Whether a value of display is plain keywords, none of them list-item or inherit (inside a page's list item,
    inherit is list-item). A comment stands for a space, and one left open runs to the end, as a browser reads it."""
    words, at = [], 0
    while at < len(value):
        start = value.find("/*", at)
        end = value.find("*/", start + 2) if start >= 0 else -1
        words += value[at:start if start >= 0 else len(value)].lower().split()
        at = end + 2 if end >= 0 else len(value)
    return bool(words) and all(_PLAIN_DISPLAY_RE.fullmatch(word) and word != "inherit" and "list-item" not in word
                               for word in words)


def _declarations(text, deadline=None):
    """(the declarations of a style attribute or a rule's body as a browser reads them, how many it throws away as
    read). One pass, as a browser's tokenizer goes: a comment is no part of the text and stands for a space (a quote
    inside one opens no string, and a name with one in it is two names), but inside a string /* is text; nothing is
    read after a comment left open; a string ends at its quote, and one left open at the end ends there; a string
    broken by a line break makes its whole declaration void, and the next one starts after the following ";"; a
    backslash takes the character after it with it; and a ";" inside ( ), [ ], { } or a string ends no declaration.
    Read as written, a quote inside a comment held the declarations after it inside one value, and a browser applied
    them (position:fixed, z-index). SvgTimeLimit past the deadline."""
    found, piece, open_blocks, void, thrown, pos, marks = [], [], [], False, 0, 0, 0

    def end():
        nonlocal piece, void, thrown
        if void:
            thrown += 1
        else:
            found.append("".join(piece))
        piece, void = [], False

    while True:
        m = _DECLARATION_MARK_RE.search(text, pos)
        if m is None:
            piece.append(text[pos:])
            break
        marks += 1
        if marks % TIME_CHECK_EVERY == 0:
            _in_time(deadline)
        piece.append(text[pos:m.start()])
        mark, pos = m.group(), m.end()
        if mark == "/*":
            close = text.find("*/", pos)
            if close < 0:
                thrown += 1
                break
            piece.append(" ")
            pos = close + 2
        elif mark in "\"'":
            start = m.start()
            while True:
                marks += 1
                if marks % TIME_CHECK_EVERY == 0:
                    _in_time(deadline)
                s = _STRING_MARK_RE[mark].search(text, pos)
                if s is None:
                    # left open at the end: it ends there
                    piece.append(text[start:] + mark)
                    pos = len(text)
                    break
                pos = s.end()
                if s.group() == mark:
                    piece.append(text[start:pos])
                    break
                if s.group()[0] != "\\":
                    void = True
                    break
        elif mark == ";" and not open_blocks:
            end()
        elif mark in "([{":
            open_blocks.append(mark)
            piece.append(mark)
        elif mark in _CLOSERS:
            if open_blocks and open_blocks[-1] == _CLOSERS[mark]:
                open_blocks.pop()
            piece.append(mark)
        else:
            piece.append(mark)
    end()
    return found, thrown


def sanitize_declarations(text, absolute=None, deadline=None):
    """Return (clean declarations, number removed) for a style attribute or a rule's body; absolute (an _Absolute)
    keeps position:absolute. The text is read as a browser reads it (_declarations); what is kept is written without
    its comments, each declaration whole. SvgTimeLimit past the deadline."""
    kept = []
    found, removed = _declarations(text or "", deadline)
    for n, decl in enumerate(found):
        if n % TIME_CHECK_EVERY == TIME_CHECK_EVERY - 1:
            _in_time(deadline)
        if not decl.strip():
            continue
        if ":" not in decl or "/*" in decl:
            removed += 1
            continue
        prop, value = decl.split(":", 1)
        prop = prop.strip()
        # a custom property (--brand: #e11d48) keeps its name as written, as names are case-sensitive: a logo colored
        # by var(--brand) draws black without it. Its value is checked as any other value is.
        custom = bool(_CUSTOM_PROPERTY_RE.fullmatch(prop))
        prop = prop if custom else prop.lower()
        value = value.strip()
        place = _important(value)[0].strip().lower() if prop == "position" else None
        if (not (custom or re.fullmatch(r"-?[a-z][a-z0-9-]*", prop))
                or prop in ("behavior", "-moz-binding", "binding", "src") or prop in PAGE_LAYOUT
                or not value or not _safe_css_value(value)
                or (prop == "display" and not _plain_display(_important(value)[0]))
                or (prop == "position" and place not in KEPT_POSITIONS
                    and not (place == "absolute" and isinstance(absolute, _Absolute)))):
            removed += 1
            continue
        if place == "absolute":
            absolute.kept += 1
        kept.append("%s:%s" % (prop, value))
    return ";".join(kept), removed


def _css_blocks(text):
    """Parse a style sheet into (prelude, body) pairs at the top level; body is None for an at-rule ending in ;."""
    items, i, n = [], 0, len(text)
    while i < n:
        j, quote = i, None
        while j < n:
            ch = text[j]
            if quote:
                if ch == quote:
                    quote = None
            elif ch in "'\"":
                quote = ch
            elif ch in "{;":
                break
            j += 1
        prelude = text[i:j].strip()
        if j >= n:
            if prelude:
                items.append((prelude, None))
            break
        if text[j] == ";":
            items.append((prelude, None))
            i = j + 1
            continue
        depth, k, quote = 1, j + 1, None
        while k < n and depth:
            ch = text[k]
            if quote:
                if ch == quote:
                    quote = None
            elif ch in "'\"":
                quote = ch
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
            k += 1
        items.append((prelude, text[j + 1:k - 1] if depth == 0 else None))
        i = k
    return items


def _strip_comments(css):
    """The style sheet without its /* */ comments; an unclosed /* stays (and refuses the sheet)."""
    out, pos = [], 0
    while True:
        start = css.find("/*", pos)
        end = css.find("*/", start + 2) if start >= 0 else -1
        if end < 0:
            out.append(css[pos:])
            return "".join(out)
        out.append(css[pos:start])
        pos = end + 2


def _string_cut(css):
    """Where the sheet is cut, or None: at the start of the top-level rule that holds a quoted string broken by a line
    break, or left open at the end. A browser ends such a string there and reads what follows another way than as it
    is written, or reads it into the string; what came before it reads the same for both."""
    quote, depth, start = None, 0, 0
    for i, ch in enumerate(css):
        if quote:
            if ch == quote:
                quote = None
            elif ch in "\n\r\f":
                return start
            continue
        if ch in "'\"":
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth = max(0, depth - 1)
            if not depth:
                start = i + 1
        elif ch == ";" and not depth:
            start = i + 1
    return start if quote else None


def sanitize_stylesheet(text, _depth=0, absolute=None):
    """Return (clean style sheet, number removed): rules keep only safe declarations; @media and @supports keep their
    safe rules, @keyframes its safe frames; @import, @font-face, @namespace and every other at-rule go. A string
    broken by a line break or left open cuts the sheet where its rule starts (_string_cut)."""
    css = text or ""
    if escaped(css) or "<" in css:
        return "", 1
    css = _strip_comments(css)
    if "/*" in css or _depth > 3:
        return "", 1
    out, removed = [], 0
    cut = _string_cut(css)
    if cut is not None:
        css, removed = css[:cut], 1
    for prelude, body in _css_blocks(css):
        low = norm_text(prelude)
        if body is None:
            removed += 1
            continue
        if prelude.startswith("@"):
            name = re.match(r"@([a-z-]*)", prelude.lower()).group(1)
            if name in CSS_KEEP_AT and _safe_css_value(prelude[len(name) + 1:]):
                inner, gone = sanitize_stylesheet(body, _depth + 1, absolute)
                removed += gone
                if inner:
                    out.append("%s{%s}" % (prelude, inner))
                continue
            if name in CSS_KEYFRAMES and re.fullmatch(r"@[a-z-]+\s+[A-Za-z0-9_-]+", prelude.strip()):
                frames = []
                for sel, decls in _css_blocks(body):
                    clean, gone = sanitize_declarations(decls or "", absolute)
                    removed += gone
                    if decls is not None and re.fullmatch(r"[a-z0-9%.,\s]+", sel.lower()) and clean:
                        frames.append("%s{%s}" % (sel, clean))
                    elif decls is None:
                        removed += 1
                if frames:
                    out.append("%s{%s}" % (prelude.strip(), "".join(frames)))
                continue
            removed += 1
            continue
        if (not prelude or re.search(r"[{};]", prelude) or "url(" in low or not _nests(prelude)
                or ":" in re.sub(r"::?[a-z-]+(\([^()]*\))?", "", low)):
            removed += 1
            continue
        clean, gone = sanitize_declarations(body, absolute)
        removed += gone
        if clean:
            out.append("%s{%s}" % (prelude, clean))
    return "".join(out), removed


# ---------------------------------------------------------------- the style sheet keeps to its own drawing

# A <style> inside an SVG inlined in a page is a style sheet of the whole page: its `.st0` reaches every other logo's
# .st0, its `path` every path on the page, its `body` and `:root` the page itself, and two logos' gradients named
# SVGID_1_ are one gradient. So a file's names and rules are scoped to it, SCOPE being ps- and 10 hex digits of the
# clean file's sha256, which the root <svg> carries as a class (only the root's own: a scope that a part of the file
# carries, such as a logo cleaned before it was drawn into this one, is a name like any other):
# - every class and every id of the file is renamed where it stands (.st0 is .st0-SCOPE, SVGID_1_ is SVGID_1_-SCOPE),
#   in its attributes, its references (url(#), href, begin and end, aria-*) and its rules alike;
# - a rule whose every selector styles by a class of the element it styles (.st0, .g .st0) is that rule renamed, of
#   the weight it had: every renderer reads it, and it reaches the shapes a <use> draws, which carry the class;
# - any other rule (by type, id or attribute, :root, :scope or &) is written twice, at its own place: for browsers,
#   inside @supports (--SCOPE:1), held to the file by :where(.SCOPE *,[class*="SCOPE"],[class*="SCOPE"] *) on the part
#   it styles, which weighs nothing, :root and :scope as .SCOPE, & as :where(.SCOPE), an attribute selector on class,
#   id, href or any other attribute the scope renames read on the file's own values (_class_attr, _renamed_attr); and as
#   written (names renamed) inside @media SCOPE, a media type no browser applies and ImageMagick's librsvg 2.40 does,
#   which reads neither @supports nor :where(): it reads the rule as it read the file's own. The copy a <use> draws
#   sits outside the root and carries only its own attributes: the element a <use> names carries the class -SCOPE
#   when it has no class (review114 #3: no other element gets one, as librsvg 2.40 styles an element without an
#   attribute only once it has one), and what is inside it is reached as inside an element of the scope. Inside an
#   @media librsvg applies (media types only), the copy for browsers is @media ...{@supports (--SCOPE:1){...}}, as
#   librsvg drops the rest of a block at a :where() it cannot parse (review114 #2). A rule inside @media with a
#   condition librsvg does not apply (a feature, only, not) or inside @supports is written once, for browsers, where
#   it stands. ImageMagick's own MSVG reads no rule inside an at-rule; at the top level it reads a class rule on an
#   element whose class is that class, and of any other rule only its stop-color, whatever the selector (the last one
#   is the color of the stops a <use> draws that have none): a rule written twice that sets stop-color leaves it at
#   its place in a rule of the class _-SCOPE (or __-SCOPE...), which no element carries (review114 #5).
SCOPE_RE = re.compile(r"ps-[0-9a-f]{10}")
# a scope where any file carries one (a class, a suffix of a class or id, a selector, a keyframes name's suffix)
_SCOPE_TOKEN_RE = re.compile(r"(?<!\w)ps-[0-9a-f]{10}(?![\w-])")
# (1.0.3 wrote it without the last part: a file it cleaned is read the same)
_SCOPE_WHERE_RE = re.compile(r':where\(\.(ps-[0-9a-f]{10}) \*,\[class\*="\1"\](?:,\[class\*="\1"\] \*)?\)')
_ROOT_WHERE_RE = re.compile(r":where\(\.(ps-[0-9a-f]{10})\)")  # a top-level & (_root_is_scope)
# the two places a rule is written twice (see above): for librsvg (one rule in each), and for browsers
_IM_COPY_RE = re.compile(r"@media[ \t\n\r\f]+ps-[0-9a-f]{10}[ \t\n\r\f]*$", re.I)
_BROWSER_COPY_RE = re.compile(r"@supports[ \t\n\r\f]*\([ \t\n\r\f]*--ps-[0-9a-f]{10}[ \t\n\r\f]*:[ \t\n\r\f]*1[ \t\n\r\f]*\)"
                              r"[ \t\n\r\f]*$", re.I)
_MEDIA_TYPE_RE = re.compile(r"[A-Za-z][\w-]*")
_SCOPE_MARK = "ps-0000000000"  # stands in for a scope where only the shape of a selector counts (_by_class)
# a class name as CSS reads it: letters, digits, _ and -, and any character past ASCII, not starting with a digit, nor
# with a hyphen and a digit (-- starts one: .--brand)
_CLASS_NAME_RE = re.compile(r"(?:--|-?[A-Za-z_\x80-\U0010ffff])[\w\x80-\U0010ffff-]*")
# what follows a . or # in a selector and is renamed with it, a name or not (.1a is no class to a browser, and is one
# to ImageMagick's MSVG)
_NAME_CHARS_RE = re.compile(r"[\w\x80-\U0010ffff-]+")
_PSEUDO_ELEMENTS = (":before", ":after", ":first-line", ":first-letter")
# an attribute selector on the class attribute (no namespace, or any): [class], [class~=st0], [*|class^="st" i]
_CLASS_ATTR_RE = re.compile(r"""^\s*(?:\*?\|)?class\s*(?:([~|^$*]?=)\s*(?:"([^"]*)"|'([^']*)'|([^\s"']+))\s*(?:([iIsS])\s*)?)?$""")
_ASCII_LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")
# what no style sheet keeps as written (sanitize_stylesheet), so no class value holding it is written into one
_UNWRITABLE_RE = re.compile(r"[\\<{};\x00-\x08\x0a-\x1f\x7f]|url\(|/\*|\*/", re.I)
_CLASS_TOKEN_RE = re.compile(r"[^ \t\n\r\f]+")
# a line break in a class value is a tab once renamed: the same space between classes, and one a sheet can write
_BREAKS_AS_TABS = {10: 9, 12: 9, 13: 9}
MAX_CLASS_ATTR_TEXT = 262144  # characters one file's attribute selectors on class are written as exactly, in all
MAX_SELECTOR_COPIES = 64  # selectors one selector is written as, for the s flag over several values (_expand)
# values one file's attribute selectors are read on, in all (each selector reads every value of its attribute once):
# past it a selector is read near (review114 #7: 3,000 [class~=x i] over 30,000 class values took 495 s)
MAX_ATTR_READS = 3000000
# what an id is referred to by, besides href: url(#id) anywhere, an animation's begin and end, aria-* lists
_URL_REF_RE = re.compile(r"""url\([ \t\n\r\f]*(['"]?)#([^'")\s]+)\1[ \t\n\r\f]*\)""", re.I)
_SYNC_REF_RE = re.compile(r"(?<![\w.-])([A-Za-z_][\w-]*)(?=\.)")
ID_LIST_ATTRIBUTES = ("aria-labelledby", "aria-describedby", "aria-details", "aria-controls", "aria-owns",
                      "aria-flowto", "aria-errormessage", "aria-activedescendant")
# the keywords of each property of the animation shorthand; an identifier none of them still takes is the name
ANIMATION_KEYWORDS = (("ease", "ease-in", "ease-out", "ease-in-out", "linear", "step-start", "step-end"),
                      ("infinite",), ("normal", "reverse", "alternate", "alternate-reverse"),
                      ("none", "forwards", "backwards", "both"), ("running", "paused"))
ANIMATION_GLOBALS = ("initial", "inherit", "unset", "revert", "revert-layer")


class _ClassValues(list):
    """[(class value before renaming, after)] of a file's elements, with the room left for what its attribute selectors
    on class are written as exactly (MAX_CLASS_ATTR_TEXT), the file's deadline and each value's classes, read once."""

    def __init__(self, pairs, deadline=None):
        list.__init__(self, pairs)
        self.room, self.deadline = MAX_CLASS_ATTR_TEXT, deadline
        self.reads = MAX_ATTR_READS
        self.tokens = self.lowered = None
        self.attrs = None  # (_AttrValues: the file's other attributes the scope renames)
        self.unused = None  # (a class no element carries, _-SCOPE, __-SCOPE...: MSVG's stop-color, see SCOPE_RE)

    def read(self, count):
        """Whether count more values can be read within MAX_ATTR_READS (and they are counted); the clock is looked at."""
        _in_time(self.deadline)
        if count > self.reads:
            self.reads = 0
            return False
        self.reads -= count
        return True

    def lower(self):
        """[(value before, value after)] in ASCII lower case, read once, for the i flag."""
        if self.lowered is None:
            self.lowered = [(b.translate(_ASCII_LOWER), a.translate(_ASCII_LOWER)) for b, a in self]
        return self.lowered

    def token_sets(self, folded=False):
        """[(classes before, classes after)] of each value (in ASCII lower case when folded, for the i flag), read once,
        the first time a selector needs them."""
        if self.tokens is None:
            self.tokens = {}
        if folded not in self.tokens:
            tokens = []
            for n, (before, after) in enumerate(self.lower() if folded else self):
                if n % TIME_CHECK_EVERY == 0:
                    _in_time(self.deadline)
                tokens.append((frozenset(class_tokens(before)), frozenset(class_tokens(after))))
            self.tokens[folded] = tokens
        return self.tokens[folded]


def _attr_text(value, op="=", flag=""):
    """[class OP "value" FLAG] as a style sheet keeps it, quoted with the quote the value does not hold; None when no
    sheet keeps it as written (a backslash, <, a brace, a semicolon, a line break or other control character, url(,
    a comment mark, a colon read as a pseudo-class, both quotes)."""
    if _UNWRITABLE_RE.search(value) or ('"' in value and "'" in value):
        return None
    if ":" in re.sub(r"::?[a-z-]+(\([^()]*\))?", "", norm_text(value)):
        return None
    quote = "'" if '"' in value else '"'
    return "[class%s%s%s%s%s]" % (op, quote, value, quote, " " + flag if flag else "")


def _scope_where(scope):
    return ':where(.%s *,[class*="%s"],[class*="%s"] *)' % (scope, scope, scope)


def _root_is_scope(selector, scope):
    """The selector with :root and :scope (outside quotes and brackets) written as .SCOPE, and & as :where(.SCOPE): in
    the file on its own they are the root <svg>, and inlined they are to stay so, never the page's <html>. A top-level
    & weighs nothing in every browser (& rect loses to .a), :root and :scope a class."""
    out, depth, quote, i = [], 0, None, 0
    while i < len(selector):
        ch = selector[i]
        if quote:
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth = max(0, depth - 1)
        elif ch == "&" and not depth:
            out.append(":where(.%s)" % scope)
            i += 1
            continue
        elif ch == ":" and not depth and selector[i - 1:i] != ":":
            word = selector[i:i + 6].lower()
            size = 5 if word[:5] == ":root" else 6 if word == ":scope" else 0
            if size and not re.match(r"[\w-]", selector[i + size:i + size + 1]):
                out.append("." + scope)
                i += size
                continue
        out.append(ch)
        i += 1
    return "".join(out)


def _renamed(name, scope):
    return name if name == scope or name.endswith("-" + scope) else "%s-%s" % (name, scope)


def _attr_matches(value, op, want, flag):
    """Whether a class attribute of this value (None: none) matches [class OP "WANT" FLAG], as Selectors 4 reads it."""
    if value is None:
        return False
    if not op:
        return True
    if flag in ("i", "I"):
        value, want = value.translate(_ASCII_LOWER), want.translate(_ASCII_LOWER)
    if op == "=":
        return value == want
    if op == "|=":
        return value == want or value.startswith(want + "-")
    if not want:
        return False  # (~=, ^=, $= and *= with an empty value match nothing)
    if op == "~=":
        return not any(c in want for c in _CSS_SPACE) and want in class_tokens(value)
    return value.startswith(want) if op == "^=" else value.endswith(want) if op == "$=" else want in value


def _values_matching(values, op, want, flag):
    """The values (of an iterable of attribute values) that [ATTR OP "WANT" FLAG] matches, as _attr_matches reads
    them: ^=, $=, *= and = read in one pass each (review116)."""
    if flag not in ("i", "I") and op in ("=", "^=", "$=", "*="):
        if op == "=":
            return [v for v in values if v == want]
        if not want:
            return []
        if op == "^=":
            return [v for v in values if v.startswith(want)]
        return [v for v in values if v.endswith(want)] if op == "$=" else [v for v in values if want in v]
    return [v for v in values if _attr_matches(v, op, want, flag)]


def _near_class_attr(op, want, flag, scope):
    """[class OP WANT FLAG] read on the renamed classes without the file's own values, for when those would take more
    room than a file is given: the same where a value or a class is named whole, near where a part of one is."""
    if not op:
        return "[class]"
    if op in ("=", "~="):
        value = _CLASS_TOKEN_RE.sub(lambda m: _renamed(m.group(), scope), want)
    elif op == "$=" and want and not any(c in want for c in _CSS_SPACE):
        value = _renamed(want, scope)
    else:
        value = want
    return _attr_text(value, op, flag) or '[class="%s %s"]' % (scope, scope)


def _class_attr(inside, scope, classes, near=False):
    """An attribute selector (its inside) read on the file's own class values when it is one on class: classes is
    [(value before renaming, value after)] of every element with a class attribute (a _ClassValues keeps count of the
    room they take). [class~=st0] is [class~="st0-SCOPE"]; any other becomes the values after of the elements it
    matched ([class="st0-SCOPE"], or :is() of several, of the same weight), or one no element has
    ([class="SCOPE SCOPE"]) when it matched none; past the room, or when near, _near_class_attr. Any other attribute
    selector stays as it is. The s flag, which Chromium and WebKit do not read (they drop the rule), stays on what is
    written; over several values it is a list of them, each with the flag, for the selector around it to be written
    once per value (_expand): inside :is() a browser would drop only that part."""
    m = _CLASS_ATTR_RE.match(inside)
    if not m:
        return _renamed_attr(inside, scope, classes)
    op, flag = m.group(1), m.group(5) or ""
    want = next((v for v in m.group(2, 3, 4) if v is not None), "")
    if near or getattr(classes, "room", 1) <= 0:
        return _near_class_attr(op, want, flag, scope)
    if op and isinstance(classes, _ClassValues) and not classes.read(2 * len(classes)):
        return _near_class_attr(op, want, flag, scope)
    strict = flag if flag in ("s", "S") else ""
    text = None
    # (with the i flag, the values in lower case, read once, and the selector's: read without it; ~= on each value's
    # classes, read once)
    folded = flag in ("i", "I") and isinstance(classes, _ClassValues)
    pairs, look, match = ((classes.lower(), want.translate(_ASCII_LOWER), "") if folded else (classes, want, flag))
    sets = classes.token_sets(folded) if op == "~=" and isinstance(classes, _ClassValues) else None
    whole = op == "~=" and want and not any(c in want for c in _CSS_SPACE)
    if sets is not None:
        hits = [whole and look in b for b, _ in sets]
    else:
        hits = [_attr_matches(before, op, look, match) for before, _ in pairs]
    if whole:
        # (a whole class: the same class renamed, when it takes the same elements renamed as before, which it does
        # unless the file already had a class ending with its scope)
        token, renamed = _renamed(want, scope), _renamed(look, scope)
        if (all(hit == (renamed in a) for hit, (_, a) in zip(hits, sets)) if sets is not None else
                all(hit == _attr_matches(after, op, renamed, match) for hit, (_, after) in zip(hits, pairs))):
            text = _attr_text(token, "~=", flag)
    if text is None:
        found = [t for t in (_attr_text(after, "=", strict) for after in dict.fromkeys(
            after for hit, (_, after) in zip(hits, classes) if hit)) if t]
        if len(found) > 1 and strict:
            text = found
        else:
            text = (found[0] if len(found) == 1 else ":is(%s)" % ",".join(found) if found
                    else '[class="%s %s"%s]' % (scope, scope, " " + strict if strict else ""))
    if isinstance(classes, _ClassValues):
        _in_time(classes.deadline)
        size = sum(map(len, text)) if isinstance(text, list) else len(text)
        if size > classes.room:
            # (more than the room left: read near, never refused, never more text than the file is given)
            text = _near_class_attr(op, want, flag, scope)
            size = len(text)
        classes.room -= size
    return text


# an attribute selector on any attribute: [id="r"], [*|href^="#"], [fill*=url i]
_ATTR_SELECTOR_RE = re.compile(r"""^[ \t\n\r\f]*(?:(\*|[\w-]*)\|)?([\w-]+)[ \t\n\r\f]*(?:([~|^$*]?=)[ \t\n\r\f]*"""
                               r"""(?:"([^"]*)"|'([^']*)'|([^ \t\n\r\f"']+))[ \t\n\r\f]*(?:([iIsS])[ \t\n\r\f]*)?)?$""")


class _AttrValues:
    """The values of the file's attributes other than class that the scope renames (ids, href, url(#) references,
    begin and end, aria-* lists, style), before and after, by element: [{(namespace, name): (before, after)}]."""

    def __init__(self, before, elements):
        self.rows, self.changed, self.columns = [], set(), {}
        self.read_as = {}  # (the same selector is read once: _renamed_attr)
        for values, el in zip(before, elements):
            row = {}
            for key, value in el.attrib.items():
                if key == "class":
                    continue
                name = _split(key)
                row[name] = (values.get(key, value), value)
                if row[name][0] != value:
                    self.changed.add(name[1])
            self.rows.append(row)

    def column(self, name, any_namespace, deadline=None):
        """One attribute's values, read once (review116: 4,000 [id=] selectors each read every element's attributes,
        5 s): (entries [(element, before, after)] in the file's order, {before: [entry]}, {after: {element}}), of the
        attribute in no namespace, or in any with any_namespace ([*|href] is href and xlink:href)."""
        key = (name, any_namespace)
        if key not in self.columns:
            entries, by_before, by_after = [], {}, {}
            for n, row in enumerate(self.rows):
                if n % TIME_CHECK_EVERY == 0:
                    _in_time(deadline)
                for (uri, local), (before, after) in row.items():
                    if local == name and (any_namespace or not uri):
                        by_before.setdefault(before, []).append(len(entries))
                        by_after.setdefault(after, set()).add(n)
                        entries.append((n, before, after))
            self.columns[key] = (entries, by_before, by_after)
        return self.columns[key]

    def folded(self, name, any_namespace, deadline=None):
        """{value before in ASCII lower case: [entry]} of column(), read once, for the i flag."""
        key = (name, any_namespace, "i")
        if key not in self.columns:
            entries = self.column(name, any_namespace, deadline)[0]
            low = {}
            for n, (_, before, _) in enumerate(entries):
                if n % TIME_CHECK_EVERY == 0:
                    _in_time(deadline)
                low.setdefault(before.translate(_ASCII_LOWER), []).append(n)
            self.columns[key] = low
        return self.columns[key]


def _near_renamed_attr(head, name, op, want, flag, scope):
    """[HEAD OP WANT FLAG] read without the file's values, as the scope renames them (an id is id-SCOPE, a link #id is
    #id-SCOPE, each id of an aria-* list id-SCOPE): a whole value (= and ~=) and its end ($=) renamed, its start and
    its inside (^=, |= and *=) as they are, as _near_class_attr reads class; None for an attribute the scope renames
    otherwise (begin, end, url(), style)."""
    if name in ("id", "href") or name in ID_LIST_ATTRIBUTES:
        value = want
        if want and op in ("=", "~=", "$=") and not (op == "~=" and any(c in want for c in _CSS_SPACE)):
            if name == "href" and op != "$=":
                value = "#" + _renamed(want[1:], scope) if want.startswith("#") and len(want) > 1 else want
            elif name in ID_LIST_ATTRIBUTES and op == "=":
                value = _CLASS_TOKEN_RE.sub(lambda m: _renamed(m.group(), scope), want)
            else:
                value = _renamed(want, scope)
        text = _attr_text(value, op, flag)
        return "[" + head + text[len("[class"):] if text else None
    return None


def _renamed_attr(inside, scope, classes):
    """An attribute selector (its inside) on an attribute whose values the scope renames (review114 #4: [id="r"] and
    use[href="#r"] matched nothing once ids were r-SCOPE), read on the file's own values: the values after of the
    elements it matched ([id="r-SCOPE"], or :is() of several, of the same weight), or one no element has. With the s
    flag, or past MAX_ATTR_READS, an id, a link or an aria-* list is read near (_near_renamed_attr: the rel104 review
    found [id="r"] left as it was there, so its rule styled nothing). As it is when nothing it names was renamed, or
    when what it is written as would select another element too."""
    attrs = getattr(classes, "attrs", None)
    m = _ATTR_SELECTOR_RE.match(inside)
    if attrs is None or not m or not m.group(3) or m.group(2) not in attrs.changed or m.group(1) not in (None, "", "*"):
        return "[" + inside + "]"
    ns, name, op, flag = m.group(1), m.group(2), m.group(3), m.group(7) or ""
    want = next((v for v in m.group(4, 5, 6) if v is not None), "")
    head = ("*|" if ns == "*" else "") + name
    entries, by_before, by_after = attrs.column(name, ns == "*", classes.deadline)
    # (= is looked up, any other operator reads each value the attribute takes once; with the i flag, in lower case)
    looked_up, index, look, match = op == "=", by_before, want, flag
    if flag in ("i", "I"):
        index, look, match = attrs.folded(name, ns == "*", classes.deadline), want.translate(_ASCII_LOWER), ""
    near = _near_renamed_attr(head, name, op, want, flag, scope) or "[" + inside + "]"
    if flag in ("s", "S") or classes.room <= 0:
        return near
    memo = (head, op, look, match, index is not by_before)  # (the i flag reads another index)
    if memo not in attrs.read_as:
        if not classes.read(1 if looked_up else len(index)):
            return near
        attrs.read_as[memo] = _read_renamed_attr(head, op, look, match, looked_up, index, entries, by_after, scope,
                                                 classes.room)
    kind, text = attrs.read_as[memo]
    if kind == "as is":
        return "[" + inside + "]"
    # (no more text than the file is given, MAX_CLASS_ATTR_TEXT with its class values: review116, 4,000 [id*=r] over
    # 4,000 ids wrote 41 MB in 30 s; past it, read near)
    size = text if kind == "too long" else len(text)
    if size > classes.room:
        classes.room -= len(near)
        return near
    classes.room -= size
    return text


def _read_renamed_attr(head, op, look, match, looked_up, index, entries, by_after, scope, room):
    """("text", what _renamed_attr writes), ("as is", None), or ("too long", at least the length it would be written
    at) when that is more than room."""
    keys = ([look] if look in index else []) if looked_up else _values_matching(index, op, look, match)
    # (each value it matched is at least [NAME="VALUE"], a value no longer than it is once renamed)
    least = sum(len(head) + len(key) + 6 for key in keys)
    if least > room:
        return "too long", least
    hits = sorted(i for key in keys for i in index[key])
    found = dict.fromkeys(entries[i][2] for i in hits)
    # (written as the values after, it must select the elements it did and no other)
    if {entries[i][0] for i in hits} != {n for after in found for n in by_after[after]}:
        return "as is", None
    size = sum(len(head) + len(after) + 6 for after in found) + 5
    if size > room:
        return "too long", size
    texts = [t for t in (_attr_text(after).replace("[class", "[" + head, 1) if _attr_text(after) else None
                         for after in found) if t]
    if len(texts) != len(found):
        return "as is", None
    return "text", (texts[0] if len(texts) == 1 else ":is(%s)" % ",".join(texts) if texts
                    else '[%s="%s %s"]' % (head, scope, scope))


# functions whose argument is a selector list (an item of it may be one of several); in :nth-child() and
# :nth-last-child() the list follows "of"; any other function (::slotted(), :host(), ...) takes one compound, so the
# item around it is the one that is written again
_LIST_FUNCTIONS = (":is", ":where", ":not", ":has", ":-webkit-any", ":-moz-any", ":matches")
_OF_FUNCTIONS = (":nth-child", ":nth-last-child")
_FUNCTION_NAME_RE = re.compile(r"::?[A-Za-z-]+$")


def _item_bounds(text, at):
    """(start, end) of the selector item around position at: between the commas or the parentheses of the selector
    list that holds it at its own level (outside quotes); the whole text for one at the top level."""
    start, end, opened = _group_bounds(text, at)
    if opened >= 0:
        m = _FUNCTION_NAME_RE.search(text, max(0, opened - 40), opened)
        name = m.group().lower() if m else ""
        if name in _OF_FUNCTIONS:
            of = re.search(r"(?i)[ \t\n\r\f]of[ \t\n\r\f]", text[opened + 1:at])
            if of and opened + 1 + of.end() > start:
                start = opened + 1 + of.end()
            elif not of:
                return _item_bounds(text, opened)
        elif name not in _LIST_FUNCTIONS:
            return _item_bounds(text, m.start() if m else opened)
    return start, end


def _group_bounds(text, at):
    """(start, end, position of the "(" that opens the group, or -1 at the top level) of the item around at."""
    groups, quote, owner = [[-1, [], len(text)]], None, None
    for i, ch in enumerate(text):
        if i == at:
            owner = groups[-1]
        if quote:
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
        elif ch == "(":
            groups.append([i, [], None])
        elif ch == ")" and len(groups) > 1:
            group = groups.pop()
            group[2] = i
            if group is owner:
                break
        elif ch == ",":
            groups[-1][1].append(i)
    start = max([c for c in owner[1] if c < at] + [owner[0]]) + 1
    end = min([c for c in owner[1] if c > at] + [owner[2] if owner[2] is not None else len(text)])
    return start, end, owner[0]


def _expand(text, alternatives, classes=()):
    """The selectors text is, where it holds the mark \\x00N\\x00 for alternatives[N] (an s-flag attribute selector
    over several values): the item around each mark written once per alternative, as a list where it stands
    (:not(A) is :not(A1,A2), :is(A) is :is(A1,A2)) or as separate selectors at the top level, each of the same
    weight as the item was. None when that would be more than MAX_SELECTOR_COPIES selectors or more room than the
    file has left (counted before anything is written): the selector is then read near (_rename_names)."""
    items = [text]
    for n, options in enumerate(alternatives):
        mark, out = "\x00%d\x00" % n, []
        while items:
            item = items.pop(0)
            at = item.find(mark)
            if at < 0:
                out.append(item)
                continue
            start, end = _item_bounds(item, at)
            top = start == 0 and end == len(item)
            grows = (end - start) * len(options) + (0 if top else len(item))
            if isinstance(classes, _ClassValues):
                _in_time(classes.deadline)
                if grows > classes.room:
                    return None
                classes.room -= grows
            if len(items) + len(out) + (len(options) if top else 1) > MAX_SELECTOR_COPIES or grows > MAX_CLASS_ATTR_TEXT:
                return None
            copies = [item[start:end].replace(mark, option, 1) for option in options]
            items[:0] = copies if top else [item[:start] + ",".join(copies) + item[end:]]
        items = out
    return items


def _rename_names(selector, scope, classes=(), near=False, raw=False):
    """The selector, as a list of the selectors it is written as (one, or one per value an s-flag attribute selector
    on class matched at the top level: _expand), with every class and id selector (outside quotes and attribute
    brackets) renamed as the file's classes and ids are: .st0 is .st0-SCOPE, #a is #a-SCOPE; an attribute selector on
    class is read on the file's class values (_class_attr), unless raw (as written: librsvg reads none)."""
    out, depth, quote, i, alternatives = [], 0, None, 0, []
    while i < len(selector):
        ch = selector[i]
        if quote:
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
        elif ch == "[" and not depth:
            # (the whole attribute selector at once: its closing bracket is the first one outside quotes)
            end, q = i + 1, None
            while end < len(selector) and (q or selector[end] != "]"):
                if q:
                    q = None if selector[end] == q else q
                elif selector[end] in "'\"":
                    q = selector[end]
                end += 1
            if raw or end >= len(selector):
                text = selector[i:end + 1]
            else:
                text = _class_attr(selector[i + 1:end], scope, classes, near)
            if isinstance(text, list):
                out.append("\x00%d\x00" % len(alternatives))
                alternatives.append(text)
            else:
                out.append(text)
            i = end + 1
            continue
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth = max(0, depth - 1)
        elif ch in ".#" and not depth:
            m = _NAME_CHARS_RE.match(selector, i + 1)
            if m:
                out.append(ch + _renamed(m.group(), scope))
                i = m.end()
                continue
        out.append(ch)
        i += 1
    if not alternatives:
        return ["".join(out)]
    items = _expand("".join(out), alternatives, classes)
    return items if items is not None else _rename_names(selector, scope, classes, near=True)


def _subject_at(selector):
    """Where the selector's last compound (the elements the rule styles) starts: after its last combinator outside
    brackets, parentheses and quotes."""
    depth, quote, start = 0, None, 0
    for i, ch in enumerate(selector):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
        elif ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        elif not depth and (ch in _CSS_SPACE or ch in ">+~"):
            start = i + 1
    return start


def _top_level(compound):
    """(index, character) of each character of a compound outside brackets, parentheses and quotes."""
    depth, quote = 0, None
    for i, ch in enumerate(compound):
        if quote:
            if ch == quote:
                quote = None
            continue
        if ch in "'\"":
            quote = ch
        elif ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        elif not depth:
            yield i, ch


def _kept_inside(compound, scope):
    """The compound selects only elements of this file: it carries one of the file's classes (every class is renamed)
    or the scope's :where() itself, at its own level (never inside :has(), :not() or other parentheses)."""
    where = _scope_where(scope)
    for i, ch in _top_level(compound):
        if ch == "." and _NAME_CHARS_RE.match(compound, i + 1):
            return True
        if ch == ":" and compound.startswith(where, i):
            return True
    return False


def _by_class(selector):
    """Whether a selector of the file as written styles only by a class of the element it styles, as every renderer
    reads it: its last compound carries a class at its own level, and it holds no :root, :scope or & (the root), no
    attribute selector on class (read on the file's values), and no scope's :where() (written for browsers)."""
    s = selector.strip()
    if not s or _root_is_scope(s, _SCOPE_MARK) != s or _SCOPE_WHERE_RE.search(s) or _ROOT_WHERE_RE.search(s):
        return False
    quote, i = None, 0
    while i < len(s):
        ch = s[i]
        if quote:
            quote = None if ch == quote else quote
        elif ch in "'\"":
            quote = ch
        elif ch == "[":
            end = s.find("]", i)
            if end < 0 or _CLASS_ATTR_RE.match(s[i + 1:end]):
                return False
            i = end
        i += 1
    return _kept_inside(s[_subject_at(s):], _SCOPE_MARK)


def scope_selector(selector, scope, classes=()):
    """The selector, written for browsers to select, inlined, exactly what it selects in the file on its own and
    nothing outside the file: classes and ids renamed, :root the root, an attribute selector on class read on the
    file's class values (classes, see _class_attr), and a part styled by type, id or attribute held to the file's own
    elements. [] for a selector that starts or ends with a combinator (no selector at all). Cleaning a clean file
    changes nothing: the file's own scope's :where() is taken off and put back (another scope's stays, renamed: what
    a logo drawn into this one styled, it still styles alone)."""
    out = []
    own = _SCOPE_WHERE_RE.sub(lambda m: "" if m.group(1) == scope else m.group(), selector.strip())
    for each in _rename_names(_root_is_scope(own, scope), scope, classes):
        scoped = _scope_one(each, scope)
        if not scoped:
            return []
        out += scoped
    return out


def _scope_one(selector, scope):
    """scope_selector for one selector whose names are renamed."""
    if selector[:1] in (">", "+", "~"):
        return []  # (a selector that starts with a combinator is no selector of a style sheet's own)
    at = _subject_at(selector)
    subject = selector[at:]
    if not subject:
        return []
    if _kept_inside(subject, scope):
        return [selector]
    cut = len(subject)
    for i, ch in _top_level(subject):
        if ch == ":" and (subject.startswith("::", i) or subject[i:i + 16].lower().startswith(_PSEUDO_ELEMENTS)):
            cut = i
            break
    return [selector[:at] + subject[:cut] + _scope_where(scope) + subject[cut:]]


def _keyframe_names(css, scope):
    """{name: scoped name} for each @keyframes of a clean style sheet (inside @media and @supports too) whose name does
    not end with the scope yet."""
    names = {}
    for prelude, body in _css_blocks(css or ""):
        m = re.match(r"@(-webkit-)?keyframes\s+([A-Za-z0-9_-]+)\s*$", prelude.strip(), re.I)
        if m and not m.group(2).endswith("-" + scope):
            names[m.group(2)] = "%s-%s" % (m.group(2), scope)
        elif prelude.startswith("@") and body is not None:
            names.update(_keyframe_names(body, scope))
    return names


def _words(value):
    """The words of a value outside parentheses, with what is between them: [(word, after)]."""
    out, depth, start = [], 0, 0
    for i, ch in enumerate(value):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        elif ch in _CSS_SPACE and not depth:
            out.append(value[start:i])
            start = i + 1
            out.append(ch)
    out.append(value[start:])
    return out


def _animation_layer(value, names):
    """One animation of the shorthand with its name renamed: the identifier that no other property of the shorthand
    takes, read as a browser does (in "ease 1s ease", the first ease is the timing, the second the name)."""
    taken, named, parts = set(), False, _words(value)
    for n, word in enumerate(parts):
        low = word.lower()
        if not word or word in _CSS_SPACE or low in ANIMATION_GLOBALS:
            continue
        slot = next((k for k, keys in enumerate(ANIMATION_KEYWORDS) if low in keys and k not in taken), None)
        if slot is not None:
            taken.add(slot)
            continue
        if not named and re.fullmatch(r"-?[A-Za-z_][\w-]*", word):
            named = True
            parts[n] = names.get(word, word)
    return "".join(parts)


def _rename_animations(decls, names):
    """A declaration block with the animation names it uses renamed (animation and animation-name)."""
    if not names or "animation" not in decls.lower():
        return decls
    out = []
    for decl in _split_top(decls, ";"):
        prop, sep, value = decl.partition(":")
        kind = prop.strip().lower()
        if sep and kind in ("animation", "-webkit-animation"):
            value, flag = _important(value)
            decl = prop + sep + ",".join(_animation_layer(layer, names) for layer in _split_top(value, ","))
            decl += "!important" if flag else ""
        elif sep and kind in ("animation-name", "-webkit-animation-name"):
            decl = prop + sep + "".join(names.get(word, word) for word in re.split(r"([\s,]+)", value))
        out.append(decl)
    return ";".join(out)


def _rename_url_refs(text, scope):
    """Every url(#id) in the text with the id renamed as the file's ids are."""
    if "url(" not in text.lower():
        return text
    return _URL_REF_RE.sub(lambda m: "url(%s#%s%s)" % (m.group(1), _renamed(m.group(2), scope), m.group(1)), text)


def _plain_media(query):
    """Whether librsvg 2.40 applies @media with this query whatever it says: media types only (no feature, and no
    only, not or and)."""
    kinds = [part.strip(_CSS_SPACE) for part in query.split(",")]
    return all(_MEDIA_TYPE_RE.fullmatch(k) and k.lower() not in ("only", "not", "and") for k in kinds)


def _scope_pieces(css, scope, names, deadline, classes, mode):
    """[(where, text)] of a clean style sheet's rules scoped (see SCOPE_RE), each where it is read: "rule" by every
    renderer, "im" by librsvg only, "browser" by browsers only. mode is where the sheet stands: "top", "plain" (inside
    @media that librsvg applies), "hidden" (inside an at-rule librsvg does not read), "im" or "browser" (inside one of
    the two copies a cleaned file already has)."""
    pieces = []
    kind = {"im": "im", "browser": "browser"}.get(mode, "rule")
    for n, (prelude, body) in enumerate(_css_blocks(css or "")):
        if n % TIME_CHECK_EVERY == 0:
            _in_time(deadline)
        if body is None:
            continue
        if prelude.startswith("@"):
            head = prelude.strip()
            m = re.match(r"(@(?:-webkit-)?keyframes\s+)([A-Za-z0-9_-]+)\s*$", head, re.I)
            if m:
                pieces.append((kind, "%s%s{%s}" % (m.group(1), names.get(m.group(2), m.group(2)), body)))
                continue
            if mode in ("top", "plain") and _IM_COPY_RE.match(head):
                pieces += [("im", text) for _, text in _scope_pieces(body, scope, names, deadline, classes, "im")]
                continue
            if mode in ("top", "plain") and _BROWSER_COPY_RE.match(head):
                pieces += [("browser", text)
                           for _, text in _scope_pieces(body, scope, names, deadline, classes, "browser")]
                continue
            media = re.match(r"@media\b(.*)$", head, re.I | re.S)
            if mode == "top" and media and _plain_media(media.group(1)):
                # (librsvg applies it: its own rules stay in it, a copy for librsvg goes beside it, and the copy for
                # browsers in @supports inside it, which librsvg skips whole: a :where() it cannot parse would cost it
                # the rest of the block)
                run, held = [], None
                for where, text in _scope_pieces(body, scope, names, deadline, classes, "plain") + [("end", "")]:
                    now = where if where in ("rule", "browser") else None
                    if run and now != held:
                        inner = "".join(run)
                        pieces.append(("rule", "%s{%s}" % (prelude, inner if held == "rule" else
                                                           "@supports (--%s:1){%s}" % (scope, inner))))
                        run = []
                    held = now
                    if now:
                        run.append(text)
                    elif where != "end":
                        pieces.append((where, text))
                continue
            inner = "".join(text for _, text in _scope_pieces(body, scope, names, deadline, classes,
                                                                mode if mode in ("im", "browser") else "hidden"))
            if inner:
                pieces.append((kind, "%s{%s}" % (prelude, inner)))
            continue
        selectors = _split_top(prelude, ",")
        decls = _rename_animations(body, names)
        if mode == "im":
            pieces.append(("im", "%s{%s}" % (",".join(_rename_names(s.strip(), scope, raw=True)[0] for s in selectors),
                                             decls)))
            continue
        scoped = [scope_selector(s, scope, classes) for s in selectors]
        if not (scoped and all(scoped)):
            continue  # (a browser drops the whole rule for a selector it cannot read)
        text = "%s{%s}" % (",".join(s for each in scoped for s in each), decls)
        if mode in ("hidden", "browser") or all(_by_class(s) for s in selectors):
            pieces.append((kind, text))
            continue
        if not any(_SCOPE_WHERE_RE.search(s) or _ROOT_WHERE_RE.search(s) for s in selectors):
            # (as written, for librsvg: a rule a cleaned file already holds for browsers had none)
            stops = ";".join(d for d in _split_top(decls, ";") if d.partition(":")[0].strip().lower() == "stop-color")
            if mode == "top" and stops:
                # (MSVG's stop-color, see SCOPE_RE: a rule at the top level of a class no element carries)
                pieces.append(("rule", ".%s{%s}" % (getattr(classes, "unused", None) or "_-" + scope, stops)))
            pieces.append(("im", "%s{%s}" % (",".join(_rename_names(s.strip(), scope, raw=True)[0] for s in selectors),
                                             decls)))
        pieces.append(("browser" if mode in ("top", "plain") else "rule", text))
    return pieces


def scope_stylesheet(css, scope, names, deadline=None, classes=()):
    """A clean style sheet scoped (see SCOPE_RE): classes and ids renamed, its @keyframes named with names ({name:
    scoped name}) and the animations that use them renamed to match, each rule written where every renderer reads it
    as it read the file's own. A rule whose selector list holds an empty selector stays out, as a browser drops the
    whole rule for it."""
    pieces, out, i = _scope_pieces(css, scope, names, deadline, classes, "top"), [], 0
    while i < len(pieces):
        if pieces[i][0] == "rule":
            out.append(pieces[i][1])
            i += 1
            continue
        j = i
        while j < len(pieces) and pieces[j][0] != "rule":
            j += 1
        # (one @media for each rule librsvg reads: a rule it cannot parse costs it that block, never the next rule)
        out.append("".join("@media %s{%s}" % (scope, text) for where, text in pieces[i:j] if where == "im"))
        browser = "".join(text for where, text in pieces[i:j] if where == "browser")
        out.append("@supports (--%s:1){%s}" % (scope, browser) if browser else "")
        i = j
    return _rename_url_refs("".join(out), scope)


def unscoped(selector):
    """One selector of a scoped sheet without any scope's :where(), for readers that look a rule up by its class or
    id (.st0-ps-<hash> is the class the elements carry)."""
    return _SCOPE_WHERE_RE.sub("", selector.strip())


def _root_scope(root):
    """The scope the root <svg> carries as a class (the last, if it carries more), or None."""
    return next((c for c in reversed(class_tokens(root.get("class"))) if SCOPE_RE.fullmatch(c)), None)


def scope_styles(root, deadline=None):
    """Scope the clean SVG to itself (see SCOPE_RE): the root gets the class ps-<hash>, every id (and, with a style
    sheet, every class) is renamed to end with it and its references and rules follow, the hash taken of the clean
    file written with a stand-in scope, so the same drawing always gets the same scope and a file cleaned again keeps
    it. A file with no style sheet and no id is left as it is."""
    sheets = [el for el in root.iter() if local_name(el) == "style" and (el.text or "").strip()]
    elements = [el for el in root.iter() if isinstance(el.tag, str)]
    if not sheets and not any(el.get("id") for el in elements):
        return root
    own = _root_scope(root)
    # (the stand-in is one the file does not hold itself: a rule of its own written with it is no scope's)
    held = set()
    for n, el in enumerate(elements):
        if n % TIME_CHECK_EVERY == 0:
            _in_time(deadline)
        for value in el.attrib.values():
            held.update(SCOPE_RE.findall(value))
    for el in sheets:
        held.update(SCOPE_RE.findall(el.text))
    mark = next(m for m in ("ps-%010x" % k for k in range(len(held) + 1)) if m not in held)

    def marked(text):
        return _SCOPE_TOKEN_RE.sub(lambda m: mark if m.group() == own else m.group(), text) if own else text

    styled = [el for el in elements if el.get("style")]
    before = [(marked(el.get("class")), el) for el in elements if el.get("class") is not None] if sheets else []
    # (every other attribute's value as the file's attribute selectors read it, when a sheet holds one)
    values = ([{key: marked(value) for key, value in el.attrib.items() if key != "class"} for el in elements]
              if any("[" in el.text for el in sheets) else None)
    taken = {}  # value once renamed: the value it was
    member = "-" + mark
    for n, (value, el) in enumerate(before):
        if n % TIME_CHECK_EVERY == 0:
            _in_time(deadline)
        # (each class renamed where it stands, its spaces and repeats kept, so a value [class="..."] matched in the
        # file is matched by no other value once renamed; one that comes out as another value did gets a space more)
        was = value
        value = _CLASS_TOKEN_RE.sub(lambda m: _renamed(m.group(), mark), value).translate(_BREAKS_AS_TABS)
        tokens = class_tokens(value)
        if el is root:
            value = value if mark in tokens else (value + " " + mark) if tokens else mark
        elif not tokens:
            value = member + " " + value  # (a class attribute with no class: one a selector can name, its own)
        while taken.setdefault(value, was) != was:
            value += " "
        el.set("class", value)
    if not sheets:
        # (a file whose sheets came out empty, cleaned again: its classes keep the names they were given)
        for el in elements:
            if el is not root and el.get("class") is not None:
                el.set("class", marked(el.get("class")))
        kept = root.get("class") or ""
        if mark not in class_tokens(marked(kept)):
            root.set("class", (marked(kept) + " " + mark) if class_tokens(kept) else mark)
        else:
            root.set("class", marked(kept))
    elif root.get("class") is None:
        root.set("class", mark)
    classes = _ClassValues([(value, el.get("class")) for value, el in before], deadline)
    carried = {c for value, el in before for c in class_tokens(el.get("class"))}
    classes.unused = next(name for name in ("%s-%s" % ("_" * k, mark) for k in range(1, len(carried) + 2))
                          if name not in carried)
    # ids, and everything that refers to one
    known = set()
    for el in elements:
        if el.get("id"):
            known.add(marked(el.get("id")))
            el.set("id", _renamed(marked(el.get("id")), mark))
    for n, el in enumerate(elements):
        if n % TIME_CHECK_EVERY == 0:
            _in_time(deadline)
        for key, value in list(el.attrib.items()):
            name = _split(key)[1] if key.startswith("{") else key
            if name == "href" and value.startswith("#"):
                el.set(key, "#" + _renamed(marked(value[1:]), mark))
            elif name in ("begin", "end"):
                el.set(key, _SYNC_REF_RE.sub(lambda m: _renamed(m.group(1), mark) if m.group(1) in known
                                             else m.group(1), marked(value)))
            elif name in ID_LIST_ATTRIBUTES:
                el.set(key, _CLASS_TOKEN_RE.sub(lambda m: _renamed(m.group(), mark) if m.group() in known
                                                else m.group(), marked(value)))
            elif name != "style" and "url(" in value.lower():
                el.set(key, _rename_url_refs(marked(value), mark))
    for el in sheets:
        el.text = marked(el.text)
    names = {}
    for el in sheets:
        names.update(_keyframe_names(el.text, mark))
    for el in styled:
        el.set("style", _rename_url_refs(_rename_animations(marked(el.get("style")), names), mark))
    if values is not None:
        classes.attrs = _AttrValues(values, elements)
    for el in sheets:
        el.text = scope_stylesheet(el.text, mark, names, deadline, classes)
    if any(_scope_where(mark) in el.text for el in sheets):
        # (a rule held to the file reaches the copy a <use> draws, which carries the attributes of the element it names
        # but sits outside the root, by the class that element carries, and what is inside it as inside the scope)
        used = {value[1:] for el in elements if local_name(el) == "use"
                for key, value in el.attrib.items() if _split(key)[1] == "href" and value.startswith("#")}
        for el in elements:
            if el is not root and el.get("class") is None and el.get("id") in used:
                el.set("class", member)
    scope = "ps-" + hashlib.sha256(serialize(root).encode("utf-8")).hexdigest()[:10]
    for el in sheets:
        el.text = el.text.replace(mark, scope)
    for el in root.iter():
        if isinstance(el.tag, str):
            for key, value in list(el.attrib.items()):
                if mark in value:
                    el.set(key, value.replace(mark, scope))
    return root


def scoped_id(root, ident):
    """The id a clean file gives the element that had the id ident (a fragment of a link into the file), or None."""
    scope = _root_scope(root)
    for el in root.iter():
        if el.get("id") in (ident, "%s-%s" % (ident, scope) if scope else ident):
            return el.get("id")
    return None


# ---------------------------------------------------------------- sizes

def parse_number(text):
    text = str(text or "").strip()
    if len(text) > MAX_NUMBER_CHARS or not _NUMBER_RE.match(text):
        return None
    value = float(text)
    return value if math.isfinite(value) else None


def parse_viewbox(text):
    """(x, y, width, height) of a viewBox with four finite numbers and a positive width and height, else None."""
    parts = [p for p in re.split(r"[\s,]+", str(text or "").strip()) if p]
    if len(parts) != 4:
        return None
    nums = [parse_number(p) for p in parts]
    if any(n is None for n in nums) or nums[2] <= 0 or nums[3] <= 0:
        return None
    return tuple(nums)


def parse_length(text):
    """A positive finite length in px (px, pt, pc, mm, cm or in), else None; percentages and em are not sizes."""
    text = str(text or "").strip()
    m = _LENGTH_RE.match(text) if len(text) <= MAX_NUMBER_CHARS else None
    if not m:
        return None
    value = float(m.group(1)) * _UNIT_PX[(m.group(2) or "").lower() or None]
    return value if math.isfinite(value) and value > 0 else None


# a length of zero as a browser takes it (0, 0px, 0.0mm, 0%): the digits 0 to 9, nothing between the number and its
# unit, digits after a dot. What a browser throws away (0 px, 0., another script's zero) leaves the width it had before
_ZERO_RE = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?(?:px|pt|pc|mm|cm|in|%)?")


def _zero_length(text):
    """Whether a width or height is zero (0, 0px, 0%, 0.0mm...): an element of no size."""
    text = str(text or "").strip(_CSS_SPACE)
    m = _ZERO_RE.fullmatch(text) if len(text) <= MAX_NUMBER_CHARS else None
    return bool(m) and float(text.rstrip("%cminptx")) == 0


# what the root's own style says against being a hidden sprite sheet: room for its box besides width and height, or
# something drawn outside it (a minimum or logical size, padding, a border, an outline, a shadow, a filter, an
# animation, all). Such a root is a drawing to be seen, and loses position:absolute as any other does.
_BOX_ROOM_RE = re.compile(r"(?i)(?<![\w-])(?:-[a-z]+-)?(?:(?:min-width|min-height|min-inline-size|min-block-size|"
                          r"inline-size|block-size|padding|border|outline|box-shadow|filter|backdrop-filter|animation)"
                          r"[\w-]*|all)[ \t\n\r\f]*:")
_OVERFLOW_DECL_RE = re.compile(r"(?i)(?<![\w-])overflow([\w-]*)[ \t\n\r\f]*:([^;{}]*)")
_OVERFLOW_SIDES = ("-x", "-y", "-inline", "-block")
# What a hidden sprite sheet's root is held to, written by the cleaner at the end of the root's style attribute. A
# declaration of a style attribute marked !important stands over every rule of a style sheet, marked or not, whatever
# its selector, its @media or its layer, over an animation's keyframes and over a <set> or <animate> of the same
# property (the cascade puts all of them below it). So the root has no size (no width, height, minimum size, padding
# or border), clips what it holds, and shows nothing (an outline, a shadow or a filter is drawn with the element's
# opacity), whatever the file's style sheet says and however it says it: nothing of the sheet has to be read to know
# it. Asking the sheet instead (which rule may apply to the root, and what it sets) was review after review of ways
# to write a size the reading missed: a comment inside a name, a class in another case, a logical width.
# No clip margin either: a browser that reaches what a box of no size holds through its clip margin (Chromium) gave a
# hidden sheet's shapes the page's clicks. It is written 0px: Chromium takes no 0 without a unit for it, and the
# declaration it throws away holds nothing. (_EARLIER_PINS: what 1.0.8 wrote, read as the pin in a file cleaned again.)
SPRITE_PIN = ("width:0!important;height:0!important;min-width:0!important;min-height:0!important;padding:0!important;"
              "border:0!important;overflow:hidden!important;overflow-clip-margin:0px!important;opacity:0!important")
_EARLIER_PINS = ("width:0!important;height:0!important;min-width:0!important;min-height:0!important;"
                 "padding:0!important;border:0!important;overflow:hidden!important;opacity:0!important",)


def style_sheet(el):
    """The sheet a browser applies for a style element: all the text directly inside it, before its first child
    element and after each one (the text of an element inside it is no part of the sheet)."""
    return (el.text or "") + "".join(child.tail or "" for child in el)


def _clips(text):
    """Whether every overflow declared in text clips: hidden or clip in each place of its value (overflow:clip visible
    is visible down the page; a value a browser throws away, hidden hidden hidden, leaves the one before it), and no
    clip margin (what is drawn reaches past the box by that much)."""
    for m in _OVERFLOW_DECL_RE.finditer(text):
        side = m.group(1).lower()
        if side.startswith("-clip-margin"):
            return False
        if side == "" or side in _OVERFLOW_SIDES:
            words = _important(m.group(2))[0].lower().split()
            if not 1 <= len(words) <= (1 if side else 2) or any(w not in ("hidden", "clip") for w in words):
                return False
    return True


def _own_values(style, name):
    """Every value a style attribute gives the property, in its order (the later one a browser throws away leaves the
    earlier one standing, and an !important one stands whatever follows it)."""
    found = []
    for decl in _split_top(style or "", ";"):
        prop, colon, value = decl.partition(":")
        if colon and prop.strip(_CSS_SPACE).lower() == name:
            found.append(_important(value)[0])
    return found


def _unpinned(style):
    """A root's style attribute without the cleaner's own SPRITE_PIN at its end: what the file says of itself."""
    style = style or ""
    for pin in (SPRITE_PIN,) + _EARLIER_PINS:
        if style == pin:
            return ""
        if style.endswith(";" + pin):
            return style[:-len(pin) - 1]
    return style


def _of_no_size(root):
    """Whether a clean root <svg> says of itself that it is a hidden sprite sheet, by its own attributes alone
    (review114 #6: width="0" height="0" with style="width:100vw;height:100vh" is the size of the page). A width or a
    height of zero: every value its style attribute gives it, or its attribute when the style attribute gives none.
    Nothing in that style giving the root room or drawn outside its box (_BOX_ROOM_RE), no filter attribute, and no
    overflow of its own but hidden or clip (what overflows a box of no size is drawn on the page: such a root is a
    drawing to be seen). The file's style sheet and its animations are not asked: the root that passes is held to no
    size by SPRITE_PIN, which stands over all of them."""
    style = _unpinned(root.attrib.get("style"))
    zero = False
    for k in ("width", "height"):
        own = _own_values(style, k)
        zero = zero or (all(_zero_length(v) for v in own) if own else _zero_length(root.attrib.get(k)))
    if not zero or _BOX_ROOM_RE.search(style) or (root.attrib.get("filter") or "").strip():
        return False
    return all(_clips(text) for text in (style, "overflow:" + (root.attrib.get("overflow") or "hidden")))


def _fmt(n):
    return ("%.6f" % n).rstrip("0").rstrip(".") if n != int(n) else str(int(n))


# ---------------------------------------------------------------- the sanitizer

class _Counter:
    def __init__(self, deadline=None, absolute=None):
        self.unsafe = 0
        self.other = 0
        self.copied, self.deadline = 0, deadline
        self.absolute = absolute  # (an _Absolute: position:absolute kept, a hidden sprite sheet, see PAGE_LAYOUT)


ANIMATION_VALUES = ("to", "from", "by", "values", "path")


def _animation_is_safe(el):
    """An animation, read by its attributes' own names (attributeName, to, values...): it changes only what ANIMATABLE
    lists, and its values load and run nothing and hold no address (an animation of paint, shapes or opacity never
    needs one)."""
    target = norm_text(el.get("attributeName")).split(":")[-1]
    if target and target not in ANIMATABLE:
        return False
    return all(safe_value(el.get(k, "")) and "//" not in norm_text(el.get(k, "")) for k in ANIMATION_VALUES)


def _copy(el, count):
    """A clean copy of one element and its children, or None when the element is not allowed."""
    count.copied += 1
    if count.copied % TIME_CHECK_EVERY == 0:
        _in_time(count.deadline)
    ns, local = _split(el.tag)
    name = ELEMENT_MAP.get(local.lower()) if ns in ("", SVG_NS) else None
    if name is None:
        if local.lower() in UNSAFE_ELEMENTS or ns not in ("", SVG_NS):
            count.unsafe += 1
        else:
            count.other += 1
        return None
    if name in ANIMATIONS and not _animation_is_safe(el):
        count.unsafe += 1
        return None
    new = ET.Element("{%s}%s" % (SVG_NS, name))
    for attr, value in el.attrib.items():
        a_ns, a_local = _split(attr)
        low = a_local.lower()
        if a_ns == XLINK_NS and low == "href" or (not a_ns and low in ("href", "src")):
            if low == "href" and name in LINKING and (is_fragment(value) or (name == "image" and is_raster_data(value))):
                new.set("{%s}href" % XLINK_NS if a_ns else "href", value.strip())
            else:
                count.unsafe += 1
            continue
        if a_ns == XML_NS:
            if low in ("space", "lang") and safe_value(value):
                new.set(attr, value)
            else:
                count.unsafe += 1
            continue
        if a_ns:
            count.other += 1
            continue
        if low.startswith("on") or low in ("base", "target", "download", "ping"):
            count.unsafe += 1
            continue
        canonical = ATTRIBUTE_MAP.get(low) or (low if OPEN_ATTRIBUTE_RE.match(low) else None)
        if canonical is None:
            count.other += 1
            continue
        if canonical == "style":
            clean, gone = sanitize_declarations(value, count.absolute, count.deadline)
            count.unsafe += gone
            if clean:
                new.set("style", clean)
            continue
        if not safe_value(value) or (canonical == "display" and not _plain_display(value)):
            count.unsafe += 1
            continue
        new.set(canonical, value)
    if name in ANIMATIONS and not _animation_is_safe(new):
        # (checked again as written: the copy above reads an attribute's name whatever its case, so attributename and
        # ATTRIBUTENAME are written as attributeName, as a page's HTML parser reads them; what is written is checked)
        count.unsafe += 1
        return None
    if name == "style":
        # the sheet a browser applies is all the text directly inside the element: the text before its first child
        # element and the text after each one. It is cleaned as that one sheet; an element inside a style element
        # draws nothing and is left out (its text is no part of the sheet).
        clean, gone = sanitize_stylesheet(style_sheet(el), absolute=count.absolute)
        count.unsafe += gone
        count.other += len(el)
        new.text = clean
        return new
    if name in ("title", "desc"):
        # a name or a description is text. A page's HTML parser reads what stands inside <title> and <desc> as HTML,
        # not as SVG: a <style> there is an HTML style element, whose text is applied as written, &amp; and all, so
        # a sheet cleaned as SVG was another sheet for the page (position:fixed over all of it), and other elements
        # there took the page's own content into them. The element's own text is kept; every element inside it is
        # left out with all it holds.
        new.text = style_sheet(el)
        for child in el:
            risky = any(_split(d.tag)[1].lower() in UNSAFE_ELEMENTS | {"style"} for d in child.iter())
            count.unsafe, count.other = count.unsafe + risky, count.other + (not risky)
        return new
    new.text = el.text
    last = None
    for child in el:
        copy = _copy(child, count)
        if copy is None:
            # keep the text that followed the removed element
            if child.tail:
                if last is None:
                    new.text = (new.text or "") + child.tail
                else:
                    last.tail = (last.tail or "") + child.tail
            continue
        copy.tail = child.tail
        new.append(copy)
        last = copy
    return new


# ---------------------------------------------------------------- the cascade, for what is drawn and how it is painted

_COMPOUND_RE = re.compile(r"^(\*|[A-Za-z][\w-]*)?((?:[.#][\w\x80-\U0010ffff-]+)*)$")
MAX_STYLE_WORK = 2000000  # selector steps one file may take; a logo needs a tiny fraction of this
ALWAYS, CONDITIONAL, NEVER = 0, 1, 2  # when a rule applies on a screen


def local_name(el):
    return _split(el.tag)[1] if isinstance(el.tag, str) else ""


def _media_applies(query):
    """ALWAYS for a media query every screen meets (screen, all, none given), NEVER for print only, else CONDITIONAL
    (a color scheme, a width, a feature)."""
    kinds = [q.strip().lower() for q in query.split(",")]
    if all(k in ("", "screen", "all", "only screen", "only all") for k in kinds):
        return ALWAYS
    if all(k in ("print", "only print", "speech") for k in kinds):
        return NEVER
    return CONDITIONAL


def style_rules(css, _when=ALWAYS):
    """(selector list, body, when) for every rule of a style sheet; rules inside @media and @supports are included,
    marked CONDITIONAL when they apply only on some screens or in some color schemes, and left out for print only."""
    out = []
    for prelude, body in _css_blocks(css or ""):
        if body is None:
            continue
        if prelude.startswith("@"):
            m = re.match(r"@(media|supports)\b(.*)$", prelude, re.I | re.S)
            if m:
                head = prelude.strip()
                when = (NEVER if _IM_COPY_RE.match(head) else _when if _BROWSER_COPY_RE.match(head)
                        else _media_applies(m.group(2)) if m.group(1).lower() == "media" else CONDITIONAL)
                when = max(when, _when)
                if when != NEVER:
                    out += style_rules(body, when)
            continue
        out.append((prelude, body, _when))
    return out


def _important(value):
    """(the value without a closing !important, whether it had one)."""
    text = value.rstrip()
    at = text.rfind("!")
    if at >= 0 and text[at + 1:].strip().lower() == "important":
        return text[:at].rstrip(), True
    return value, False


def declarations(text, important=None):
    """{property: value} of a style attribute or a rule's body (later wins). With important=False only the normal
    declarations, with important=True only the !important ones (marker dropped), with None all of them."""
    out = {}
    for decl in _split_top(text or "", ";"):
        if ":" in decl:
            prop, value = decl.split(":", 1)
            prop = prop.strip().lower()
            value = value.strip()
            value, flagged = _important(value)
            if prop and (important is None or important == flagged):
                out[prop] = value
    return out


def parse_selector(selector):
    """[((tag, classes, ids), combinator)] for a selector made of tag, .class, #id and * joined by spaces or >; None
    for anything more complex (pseudo-classes, attributes, sibling combinators)."""
    tokens = re.findall(r"[^ \t\n\r\f>]+|>", selector.strip(_CSS_SPACE))
    comps, comb = [], " "
    for tok in tokens:
        if tok == ">":
            if not comps or comb == ">":
                return None
            comb = ">"
            continue
        m = _COMPOUND_RE.match(tok)
        if not m or not tok:
            return None
        tag = (m.group(1) or "*").lower()
        classes = frozenset(re.findall(r"\.([\w\x80-\U0010ffff-]+)", m.group(2)))
        ids = frozenset(re.findall(r"#([\w\x80-\U0010ffff-]+)", m.group(2)))
        comps.append(((tag, classes, ids), comb))
        comb = " "
    return comps or None


class Styles:
    """What each element of a clean SVG declares, in cascade order: its presentation attributes, the <style> rules that
    match it (by specificity, then order), its style attribute, then the !important rules and the style attribute's
    !important part. Selectors are matched for tag, .class, #id, * and the descendant and child combinators; a rule
    with a more complex selector is listed in `unmatched`. Rules for print only are left out."""

    def __init__(self, root, deadline=None):
        self.deadline = deadline
        self.parents = {child: parent for parent in root.iter() for child in parent}
        self.ids = {}
        for el in root.iter():
            ident = el.get("id")
            if ident and ident not in self.ids:
                self.ids[ident] = el
        self.unmatched, self.by_key, self.memo, self.classes, self.work = [], {}, {}, {}, 0
        order = 0
        for el in root.iter():
            if local_name(el) != "style":
                continue
            for selector_list, body, when in style_rules(el.text):
                normal, important = declarations(body, False), declarations(body, True)
                for selector in _split_top(selector_list, ","):
                    if order % TIME_CHECK_EVERY == 0:
                        _in_time(self.deadline)
                    # (the scope's :where() is read as what it says: the element is the scope's root or inside it)
                    inside = _SCOPE_WHERE_RE.search(selector)
                    inside = inside.group(1) if inside else None
                    plain = _SCOPE_WHERE_RE.sub("", selector)
                    light = len(_ROOT_WHERE_RE.findall(plain))  # (& is the root, and weighs nothing)
                    comps = parse_selector(_ROOT_WHERE_RE.sub(r".\1", plain))
                    if comps is None:
                        self.unmatched.append(dict(normal, **important))
                        continue
                    tag, classes, ids = comps[-1][0]
                    key = ("#", next(iter(ids))) if ids else (".", next(iter(classes))) if classes else ("", tag)
                    spec = (sum(len(c[0][2]) for c in comps), sum(len(c[0][1]) for c in comps) - light,
                            sum(c[0][0] != "*" for c in comps))
                    self.by_key.setdefault(key, []).append((spec, order, comps, normal, important, when, inside))
                    order += 1

    def _class_set(self, el):
        found = self.classes.get(el)
        if found is None:
            found = self.classes[el] = frozenset(class_tokens(el.attrib.get("class")))
        return found

    def _compound_ok(self, el, compound):
        tag, classes, ids = compound
        if tag != "*" and local_name(el).lower() != tag:
            return False
        if classes and not classes <= self._class_set(el):
            return False
        return not ids or ids == {el.attrib.get("id")}

    def _matches(self, el, comps, i):
        self.work += 1
        if self.work % (TIME_CHECK_EVERY * 16) == 0:
            _in_time(self.deadline)
        if self.work > MAX_STYLE_WORK:
            raise SvgError("has style rules too many or too complex to check")
        if not self._compound_ok(el, comps[i][0]):
            return False
        if i == 0:
            return True
        parent = self.parents.get(el)
        if comps[i][1] == ">":
            return parent is not None and self._matches(parent, comps, i - 1)
        while parent is not None:
            if self._matches(parent, comps, i - 1):
                return True
            parent = self.parents.get(parent)
        return False

    def _inside(self, el, scope):
        """The element is one of the scope's file (the scope's :where()): a class it carries holds the scope, or it is
        inside an element one of whose classes does (the root, or the element a <use> names)."""
        while el is not None:
            if any(scope in c for c in self._class_set(el)):
                return True
            el = self.parents.get(el)
        return False

    def declared(self, el, conditional=True):
        """{property: value} the element declares after the cascade (inherited values are not included); without the
        rules inside @media and @supports that apply only on some screens when conditional is False."""
        if (el, conditional) in self.memo:
            return self.memo[(el, conditional)]
        out = {k.lower(): v for k, v in el.attrib.items() if not k.startswith("{")}
        keys = [("", "*"), ("", local_name(el).lower())] + [(".", c) for c in self._class_set(el)]
        if el.get("id"):
            keys.append(("#", el.get("id")))
        found = []
        for key in keys:
            for rule in self.by_key.get(key, ()):
                if ((conditional or rule[5] == ALWAYS) and (rule[6] is None or self._inside(el, rule[6]))
                        and self._matches(el, rule[2], len(rule[2]) - 1)):
                    found.append(rule)
        found.sort(key=lambda r: (r[0], r[1]))
        style = el.get("style")
        for rule in found:
            out.update(rule[3])
        out.update(declarations(style, False))
        for rule in found:
            out.update(rule[4])
        out.update(declarations(style, True))
        self.memo[(el, conditional)] = out
        return out


# ---------------------------------------------------------------- what the SVG draws

SHAPES = {"path", "rect", "circle", "ellipse", "line", "polyline", "polygon", "text", "image"}
_HIDDEN_VISIBILITY = ("hidden", "collapse")
_NUMBER_UNIT_RE = re.compile(r"^([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*([a-z%]*)$", re.I)
_NUMBERS_RE = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?")
_RASTER_MAGIC = (b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"GIF87a", b"GIF89a")


def _keyword(value):
    return str(value or "").strip().lower()


def _measure(value):
    """(number, unit) of a length such as 10, 2.5px, 50% or 3em, else None."""
    text = str(value or "").strip()
    m = _NUMBER_UNIT_RE.match(text) if len(text) <= MAX_NUMBER_CHARS else None
    if not m:
        return None
    n = float(m.group(1))
    return (n, m.group(2).lower()) if math.isfinite(n) else None


def _positive(value):
    m = _measure(value)
    return m is not None and m[0] > 0


def _zero_opacity(value):
    m = _measure(value)
    return m is not None and m[1] in ("", "%") and m[0] <= 0


@functools.lru_cache(maxsize=4096)
def _paints(value):
    """A fill or stroke that puts color down: not none, not transparent, not a color with zero alpha."""
    v = _keyword(value)
    if v in ("none", "transparent", ""):
        return False
    m = re.fullmatch(r"(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch)\((.*)\)", v)
    if m:
        args = m.group(1)
        alpha = args.split("/", 1)[1] if "/" in args else (args.split(",")[3] if args.count(",") == 3 else None)
        return not _zero_opacity(alpha) if alpha is not None else True
    return True


_PATH_NUMBER_RE = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?")
_PATH_ARITY = {"m": 2, "l": 2, "h": 1, "v": 1, "c": 6, "s": 4, "q": 4, "t": 2, "a": 7}


class _Extent:
    """Whether a run of points has length (two points apart) and area (three points not on one line), per subpath."""

    def __init__(self):
        self.length = self.area = False
        self.first = self.second = None

    def start(self, p):
        self.first, self.second = p, None

    def add(self, p, frm):
        if p != frm:
            self.length = True
        if self.second is None:
            if p != self.first:
                self.second = p
            return
        (x0, y0), (x1, y1) = self.first, self.second
        cross = (x1 - x0) * (p[1] - y0) - (y1 - y0) * (p[0] - x0)
        scale = max(abs(x1 - x0), abs(y1 - y0), abs(p[0] - x0), abs(p[1] - y0))
        if abs(cross) > 1e-9 * scale * scale:
            self.area = True


def _arc_bounds(x1, y1, args, end):
    """Two corners of the box of the whole ellipse an arc lies on (its radii scaled up as SVG scales radii too small to
    join the two ends), which holds the arc; the end alone for an arc drawn as a straight line."""
    x2, y2 = end
    rx, ry = abs(args[0]), abs(args[1])
    if not rx or not ry or (x1, y1) == (x2, y2):
        return [end]
    try:
        phi = math.radians(args[2] % 360.0)
        cos, sin = math.cos(phi), math.sin(phi)
        dx, dy = (x1 - x2) / 2.0, (y1 - y2) / 2.0
        xp, yp = cos * dx + sin * dy, -sin * dx + cos * dy
        lam = (xp / rx) * (xp / rx) + (yp / ry) * (yp / ry)
        if lam > 1:
            rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
        num = (rx * ry) * (rx * ry) - (rx * yp) * (rx * yp) - (ry * xp) * (ry * xp)
        den = (rx * yp) * (rx * yp) + (ry * xp) * (ry * xp)
        coef = math.sqrt(max(0.0, num / den)) if den else 0.0
        if args[3] == args[4]:
            coef = -coef
        cxp, cyp = coef * rx * yp / ry, -coef * ry * xp / rx
        mx, my = cos * cxp - sin * cyp + (x1 + x2) / 2.0, sin * cxp + cos * cyp + (y1 + y2) / 2.0
        hw, hh = math.hypot(rx * cos, ry * sin), math.hypot(rx * sin, ry * cos)
        return [(mx - hw, my - hh), (mx + hw, my + hh)]
    except (ArithmeticError, ValueError):
        return [(math.inf, math.inf)]


def _path_extent(d, bounds=None):
    """(has length, has area) of a path's data, read as SVG reads it: a moveto first, each command with its full set of
    numbers (an arc's two flags may be written as single digits run together, as SVGO writes them), repeated sets
    continuing the command, and the drawing stopping at the first error. Given a list, bounds receives the box of what
    is drawn (x0, y0, x1, y1: every point reached, the control points of each curve and the whole ellipse of each arc,
    which hold the curve), or [None] when a number is too large to place; the path is then read to its end."""
    text = str(d or "").strip()
    m = re.fullmatch(r"path\(\s*(['\"])(.*)\1\s*\)", text, re.S)  # the CSS form d: path("...")
    if m:
        text = m.group(2)
    ext, n, pos = _Extent(), len(text), 0
    cx = cy = sx = sy = 0.0
    cmd = last = None
    ctrl = (0.0, 0.0)  # the last control point of the curve before, which S and T reflect

    def skip(at):
        while at < n and text[at] in " \t\r\n\f,":
            at += 1
        return at

    def numbers(at, count, flags=()):
        out = []
        for i in range(count):
            at = skip(at)
            if i in flags:
                if at < n and text[at] in "01":
                    out.append(float(text[at]))
                    at += 1
                    continue
                return None, at
            m = _PATH_NUMBER_RE.match(text, at)
            if not m:
                return None, at
            out.append(float(m.group(0)))
            at = m.end()
        return out, at

    def reach(points):
        for x, y in points:
            if not (math.isfinite(x) and math.isfinite(y)):
                bounds[:] = [None]
            elif not bounds:
                bounds.extend((x, y, x, y))
            elif bounds[0] is not None:
                bounds[:] = [min(bounds[0], x), min(bounds[1], y), max(bounds[2], x), max(bounds[3], y)]

    while bounds is not None or not ext.area:
        pos = skip(pos)
        if pos >= n:
            break
        ch = text[pos]
        if ch.isalpha():
            if ch not in "MmZzLlHhVvCcSsQqTtAa" or (cmd is None and ch not in "Mm"):
                break
            cmd, pos = ch, pos + 1
            if cmd in "Zz":
                ext.add((sx, sy), (cx, cy))
                cx, cy = sx, sy
                last = "z"
                continue
        elif cmd is None or cmd in "Zz":
            break
        c, rel = cmd.lower(), cmd.islower()
        args, pos = numbers(pos, _PATH_ARITY[c], (3, 4) if c == "a" else ())
        if args is None:
            break
        if c == "h":
            pts = [(cx + args[0] if rel else args[0], cy)]
        elif c == "v":
            pts = [(cx, cy + args[0] if rel else args[0])]
        elif c == "a":
            pts = [(cx + args[5], cy + args[6]) if rel else (args[5], args[6])]
        else:
            pts = [(cx + args[i], cy + args[i + 1]) if rel else (args[i], args[i + 1]) for i in range(0, len(args), 2)]
        if c == "m":
            cx, cy = sx, sy = pts[0]
            ext.start(pts[0])
            if bounds is not None:
                reach(pts)
            cmd = "l" if rel else "L"  # more pairs after a move are lines
            last = "m"
            continue
        if c in "st":  # the first control point mirrors the curve before, or is the current point
            mirrored = (2 * cx - ctrl[0], 2 * cy - ctrl[1]) if last in (("c", "s") if c == "s" else ("q", "t")) \
                else (cx, cy)
        if bounds is not None:
            reach(pts)
            if c in "st":
                reach([mirrored])
            elif c == "a":
                reach(_arc_bounds(cx, cy, args, pts[-1]))
        if c in "csq":
            ctrl = pts[-2]
        elif c == "t":
            ctrl = mirrored
        for p in pts:
            ext.add(p, (cx, cy))
        if c == "a" and args[0] and args[1] and pts[-1] != (cx, cy):
            ext.area = True  # an arc of some radius between two points bulges
        cx, cy = pts[-1]
        last = c
    return ext.length, ext.area


def _points_extent(points, closed):
    nums = [float(v) for v in _NUMBERS_RE.findall(points or "")]
    pts = list(zip(nums[0::2], nums[1::2]))
    ext = _Extent()
    if not pts:
        return False, False
    ext.start(pts[0])
    for prev, p in zip(pts, pts[1:] + (pts[:1] if closed else [])):
        ext.add(p, prev)
    return ext.length, ext.area


def _raster_bytes(value):
    """The picture embedded in a data: address, when it is a PNG, JPEG, GIF or WebP; else None."""
    value = str(value or "").strip()
    if not is_raster_data(value):
        return None
    try:
        data = base64.b64decode(re.sub(r"\s+", "", value.split(",", 1)[1]), validate=True)
    except ValueError:
        return None
    if data.startswith(_RASTER_MAGIC) or (data[:4] == b"RIFF" and data[8:12] == b"WEBP"):
        return data
    return None


# steps one drawing check may take, every walk together (an element looked at in one state, <use> followed): a
# base, and more for each element of a larger file. Of 13,504 real SVGs in the corpora the most any needs is 504
# (an icon sprite of 879 elements) and none needs more than 2 per element; a small hostile file stops in about a
# quarter second.
DRAW_STEPS = 20000
DRAW_STEPS_PER_ELEMENT = 2
VISIBLE_OPACITY = 8 / 255.0  # paint fainter than this, every opacity on the way multiplied, shows nothing
_ABS_UNITS = {"": 1.0, "px": 1.0, "pt": 4.0 / 3.0, "pc": 16.0, "mm": 96.0 / 25.4, "cm": 96.0 / 2.54, "in": 96.0}
_ANGLE_UNITS = {"": 1.0, "deg": 1.0, "rad": 180.0 / math.pi, "grad": 0.9, "turn": 360.0}
_IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
_ORIGIN_ZERO = ("", "0 0", "0px 0px", "0 0 0", "0px 0px 0px", "0% 0%", "left top", "top left")
# one function of a transform list, from the first letter of its name (the separators between are skipped first)
_TRANSFORM_FN_RE = re.compile(r"(?<![A-Za-z0-9])([A-Za-z][A-Za-z0-9]*)\s*\(([^()]*)\)")
_HEX_RE = re.compile(r"#([0-9a-f]+)")
_EMPTY = "empty"  # a clip that lets nothing through
# properties a style rule with a selector too complex to match here could set to move, flatten, fade or cut shapes:
# when one does, where the shapes fall is not judged, only whether they are painted
_PLACING = {"opacity", "fill-opacity", "stroke-opacity", "stroke-width", "stroke-miterlimit", "transform",
            "transform-origin", "transform-box", "translate", "rotate", "scale", "offset-path", "clip-path", "mask",
            "filter", "x", "y", "cx", "cy", "r", "rx", "ry", "width", "height", "d", "points", "x1", "y1", "x2",
            "y2", "overflow", "vector-effect", "marker", "marker-start", "marker-mid", "marker-end", "animation",
            "animation-name", "mask-type", "clip-rule"}
_State = collections.namedtuple("_State", "visibility fill stroke fill_opacity stroke_opacity stroke_width miter alpha "
                                          "ctm window filtered flat lum")


def _opacity(value):
    """An opacity from 0 to 1 (a number or a percentage), 1 when none is given or it cannot be read."""
    m = _measure(value)
    if m is None or m[1] not in ("", "%"):
        return 1.0
    return min(1.0, max(0.0, m[0] / 100.0 if m[1] == "%" else m[0]))


@functools.lru_cache(maxsize=4096)
def _color_alpha(value):
    """The alpha a paint puts down, from 0 to 1: that of #rgba, #rrggbbaa and the color functions, 0 for transparent,
    1 for any other paint (a named color, a gradient, currentColor)."""
    v = _keyword(value)
    if v == "transparent":
        return 0.0
    m = _HEX_RE.fullmatch(v)
    if m and len(m.group(1)) in (4, 8):
        digits = m.group(1)[-1] * 2 if len(m.group(1)) == 4 else m.group(1)[-2:]
        return int(digits, 16) / 255.0
    m = re.fullmatch(r"(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch)\((.*)\)", v)
    if m:
        args = m.group(1)
        alpha = args.split("/", 1)[1] if "/" in args else (args.split(",")[3] if args.count(",") == 3 else None)
        if alpha is not None:
            return _opacity(alpha)
    return 1.0


@functools.lru_cache(maxsize=4096)
def _is_black(value):
    """Whether a paint is black, which gives no light in a luminance mask: black, #000, rgb(0 0 0), hsl(h s 0%)."""
    v = _keyword(value)
    if v == "black":
        return True
    m = _HEX_RE.fullmatch(v)
    if m:
        digits = m.group(1)
        return len(digits) in (3, 4, 6, 8) and set(digits[:6 if len(digits) > 4 else 3]) == {"0"}
    m = re.fullmatch(r"(rgba?|hsla?)\((.*)\)", v)
    if not m:
        return False
    parts = [p for p in re.split(r"[\s,/]+", m.group(2).strip()) if p]
    zero = [_measure(p) is not None and _measure(p)[0] == 0 for p in parts[:3]]
    return len(zero) == 3 and (all(zero) if m.group(1).startswith("rgb") else zero[2])


def _multiply(m, n):
    """The matrix m then n (n applied first to a point), each (a, b, c, d, e, f)."""
    a, b, c, d, e, f = m
    return (a * n[0] + c * n[1], b * n[0] + d * n[1], a * n[2] + c * n[3], b * n[2] + d * n[3],
            a * n[4] + c * n[5] + e, b * n[4] + d * n[5] + f)


def _transform(text):
    """The matrix of an SVG transform list or a CSS transform (none: no change), or None when it cannot be read here (a
    length relative to a box or a font, a 3D function, anything unknown)."""
    text = str(text or "").strip()
    if _keyword(text) in ("", "none"):
        return _IDENTITY
    out, pos = _IDENTITY, 0
    while True:
        while pos < len(text) and (text[pos].isspace() or text[pos] == ","):
            pos += 1
        if pos >= len(text):
            break
        fn = _TRANSFORM_FN_RE.match(text, pos)
        if not fn:
            return None
        pos = fn.end()
        name = fn.group(1).lower()
        args = [_measure(t) for t in re.split(r"[\s,]+", fn.group(2).strip()) if t]
        if any(a is None for a in args):
            return None
        plain = [a[0] if a[1] == "" else None for a in args]
        sizes = [a[0] * _ABS_UNITS[a[1]] if a[1] in _ABS_UNITS else None for a in args]
        turns = [math.radians(a[0] * _ANGLE_UNITS[a[1]]) if a[1] in _ANGLE_UNITS else None for a in args]
        scales = [a[0] / 100.0 if a[1] == "%" else p for a, p in zip(args, plain)]
        n = len(args)
        if name == "matrix" and n == 6 and None not in plain:
            step = tuple(plain)
        elif name == "translate" and n in (1, 2) and None not in sizes:
            step = (1.0, 0.0, 0.0, 1.0, sizes[0], sizes[1] if n == 2 else 0.0)
        elif name in ("translatex", "translatey") and n == 1 and sizes[0] is not None:
            step = (1.0, 0.0, 0.0, 1.0) + ((sizes[0], 0.0) if name == "translatex" else (0.0, sizes[0]))
        elif name == "scale" and n in (1, 2) and None not in scales:
            step = (scales[0], 0.0, 0.0, scales[-1], 0.0, 0.0)
        elif name in ("scalex", "scaley") and n == 1 and scales[0] is not None:
            step = (scales[0], 0.0, 0.0, 1.0, 0.0, 0.0) if name == "scalex" else (1.0, 0.0, 0.0, scales[0], 0.0, 0.0)
        elif name == "rotate" and n in (1, 3) and turns[0] is not None and None not in sizes[1:]:
            cos, sin = math.cos(turns[0]), math.sin(turns[0])
            step = (cos, sin, -sin, cos, 0.0, 0.0)
            if n == 3:  # about a point: there, turned, and back
                px, py = sizes[1], sizes[2]
                step = _multiply(_multiply((1.0, 0.0, 0.0, 1.0, px, py), step), (1.0, 0.0, 0.0, 1.0, -px, -py))
        elif name in ("skewx", "skewy", "skew") and 1 <= n <= (2 if name == "skew" else 1) and None not in turns:
            tx = math.tan(turns[0]) if name != "skewy" else 0.0
            ty = math.tan(turns[-1]) if name == "skewy" else (math.tan(turns[1]) if n == 2 else 0.0)
            step = (1.0, ty, tx, 1.0, 0.0, 0.0)
        else:
            return None
        out = _multiply(out, step)
    return out if all(math.isfinite(v) for v in out) else None


def _own_transform(decl):
    """(the element's own transform, None when its placement is not known here; whether it flattens all it holds to a
    line or a point). Moved about another origin or box, it is not placed, but a flattening still counts."""
    m = _transform(decl.get("transform"))
    if m is None:
        return None, False
    flat = m[0] * m[3] - m[1] * m[2] == 0
    if any(_keyword(decl.get(k)) not in ("", "none") for k in ("translate", "rotate", "scale", "offset-path")):
        return None, flat
    if m != _IDENTITY and (_keyword(decl.get("transform-origin")) not in _ORIGIN_ZERO
                           or _keyword(decl.get("transform-box")) not in ("", "view-box")):
        return None, flat
    return m, flat


def _length(value, default=0.0):
    """A coordinate in user units (a number or an absolute unit), default when none is given; None for a percentage, em
    and other lengths relative to something this check does not know."""
    if _keyword(value) == "":
        return default
    m = _measure(value)
    if m is None or m[1] not in _ABS_UNITS:
        return None
    return m[0] * _ABS_UNITS[m[1]]


def _map_box(m, box):
    """The box (x0, y0, x1, y1) around box after the matrix m; None when a number in it is not finite."""
    xs, ys = [], []
    for x, y in ((box[0], box[1]), (box[2], box[1]), (box[0], box[3]), (box[2], box[3])):
        xs.append(m[0] * x + m[2] * y + m[4])
        ys.append(m[1] * x + m[3] * y + m[5])
    out = (min(xs), min(ys), max(xs), max(ys))
    return out if all(math.isfinite(v) for v in out) else None


def _overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _shape_box(name, decl):
    """The box of one basic shape, path or picture in its own units, before any stroke; None when it is not known."""
    if name == "path":
        bounds = []
        _path_extent(decl.get("d"), bounds)
        return tuple(bounds) if len(bounds) == 4 else None
    if name in ("rect", "image"):
        x, y, w, h = (_length(decl.get(k), None if k in ("width", "height") else 0.0)
                      for k in ("x", "y", "width", "height"))
        return None if None in (x, y, w, h) else (x, y, x + w, y + h)
    if name == "circle":
        x, y, r = (_length(decl.get(k)) for k in ("cx", "cy", "r"))
        return None if None in (x, y, r) else (x - r, y - r, x + r, y + r)
    if name == "ellipse":
        rx, ry = decl.get("rx"), decl.get("ry")
        rx = ry if _keyword(rx) in ("", "auto") else rx
        ry = rx if _keyword(ry) in ("", "auto") else ry
        x, y, rx, ry = _length(decl.get("cx")), _length(decl.get("cy")), _length(rx), _length(ry)
        return None if None in (x, y, rx, ry) else (x - rx, y - ry, x + rx, y + ry)
    if name == "line":
        x1, y1, x2, y2 = (_length(decl.get(k)) for k in ("x1", "y1", "x2", "y2"))
        return None if None in (x1, y1, x2, y2) else (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
    if name in ("polyline", "polygon"):
        nums = [float(v) for v in _NUMBERS_RE.findall(decl.get("points") or "")]
        xs, ys = nums[0:len(nums) - len(nums) % 2:2], nums[1::2]
        if not xs or not all(math.isfinite(v) for v in xs + ys):
            return None
        return (min(xs), min(ys), max(xs), max(ys))
    return None


def _fragment(value):
    """The id a url(#id) value names, else None."""
    m = re.fullmatch(r"url\(\s*(['\"]?)#([^'\"()\s]+)\1\s*\)", str(value or "").strip())
    return m.group(2) if m else None


_INHERITED = object()  # a stroke width the element leaves to its parent


class _Facts:
    """What one element declares, as the drawing check reads it (see _Drawing._facts)."""
    __slots__ = ("decl", "animated", "hidden", "span_hidden", "paint", "fill_opacity", "stroke_opacity",
                 "stroke_width", "miter", "opacity", "transform", "clip", "mask", "offset", "viewport",
                 "filter", "non_scaling", "ref", "picture", "text", "spans", "tails")


class _Drawing:
    """Finds one painted, visible shape with real geometry, following <use> to what it shows. Each element is looked
    at once per inherited state (a memo), so <use> chains that fan out cost no more than the elements they name.

    Placed (place=True), it also follows where each shape lands and how much of it shows: transforms, clips, masks,
    every opacity on the way and the SVG's own box, and a shape counts only when it reaches into that box with paint
    left to see. Anything it cannot place (a percentage, a filter, an animation, a nested viewport) counts as shown."""

    def __init__(self, styles, conditional, root=None, place=False, budget=None, limit=None):
        self.styles, self.conditional, self.root, self.place = styles, conditional, root, place
        self.memo, self.shapes, self.boxes, self.clips, self.covers = {}, {}, {}, {}, {}
        self.facts, self.masks, self.mask_states = {}, {}, {}
        # steps taken so far by every walk of this check (shared), and where this walk must stop
        self.budget = budget if budget is not None else [0]
        self.limit = limit if limit is not None else DRAW_STEPS
        # a rule whose selector is too complex to match here may paint any shape
        self.maybe_paint = any(_paints(d.get("fill")) or _paints(d.get("stroke")) for d in styles.unmatched)
        window, self.markers, self.non_scaling = None, False, False
        if place:
            window = self._window(root)
            for el in root.iter():
                self.markers = self.markers or local_name(el) == "marker"
                text = " ".join(list(el.attrib.values()) + ([el.text or ""] if local_name(el) == "style" else []))
                self.non_scaling = self.non_scaling or "non-scaling-stroke" in text.lower()
        self.start = _State("visible", "black", "none", 1.0, 1.0, 1.0, 4.0, 1.0,
                            _IDENTITY if place else None, window, not place, False, False)

    @staticmethod
    def can_place(styles):
        return not any(_PLACING & set(d) for d in styles.unmatched)

    def _window(self, root):
        """The area the SVG shows, in its own units: the viewBox, widened to the width and height it is drawn at when
        those keep another shape; None (no limit) without a viewBox or when it lets its drawing overflow."""
        box = parse_viewbox(root.get("viewBox"))
        decl = self._declared(root)
        if box is None or _keyword(decl.get("overflow")) in ("visible", "auto"):
            return None
        x, y, w, h = box
        vw, vh = parse_length(decl.get("width")), parse_length(decl.get("height"))
        fit = _keyword(root.get("preserveAspectRatio"))
        if vw and vh and not fit.startswith("none") and "slice" not in fit:
            scale = min(vw / w, vh / h)
            ex, ey = vw / scale - w, vh / scale - h  # room beside the viewBox, on either side as it is aligned
            x, y, w, h = x - ex, y - ey, w + 2 * ex, h + 2 * ey
        return (x, y, x + w, y + h)

    def _declared(self, el):
        return self.styles.declared(el, self.conditional)

    def _animated(self, el, decl):
        names = {_keyword(child.get("attributeName")) for child in el if local_name(child) in ANIMATIONS}
        if any(local_name(child) == "animateMotion" for child in el):
            names.add("transform")
        running = _keyword(decl.get("animation-name") or decl.get("animation"))
        if running and running.split()[0] not in ("none", "initial", "unset", "inherit"):
            names |= {"display", "opacity", "visibility", "*"}  # a CSS animation may change anything
        return names

    def _facts(self, el):
        """What the element itself declares, read once per walk however many states it is met in: a long value, many
        children or an embedded picture then costs once, not once per placement."""
        f = self.facts.get(el)
        if f is not None:
            return f
        f = self.facts[el] = _Facts()
        name = local_name(el)
        decl = f.decl = self._declared(el)
        animated = f.animated = self._animated(el, decl)

        def given(k):
            return _keyword(decl.get(k)) not in ("", "inherit")

        def moving(k):
            return k in animated or "*" in animated

        display_none, zero = _keyword(decl.get("display")) == "none", _zero_opacity(decl.get("opacity"))
        f.span_hidden = display_none or zero
        f.hidden = (display_none and "display" not in animated or zero and "opacity" not in animated
                    or name == "svg" and any(_measure(decl.get(k)) is not None and _measure(decl.get(k))[0] <= 0
                                             for k in ("width", "height")))
        f.paint = tuple(_keyword(decl.get(k)) if given(k) else None for k in ("visibility", "fill", "stroke"))
        f.fill_opacity = 1.0 if moving("fill-opacity") else _opacity(decl["fill-opacity"]) if given("fill-opacity") \
            else None
        f.stroke_opacity = 1.0 if moving("stroke-opacity") else _opacity(decl["stroke-opacity"]) \
            if given("stroke-opacity") else None
        f.stroke_width = _INHERITED
        if moving("stroke-width"):
            f.stroke_width = None
        elif given("stroke-width"):
            m = _measure(decl["stroke-width"])
            f.stroke_width = None if m is None or m[1] not in _ABS_UNITS else _INHERITED if m[0] < 0 \
                else m[0] * _ABS_UNITS[m[1]]
        m = _measure(decl.get("stroke-miterlimit")) if given("stroke-miterlimit") else None
        f.miter = m[0] if m is not None and m[1] == "" and m[0] >= 1 else None
        f.opacity = 1.0 if moving("opacity") else _opacity(decl.get("opacity"))
        f.transform = (None, False) if moving("transform") else _own_transform(decl)
        f.clip = None if {"clip-path", "*"} & animated else _fragment(decl.get("clip-path"))
        f.mask = None if {"mask", "*"} & animated else _fragment(decl.get("mask"))
        f.offset = (_length(decl.get("x")), _length(decl.get("y"))) if name == "use" else None
        f.viewport = (name == "svg" and el is not self.root) or (name == "symbol" and any(
            el.get(k) is not None for k in ("viewBox", "x", "y", "width", "height")))
        f.filter = _keyword(decl.get("filter")) not in ("", "none")
        f.non_scaling = _keyword(decl.get("vector-effect")) == "non-scaling-stroke"
        f.ref = (el.get("href") or el.get("{%s}href" % XLINK_NS) or "").strip()[1:] if name == "use" else None
        f.picture = self._picture(el, decl) if name == "image" else False
        f.text = bool((el.text or "").strip())
        f.spans = [child for child in el if local_name(child) in ("tspan", "textPath", "a")]
        f.tails = any((child.tail or "").strip() for child in el)
        return f

    def drawn(self, el, st=None, via_use=False, seen=frozenset(), depth=0):
        st = st or self.start
        key = (el, st, via_use)
        if key in self.memo:
            return self.memo[key]
        self._step()
        result = self.memo[key] = self._drawn(el, st, via_use, seen, depth)
        return result

    def _step(self):
        self.budget[0] += 1
        if self.budget[0] % TIME_CHECK_EVERY == 0:
            _in_time(self.styles.deadline)
        if self.budget[0] > self.limit:
            raise SvgError("is too complex to check")

    def _inherit(self, f, st):
        """The state the element passes on: visibility, fill and stroke; placed, also the opacities (a group's opacity
        multiplies what it holds), the stroke's width and miter limit."""
        vis, fill, stroke = (st[i] if f.paint[i] is None else f.paint[i] for i in range(3))
        if "visibility" in f.animated:
            vis = "visible"
        if not self.place or st.filtered:
            return st._replace(visibility=vis, fill=fill, stroke=stroke)
        return st._replace(visibility=vis, fill=fill, stroke=stroke,
                           fill_opacity=st.fill_opacity if f.fill_opacity is None else f.fill_opacity,
                           stroke_opacity=st.stroke_opacity if f.stroke_opacity is None else f.stroke_opacity,
                           stroke_width=st.stroke_width if f.stroke_width is _INHERITED else f.stroke_width,
                           miter=st.miter if f.miter is None else f.miter, alpha=st.alpha * f.opacity)

    def _place_in(self, el, name, f, st, seen, depth):
        """The state for what the element holds, or None when nothing in it can show: faded below VISIBLE_OPACITY,
        flattened by a transform, clipped to nothing or outside the box, masked to nothing."""
        if st.alpha < VISIBLE_OPACITY:
            return None
        ctm, flat, window = st.ctm, st.flat, st.window
        if el is not self.root:  # the outer <svg>'s own transform moves its box, not its drawing within it
            own, flattens = f.transform
            flat = flat or flattens
            ctm = _multiply(ctm, own) if ctm is not None and own is not None else None
        if flat and not self.non_scaling:
            return None
        target = self.styles.ids.get(f.clip) if f.clip else None
        if target is not None and local_name(target) == "clipPath":
            region = self._clip_region(target, ctm)
            if region == _EMPTY:
                return None
            if region is not None:
                window = region if window is None else (max(window[0], region[0]), max(window[1], region[1]),
                                                        min(window[2], region[2]), min(window[3], region[3]))
                if window[0] >= window[2] or window[1] >= window[3]:
                    return None
        target = self.styles.ids.get(f.mask) if f.mask else None
        if target is not None and local_name(target) == "mask" and self._mask_blank(target, ctm, window, seen, depth):
            return None
        if name == "use" and ctm is not None:  # x and y move what it shows, not the <use> itself
            x, y = f.offset
            ctm = None if x is None or y is None else _multiply(ctm, (1.0, 0.0, 0.0, 1.0, x, y))
        if f.viewport:
            ctm = None  # a viewport of its own: what it holds is not placed here
        return st._replace(ctm=ctm, window=window, flat=flat, filtered=f.filter)

    def _clip_region(self, clip, ctm):
        """_EMPTY when the clip lets nothing through (no child with an inside), else the box it lets through in the
        SVG's units (around everything its children cover), or None when that box is not known here."""
        key = (clip, ctm)
        if key not in self.clips:
            local = region = self._clip_cover(clip)
            if local is not _EMPTY:
                own = self._facts(clip).transform[0]
                region = None if None in (local, ctm, own) or _keyword(clip.get("clipPathUnits")) == \
                    "objectboundingbox" else _map_box(_multiply(ctm, own), local)
            self.clips[key] = region
        return self.clips[key]

    def _clip_cover(self, clip):
        """_EMPTY, or the box the clip's children cover in its own units (None when that is not known here): read once
        per walk, wherever the clip is used."""
        if clip in self.covers:
            return self.covers[clip]
        box, unknown, inside = None, False, False
        for child in clip:
            name = local_name(child)
            if name in ANIMATIONS or name in ("title", "desc", "metadata"):
                continue
            f = self._facts(child)
            if _keyword(f.decl.get("display")) == "none" or _keyword(f.decl.get("visibility")) in _HIDDEN_VISIBILITY:
                continue
            if name not in SHAPES or name in ("text", "image") or f.animated:
                unknown = True  # text, <use>, a group: browsers differ, so it lets something through
                continue
            own, flattens = _own_transform(f.decl)
            if flattens or not self._extent(child, name, f.decl)[1]:
                continue
            inside = True
            shape = self._box(child, name, f.decl)
            placed = _map_box(own, shape) if None not in (own, shape) else None
            if placed is None:
                unknown = True
            else:
                box = placed if box is None else (min(box[0], placed[0]), min(box[1], placed[1]),
                                                  max(box[2], placed[2]), max(box[3], placed[3]))
        self.covers[clip] = _EMPTY if not inside and not unknown else None if unknown else box
        return self.covers[clip]

    def _mask_blank(self, mask, ctm, window, seen, depth):
        """True when the mask lets nothing through: nothing in it is painted and shown, or (as a luminance mask, the
        default) only black is."""
        ident = mask.get("id")
        if ident in seen:
            return False
        key = (mask, ctm, window)
        if key not in self.masks:
            if mask not in self.mask_states:  # mask content inherits from the mask and its ancestors
                chain, node = [], mask
                while node is not None:
                    chain.append(node)
                    node = self.styles.parents.get(node)
                st = self.start._replace(lum=_keyword(self._facts(mask).decl.get("mask-type")) != "alpha")
                for node in reversed(chain):
                    st = self._inherit(self._facts(node), st)
                self.mask_states[mask] = st._replace(alpha=1.0)
            st = self.mask_states[mask]._replace(
                window=window, ctm=None if _keyword(mask.get("maskContentUnits")) == "objectboundingbox" else ctm)
            self.masks[key] = not any(self.drawn(child, st, False, seen | {ident}, depth + 1) for child in mask)
        return self.masks[key]

    def _painting(self, st):
        """(whether the fill shows, whether the stroke shows) in this state."""
        if not self.place or st.filtered:
            return _paints(st.fill) or self.maybe_paint, _paints(st.stroke) or self.maybe_paint
        fills = (_paints(st.fill) and st.fill_opacity * _color_alpha(st.fill) * st.alpha >= VISIBLE_OPACITY
                 and not (st.lum and _is_black(st.fill)))
        strokes = (_paints(st.stroke) and st.stroke_width != 0 and not (st.lum and _is_black(st.stroke))
                   and st.stroke_opacity * _color_alpha(st.stroke) * st.alpha >= VISIBLE_OPACITY)
        return fills or self.maybe_paint, strokes or self.maybe_paint

    def _drawn(self, el, st, via_use, seen, depth):
        name = local_name(el)
        if depth > 200 or (name in NOT_DRAWN and not (via_use and name == "symbol")):
            return False
        f = self._facts(el)
        if f.hidden:
            return False
        st = self._inherit(f, st)
        if self.place and not st.filtered:
            st = self._place_in(el, name, f, st, seen, depth)
            if st is None:
                return False
        if name == "text":
            return self._text_drawn(el, st, depth)
        if name in SHAPES:
            if st.visibility in _HIDDEN_VISIBILITY:
                return False
            if name == "image":
                return f.picture and self._reaches(el, name, f, st, False)
            # a fill shows only over some area, a stroke along some length (a line has no inside to fill)
            fills, strokes = self._painting(st)
            fills = fills and name != "line"
            if not (fills or strokes):
                return False
            length, area = self._extent(el, name, f.decl)
            if not (strokes and length or fills and area):
                return False
            if self.place and st.flat and not (strokes and f.non_scaling):
                return False
            return self._reaches(el, name, f, st, strokes)
        if name == "use":
            target = self.styles.ids.get(f.ref)
            if target is None or f.ref in seen:
                return False
            return self.drawn(target, st, True, seen | {f.ref}, depth + 1)
        return any(self.drawn(child, st, False, seen, depth + 1) for child in el)

    def _extent(self, el, name, decl):
        if el not in self.shapes:
            self.shapes[el] = _shape_extent(name, decl)
        return self.shapes[el]

    def _box(self, el, name, decl):
        if el not in self.boxes:
            self.boxes[el] = _shape_box(name, decl)
        return self.boxes[el]

    def _reaches(self, el, name, f, st, strokes):
        """Whether the shape, its stroke included, reaches into the area the SVG shows (True when that is not known)."""
        if not self.place or st.filtered or st.window is None or st.ctm is None or f.animated:
            return True
        if self.markers and name in ("path", "line", "polyline", "polygon"):
            return True  # markers on it may draw anywhere
        box = self._box(el, name, f.decl)
        if box is None:
            return True
        margin = 0.0
        if strokes:
            if st.stroke_width is None or f.non_scaling:
                return True
            margin = st.stroke_width / 2.0 * max(st.miter, 1.5)  # miter joins reach this far, square caps less
        placed = _map_box(st.ctm, (box[0] - margin, box[1] - margin, box[2] + margin, box[3] + margin))
        return placed is None or _overlaps(placed, st.window)

    def _text_drawn(self, el, st, depth):
        self._step()
        f = self._facts(el)
        fills, strokes = self._painting(st)
        shows = st.visibility not in _HIDDEN_VISIBILITY and (fills or strokes)
        if shows and (f.text or f.tails):
            return True
        for child in f.spans if depth < 200 else ():
            span = self._facts(child)
            if not span.span_hidden and self._text_drawn(child, self._inherit(span, st), depth + 1):
                return True
        return False

    def _picture(self, el, decl):
        href = el.get("href") or el.get("{%s}href" % XLINK_NS)
        sizes = [_measure(decl.get(k)) for k in ("width", "height")]
        return _raster_bytes(href) is not None and not any(s is not None and s[0] <= 0 for s in sizes)


def _shape_extent(name, decl):
    """(has length, has area) of one basic shape or path, from its geometry after the cascade."""
    if name == "path":
        return _path_extent(decl.get("d"))
    if name == "rect":
        ok = _positive(decl.get("width")) and _positive(decl.get("height"))
    elif name == "circle":
        ok = _positive(decl.get("r"))
    elif name == "ellipse":
        rx, ry = decl.get("rx"), decl.get("ry")
        rx = ry if _keyword(rx) in ("", "auto") else rx
        ry = rx if _keyword(ry) in ("", "auto") else ry
        ok = _positive(rx) and _positive(ry)
    elif name == "line":
        ends = [_measure(decl.get(k)) or (0.0, "") for k in ("x1", "y1", "x2", "y2")]
        return ends[:2] != ends[2:], False
    elif name in ("polyline", "polygon"):
        return _points_extent(decl.get("points"), name == "polygon")
    else:
        return False, False
    return ok, ok


def _draws(root, deadline=None):
    """True when the SVG paints something: a visible shape with real geometry (a path with segments after its moveto,
    a rectangle, circle or ellipse of positive size, a line of some length, a polyline or polygon of two points or
    more, text with characters, an embedded picture), not hidden by display, visibility or zero opacity on itself or
    an ancestor, with a fill or stroke; followed through <use>. It is enough that it draws on screens with or without
    the rules that apply only to some (a color scheme, a width); rules for print only never count.

    The shape must also show in the SVG's box: some of it inside the viewBox (as transforms, clips and nested boxes
    place it), not flattened by a transform, not clipped or masked to nothing, and with paint at VISIBLE_OPACITY or more
    once every opacity on the way is multiplied.

    All the walks share one budget of DRAW_STEPS plus DRAW_STEPS_PER_ELEMENT for each element: placing may use half
    of it, and a drawing too intricate to place shape by shape within that is judged by its paint alone, with the
    rest. Past the whole budget, the SVG is too complex to check and counts as drawing nothing. Past the run's
    deadline, SvgTimeLimit."""
    _in_time(deadline)
    try:
        styles = Styles(root, deadline)
    except (SvgError, RecursionError):
        return False

    budget = [0]
    total = DRAW_STEPS + DRAW_STEPS_PER_ELEMENT * sum(1 for _ in root.iter())

    def check(place, limit):
        return any(_Drawing(styles, conditional, root, place, budget, limit).drawn(root) for conditional in (False, True))

    if _Drawing.can_place(styles):
        try:
            return check(True, total // 2)
        except SvgTimeLimit:
            raise
        except (SvgError, RecursionError):
            pass
    try:
        return check(False, total)
    except SvgTimeLimit:
        raise
    except (SvgError, RecursionError):
        return False


# the space after DOCTYPE is one character, then the class (which holds spaces too) reads the rest once
_PLAIN_DOCTYPE_RE = re.compile(r"<!DOCTYPE\s[^\[\]<>]*>", re.I)


def drop_plain_doctype(text):
    """The text without its first DOCTYPE when that one has no internal subset (the plain SVG 1.0 or 1.1 line
    Illustrator and potrace write); nothing is fetched from it, so dropping it changes nothing. A DOCTYPE with an
    internal subset, a second DOCTYPE and any entity stay in place, and parse_svg refuses them."""
    return _PLAIN_DOCTYPE_RE.sub("", text, count=1)


def parse_svg(data):
    """Parse SVG bytes or text into an ElementTree element, refusing DTDs and entities (a lone DOCTYPE with no internal
    subset is dropped first). Raises SvgError."""
    if isinstance(data, bytes):
        if len(data) > MAX_BYTES:
            raise SvgError("larger than 10 MB")
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise SvgError("not UTF-8 text")
    else:
        text = str(data)
    text = drop_plain_doctype(text)
    if re.search(r"<!DOCTYPE|<!ENTITY", text, re.I):
        raise SvgError("has a DTD or entities")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        raise SvgError("does not parse: %s" % e)
    ns, local = _split(root.tag)
    if ns not in ("", SVG_NS) or local.lower() != "svg":
        raise SvgError("the root element is not <svg>")
    stack = [(root, 1)]  # looked at without recursion, so a hostile depth is refused, not a crash
    while stack:
        el, depth = stack.pop()
        if depth > MAX_DEPTH:
            raise SvgError("nests elements more than %d deep" % MAX_DEPTH)
        stack.extend((child, depth + 1) for child in el)
    return root


def serialize(root):
    ET.register_namespace("", SVG_NS)
    ET.register_namespace("xlink", XLINK_NS)
    return ET.tostring(root, encoding="unicode")


def _sprite_sheet(root, deadline=None):
    """Whether a source's root <svg> says of itself that it is a hidden sprite sheet (_of_no_size), by its own
    attributes as the clean file writes them: known before the file is cleaned, and the same for the clean file."""
    own = _copy(ET.Element(root.tag, dict(root.attrib)), _Counter(deadline, absolute=_Absolute()))
    return own is not None and _of_no_size(own)


def sanitize_tree(root, deadline=None):
    """Return (clean root, info) for a parsed SVG root; SvgTimeLimit past the deadline (time.monotonic())."""
    # position:absolute stays only in a hidden sprite sheet, and its root is then held to no size (SPRITE_PIN, last
    # in its style attribute and written once, also for a file cleaned again), wherever the file says absolute: in
    # the root's own style or in a rule
    count = _Counter(deadline, absolute=_Absolute() if _sprite_sheet(root, deadline) else None)
    clean = _copy(root, count)
    if count.absolute is not None and count.absolute.kept:
        clean.set("style", ";".join(part for part in (_unpinned(clean.get("style")), SPRITE_PIN) if part))
    box = parse_viewbox(clean.attrib.get("viewBox"))
    if box is None:
        if "viewBox" in clean.attrib:
            del clean.attrib["viewBox"]
        w, h = parse_length(clean.attrib.get("width")), parse_length(clean.attrib.get("height"))
        if w and h:
            box = (0.0, 0.0, w, h)
            clean.set("viewBox", "0 0 %s %s" % (_fmt(w), _fmt(h)))
    scope_styles(clean, deadline)
    info = {"removed_unsafe": count.unsafe, "removed_other": count.other, "draws": _draws(clean, deadline),
            "viewBox": clean.attrib.get("viewBox") if box else None,
            "width": box[2] if box else None, "height": box[3] if box else None}
    return clean, info


def sanitize(data, deadline=None):
    """Clean SVG bytes or text. Returns (clean UTF-8 bytes, info); raises SvgError when the input is not usable.

    info: removed_unsafe (scripts, handlers, outside links, unsafe CSS and animation removed), removed_other (editor
    data and unknown attributes dropped), draws (a visible shape with real geometry is painted, see _draws), viewBox,
    width and height (None when the file has no usable viewBox or size). With a deadline (time.monotonic()), the
    check stops there with SvgTimeLimit.
    """
    _in_time(deadline)
    clean, info = sanitize_tree(parse_svg(data), deadline)
    return serialize(clean).encode("utf-8"), info


def main(argv=None):
    p = argparse.ArgumentParser(prog="svg_sanitize.py", description="Clean an SVG so it is safe to inline: keeps the "
                                "drawing, removes scripts, handlers, outside links and unsafe CSS.", epilog=EPILOG,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("input", help="the SVG file")
    p.add_argument("output", help="where to write the clean SVG (- prints it)")
    p.add_argument("--version", action="version", version="%(prog)s " + VERSION)
    args = p.parse_args(argv)
    try:
        with open(args.input, "rb") as fh:
            data = fh.read(MAX_BYTES + 1)
        clean, info = sanitize(data)
    except (OSError, SvgError) as e:
        sys.stderr.write("svg_sanitize.py: %s: %s\n" % (args.input, e))
        return 2
    if args.output == "-":
        sys.stdout.write(clean.decode("utf-8") + "\n")
        return 0
    with open(args.output, "wb") as fh:
        fh.write(clean + b"\n")
    sys.stdout.write("%s -> %s (removed %d unsafe parts)\n" % (args.input, args.output, info["removed_unsafe"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
