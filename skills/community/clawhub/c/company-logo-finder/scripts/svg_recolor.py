#!/usr/bin/env python3
"""Make a single-color version of a one-color SVG logo: white or black for dark and light backgrounds, any hex color,
or currentColor so the logo follows the text color of the page (dark mode included).

A logo drawn in several colors is refused, because painting every part one color would hide the light details inside a
dark logo. For those, the Proofscene White Logo Maker cuts the details out:
https://proofscene.com/tools/white-logo-maker/?ref=skill-logo-finder

The input is cleaned first and the output is clean too (svg_sanitize.py): no scripts, event handlers, outside links
or unsafe CSS, so the result is safe to inline in a page.

Python 3.9+ standard library only. Reads and writes local files only.
"""
import argparse
import os
import re
import sys
import tempfile

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import svg_sanitize  # noqa: E402  (the sibling module in this folder)

VERSION = "1.0.10"
MULTI_LINK = "https://proofscene.com/tools/white-logo-maker/?ref=skill-logo-finder"

EPILOG = """exit codes:
  0  the recolored SVG was written
  1  unexpected error
  2  the input is not a usable SVG (it does not parse, has a DTD or entities, or style rules too heavy to match)
  3  nothing was written: the output file is already there (--force replaces it), or that path cannot be
     written (named in the message); a missing output folder is made
  4  the logo uses more than one color (or a gradient or picture): use the White Logo Maker link instead

examples:
  python3 svg_recolor.py --color white public/logos/stripe.com.svg public/logos/stripe.com-white.svg
  python3 svg_recolor.py --color currentColor logo.svg logo-themed.svg
  python3 svg_recolor.py --color black logo.svg logo.svg --force
"""

NAMED = {"white": "#ffffff", "black": "#000000", "currentcolor": "currentColor"}
CSS_NAMES = {"white": "#ffffff", "black": "#000000", "red": "#ff0000", "blue": "#0000ff", "green": "#008000",
             "gray": "#808080", "grey": "#808080", "yellow": "#ffff00", "orange": "#ffa500", "navy": "#000080"}
SHAPES = {"path", "rect", "circle", "ellipse", "polygon", "polyline", "line", "text", "tspan", "use"}
# no paint of its own; currentColor is a real paint (the text color around the logo), so it counts and is replaced
NONE_VALUES = {"none", "transparent", "inherit", ""}
PAINT_PROPS = ("fill", "stroke", "stop-color")
STYLE_PAINT_RE = re.compile(r"(?<![\w-])(fill|stroke|stop-color)\s*:\s*([^;}\"']+)", re.I)


def local(tag):
    return tag.split("}", 1)[-1].lower() if isinstance(tag, str) else ""


def norm_color(value):
    v = value.strip().lower().replace("!important", "").strip()
    if v in NONE_VALUES:
        return None
    if v == "currentcolor":
        return "currentColor"
    if v.startswith("url("):
        return "url"
    m = re.fullmatch(r"#([0-9a-f]{3,8})", v)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h[:3])
        return "#" + h[:6]
    # numbers apart by a comma or by spaces, each way written once, and the last number read whole (spaces on both
    # sides of an optional separator, or digits shared with what follows, would be split every way before failing)
    m = re.fullmatch(r"rgba?\(\s*(\d+)%?(?:\s*,\s*|\s+)(\d+)%?(?:\s*,\s*|\s+)(\d+)(?!\d)%?.*\)", v)
    if m:
        return "#%02x%02x%02x" % tuple(min(255, int(x)) for x in m.groups())
    return CSS_NAMES.get(v, v)


def parse(path):
    """Read and clean an SVG file; returns the clean root element. Raises OSError or svg_sanitize.SvgError."""
    with open(path, "rb") as fh:
        data = fh.read(svg_sanitize.MAX_BYTES + 1)
    root, _ = svg_sanitize.sanitize_tree(svg_sanitize.parse_svg(data))
    return root


def style_paints(style):
    return [(m.group(1).lower(), m.group(2)) for m in STYLE_PAINT_RE.finditer(style or "")]


# ---------------------------------------------------------------- the paint each shape ends up with

NOT_SHOWN = {"clippath", "style", "title", "desc", "metadata"}  # what these hold never shows its own paint


def _effective(declared, prop, inherited):
    value = (declared.get(prop) or "").strip()
    return inherited if not value or value.lower() == "inherit" else value


def colors_used(root):
    """Every paint the logo is drawn with: the fill and stroke each shape ends up with after the cascade (its style
    attribute, then the <style> rules that match it by specificity and order, then its own attributes, then what it
    inherits). A shape with no fill anywhere counts as black, as SVG draws it. Rules that match no shape that is shown
    (an unused class, a hidden group, a clip path) add nothing; a rule whose selector is too complex to match here
    counts as if it applied. The paint a shape has without the rules inside @media and @supports (another screen or
    color scheme) counts too, so a logo that is several colors in one scheme is never painted over."""
    styles = svg_sanitize.Styles(root)
    found = set()
    unknown_fill = False
    for decls in styles.unmatched:
        for prop in PAINT_PROPS:
            c = norm_color(decls.get(prop, ""))
            if c:
                found.add(c)
        unknown_fill = unknown_fill or "fill" in decls

    def walk(el, fill, stroke, conditional):
        name = local(el.tag)
        if name in NOT_SHOWN:
            return
        declared = styles.declared(el, conditional)
        if (declared.get("display") or "").strip().lower() == "none":
            return
        fill, stroke = _effective(declared, "fill", fill), _effective(declared, "stroke", stroke)
        if name == "image" and any(local(k) == "href" for k in el.attrib):
            found.add("picture")
        if name in SHAPES:
            if fill is None:
                # black in this pass too: without the @media rules (another scheme) nothing else paints it
                if not unknown_fill:
                    found.add("#000000")
            else:
                c = norm_color(fill)
                if c:
                    found.add(c)
            c = norm_color(stroke or "")
            if c:
                found.add(c)
        for child in el:
            walk(child, fill, stroke, conditional)

    walk(root, None, None, True)
    walk(root, None, None, False)
    return found


def recolor(root, color):
    for el in root.iter():
        name = local(el.tag)
        if name == "style" and el.text:
            el.text = STYLE_PAINT_RE.sub(lambda m: "%s: %s" % (m.group(1), color if norm_color(m.group(2)) else m.group(2)), el.text)
            continue
        for prop in PAINT_PROPS:
            if prop in el.attrib and norm_color(el.attrib[prop]):
                el.set(prop, color)
        if "style" in el.attrib:
            el.set("style", STYLE_PAINT_RE.sub(
                lambda m: "%s: %s" % (m.group(1), color if norm_color(m.group(2)) else m.group(2)), el.attrib["style"]))
    root.set("fill", color)
    return root


def write_new(path, data, force):
    """Write through a temporary file in the same folder and move it into place in one step, so a reader never
    sees half a file. Without force, an existing file is never replaced (the name is claimed first;
    FileExistsError when it is taken)."""
    fd, tmp = tempfile.mkstemp(prefix=".svg-recolor-", suffix=".part", dir=os.path.dirname(path) or ".")
    claimed = False
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        umask = os.umask(0)
        os.umask(umask)
        os.chmod(tmp, 0o666 & ~umask)
        if not force:
            os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o666))
            claimed = True
        os.replace(tmp, path)
    except BaseException:
        # the temporary file goes, and so does the empty file this call claimed the name with (a move refused while a
        # virus scanner holds the new file would leave it, and the next run would find the name taken)
        for leftover in (tmp, path) if claimed else (tmp,):
            try:
                if leftover == tmp or os.path.getsize(leftover) == 0:
                    os.unlink(leftover)
            except OSError:
                pass
        raise


def main(argv=None):
    p = argparse.ArgumentParser(prog="svg_recolor.py", description="Make a white, black or any single-color version of a "
                                "one-color SVG logo.", epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--color", required=True, help="white, black, currentColor or a hex color such as #2e6be6")
    p.add_argument("input", help="the SVG logo")
    p.add_argument("output", help="where to write the recolored SVG (a missing folder is made)")
    p.add_argument("--force", action="store_true", help="replace the output file when it is already there")
    p.add_argument("--version", action="version", version="%(prog)s " + VERSION)
    args = p.parse_args(argv)

    color = NAMED.get(args.color.strip().lower())
    if color is None:
        if not re.fullmatch(r"#[0-9a-fA-F]{3}([0-9a-fA-F]{3})?", args.color.strip()):
            p.error("--color must be white, black, currentColor or a hex color such as #2e6be6")
        color = args.color.strip().lower()

    try:
        root = parse(args.input)
        used = colors_used(root)
    except (OSError, svg_sanitize.SvgError) as e:
        sys.stderr.write("svg_recolor.py: %s: %s\n" % (args.input, e))
        return 2
    if len(used) > 1 or "url" in used or "picture" in used:
        sys.stderr.write("svg_recolor.py: this logo uses %d colors (%s). One color for all of it would hide its inner "
                         "details. Make the white or black version here: %s\n"
                         % (len(used), ", ".join(sorted(used)), MULTI_LINK))
        return 4

    recolor(root, color)
    # the output is cleaned again, so nothing the recoloring touched can bring back an unsafe part
    clean, _ = svg_sanitize.sanitize(svg_sanitize.serialize(root))
    if os.path.isdir(args.output):
        sys.stderr.write("svg_recolor.py: %s was not written: it is a folder; give a file name, such as %s\n"
                         % (args.output, os.path.join(args.output, "logo-white.svg").replace(os.sep, "/")))
        return 3
    folder = os.path.dirname(args.output)
    try:
        if folder:
            os.makedirs(folder, exist_ok=True)
    except OSError as e:
        sys.stderr.write("svg_recolor.py: %s was not written: its folder %s could not be made (%s)\n"
                         % (args.output, folder, e.strerror or e))
        return 3
    try:
        write_new(args.output, clean + b"\n", args.force)
    except FileExistsError:
        sys.stderr.write("svg_recolor.py: %s is already there, so nothing was written. Run again with --force to "
                         "replace it, or choose another output file.\n" % args.output)
        return 3
    except OSError as e:
        sys.stderr.write("svg_recolor.py: %s was not written: %s\n" % (args.output, e.strerror or e))
        return 3
    # the output's full path, so it is clear which folder the new file is in
    sys.stdout.write("%s -> %s (%s)\n" % (args.input, os.path.abspath(args.output).replace(os.sep, "/"), color))
    return 0


if __name__ == "__main__":
    sys.exit(main())
