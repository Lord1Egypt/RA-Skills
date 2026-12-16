"""Find sentences that claim what happens on failure, what can be undone or what does not exist, and cite nothing.

These are the sentences a successor acts on during an incident, and the ones an author writes from expectation: "the
screen just gets slower", "it can be approved again", "no account is seeded". In trial notes most wrong statements had
this form. A link to the note that holds the evidence settles a sentence, so one fact stays in one place.
"""

import re

from citations import CITATION, LIST
from markdown_links import CODE


CLAIMS = {
    "failure": re.compile(r"실패(?:하면|해도|하더라도|한\s|했|합|로\b|만\b|\s*\|)|멈추면|끊기면|장애(?:\s|가|면|\b)"
                          r"|(?i:\b(?:fails?|failed|failure|outage|goes down)\b)"),
    "undo": re.compile(r"되돌리|되돌릴|되돌아|복구할|복구하|복구해|다시 (?:승인|살리|살릴|가입|만들)|재승인|무효"
                       r"|(?i:\b(?:irreversibl[ey]|cannot be undone|roll(?:s|ed)? back|restored?|undone)\b)"),
    "absence": re.compile(r"(?:코드|기능|절차|계정|설정|쓰는 곳|방법)[은는이가도]?\s[^.|]{0,12}없(?:습니다|음|다)"
                          r"|빈 (?:표|테이블)|(?:코드|소스)에서 (?:찾지|확인하지) 못"
                          r"|(?i:\b(?:there is no|no code|nothing (?:reads|calls|writes))\b)"),
}
# An open question or a procedure step is not a claim.
OPEN = re.compile(r"미확인|확인 필요|확인해야|확인이 필요|(?i:\b(?:unverified|not verified|not confirmed)\b)")
NOTE_LINK = re.compile(r"\]\([^)\s]+\.md(?:#[^)\s]*)?\)")
RULE_ROW = re.compile(r"^\|[-\s|:]+$")
SHORTEST = 15


def unbacked_claims(texts):
    rows = []
    for text in texts:
        body = CODE.sub(lambda match: "" if match["fence"] else match[0], LIST.sub("", text))
        title = re.search(r"^# ([^\n]+)", body, re.M)
        lines = body.split("\n")
        for number, line in enumerate(lines):
            header = number + 1 < len(lines) and RULE_ROW.match(lines[number + 1].strip())
            # A lead-in such as "to undo it:" is backed by the list that follows.
            if (len(line.strip()) < SHORTEST or line.startswith("#") or header or line.rstrip().endswith((":", "다음과 같습니다."))
                    or CITATION.search(line) or NOTE_LINK.search(line) or OPEN.search(line)):
                continue
            kinds = [kind for kind, pattern in CLAIMS.items() if pattern.search(line)]
            if kinds:
                rows.append({"path": title[1].strip() if title else "", "claims": kinds,
                             "text": " ".join(line.split())[:200]})
    return rows
