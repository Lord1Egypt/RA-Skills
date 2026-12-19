"""Read a portable projection of an ISA without executing its contents."""
from dataclasses import dataclass
import json
import re


@dataclass(frozen=True)
class Criterion:
    id: str
    text: str
    state: str
    anti: bool
    owner: str
    proof: str


@dataclass(frozen=True)
class Record:
    title: str
    step: str
    owner: str
    revision: str
    last_proof: str
    blocker: str
    next_action: str
    decisions: tuple[str, ...]
    proposals: tuple[str, ...]
    goal: str
    criteria: tuple[Criterion, ...]
    remaining: tuple[str, ...]
    progress: str
    declared_progress: str
    warnings: tuple[str, ...]
    operation: str
    operation_state: str
    inspect: str


_FIELDS = ("step", "owner", "revision", "last_proof", "blocker", "next_action")
_KEYS = {*_FIELDS, "title", "name", "task", "phase", "progress", "operation",
         "operation_state", "inspect"}
_LABEL = re.compile(r"^(?:[-*]\s+)?(?:\*\*)?([a-zA-Z][\w -]*?)(?:\*\*)?\s*:\s*(.*?)\s*$")
_ID = r"(?:ISC-[\w.-]+|[A-Z]{1,6}-[A-Z0-9][\w.-]*|[A-Z]{1,4}\d+[a-z]?(?:\.\d+)*)"
_CLAIM = re.compile(rf"^(?:Anti:\s*)?[`*]*({_ID})[`*]*\s*[:.—–]?\**\s+(.*)$", re.I)
_BOX = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+\[([ xX~-]|DEFERRED-VERIFY)\]\s*(.*)")
_SECTIONS = re.compile(r"^(?:features|(?:ideal state |isc |bridge )?criteria|claims|anti-(?:criteria|claims))\b")


def scalar(value):
    value = value.strip()
    if value.startswith('"'):
        try:
            result, end = json.JSONDecoder().raw_decode(value)
        except ValueError as exc:
            raise ValueError("invalid quoted scalar") from exc
        if value[end:].strip() and not value[end:].strip().startswith("#"):
            raise ValueError("invalid quoted scalar")
        return result
    if value.startswith("'"):
        if not value.endswith("'"):
            raise ValueError("invalid quoted scalar")
        return value[1:-1].replace("''", "'")
    return re.split(r"\s+#", value, maxsplit=1)[0].strip()


def document(text):
    text = re.sub(r"\A(?:\s*<!--.*?-->\s*)+", "", text, flags=re.S)
    lines = text.splitlines()
    values = {}
    header = bool(lines and lines[0].strip() == "---")
    section = sub = ""
    fence = None
    rows = []

    def add(key, raw):
        if key in values:
            raise ValueError(f"duplicate field: {key}")
        values[key] = scalar(raw) or "Unknown"

    for line in lines[1:] if header else lines:
        if header and line.strip() == "---":
            header = False
            continue
        if not line.strip():
            continue
        if header and line[0].isspace():
            continue
        marker = re.match(r"^\s*(`{3,}|~{3,})(.*)", line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = None
            continue
        if marker:
            fence = marker[1]
            continue
        heading = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
        if heading and not header:
            level, title = heading.groups()
            if level == "#":
                if "title" not in values:
                    values["title"] = title
                section = sub = ""
            elif level == "##" or (level == "###" and title.lower() == "criteria"):
                section, sub = title.lower(), ""
            else:
                sub = title.lower()
            continue
        if not section:
            match = _LABEL.match(re.sub(r"^(\*\*[^:]+):\*\*", r"\1:", line.strip()))
            if match:
                key = "_".join(match[1].lower().replace("_", " ").split())
                if key in _KEYS:
                    add(key, match[2])
            continue
        rows.append((section, sub, line))
    if header or fence:
        raise ValueError("unterminated front matter or code fence")
    return values, rows


def parse(text: str) -> Record:
    values, rows = document(text)
    decisions, proposals, remaining, issues = [], [], [], []
    goal = ""
    proofs, owners, claims = {}, {}, {}
    current = None
    for i, (section, sub, line) in enumerate(rows):
        item = re.sub(r"^[-*+]\s+", "", line.strip())
        if section == "ideal state" and sub.startswith("l3") and not goal:
            goal = item
        elif section in ("decisions", "proposals"):
            proposal = re.match(r"^(D\d+\s*:\s*)?Proposal only\s*:\s*(.*)$", item, re.I)
            if proposal:
                identifier, body = proposal.groups()
                proposals.append(f"{identifier.strip()} {body}" if identifier else body)
                current = proposals
            elif current and (line.startswith((" ", "\t")) or item.lower().startswith("rationale:")):
                current[-1] += "\n" + item
            else:
                current = decisions if section == "decisions" else proposals
                current.append(item)
        elif section in ("verification", "log"):
            proof = _CLAIM.match(item)
            if proof and proof[2].strip():
                proofs[proof[1]] = proof[2].strip()
        elif section == "remaining work" and item.startswith("[ ] "):
            remaining.append(item[4:])
        elif _SECTIONS.match(section):
            if section.startswith("features") and item.lower().startswith("owner:"):
                owners[sub] = item.split(":", 1)[1].strip()
                continue
            box = _BOX.match(line)
            if box and i + 1 < len(rows) and rows[i+1][:2] == (section, sub):
                child = _BOX.match(rows[i+1][2])
                if child and len(child[1]) > len(box[1]):
                    continue
            content = box[3] if box else item
            claim = _CLAIM.match(content)
            if not claim:
                if box or (line.startswith("|") and re.search(r"ISC-\d", line)):
                    issues.append("Uncounted criterion. Check " + line.strip()[:70])
                continue
            key, body = claim.groups()
            if key in claims:
                raise ValueError(f"duplicate criterion: {key}")
            checked = box[2].lower() if box else " "
            state = "open"
            if body.upper().startswith("[DROPPED"):
                state = "dropped"
            elif checked == "deferred-verify" or "[DEFERRED-VERIFY]" in body.upper():
                state = "deferred"
            elif checked == "x":
                state = "done"
            elif checked == "~":
                state = "partial"
            anti = section.startswith("anti-") or content.lower().startswith("anti:") or body.lower().startswith("anti:") or bool(re.match(r"A\d", key))
            claims[key] = body, state, anti, sub

    if not (set(values) - {"title", "name", "task"}) and not (claims or decisions or proposals):
        raise ValueError("unrecognized ISA document")
    criteria = tuple(Criterion(key, body, state, anti, owners.get(sub, ""), proofs.get(key, ""))
                     for key, (body, state, anti, sub) in claims.items())
    live = [c for c in criteria if c.state != "dropped"]
    done = sum(c.state == "done" for c in live)
    declared = values.get("progress", "")
    progress = f"{done}/{len(live)}" if criteria else ""
    if declared and declared != progress:
        issues.append(f"Header says {declared}. Counted {progress or 'no readable criteria'}.")
    if values.get("phase") == "complete" and (not live or done != len(live)):
        issues.append("Phase is complete but the criteria do not establish completion.")
    missing = [c.id for c in live if c.state == "done" and not c.proof]
    if missing:
        issues.append("No verification reference for " + ", ".join(missing) + ".")
    for key in sorted(proofs.keys() - claims.keys()):
        issues.append(f"Verification refers to unknown criterion {key}.")
    fields = {k: values.get(k, "Unknown") for k in _FIELDS}
    fields["step"] = values.get("step", values.get("phase", "Unknown"))
    operation = values.get("operation", "")
    state = values.get("operation_state", "")
    inspect = values.get("inspect", "")
    if operation or state or inspect:
        if operation in ("", "Unknown") or state not in ("started", "interrupted") or inspect in ("", "Unknown"):
            raise ValueError("Pending work needs operation, operation_state (started/interrupted) and inspect")
        fields["next_action"] = "Verify before retrying. " + inspect
    title = values.get("task") or values.get("name") or values.get("title", "Unknown")
    return Record(title=title, **fields, decisions=tuple(decisions), proposals=tuple(proposals),
                  goal=goal, criteria=criteria, remaining=tuple(remaining), progress=progress,
                  declared_progress=declared, warnings=tuple(issues), operation=operation,
                  operation_state=state, inspect=inspect)
