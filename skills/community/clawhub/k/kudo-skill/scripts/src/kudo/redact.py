"""Masks secrets in everything that goes into File A and File B. The original files keep them.

The patterns are made for the logs of scan tools.
"""

from __future__ import annotations

import re

MASK = "[REDACTED]"
SHORTEST_VALUE = 6  # a shorter value would also mask ordinary text
KEY_LINES = 200  # a private key has fewer lines. A start without an end must not hide a whole log

KEY_START = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----")
KEY_END = re.compile(r"-----END [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----")
# What can stand between them. A server can also send only the start, and then the next lines are about something else
KEY_LINE = re.compile(r"[\s|_#>*]*(?:(?:Proc-Type|DEK-Info|Version|Comment): [^\n]{0,200}|[A-Za-z0-9+/=]{0,200})[\s|]*")

LABEL = (
    r"(?:pass(?:word|wd|phrase)|(?<=_)pass|(?<![A-Za-z])pass(?=\s{0,3}=|\\?[\"']\s{0,9}(?:=>|:)\s{0,9}\\?[\"'])|pwd|secret|token|credentials?"
    r"|(?:api|access|account|storage|master|encryption|decryption|validation|signing|private|secret|auth)[_-]?key"
    r"|client[_-]?secret)"
)
HEADER = r"(?:(?:proxy-)?authorization|(?:set-)?cookie|x-api-key|x-auth-token|x-amz-security-token|api-key)"
# Names in the environment of a program: APP_KEY, AUTH_SALT, SENTRY_DSN
SETTING = r"(?:(?<![A-Za-z0-9])|(?<=\\[rn]))(?:[A-Z0-9]{1,40}_){1,6}(?:KEY|SALT|DSN)(?:_[A-Z0-9_]{1,40})?"
NAMED = LABEL + r"[\w.-]{0,40}\\?[\"']?\s{0,9}(?:=>|[:=])\s{0,9}"
QUOTED = r"(?P<quote>\\?[\"'])(?P<secret>(?:(?!(?P=quote)).){1,9999})"
SECRET_OPTION = re.compile(r"--?[\w-]{0,40}?" + LABEL + r"[\w-]{0,20}", re.I)
# Words after "password:" that say something about the setting. They are evidence, not a secret.
STATE = re.compile(
    r"(?:true|false|null|none|nil|not|yes|on|off|enabled|disabled|required|optional|unknown|undefined"
    r"|empty|missing|set|unset|supported|unsupported|protected|accepted|rejected|expired|invalid|valid|passed|failed)"
    r"\W*",
    re.I,
)

# A line that ends with the name of a secret, and a next line that is only one word
NAME_AT_THE_END = re.compile(rf"(?:{LABEL}[\w.-]{{0,40}}[\"']?\s{{0,9}}(?:=>|[:=])|\b{HEADER}\s{{0,9}}:)\s*$", re.I)
ONE_WORD = re.compile(rf"(\s*)([^\s|]\S{{{SHORTEST_VALUE - 1},9999}})(\s*)")
EMPTY_LINES = 3  # that can stand between them

# Every repetition has a limit. Without one, a long line from a hostile server would take minutes. The limit of a value
# is above the longest line that is looked at, so that no secret is masked only in part.
PATTERNS = [
    re.compile(pattern, flags)
    for pattern, flags in (
        (HEADER + r"\\?[\"']\s{0,9}:\s{0,9}" + QUOTED, re.I),  # "Authorization": "Bearer secret"
        (r"(?:\b|(?<=\\[rn]))" + HEADER + r"\s{0,9}:\s{0,9}(?P<secret>(?:(?!\\[rn])[^\r\n]){1,9999})", re.I),
        # https://user:secret@host. The second one is for a secret with @ or /, but not for a port with a path
        (r"://[^\s:/@]{0,200}:(?P<secret>[^\s@/]{1,9999})@(?![^\s\"'<>]{0,300}@)", re.I),
        (r"://[^\s:/@]{0,200}:(?!\d{1,5}(?:[/?#]|$))(?P<secret>[^\s\"'<>]{1,300})@", re.I),
        (
            r"define\(\s{0,9}[\"'][\w.-]{0,60}(?:PASS|KEY|SALT|SECRET|TOKEN|DSN)[\w.-]{0,40}[\"']\s{0,9},\s{0,9}"
            + QUOTED,
            re.I,
        ),
        (r"\\?[\"']auth\\?[\"']\s{0,9}:\s{0,9}" + QUOTED, re.I),  # in the settings of Docker
        (
            r"<[\w:.-]{0,40}(?:passw(?:or)?d|secret|token|api-?key)[\w:.-]{0,20}(?:\s[^<>]{0,200})?>"
            r"(?P<secret>[^<\r\n]{1,9999})<",
            re.I,
        ),
        (r"type=\\?[\"']?password\b[^<>]{0,200}?\svalue=\\?[\"'](?P<secret>[^\"'<>\\]{1,9999})", re.I),
        (r"\bSecret: \[(?P<secret>[^\n]{1,9999}?)\](?= Product Type: \[|\s*$)", re.M),  # as BBOT shows it
        (r"\bsecret \([\w ]{1,40}\): \\?\"(?P<secret>[^\"\\]{1,9999})", re.I),
        (NAMED + QUOTED, re.I),  # password = "secret"
        (NAMED + r"(?P<secret>[^\s&\"'\\][^\s&]{2,9999})", re.I),  # password=secret
        (SETTING + r"\\?[\"']?\s{0,9}[:=]\s{0,9}" + QUOTED, 0),  # "APP_KEY": "secret"
        (SETTING + r"\\?[\"']?\s{0,9}[:=]\s{0,9}(?P<secret>(?:(?!\\[rn\"'])[^\s\"]){3,9999})", 0),  # APP_KEY=secret
        (r"\b(?:bearer|basic)\s{1,9}(?P<secret>[A-Za-z0-9._~+/-]{8,9999}=*)", re.I),
        (r"(?P<secret>(?:AKIA|ASIA)[0-9A-Z]{16})", 0),
        (r"(?P<secret>gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,}|glpat-[\w-]{20,})", 0),
        (r"(?P<secret>xox[abeprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35})", 0),
        (r"(?<![\w-])(?P<secret>eyJ[\w-]{8,9999}\.[\w-]{8,9999}\.[\w-]{8,9999})", 0),
        (r"(?P<secret>[sr]k_(?:live|test)_[0-9A-Za-z]{16,}|sk-(?:ant|proj)-[\w-]{20,}|npm_[A-Za-z0-9]{36})", 0),
        (r"(?P<secret>\bSG\.[\w-]{16,}\.[\w-]{16,}|\bT[A-Z0-9]{7,}/B[A-Z0-9]{7,}/[A-Za-z0-9]{20,})", 0),
        # Hashes with their kind, as in the files for passwords: $6$salt$hash and {SSHA}hash
        (
            r"(?P<secret>\$(?:1|2[abxy]?|5|6|7|g?y|apr1|sha1|md5|scrypt|argon2\w{0,2}|pbkdf2[\w-]{0,20})"
            r"\$[^\s:\"'<>\\]{12,999})",
            0,
        ),
        (r"(?P<secret>\{(?:S?SHA(?:256|384|512)?|S?MD5|CRYPT|PBKDF2[\w-]{0,20})\}[A-Za-z0-9+/=.$]{12,999})", re.I),
        # The settings of Redis and SNMP. Everybody knows the communities public and private, and they are the evidence
        (r"\b(?:requirepass|masterauth)\s{1,9}(?!is\b|not\b)[\"']?(?P<secret>[^\s\"']{3,9999})", re.I),
        (
            r"\b(?:snmp-server\s{1,9}community|r[ow]community6?|community(?:\s{1,3}string\s{0,3}:|(?:\s{1,3}string)?\s{0,3}=))"
            r"\s{0,9}(?![\"']?(?:public|private)\b)[\"']?(?P<secret>[^\s\"']{3,9999})",
            re.I,
        ),
        (r"\b(?:jsessionid|phpsessid|asp\.net_sessionid|session_?id)=(?P<secret>[\w.%-]{8,9999})", re.I),
        # A short name for a session, but also for a database of Oracle and for an account of Windows
        (r"\bsid=(?!S-1-\d)(?P<secret>(?=[\w.%-]{0,200}\d)[\w.%-]{16,9999})", re.I),
        # In a sentence. A word with a digit or a sign, because "the password is weak" is evidence
        (
            r"\bpass(?:word|wd|phrase)\s{1,3}(?:is|was)\s{0,3}:?\s{0,3}[\"']?(?!(?:md\d|sha-?\d{1,3}|[bs]crypt|argon2|pbkdf2)\b)"
            r"(?!(?:EV|[A-GKLPR])-[0-9a-f]{2,8}\b)"
            r"(?P<secret>(?=[^\s\"']{0,200}[\d!@#$%^&*])[^\s\"']{4,9999})",
            re.I,
        ),
    )
]


class Redactor:
    """One for each run, so that a secret that one tool reports is masked in the output of all tools."""

    def __init__(self) -> None:
        self.known: set[str] = set()
        self.in_key: dict[str, int] = {}  # lines that are still masked, for each stream
        self.after_name: dict[str, int] = {}  # lines in which the value of a named secret can still come

    def learn(self, value: str) -> None:
        if len(value) >= SHORTEST_VALUE:
            self.known.add(value)

    def mask(self, text: str) -> str:
        return self.mask_keys(text, 0)[0]

    def mask_line(self, line: str, stream: str) -> str:
        """For text that arrives line by line. A private key has many lines, and a value can stand below its name."""
        left, word = self.after_name.get(stream, 0), ONE_WORD.fullmatch(line)
        text, self.in_key[stream] = self.mask_keys(line, self.in_key.get(stream, 0))
        if left and word and not STATE.fullmatch(word[2]):
            text = f"{word[1]}{MASK}{word[3]}"
        named = NAME_AT_THE_END.search(line[-300:])
        self.after_name[stream] = EMPTY_LINES + 1 if named else left - 1 if left and not line.strip() else 0
        return text

    def mask_keys(self, text: str, left: int) -> tuple[str, int]:
        """left: how many more lines belong to a key that started earlier. Returns the text and the new number."""
        parts, place, started = [], 0, False
        while True:
            if left:
                stop, is_open = end_of_key(text, place, started)
                if is_open:
                    return "".join([*parts, MASK]), left - 1
                if stop > place:
                    parts.append(MASK + ("\n" if text[stop - 1] == "\n" else ""))
                place, left = stop, 0
            start = KEY_START.search(text, place)
            if not start:
                return "".join([*parts, self.mask_values(text[place:])]), 0
            parts.append(self.mask_values(text[place : start.start()]))
            place, left, started = start.end(), KEY_LINES, True

    def mask_values(self, text: str) -> str:
        for value in sorted(self.known, key=len, reverse=True):
            text = text.replace(value, MASK)
        for pattern in PATTERNS:
            text = pattern.sub(mask_secret, text)
        return text

    def mask_command(self, argv: list[str]) -> list[str]:
        """Also masks an argument that follows an option such as --password."""
        hidden = [bool(SECRET_OPTION.fullmatch(before)) for before in ["", *argv][: len(argv)]]
        return [MASK if hide else self.mask(part) for part, hide in zip(argv, hidden, strict=True)]


def end_of_key(text: str, place: int, started: bool) -> tuple[int, bool]:
    """Where a key ends, and whether it can go on in the next line. started: the key begins in this text, so the rest
    of its first line belongs to it whatever it is."""
    first = started
    while True:
        stop = text.find("\n", place)
        line_end = len(text) if stop < 0 else stop
        if end := KEY_END.search(text, place, line_end):
            return end.end(), False
        if not first and not KEY_LINE.fullmatch(text, place, line_end):
            return place, False
        if stop < 0:
            return line_end, True
        place, first = stop + 1, False


def mask_secret(found: re.Match) -> str:
    value = found["secret"]
    if not value.replace(MASK, "").strip(" ;,") or STATE.fullmatch(value):
        return found[0]
    start, end = found.start("secret") - found.start(), found.end("secret") - found.start()
    return found[0][:start] + MASK + found[0][end:]
