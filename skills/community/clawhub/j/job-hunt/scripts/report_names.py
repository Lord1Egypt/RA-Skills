"""Workspace report filename stems. Reads only regular files inside the workspace."""

from __future__ import annotations

import hashlib
import re
import unicodedata
from pathlib import Path

import yaml

_SEP = "－"
_MAX_BYTES = 200
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
# Control characters plus characters that are illegal in file names.
_UNSAFE = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029\ufeff\\/:*?\"<>|]")
# The report type ends the file name, in the report's own language (deliver.py's
# text_language). Chinese is the default and the only form an older delivery has.
MODE_NAMES = {
    "zh": {"discover": "岗位推荐报告", "assess": "岗位评估报告", "apply": "投递建议报告",
           "interview": "面试复盘报告", "prepare": "面试准备计划"},
    "en": {"discover": "Job recommendations", "assess": "Job assessment",
           "apply": "Application advice", "interview": "Interview debrief",
           "prepare": "Interview preparation plan"},
    "es": {"discover": "Recomendación de puestos", "assess": "Evaluación del puesto",
           "apply": "Consejos de candidatura", "interview": "Revisión de la entrevista",
           "prepare": "Plan de preparación de entrevistas"},
    "nl": {"discover": "Vacatureaanbevelingen", "assess": "Vacaturebeoordeling",
           "apply": "Sollicitatieadvies", "interview": "Terugblik op het gesprek",
           "prepare": "Plan voor gespreksvoorbereiding"},
    "de": {"discover": "Stellenempfehlungen", "assess": "Stellenbewertung",
           "apply": "Bewerbungsberatung", "interview": "Nachbereitung des Gesprächs",
           "prepare": "Plan zur Gesprächsvorbereitung"},
    "fr": {"discover": "Recommandations d'offres", "assess": "Évaluation de l'offre",
           "apply": "Conseils de candidature", "interview": "Bilan de l'entretien",
           "prepare": "Plan de préparation à l'entretien"},
    "ja": {"discover": "求人推薦レポート", "assess": "求人評価レポート", "apply": "応募アドバイス",
           "interview": "面接振り返りレポート", "prepare": "面接準備プラン"},
    "ko": {"discover": "채용 추천 보고서", "assess": "채용 평가 보고서", "apply": "지원 조언 보고서",
           "interview": "면접 복기 보고서", "prepare": "면접 준비 계획"},
}
LEGACY_NAMES = {"zh": "求职建议报告", "en": "Career consultation report",
                "es": "Informe de orientación profesional", "ja": "キャリア相談レポート",
                "ko": "커리어 상담 보고서", "nl": "Loopbaanadviesrapport",
                "de": "Bericht zur Karriereberatung", "fr": "Rapport de conseil en carrière"}
_MODES = MODE_NAMES["zh"]
_LEGACY = LEGACY_NAMES["zh"]
_PROFILE_FILES = ("candidate-profile.yaml", "tailored-profile.yaml", "profile.yaml")


def report_stem(workspace: Path, mode: str, lang: str = "zh") -> str:
    """Build a UTF-8 filename stem of at most 200 bytes.

    Name comes from the first readable profile ``meta.name``. Context comes from
    ``posting.yaml`` (company plus role_title, otherwise title), or else from up
    to three ``brief.yaml`` locations plus the brief's ``report_label`` (a short
    reader-facing direction), falling back to its first target title, or else
    from the first ``direction.yaml`` target title (prepare mode). The date is the
    first YYYY-MM-DD in ``workspace.name``. Missing pieces are left out. With
    neither a name nor a context, the legacy stem is returned.
    """
    workspace = Path(workspace)
    name = _person_name(workspace)
    context = _context(workspace)
    if not name and not context:
        return LEGACY_NAMES.get(lang, _LEGACY)
    found = _DATE.search(workspace.name)
    parts = [name, context, found.group(0) if found else None, _report_type(mode, lang)]
    return _fit(_SEP.join(part for part in parts if part))


def _report_type(mode: str, lang: str = "zh") -> str:
    return MODE_NAMES.get(lang, _MODES).get(mode, LEGACY_NAMES.get(lang, _LEGACY))


def _person_name(workspace: Path) -> str | None:
    for filename in _PROFILE_FILES:
        data = _mapping(workspace, filename)
        if data is None:
            continue
        meta = data.get("meta")
        if not isinstance(meta, dict):
            continue
        cleaned = _clean(meta.get("name"))
        if cleaned:
            return cleaned
    return None


def _context(workspace: Path) -> str | None:
    posting = _mapping(workspace, "posting.yaml")
    if posting is not None:
        company = _clean(posting.get("company"))
        role = _clean(posting.get("role_title")) or _clean(posting.get("title"))
        parts = [part for part in (company, role) if part]
        if parts:
            return _SEP.join(parts)
    brief = _mapping(workspace, "brief.yaml")
    if brief is None:
        # A prepare workspace has neither a posting nor a brief; its direction.yaml
        # names the target, and the first title stands for the session.
        direction_file = _mapping(workspace, "direction.yaml")
        titles = _strings(direction_file.get("target_titles"), limit=1) if direction_file else []
        return titles[0] if titles else None
    # target_titles are search queries, written in both market languages and in
    # run order. Measured 2026-11-01, three of them made a 180-byte name mixing
    # English and Dutch query variants ("…medical imaging AI－medische
    # beeldvorming－LLM engineer…"). A brief names its direction once, in the
    # reader's words, through report_label; otherwise the first, most specific
    # query stands for the round.
    direction = _clean(brief.get("report_label"))
    locations = _strings(brief.get("locations"))
    if direction and len(locations) == 1 and direction.casefold().startswith(locations[0].casefold()):
        # 北京产品经理 already includes 北京. In alphabetic names, require
        # a word boundary so York does not disappear before Yorkshire.
        city = locations[0]
        if re.search(r"[一-鿿]$", city) or re.match(re.escape(city) + r"\b", direction, re.I):
            return direction
    parts = locations + (
        [direction] if direction else _strings(brief.get("target_titles"), limit=1))
    if not parts:
        return None
    return _SEP.join(parts)


def _strings(value: object, limit: int = 3) -> list[str]:
    if not isinstance(value, list):
        return []
    found: list[str] = []
    for item in value:
        cleaned = _clean(item)
        if not cleaned:
            continue
        found.append(cleaned)
        if len(found) >= limit:
            break
    return found


def _clean(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    text = _UNSAFE.sub("", value)
    text = "".join(char for char in text if unicodedata.category(char) not in {"Cc", "Cf", "Cs"})
    # Every kind of space, not only U+0020: a name pasted with a leading
    # ideographic or no-break space made a stem deliver.py's own manifest check
    # (which strips them all) refused to read back, so the first delivery passed
    # and every later one to that folder stopped at DELIVER_MANIFEST_UNREADABLE.
    text = re.sub(r"^[\s.]+|[\s.]+$", "", text)
    return text or None


def _mapping(workspace: Path, filename: str) -> dict | None:
    """Load one mapping from a regular file. Symlinks and bad YAML are skipped."""
    path = workspace / filename
    try:
        if path.is_symlink() or not path.is_file():
            return None
        raw = path.read_bytes()
    except OSError:
        return None
    try:
        data = yaml.safe_load(raw)
    except yaml.YAMLError:
        return None
    if not isinstance(data, dict):
        return None
    return data


def _fit(stem: str) -> str:
    if len(stem.encode("utf-8")) <= _MAX_BYTES:
        return stem
    prefix, _, suffix = stem.rpartition(_SEP)
    if not suffix:
        suffix = _LEGACY
        prefix = stem
    digest = hashlib.sha256(stem.encode("utf-8")).hexdigest()[:8]
    tail = f"{_SEP}{digest}{_SEP}{suffix}"
    room = _MAX_BYTES - len(tail.encode("utf-8"))
    if room <= 0:
        return _truncate(f"{digest}{_SEP}{suffix}", _MAX_BYTES)
    head = _truncate(prefix, room).rstrip(f" {_SEP}.")
    if not head:
        return f"{digest}{_SEP}{suffix}"
    return head + tail


def _truncate(text: str, max_bytes: int) -> str:
    raw = text.encode("utf-8")
    if len(raw) <= max_bytes:
        return text
    raw = raw[:max_bytes]
    while raw:
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError:
            raw = raw[:-1]
    return ""
