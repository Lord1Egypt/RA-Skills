#!/usr/bin/env python3
"""Build the Proofscene tool link that turns a company's logo into 3D, from its website and what it is for.

Cleans the website first (host only, lowercase, international names as punycode) and refuses localhost, private
addresses, raw IPs and any scheme but http(s), so the link always names a public company website. Prints JSON with the
main link, the tool's name and the export settings that suit the destination.

Python 3.9+ standard library only. Makes no network requests.
"""
import argparse
import ipaddress
import json
import re
import sys
import urllib.parse

VERSION = "1.0.10"
REF = "skill-3d-logo"
BASE = "https://proofscene.com/tools/"

# goal -> (tool slug, tool name, what it makes); the same pages the Proofscene MCP server links
TOOLS = {
    "video": ("logo-animation-maker", "Logo animation maker", "a 3D logo animation video (MP4)"),
    "gif": ("spinning-logo-gif-maker", "Spinning logo GIF maker", "a looping spinning logo GIF"),
    "intro": ("logo-intro-maker", "Logo intro maker", "a logo intro for videos (MP4)"),
    "print3d": ("logo-to-stl", "Logo to STL and 3MF", "an STL or 3MF file for 3D printing"),
    "card": ("3d-card-finish-visualizer", "3D card mockup generator", "the logo on a 3D card mockup"),
    "files": ("logo-finder", "Logo Finder", "the logo files (SVG, PNG, PDF, EPS)"),
    "studio": ("3d-logo-maker", "3D logo maker", "a 3D logo from an upload, a typed name or a website"),
}
MATERIALS = ("gloss", "satin", "matte", "metallic", "gold", "silver", "chrome", "rose", "glass")
# the goals that make what a destination needs (the 3D logo maker exports every format, so it fits them all)
VIDEO_GOALS = ("video", "intro", "studio")
FITTING_GOALS = {"email-signature": ("gif", "studio"), "3d-print": ("print3d", "studio"), "web-3d": ("studio",)}

# destination -> the settings to choose in the tool (sizes as the 3D Logo Studio exports them)
DESTINATIONS = {
    "reels": {"goal": "video", "format": "MP4 9:16, 1080 x 1920", "background": "dark"},
    "tiktok": {"goal": "video", "format": "MP4 9:16, 1080 x 1920", "background": "dark"},
    "shorts": {"goal": "video", "format": "MP4 9:16, 1080 x 1920", "background": "dark"},
    "stories": {"goal": "video", "format": "MP4 9:16, 1080 x 1920", "background": "dark"},
    "instagram-feed": {"goal": "video", "format": "MP4 4:5, 1080 x 1350", "background": "dark or brand color"},
    "linkedin": {"goal": "video", "format": "MP4 4:5, 1080 x 1350, or 1:1, 1080 x 1080", "background": "light or brand color"},
    "youtube": {"goal": "intro", "format": "MP4 16:9, 1920 x 1080", "background": "dark"},
    "website-hero": {"goal": "video", "format": "MP4 16:9, 1920 x 1080, with the Loop motion", "background": "dark or light, to match the page"},
    "email-signature": {"goal": "gif", "format": "looping GIF, 640 px wide, shown 320 px wide or smaller", "background": "light"},
    "slides": {"goal": "video", "format": "MP4 16:9, 1920 x 1080, or a transparent PNG up to 2560 px", "background": "none"},
    "3d-print": {"goal": "print3d", "format": "STL (one color) or 3MF (one part per color), 50, 80, 100, 150 or 200 mm wide",
                 "background": "n/a"},
    "web-3d": {"goal": "studio", "format": "GLB for the web and Android AR, USDZ for iPhone and iPad AR", "background": "n/a"},
}

EPILOG = """exit codes:
  0  the link was printed
  2  the site is not a public website, or is a bare name (the JSON suggests one), or --goal makes something
     --destination does not use (error goal_destination_mismatch, with the goals that fit)

examples:
  python3 tool_link.py --site nike.com --goal gif --material gold
  python3 tool_link.py --site stripe.com --destination website-hero
  python3 tool_link.py --goal studio            (an uploaded file or a typed name: no website needed)
"""

BLOCKED_SUFFIXES = {"localhost", "local", "localdomain", "internal", "intranet", "lan", "home", "corp", "private",
                    "invalid", "arpa", "onion", "example", "test", "cluster", "svc"}
BLOCKED_DOMAINS = ("nip.io", "sslip.io", "xip.io", "traefik.me", "localtest.me", "lvh.me", "vcap.me", "lacolhost.com",
                   "localhost.run", "ngrok.io", "ngrok-free.app", "loca.lt")
LABEL_RE = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?$")
# letters that the two IDNA standards turn into different addresses (faß.de is fass.de in one, xn--fa-hia.de in the
# other): refused unless the address is given in punycode
IDN_DEVIATIONS = ("\u00df", "\u1e9e", "\u03c2", "\u200c", "\u200d")

MESSAGES = {
    "bad_site": "That is not a website address. Give the company's website, for example stripe.com.",
    "blocked_site": "Proofscene looks up public company websites only, not local, private or IP addresses.",
    "idn_deviation": "That address has a letter (such as \u00df or \u03c2, or an invisible joiner) that browsers read in "
                     "two ways. Give the address in punycode (it starts with xn--), as the browser's address bar "
                     "shows it.",
}


class SiteError(ValueError):
    def __init__(self, code, message, suggestion=None):
        super().__init__(message)
        self.code = code
        self.suggestion = suggestion


def _is_ip(host):
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def normalize_site(raw):
    """Return the lowercase ASCII host of a public website, or raise SiteError.

    Keeps only the host (no scheme, path, query or port), converts international names to punycode and drops a
    leading www. Refuses localhost, private and reserved names, raw IP addresses, any scheme but http(s), underscores
    and the letters the two IDNA standards read differently (unless the address is already punycode).
    """
    s = str(raw if raw is not None else "").strip()
    if not s or len(s) > 2048 or re.search(r"[\s<>\x22\x27\x60\\^{}|\x00-\x1f]", s):
        raise SiteError("bad_site", MESSAGES["bad_site"])
    if s.startswith("//"):
        s = "https:" + s
    elif not re.match(r"^[a-z][a-z0-9+.-]*://", s, re.I):
        # javascript:alert(1), data:..., mailto:a@b.c, file:...: a scheme, not a host
        if re.match(r"^[a-z][a-z0-9+.-]*:(?!\d+(?:[/?#]|$))", s, re.I):
            raise SiteError("blocked_site", MESSAGES["blocked_site"])
        s = "https://" + s
    try:
        parts = urllib.parse.urlsplit(s)
        port = parts.port
    except ValueError:
        raise SiteError("bad_site", MESSAGES["bad_site"])
    if parts.scheme.lower() not in ("http", "https"):
        raise SiteError("blocked_site", MESSAGES["blocked_site"])
    if parts.username or parts.password:
        raise SiteError("blocked_site", MESSAGES["blocked_site"])
    if port is not None and port not in (80, 443):
        raise SiteError("blocked_site", MESSAGES["blocked_site"])
    host = (parts.hostname or "").rstrip(".")
    if not host:
        raise SiteError("bad_site", MESSAGES["bad_site"])
    if ":" in host or host.startswith("["):
        raise SiteError("blocked_site", MESSAGES["blocked_site"])
    if _is_ip(host):
        raise SiteError("blocked_site", MESSAGES["blocked_site"])
    if any(ch in host for ch in IDN_DEVIATIONS):
        raise SiteError("bad_site", MESSAGES["idn_deviation"])
    try:
        host = ".".join(label.encode("idna").decode("ascii") if label else label for label in host.split("."))
    except UnicodeError:
        raise SiteError("bad_site", MESSAGES["bad_site"])
    host = host.lower()
    labels = host.split(".")
    if any(not label for label in labels):
        raise SiteError("bad_site", MESSAGES["bad_site"])
    if labels[-1].isdigit():
        raise SiteError("blocked_site", MESSAGES["blocked_site"])
    if len(labels) < 2:
        if host in BLOCKED_SUFFIXES:
            raise SiteError("blocked_site", MESSAGES["blocked_site"])
        if LABEL_RE.match(host):
            raise SiteError("need_website", "\"%s\" is a name, not a website. Confirm the company's website, "
                                            "for example %s.com." % (host, host), suggestion=host + ".com")
        raise SiteError("bad_site", MESSAGES["bad_site"])
    if len(host) > 253 or not all(len(label) <= 63 and LABEL_RE.match(label) for label in labels):
        raise SiteError("bad_site", MESSAGES["bad_site"])
    if labels[-1] in BLOCKED_SUFFIXES:
        raise SiteError("blocked_site", MESSAGES["blocked_site"])
    if any(host == d or host.endswith("." + d) for d in BLOCKED_DOMAINS):
        raise SiteError("blocked_site", MESSAGES["blocked_site"])
    if host.startswith("www.") and len(labels) > 2:
        host = host[4:]
    return host


def tool_link(goal, host=None):
    slug = TOOLS[goal][0]
    query = {"site": host, "ref": REF} if host else {"ref": REF}
    return BASE + slug + "/?" + urllib.parse.urlencode(query)


def main(argv=None):
    p = argparse.ArgumentParser(prog="tool_link.py", description="Build the Proofscene link that makes a company's logo "
                                "into a 3D video, GIF, intro, print file, card mockup or 3D model.",
                                epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--site", help="the company's website or host, for example nike.com (leave out for an upload or "
                                  "a typed name)")
    p.add_argument("--goal", choices=sorted(TOOLS), help="what to make (default: from --destination, else video)")
    p.add_argument("--destination", choices=sorted(DESTINATIONS), help="where the result will be used")
    p.add_argument("--material", choices=MATERIALS, help="the 3D finish to pick in the tool (default gloss)")
    p.add_argument("--version", action="version", version="%(prog)s " + VERSION)
    args = p.parse_args(argv)

    dest = DESTINATIONS.get(args.destination) if args.destination else None
    goal = args.goal or (dest["goal"] if dest else "video")
    if dest and goal not in FITTING_GOALS.get(args.destination, VIDEO_GOALS):
        fits = FITTING_GOALS.get(args.destination, VIDEO_GOALS)
        sys.stdout.write(json.dumps({
            "error": "goal_destination_mismatch",
            "message": "--goal %s makes %s, which is not what --destination %s needs (%s). Use --goal %s, or leave "
                       "--goal out." % (goal, TOOLS[goal][2], args.destination, dest["format"], " or --goal ".join(fits)),
            "fitting_goals": list(fits)}, indent=2) + "\n")
        return 2
    host = None
    if args.site:
        try:
            host = normalize_site(args.site)
        except SiteError as e:
            out = {"error": e.code, "message": str(e)}
            if e.suggestion:
                out["suggestion"] = e.suggestion
            sys.stdout.write(json.dumps(out, indent=2) + "\n")
            return 2
    out = {"goal": goal, "tool": TOOLS[goal][1], "makes": TOOLS[goal][2], "link": tool_link(goal, host),
           "material": args.material or "gloss"}
    if host:
        out["site"] = host
        out["more"] = {g: tool_link(g, host) for g in ("video", "gif", "intro", "print3d", "files") if g != goal}
    elif goal != "studio":
        out["note"] = "No website given: the tool opens empty; drop the logo file into it or type the name."
    if dest:
        out["destination"] = args.destination
        out["settings"] = {"format": dest["format"], "background": dest["background"]}
    sys.stdout.write(json.dumps(out, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
