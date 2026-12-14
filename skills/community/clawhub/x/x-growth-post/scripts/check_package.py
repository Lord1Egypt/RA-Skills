#!/usr/bin/env python3
"""Check an X growth package against the mechanical rules in SKILL.md.

Usage:
  python3 scripts/check_package.py check <file> --repo <url>
  python3 scripts/check_package.py check --main <path> --reply <path> --repo <url>

The file may be a simple package:

    MAIN
    <text>

    REPLY
    <text>

or a markdown file with one or more `MAIN (n)` / `REPLY (n)` fenced blocks,
as in references/examples.md. Character counts include line breaks and exclude
a trailing newline. Exit 0 if every package passes, 1 otherwise.
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

URL_RE = re.compile(r"(https?://|www\.)", re.I)
HASHTAG_RE = re.compile(r"(?<!\w)#([A-Za-z][A-Za-z0-9_]{0,139})")
NPX_RE = re.compile(r"\bnpx\b", re.I)
INSTALL_CTA_RE = re.compile(
    r"(skills\s+add\b|npm\s+i(?:nstall)?\b|pip\s+install\b|"
    r"add this skill|install (?:this|the) skill|install command)",
    re.I,
)
MAIN_HEAD_RE = re.compile(r"^MAIN(?:\s*\((\d+)\))?\s*$", re.M | re.I)
REPLY_HEAD_RE = re.compile(r"^REPLY(?:\s*\((\d+)\))?\s*$", re.M | re.I)
FENCE_RE = re.compile(r"```(?:[a-z0-9_-]*)\n(.*?)```", re.S | re.I)


def char_count(text: str) -> int:
    """Pasted length: keep inner newlines, drop a single trailing newline."""
    if text.endswith("\n"):
        text = text[:-1]
    return len(text)


def hashtags(text: str) -> list[str]:
    return HASHTAG_RE.findall(text)


@dataclass
class Package:
    main: str
    reply: str
    repo: str | None = None
    label: str = "package"
    claimed_main: int | None = None
    claimed_reply: int | None = None


@dataclass
class Finding:
    ok: bool
    rule: str
    detail: str


def check_package(pkg: Package, repo: str, *, hashtag_spam_at: int = 2) -> list[Finding]:
    findings: list[Finding] = []
    main, reply = pkg.main, pkg.reply
    repo = (repo or pkg.repo or "").strip()

    def add(ok: bool, rule: str, detail: str) -> None:
        findings.append(Finding(ok, rule, detail))

    if not main.strip():
        add(False, "main-present", f"{pkg.label}: main post is empty")
    if not reply.strip():
        add(False, "reply-present", f"{pkg.label}: first reply is empty")

    main_n = char_count(main)
    reply_n = char_count(reply)
    add(
        main_n <= 280,
        "main-280",
        f"{pkg.label}: main is {main_n} characters (limit 280)",
    )
    add(
        reply_n <= 280,
        "reply-280",
        f"{pkg.label}: reply is {reply_n} characters (limit 280)",
    )
    if pkg.claimed_main is not None and pkg.claimed_main != main_n:
        add(
            False,
            "main-count",
            f"{pkg.label}: advertised MAIN ({pkg.claimed_main}) but counted {main_n}",
        )
    if pkg.claimed_reply is not None and pkg.claimed_reply != reply_n:
        add(
            False,
            "reply-count",
            f"{pkg.label}: advertised REPLY ({pkg.claimed_reply}) but counted {reply_n}",
        )

    main_urls = URL_RE.search(main)
    add(
        main_urls is None,
        "main-no-link",
        f"{pkg.label}: main post must have no link"
        + (f" (found {main_urls.group(0)!r})" if main_urls else ""),
    )

    if not repo:
        add(False, "repo-url", f"{pkg.label}: no repo URL was given to check against")
    else:
        add(
            repo in reply,
            "reply-has-repo",
            f"{pkg.label}: first reply must contain {repo}",
        )
        add(
            repo not in main,
            "main-no-repo",
            f"{pkg.label}: main post must not contain the repo URL",
        )

    combined = f"{main}\n{reply}"
    if NPX_RE.search(combined) or INSTALL_CTA_RE.search(combined):
        add(False, "no-npx-cta", f"{pkg.label}: post or reply contains an install or npx CTA")
    else:
        add(True, "no-npx-cta", f"{pkg.label}: no npx or install CTA")

    tags = hashtags(combined)
    add(
        len(tags) < hashtag_spam_at,
        "no-hashtag-spam",
        f"{pkg.label}: {len(tags)} hashtag(s) {tags}; spam starts at {hashtag_spam_at}",
    )
    return findings


def _first_fence_or_body(chunk: str) -> str:
    """Prefer the first fenced block (examples.md). Otherwise use the plain body."""
    m = FENCE_RE.search(chunk)
    if m:
        return m.group(1).rstrip("\n")
    return chunk.strip("\n")


def _split_simple(text: str) -> Package | None:
    m = MAIN_HEAD_RE.search(text)
    r = REPLY_HEAD_RE.search(text)
    if not m or not r or r.start() <= m.start():
        return None
    main = _first_fence_or_body(text[m.end() : r.start()])
    # Reply body stops at the next markdown heading so later prose is not included.
    after = text[r.end() :]
    stop = re.search(r"^#{1,6} ", after, re.M)
    if stop:
        after = after[: stop.start()]
    reply = _first_fence_or_body(after)
    claimed_main = int(m.group(1)) if m.group(1) else None
    claimed_reply = int(r.group(1)) if r.group(1) else None
    return Package(
        main=main,
        reply=reply,
        claimed_main=claimed_main,
        claimed_reply=claimed_reply,
    )


def _unwrap_fence(block: str) -> str:
    block = block.strip("\n")
    m = FENCE_RE.fullmatch(block.strip())
    if m:
        return m.group(1).rstrip("\n")
    return block


def extract_packages(text: str, *, source: str = "input") -> list[Package]:
    """Pull MAIN/REPLY packages from a simple file or from markdown examples."""
    simple = _split_simple(text)
    # A simple package file starts with MAIN and has exactly one pair. Markdown
    # examples have prose before the first MAIN, so we also scan heading by heading.
    packages: list[Package] = []
    heads = list(MAIN_HEAD_RE.finditer(text))
    if not heads:
        return packages
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        chunk = text[m.start() : end]
        pkg = _split_simple(chunk)
        if pkg is None:
            continue
        # Skip rejected / bad examples: they have no proper reply package we want
        # to treat as a passing fixture. Callers can still pass a simple file.
        pkg.label = f"{source} package {i + 1}"
        packages.append(pkg)
    return packages


def parse_file(path: Path) -> list[Package]:
    text = path.read_text()
    return extract_packages(text, source=str(path))


def report(findings: list[Finding], *, stream=sys.stdout) -> int:
    fails = [f for f in findings if not f.ok]
    for f in findings:
        tag = "PASS" if f.ok else "FAIL"
        print(f"{tag}  {f.rule}: {f.detail}", file=stream)
    print(f"\n{len(fails)} fail, {len(findings) - len(fails)} pass", file=stream)
    return 1 if fails else 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="check a package file")
    c.add_argument("file", nargs="?", help="package or examples markdown file")
    c.add_argument("--main", help="path to the main post text")
    c.add_argument("--reply", help="path to the first reply text")
    c.add_argument("--repo", required=True, help="expected repo URL in the reply")
    c.add_argument(
        "--include-rejected",
        action="store_true",
        help="also check packages after a 'do not ship' / 'bad' heading",
    )
    args = p.parse_args(argv)

    if args.cmd != "check":
        p.error("unknown command")

    if args.main or args.reply:
        if not (args.main and args.reply):
            p.error("provide both --main and --reply")
        pkgs = [
            Package(
                main=Path(args.main).read_text(),
                reply=Path(args.reply).read_text(),
                repo=args.repo,
                label="cli",
            )
        ]
    elif args.file:
        text = Path(args.file).read_text()
        pkgs = extract_packages(text, source=args.file)
        if not args.include_rejected:
            pkgs = [pkg for pkg in pkgs if _is_good_example(text, pkg)]
        if not pkgs:
            print(f"FAIL  no MAIN/REPLY package found in {args.file}", file=sys.stderr)
            return 1
    else:
        p.error("give a file, or --main and --reply")

    findings: list[Finding] = []
    for pkg in pkgs:
        findings.extend(check_package(pkg, args.repo))
    return report(findings)


def _is_good_example(text: str, pkg: Package) -> bool:
    """Drop packages that sit under a rejection heading."""
    # Find the last heading before this package's main text appears.
    idx = text.find(pkg.main)
    if idx < 0:
        return True
    prefix = text[:idx].lower()
    # The nearest markdown heading wins.
    heads = list(re.finditer(r"^## .+$", text[:idx], re.M))
    if not heads:
        return True
    title = heads[-1].group(0).lower()
    return not any(w in title for w in ("bad", "counterexample", "do not ship", "rejection"))


if __name__ == "__main__":
    sys.exit(main())
