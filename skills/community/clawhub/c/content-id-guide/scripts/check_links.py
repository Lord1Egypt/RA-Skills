#!/usr/bin/env python3
"""Check links in this Markdown bundle with Python 3.9 or later.

Run python3 scripts/check_links.py for local files and heading or HTML anchors.
Add --online to check HTTP reachability of the public sources listed below.
Use --root DIR to check another unpacked copy. A nonzero exit indicates items
needing review. A human must read the applicable passage before citing a rule.
"""

import argparse
import html
import re
import unicodedata
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urldefrag, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


# Review each complete public URL before adding it. Only these literal addresses
# can be requested. An official hostname alone could also contain a private case.
PUBLIC_URLS = frozenset("""
https://about.fb.com/news/2020/01/privacy-checkup/
https://about.fb.com/news/2020/09/helping-creators-and-publishers-manage-their-intellectual-property/
https://about.fb.com/news/2023/01/helping-creators-and-publishers-manage-intellectual-property/
https://about.fb.com/news/2026/03/rewarding-original-creators-on-facebook/
https://ads.tiktok.com/resources/help/article/commercial-music-library?lang=en
https://ads.tiktok.com/resources/help/article/how-to-use-the-commercial-music-library?lang=en
https://artists.spotify.com/en/artificial-streaming
https://blog.themlc.com/resources/should-i-become-a-member-of-the-mlc-if-i-am-based-outside-of-the-united-states
https://blog.youtube/news-and-events/easier-copyright-management-on-youtube/
https://business.facebook.com/business/learn/video/reels-ads-course
https://business.facebook.com/business/protecting-businesses
https://creators.spotify.com/resources/copyright-creator-education
https://developers.facebook.com/docs/graph-api/reference/video-copyright/
https://digital-strategy.ec.europa.eu/en/factpages/user-rights-under-digital-services-act
https://digital-strategy.ec.europa.eu/en/policies/dsa-out-court-dispute-settlement
https://docs.openclaw.ai/gateway/security/secrets-and-storage
https://help.instagram.com/825171856327681
https://help.soundcloud.com/hc/en-us/articles/115003448747-Dispute-a-content-ownership-related-takedown
https://help.soundcloud.com/hc/en-us/articles/4402637287835-Why-was-my-track-taken-down-from-SoundCloud
https://help.themlc.com/en/support/catalog-transfer-process-and-faqs
https://help.themlc.com/en/support/what-is-an-overclaim-and-how-do-i-resolve-one-using-the-overclaims-tool
https://help.themlc.com/en/support/what-is-the-matching-tool
https://help.twitch.tv/articles/en_US/Knowledge/copyrighted-audio-warnings
https://imaginationlibrary.com/about-us/
https://ised-isde.canada.ca/site/office-consumer-affairs/en/connected-consumer/notices-canadian-internet-subscribers
https://isrc.ifpi.org/why-use-isrc/ownership
https://laws-lois.justice.gc.ca/eng/acts/C-42/section-41.25.html?txthl=notice
https://laws-lois.justice.gc.ca/eng/acts/c-42/section-41.26.html
https://legal.twitch.com/en/legal/dmca-guidelines/
https://eur-lex.europa.eu/eli/reg/2022/2065/oj/eng/pdf
https://pages.themlc.com/iswc-isrc-codes
https://seller-us.tiktok.com/university/essay?default_language=en&knowledge_id=2419888845981482
https://support.distrokid.com/hc/en-us/articles/1500010013021-Setting-a-Recoupment-in-Splits
https://support.google.com/youtube/answer/11413959?hl=en
https://support.google.com/youtube/answer/11610212?hl=en
https://support.google.com/youtube/answer/11611019?hl=en
https://support.google.com/youtube/answer/12104471?hl=en
https://support.google.com/youtube/answer/12497556?hl=en
https://support.google.com/youtube/answer/1311392?hl=en
https://support.google.com/youtube/answer/13823830?hl=en
https://support.google.com/youtube/answer/14728151?hl=en
https://support.google.com/youtube/answer/15424877?hl=en
https://support.google.com/youtube/answer/1727191?hl=en
https://support.google.com/youtube/answer/2490020?hl=en
https://support.google.com/youtube/answer/2605065?hl=en
https://support.google.com/youtube/answer/2797454?hl=en
https://support.google.com/youtube/answer/2801895?hl=en
https://support.google.com/youtube/answer/2807684?hl=en
https://support.google.com/youtube/answer/2807691?hl=en
https://support.google.com/youtube/answer/2814000?hl=en
https://support.google.com/youtube/answer/2902117?hl=en
https://support.google.com/youtube/answer/3301938?hl=en
https://support.google.com/youtube/answer/3367684?hl=en
https://support.google.com/youtube/answer/3369929?hl=en
https://support.google.com/youtube/answer/4389910?hl=en
https://support.google.com/youtube/answer/55770?hl=en
https://support.google.com/youtube/answer/6013276?hl=en
https://support.google.com/youtube/answer/6070344?hl=en
https://support.google.com/youtube/answer/6154216?hl=en
https://support.google.com/youtube/answer/6154228?hl=en
https://support.google.com/youtube/answer/7000961?hl=en
https://support.google.com/youtube/answer/7671399?hl=en
https://support.google.com/youtube/answer/9181200?hl=en
https://support.google.com/youtube/answer/9564590?hl=en
https://support.spotify.com/us/artists/article/music-live-after-takedown/
https://support.spotify.com/us/artists/article/music-mixed-up-with-another-artist/
https://support.spotify.com/us/artists/article/music-not-live-on-release-day/
https://support.spotify.com/us/artists/article/music-that-impersonates-another-artists-voice/
https://support.spotify.com/us/artists/article/music-unexpectedly-removed-from-spotify/
https://support.spotify.com/us/artists/article/re-uploading-music/
https://support.spotify.com/us/artists/article/reporting-music-uploaded-without-your-permission/
https://support.spotify.com/us/artists/article/third-party-services-that-guarantee-streams/
https://support.spotify.com/us/artists/article/understanding-spotify-royalties/
https://support.spotify.com/us/artists/article/unreleased-music-in-spotify-for-artists/
https://support.spotify.com/us/creators/article/impersonation-policy/
https://support.spotify.com/us/creators/article/policy-on-submitting-music-via-spotify-for-creators/
https://support.spotify.com/mx-en/creators/article/video-episode-blocked/
https://support.spotify.com/us/creators/article/video-episode-blocked/
https://support.symdistro.com/hc/en-us/articles/14093105726989-Recouped-earnings-for-payees
https://support.tiktok.com/en/log-in-troubleshoot/troubleshooting/a-sound-i-added-to-tiktok-was-removed
https://support.tiktok.com/en/log-in-troubleshoot/troubleshooting/a-sound-was-removed-from-my-video
https://t.tiktok.com/legal/page/global/copyright-policy/en?lang=en
https://tile.loc.gov/storage-services/service/ll/usrep/usrep449/usrep449383/usrep449383.pdf
https://uscode.house.gov/us/usc/t11/s323/
https://uscode.house.gov/us/usc/t11/s541/
https://uscode.house.gov/us/usc/t17/s201/
https://uscode.house.gov/us/usc/t17/s512/
https://www.copyright.gov/512/
https://www.copyright.gov/512/index.html
https://www.copyright.gov/engage/musicians/
https://www.copyright.gov/fair-use/more-info.html
https://www.copyright.gov/music-modernization/educational-materials/Sampling-Interpolations-Beat-Stores-and-More-An-Introduction-for-Musicians-Using-Preexisting.pdf
https://www.copyright.gov/music-modernization/educational-materials/musicians-income.pdf
https://www.copyright.gov/recordation/termination.html
https://www.copyright.gov/register/pa-sr.html
https://www.copyright.gov/title17/92chap2.html
https://www.legislation.gov.uk/ukpga/1988/48/section/30
https://www.meta.com/help/policies/3234337743488413/
https://www.spotify.com/us/legal/intellectual-property-policy/
https://www.spotify.com/us/safetyandprivacy/reporting-content
https://www.themlc.com/how-it-works
https://www.themlc.com/statutory-terminations
https://www.uscourts.gov/sites/default/files/ao440.pdf
https://www.w3.org/TR/WCAG22/
""".split())

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
INLINE_CODE = re.compile(r"(?<!`)(`+)(?!`)(.*?)\1(?!`)")
ATX = re.compile(r"^ {0,3}#{1,6}(?:[ \t]+(.*)|$)")
SETEXT = re.compile(r"^ {0,3}(?:=+|-+)[ \t]*$")
LINK_START = re.compile(r"(?<!\\)\]\(\s*")
DEFINITION = re.compile(r"^ {0,3}\[(?!\^)[^\]\n]+\]:[ \t]*")
AUTOLINK = re.compile(r"<(https?://[^<>\s]+)>", re.I)
HTML_TAG = re.compile(r"<[a-z][^>]*>", re.I)
HTML_ANCHOR = re.compile(r"""\s(?:id|name)\s*=\s*(?:"([^"]+)"|'([^']+)'|([^\s"'=<>`]+))""", re.I)


def destination(text):
    """Read an angle-delimited or balanced-parenthesis Markdown destination."""
    if text.startswith("<"):
        return text[1:].split(">", 1)[0]
    value = []
    depth = 0
    escaped = False
    for char in text:
        if escaped:
            escaped = False
        elif char == "\\":
            escaped = True
            continue
        elif char == "(":
            depth += 1
        elif char == ")":
            if depth == 0:
                break
            depth -= 1
        elif char.isspace():
            break
        value.append(char)
    return "".join(value)


def heading_slug(text):
    text = re.sub(r"[ \t]+#+[ \t]*$", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"(?<![\w\\])(_{1,3})(?![\s_])(.+?)(?<![\s_])\1(?!\w)", r"\2", text)
    text = html.unescape(HTML_TAG.sub("", text)).strip().lower()
    return "".join(
        "-" if char.isspace() else char
        for char in text
        if char.isspace() or char in "_-" or unicodedata.category(char)[0] in "LMN"
    )


def scan_document(path):
    anchors, headings, links = set(), set(), []
    fence = previous = ""
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    frontmatter = bool(lines and lines[0] == "---" and "---" in lines[1:])
    for number, line in enumerate(lines, 1):
        if frontmatter:
            if number > 1 and line == "---":
                frontmatter = False
            continue
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
            continue
        if marker:
            fence = marker[1]
            previous = ""
            continue
        heading = ATX.match(line)
        title = heading[1] if heading else previous if SETEXT.match(line) else ""
        if title:
            base = slug = heading_slug(title)
            index = 0
            while slug in headings:
                index += 1
                slug = f"{base}-{index}"
            headings.add(slug)
        previous = line.strip() if not heading else ""
        visible = INLINE_CODE.sub("", line)
        for tag in HTML_TAG.findall(visible):
            for match in HTML_ANCHOR.finditer(tag):
                anchors.add(html.unescape(next(group for group in match.groups() if group)))
        for match in LINK_START.finditer(visible):
            links.append((number, destination(visible[match.end():])))
        definition = DEFINITION.match(visible)
        if definition:
            links.append((number, destination(visible[definition.end():])))
        links.extend((number, link) for link in AUTOLINK.findall(visible))
    return headings | anchors, links


def local_issue(root, source, parts, documents):
    path_text = unquote(parts.path)
    if Path(path_text).is_absolute() or "\\" in path_text:
        return "use a path relative to this bundle"
    target = (source.parent / path_text).resolve() if path_text else source.resolve()
    if not target.is_relative_to(root):
        return "target leaves the bundle"
    if not target.exists():
        return "missing local target"
    if parts.fragment:
        if target.is_dir():
            target = (target / "README.md").resolve()
        anchor = unquote(parts.fragment)
        if target not in documents:
            return "fragment needs a readable bundled Markdown or HTML target"
        if anchor not in documents[target][0]:
            return "missing local anchor"
    return None


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # A redirect might copy identifiers or lead to an account-specific page.
        return None


LOGIN_TITLE = re.compile(r"\b(?:log[ -]?in|sign[ -]?in|authentication required)\b", re.I)
BLOCKED_TITLE = re.compile(r"\b(?:access denied|request blocked|just a moment|captcha|security check|verify you are human)\b", re.I)
UNAVAILABLE_TITLE = re.compile(r"\b(?:page not found|content (?:is )?unavailable|page isn't available)\b", re.I)


def login_redirect(url, location):
    try:
        target = urlsplit(urljoin(url, location))
        host = (target.hostname or "").lower()
        components = set(unquote(target.path).lower().split("/"))
    except ValueError:
        return False
    return host.startswith(("login.", "signin.", "accounts.")) or bool(
        components & {"login", "log-in", "signin", "sign-in", "servicelogin", "checkpoint"}
    )


def probe(url, opener):
    """Request one fixed public page. Inspect only the status, redirect or title."""
    if url not in PUBLIC_URLS:
        return "unlisted destination skipped", False
    request = Request(url, headers={"User-Agent": "ContentClaimNavigator-LinkCheck/1.0"})
    try:
        try:
            response = opener.open(request, timeout=6)
        except HTTPError as error:
            response = error
        with response:
            status = response.getcode()
            if status in {401, 407}:
                return "sign-in or authentication required", False
            if status in {403, 451}:
                return "access blocked", False
            if status == 429:
                return "rate limited", False
            if 300 <= status < 400:
                if login_redirect(url, response.headers.get("Location", "")):
                    return "redirect to sign-in", False
                return "redirect needs review", False
            if not 200 <= status < 300:
                return f"HTTP {status} needs review", False
            if "html" in response.headers.get("Content-Type", "").lower():
                sample = response.read(65536).decode("utf-8", "replace")
                match = re.search(r"<title\b[^>]*>(.*?)</title\s*>", sample, re.I | re.S)
                title = html.unescape(HTML_TAG.sub("", match[1])) if match else ""
                if LOGIN_TITLE.search(title):
                    return f"sign-in page (HTTP {status})", False
                if BLOCKED_TITLE.search(title):
                    return f"access gate (HTTP {status})", False
                if UNAVAILABLE_TITLE.search(title):
                    return f"unavailable page (HTTP {status})", False
            return f"HTTP {status} reachable", True
    except (URLError, OSError, HTTPException, ValueError):
        return "connection or response unavailable", False


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1], help="unpacked bundle directory")
    parser.add_argument("--online", action="store_true", help="probe fixed public sources by HTTPS")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if not root.is_dir():
        parser.error("the bundle directory could not be opened")
    documents, sources, external = {}, [], {}
    issues = 0
    for path in sorted(root.rglob("*")):
        if path.suffix.lower() not in {".md", ".markdown", ".html", ".htm"} or not path.is_file():
            continue
        try:
            key = path.resolve()
            if not key.is_relative_to(root):
                raise ValueError("outside bundle")
            documents[key] = scan_document(path)
            if path.suffix.lower() in {".md", ".markdown"}:
                sources.append(path)
        except (OSError, ValueError, RuntimeError):
            print(f"{path.relative_to(root)} — unreadable or outside the bundle")
            issues += 1
    if not sources:
        print("No readable Markdown files in the bundle.")
        return 1
    local_count = 0
    for path in sources:
        for line, raw in documents[path.resolve()][1]:
            label = f"{path.relative_to(root)}:{line}"
            try:
                link = html.unescape(raw)
                parts = urlsplit(link)
                if parts.scheme or parts.netloc:
                    external.setdefault(urldefrag(link).url, label)
                    continue
                local_count += 1
                problem = local_issue(root, path, parts, documents)
            except (OSError, ValueError, RuntimeError):
                problem = "malformed or unreadable target"
            if problem:
                print(f"{label} — {problem} ({raw!r})")
                issues += 1
    print(f"{len(sources)} Markdown files, {local_count} local links, {issues} local issues.")
    if not args.online:
        print(f"{len(external)} distinct external destinations. Network disabled.")
        return int(bool(issues))

    opener = build_opener(NoRedirect())
    for url in sorted(PUBLIC_URLS):
        if url not in external:
            continue
        result, ok = probe(url, opener)
        print(f"{result} — {url}", flush=True)
        issues += int(not ok)
    for url in sorted(external.keys() - PUBLIC_URLS):
        print(f"{external[url]} — skipped external destination outside the reviewed list")
        issues += 1
    print("HTTP results describe reachability. Read the applicable public passage to assess the rule.")
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())
