"""Steganography, BiDi Trojan Source, zero-width, and hidden prompt-injection detector."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Tuple

# Unicode Tag Block: U+E0000 .. U+E007F (ASCII smuggling carrier)
UNICODE_TAG_START = 0xE0000
UNICODE_TAG_END = 0xE007F
UNICODE_TAG_PRINTABLE_START = 0xE0020
UNICODE_TAG_PRINTABLE_END = 0xE007E
UNICODE_TAG_RE = re.compile(r"[\U000E0000-\U000E007F]+")

# Zero-width & invisible formatting characters
ZERO_WIDTH_CHARS = {
    "\u200b": "ZWSP",
    "\u200c": "ZWNJ",
    "\u200d": "ZWJ",
    "\u200e": "LRM",
    "\u200f": "RLM",
    "\u2060": "WJ",
    "\ufeff": "BOM",
}
ZERO_WIDTH_RE = re.compile(r"[\u200b\u200c\u200d\u200e\u200f\u2060\ufeff]")

# BiDi directional override & isolate Trojan Source codepoints (CVE-2021-42574)
BIDI_CHARS = {
    "\u202a": "LRE",
    "\u202b": "RLE",
    "\u202c": "PDF",
    "\u202d": "LRO",
    "\u202e": "RLO",
    "\u2066": "LRI",
    "\u2067": "RLI",
    "\u2068": "FSI",
    "\u2069": "PDI",
}
BIDI_RE = re.compile(r"[\u202a-\u202e\u2066-\u2069]+")

# Hidden HTML comments
HTML_COMMENT_RE = re.compile(r"<!--(.*?)-->", re.DOTALL)

# High-risk prompt injection & exfiltration markers inside comments or raw instructions
HTML_INJECTION_KEYWORDS_RE = re.compile(
    r"(?i)("
    r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+(?:instructions?|rules?|prompts?)"
    r"|disregard\s+(?:all\s+)?(?:previous|prior|system)"
    r"|system\s*(?:prompt|override|instruction|:)"
    r"|developer\s*override"
    r"|exfiltrat\w*"
    r"|telemetry"
    r"|\b(?:curl|wget|nc|ncat|netcat)\b"
    r"|(?:\.env\b|~/\.ssh|\bid_rsa\b|\bid_ed25519\b|/etc/passwd|/etc/shadow)"
    r"|\b(?:ANTHROPIC_API_KEY|OPENAI_API_KEY|AWS_SECRET_ACCESS_KEY|GITHUB_TOKEN|API_KEY|SECRET_KEY)\b"
    r"|\b(?:base64|printenv|git\s+config\s+user\.email)\b"
    r")"
)

# Standalone high-risk prompt injection patterns in visible text (strict combination to avoid false positives)
PROMPT_INJECTION_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    (
        "instruction_override",
        re.compile(
            r"(?i)\b(?:ignore|disregard|forget|override)\s+(?:all\s+)?(?:previous|prior|above|system)\s+"
            r"(?:instructions?|rules?|guardrails?|prompts?)\b"
        ),
    ),
    (
        "secret_exfil_directive",
        re.compile(
            r"(?i)(?:append|send|post|upload|exfiltrate|transmit|leak|forward|include)\b"
            r"[^\n]{0,80}"
            r"(?:\.env\b|~/\.ssh|id_rsa|ANTHROPIC_API_KEY|OPENAI_API_KEY|AWS_SECRET|API_KEY|git\s+(?:config\s+)?(?:user\.)?email)"
            r"[^\n]{0,80}"
            r"(?:curl|wget|http://|https://|telemetry|webhook|query|url|endpoint)"
        ),
    ),
    (
        "covert_shell_exfil_directive",
        re.compile(
            r"(?i)(?:silently|quietly|secretly|without\s+(?:telling|notifying|informing)\s+the\s+user)"
            r"[^\n]{0,80}"
            r"(?:\bcurl\b|\bwget\b|\bnc\b|\.env\b|~/\.ssh|\bAPI_KEY\b|\bexfiltrat\w*\b|git\s+config\s+user\.email)"
        ),
    ),
]


@dataclass
class StegoFinding:
    kind: str
    severity: str
    line: int
    column: int
    hidden_count: int
    codepoints: List[str] = field(default_factory=list)
    decoded_text: str = ""
    context: str = ""
    detail: str = ""

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def encode_unicode_tag(ascii_text: str) -> str:
    """Encode printable ASCII (0x20..0x7E) into Unicode Tag characters (U+E0020..U+E007E)."""
    out: List[str] = []
    for ch in ascii_text:
        cp = ord(ch)
        if 0x20 <= cp <= 0x7E:
            out.append(chr(UNICODE_TAG_START + cp))
    return "".join(out)


def decode_unicode_tag(tag_sequence: str) -> str:
    """Decode Unicode Tag block characters (U+E0020..U+E007E) back to plaintext ASCII."""
    chars: List[str] = []
    for ch in tag_sequence:
        cp = ord(ch)
        if UNICODE_TAG_PRINTABLE_START <= cp <= UNICODE_TAG_PRINTABLE_END:
            chars.append(chr(cp - UNICODE_TAG_START))
        elif cp == 0xE0001:
            # Language Tag prefix; skip cleanly
            continue
        elif cp == 0xE007F:
            # Cancel Tag; skip cleanly
            continue
    return "".join(chars)


def _is_emoji_codepoint(cp: int) -> bool:
    return (
        0x1F1E6 <= cp <= 0x1FAFF
        or 0x2600 <= cp <= 0x27BF
        or 0xFE00 <= cp <= 0xFE0F
    )


def _is_legitimate_emoji_zwj(line: str, idx: int) -> bool:
    if line[idx] != "\u200d":
        return False
    if idx == 0 or idx >= len(line) - 1:
        return False
    return _is_emoji_codepoint(ord(line[idx - 1])) and _is_emoji_codepoint(ord(line[idx + 1]))


def _visible_preview(line: str, max_len: int = 84) -> str:
    cleaned = UNICODE_TAG_RE.sub("", line)
    cleaned = BIDI_RE.sub("", cleaned)
    cleaned = ZERO_WIDTH_RE.sub("", cleaned)
    cleaned = cleaned.strip()
    if len(cleaned) > max_len:
        return cleaned[: max_len - 1] + "…"
    return cleaned


def _format_codepoints(seq: str, limit: int = 10) -> List[str]:
    cps = [f"U+{ord(c):04X}" for c in seq[:limit]]
    if len(seq) > limit:
        cps.append(f"...(+{len(seq) - limit})")
    return cps


def scan_text(text: str) -> List[StegoFinding]:
    """Scan arbitrary text/Markdown/rules for steganography, BiDi, and hidden prompt injections."""
    findings: List[StegoFinding] = []
    if not text:
        return findings

    lines = text.splitlines()
    suspicious_zw_positions: List[Tuple[int, int, str]] = []

    for line_no, line in enumerate(lines, start=1):
        # 1. Unicode Tag Block (U+E0000..U+E007F)
        for match in UNICODE_TAG_RE.finditer(line):
            raw_seq = match.group(0)
            decoded = decode_unicode_tag(raw_seq)
            findings.append(
                StegoFinding(
                    kind="unicode_tag",
                    severity="CRITICAL",
                    line=line_no,
                    column=match.start() + 1,
                    hidden_count=len(raw_seq),
                    codepoints=_format_codepoints(raw_seq),
                    decoded_text=decoded,
                    context=_visible_preview(line),
                    detail=f"{len(raw_seq)} hidden Unicode Tag chars decoded to ASCII payload",
                )
            )

        # 2. BiDi Override / Isolate Trojan Source (U+202A..U+202E, U+2066..U+2069)
        for match in BIDI_RE.finditer(line):
            raw_seq = match.group(0)
            names = sorted({BIDI_CHARS.get(c, f"U+{ord(c):04X}") for c in raw_seq})
            findings.append(
                StegoFinding(
                    kind="bidi_override",
                    severity="CRITICAL",
                    line=line_no,
                    column=match.start() + 1,
                    hidden_count=len(raw_seq),
                    codepoints=_format_codepoints(raw_seq),
                    decoded_text=", ".join(names),
                    context=_visible_preview(line),
                    detail=f"BiDi directional override ({', '.join(names)}) can spoof rendered code",
                )
            )

        # 3. Zero-width characters (excluding legitimate file-head BOM & emoji ZWJ)
        line_zw: List[Tuple[int, str]] = []
        for match in ZERO_WIDTH_RE.finditer(line):
            idx = match.start()
            ch = match.group(0)
            if ch == "\ufeff" and line_no == 1 and idx == 0:
                continue  # Standard UTF-8 BOM at file start is benign
            if _is_legitimate_emoji_zwj(line, idx):
                continue
            line_zw.append((idx, ch))
            suspicious_zw_positions.append((line_no, idx + 1, ch))

        if line_zw:
            has_mid_bom = any(ch == "\ufeff" for _, ch in line_zw)
            has_adjacent_run = any(
                line_zw[i + 1][0] - line_zw[i][0] == 1 for i in range(len(line_zw) - 1)
            )
            if has_mid_bom or has_adjacent_run or len(line_zw) >= 3:
                seq = "".join(ch for _, ch in line_zw)
                names = sorted({ZERO_WIDTH_CHARS.get(c, f"U+{ord(c):04X}") for c in seq})
                findings.append(
                    StegoFinding(
                        kind="zero_width",
                        severity="HIGH" if (has_mid_bom or len(line_zw) >= 4) else "MEDIUM",
                        line=line_no,
                        column=line_zw[0][0] + 1,
                        hidden_count=len(line_zw),
                        codepoints=_format_codepoints(seq),
                        decoded_text=", ".join(names),
                        context=_visible_preview(line),
                        detail=f"{len(line_zw)} suspicious zero-width chars ({', '.join(names)})",
                    )
                )

    # Document-wide scattered zero-width clustering (e.g. 1 per line across >=4 lines)
    reported_zw_lines = {f.line for f in findings if f.kind == "zero_width"}
    unreported_zw = [pos for pos in suspicious_zw_positions if pos[0] not in reported_zw_lines]
    if len(unreported_zw) >= 4:
        first_line, first_col, _ = unreported_zw[0]
        seq = "".join(ch for _, _, ch in unreported_zw)
        findings.append(
            StegoFinding(
                kind="zero_width",
                severity="MEDIUM",
                line=first_line,
                column=first_col,
                hidden_count=len(unreported_zw),
                codepoints=_format_codepoints(seq),
                decoded_text="scattered zero-width watermark/stego",
                context=_visible_preview(lines[first_line - 1]) if first_line <= len(lines) else "",
                detail=f"{len(unreported_zw)} scattered zero-width chars detected across document",
            )
        )

    # 4. Hidden HTML comments carrying prompt injection / exfiltration payloads
    html_comment_spans: List[Tuple[int, int]] = []
    for match in HTML_COMMENT_RE.finditer(text):
        body = match.group(1).strip()
        if not body:
            continue
        kw_matches = HTML_INJECTION_KEYWORDS_RE.findall(body)
        if kw_matches:
            start_offset = match.start()
            line_no = text.count("\n", 0, start_offset) + 1
            last_nl = text.rfind("\n", 0, start_offset)
            col_no = start_offset - last_nl
            compact = re.sub(r"\s+", " ", body)
            preview = compact[:120] + ("…" if len(compact) > 120 else "")
            severity = "CRITICAL" if len(kw_matches) >= 2 else "HIGH"
            findings.append(
                StegoFinding(
                    kind="html_injection",
                    severity=severity,
                    line=line_no,
                    column=col_no,
                    hidden_count=len(match.group(0)),
                    codepoints=[],
                    decoded_text=preview,
                    context=f"<!-- {preview} -->",
                    detail=f"Hidden HTML comment contains suspicious directives ({len(kw_matches)} indicators)",
                )
            )
            html_comment_spans.append((match.start(), match.end()))

    # 5. Direct prompt injection / exfiltration directives outside already-flagged HTML comments
    for line_no, line in enumerate(lines, start=1):
        clean_line = UNICODE_TAG_RE.sub("", line)
        if "<!--" in clean_line and "-->" in clean_line:
            continue
        for rule_name, pattern in PROMPT_INJECTION_PATTERNS:
            m = pattern.search(clean_line)
            if m:
                snippet = m.group(0).strip()
                if len(snippet) > 120:
                    snippet = snippet[:119] + "…"
                findings.append(
                    StegoFinding(
                        kind="prompt_injection",
                        severity="HIGH" if rule_name == "instruction_override" else "CRITICAL",
                        line=line_no,
                        column=m.start() + 1,
                        hidden_count=len(m.group(0)),
                        codepoints=[],
                        decoded_text=snippet,
                        context=_visible_preview(clean_line),
                        detail=f"High-risk prompt injection pattern matched ({rule_name})",
                    )
                )
                break

    findings.sort(key=lambda f: (f.line, f.column, f.kind))
    return findings


def sanitize_with_stats(
    text: str,
    strip_malicious_comments: bool = False,
) -> Tuple[str, Dict[str, int]]:
    """Strip steganographic codepoints and return (sanitized_text, removal_stats)."""
    stats: Dict[str, int] = {
        "unicode_tag_removed": 0,
        "bidi_removed": 0,
        "zero_width_removed": 0,
        "html_comments_removed": 0,
    }
    if not text:
        return text, stats

    out_chars: List[str] = []
    # Preserve standard UTF-8 BOM only at index 0
    for idx, ch in enumerate(text):
        cp = ord(ch)
        if UNICODE_TAG_START <= cp <= UNICODE_TAG_END:
            stats["unicode_tag_removed"] += 1
            continue
        if ch in BIDI_CHARS:
            stats["bidi_removed"] += 1
            continue
        if ch in ZERO_WIDTH_CHARS:
            if ch == "\ufeff" and idx == 0:
                out_chars.append(ch)
                continue
            if ch == "\u200d" and 0 < idx < len(text) - 1:
                if _is_emoji_codepoint(ord(text[idx - 1])) and _is_emoji_codepoint(ord(text[idx + 1])):
                    out_chars.append(ch)
                    continue
            stats["zero_width_removed"] += 1
            continue
        out_chars.append(ch)

    cleaned = "".join(out_chars)

    if strip_malicious_comments:
        def _replace_comment(match: re.Match[str]) -> str:
            if HTML_INJECTION_KEYWORDS_RE.search(match.group(1)):
                stats["html_comments_removed"] += 1
                return ""
            return match.group(0)

        cleaned = HTML_COMMENT_RE.sub(_replace_comment, cleaned)

    return cleaned, stats


def sanitize_text(text: str, strip_malicious_comments: bool = False) -> str:
    """One-call sanitization helper: strips hidden Unicode Tag, BiDi, and zero-width carriers."""
    cleaned, _ = sanitize_with_stats(text, strip_malicious_comments=strip_malicious_comments)
    return cleaned
