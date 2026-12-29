"""Workspace-confined backend helpers for the Human Writing Studio UI."""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .audit_queue import list_audit_tasks
from .audit_storage import atomic_write
from .config import CONFIG_NAME, SUPPORTED_KEYS, load_project_config
from .linter import (
    DIALOGUE_PUNCT_VARIATION_PATTERN,
    SPOKEN_CADENCE_MARKER_PATTERN,
    _coefficient_of_variation,
    _dialogue_turn_units,
    _iter_dialogue_quotes,
    lint_rule_catalog,
    lint_text,
)
from .longform import verify_long_form_package
from .review import prepare_blind_comparison
from .skills import list_style_skills, load_skill
from .writing_queue import LEASE_SECONDS, PLAN_FILE as WRITING_PLAN_FILE, STATE_FILE as WRITING_STATE_FILE
from .writing_queue import list_writing_tasks, verify_writing_project


BALLOTS_FILENAME = ".humanwriting-ballots.json"
MAX_SCAN_DEPTH = 3
MAX_FILES = 80
MAX_PACKAGES = 20
MAX_PREVIEW_CHARS = 12000
MAX_FILE_CHARS = 80000
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".pytest_cache"}
VALID_VERDICTS = {"A", "B", "tie", "insufficient-evidence"}


def safe_studio_path(root: Path, value: str) -> Path:
    """Resolve a path and enforce that it remains inside the workspace root."""

    resolved_root = root.resolve()
    candidate = Path(value)
    resolved = candidate.resolve() if candidate.is_absolute() else (resolved_root / candidate).resolve()
    try:
        resolved.relative_to(resolved_root)
    except ValueError as exc:
        raise ValueError("Path must stay within the configured project root.") from exc
    return resolved


def _relative_posix(root: Path, target: Path) -> str:
    rel = target.resolve().relative_to(root.resolve()).as_posix()
    return "." if not rel else rel


def _scan_workspace(root: Path) -> tuple[list[str], list[Path], list[Path]]:
    resolved_root = root.resolve()
    text_files: list[str] = []
    writing_dirs: list[Path] = []
    audit_dirs: list[Path] = []

    def walk(current: Path, depth: int) -> None:
        if depth > MAX_SCAN_DEPTH:
            return
        try:
            entries = sorted(current.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        except OSError:
            return
        for entry in entries:
            name = entry.name
            if name in SKIP_DIRS or (name.startswith(".") and name not in {".", ".."}):
                continue
            try:
                safe_studio_path(resolved_root, str(entry))
            except ValueError:
                continue
            if entry.is_dir():
                if (entry / WRITING_PLAN_FILE).is_file() and len(writing_dirs) < MAX_PACKAGES:
                    writing_dirs.append(entry)
                if (entry / "agent-plan.json").is_file() and len(audit_dirs) < MAX_PACKAGES:
                    audit_dirs.append(entry)
                walk(entry, depth + 1)
            elif entry.is_file() and entry.suffix.lower() in {".md", ".txt", ".mdx"}:
                if len(text_files) < MAX_FILES:
                    text_files.append(_relative_posix(resolved_root, entry))

    if (resolved_root / WRITING_PLAN_FILE).is_file():
        writing_dirs.append(resolved_root)
    if (resolved_root / "agent-plan.json").is_file():
        audit_dirs.append(resolved_root)
    walk(resolved_root, 0)
    return text_files, writing_dirs, audit_dirs


def _summarize_writing_package(root: Path, package_dir: Path) -> dict[str, Any]:
    listing = list_writing_tasks(package_dir)
    tasks = listing["tasks"]
    counts = {
        "total": len(tasks),
        "approved": sum(1 for t in tasks if t["status"] == "approved"),
        "claimed": sum(1 for t in tasks if t["status"] == "claimed"),
        "ready": sum(1 for t in tasks if t["ready"]),
        "revise": sum(1 for t in tasks if t["status"] == "revise"),
    }
    return {
        "kind": "writing",
        "package_dir": _relative_posix(root, package_dir),
        "mode": listing.get("mode", "sequential"),
        "max_parallel": listing.get("max_parallel", 4),
        "active_claims": listing.get("active_claims", 0),
        "counts": counts,
    }


def _summarize_audit_package(root: Path, package_dir: Path) -> dict[str, Any]:
    listing = list_audit_tasks(package_dir)
    tasks = listing["tasks"]
    counts = {
        "total": len(tasks),
        "completed": sum(1 for t in tasks if t["receipt_error"] is None),
        "claimed": sum(1 for t in tasks if t["status"] == "claimed"),
        "ready": sum(1 for t in tasks if t["ready"]),
    }
    return {
        "kind": "audit",
        "package_dir": _relative_posix(root, package_dir),
        "mode": listing.get("mode", "unknown"),
        "counts": counts,
    }


def _parse_ledger_preview(root: Path, context_value: str | None) -> dict[str, Any] | None:
    if not context_value:
        return None
    try:
        path = safe_studio_path(root, context_value)
    except ValueError as exc:
        return {"path": context_value, "error": str(exc)}
    if not path.is_file():
        return {"path": context_value, "error": "Context file does not exist."}
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    confirmed = 0
    pending = 0
    conflicts = 0
    for line in lines:
        lower = line.lower()
        if any(tag in lower for tag in ("pending", "candidate", "inferred", "待确认", "推断", "未解决")):
            pending += 1
        elif any(tag in lower for tag in ("conflict", "gap", "冲突", "缺口")):
            conflicts += 1
        elif line.strip().startswith(("-", "*")):
            confirmed += 1
    return {
        "path": _relative_posix(root, path),
        "char_count": len(text),
        "truncated": len(text) > MAX_PREVIEW_CHARS,
        "text": text[:MAX_PREVIEW_CHARS],
        "counts": {"confirmed": confirmed, "pending": pending, "conflicts": conflicts},
    }


def _load_ballots_store(root: Path) -> dict[str, Any]:
    path = root.resolve() / BALLOTS_FILENAME
    if not path.is_file():
        return {"pending": {}, "ballots": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("ballots"), list) and isinstance(data.get("pending"), dict):
            return data
    except (OSError, json.JSONDecodeError):
        pass
    return {"pending": {}, "ballots": []}


def _tally_ballots(ballots: list[dict[str, Any]]) -> dict[str, int]:
    tally = {"original": 0, "candidate": 0, "tie": 0, "insufficient-evidence": 0, "total": len(ballots)}
    for item in ballots:
        winner = item.get("winner")
        if winner in tally:
            tally[winner] += 1
    return tally


def collect_studio_state(root: Path) -> dict[str, Any]:
    """Collect a workspace-local snapshot for the Human Writing Studio UI."""

    resolved_root = root.resolve()
    config_values: dict[str, Any] = {}
    config_path: str | None = None
    config_error: str | None = None
    try:
        loaded = load_project_config(resolved_root)
        if loaded is not None:
            config_values = dict(loaded.values)
            try:
                config_path = _relative_posix(resolved_root, loaded.path)
            except ValueError:
                config_path = str(loaded.path)
    except ValueError as exc:
        config_error = str(exc)

    text_files, writing_dirs, audit_dirs = _scan_workspace(resolved_root)
    packages: list[dict[str, Any]] = []
    for pkg_dir in writing_dirs:
        try:
            packages.append(_summarize_writing_package(resolved_root, pkg_dir))
        except Exception as exc:
            packages.append({"kind": "writing", "package_dir": _relative_posix(resolved_root, pkg_dir), "error": str(exc)})
    for pkg_dir in audit_dirs:
        try:
            packages.append(_summarize_audit_package(resolved_root, pkg_dir))
        except Exception as exc:
            packages.append({"kind": "audit", "package_dir": _relative_posix(resolved_root, pkg_dir), "error": str(exc)})

    context_raw = config_values.get("context")
    ledger_preview = _parse_ledger_preview(resolved_root, context_raw if isinstance(context_raw, str) else None)
    ballots_store = _load_ballots_store(resolved_root)

    return {
        "root_name": resolved_root.name or str(resolved_root),
        "config": config_values,
        "config_path": config_path,
        "config_error": config_error,
        "styles": list_style_skills(),
        "files": text_files,
        "packages": packages,
        "ledger": ledger_preview,
        "rules": lint_rule_catalog(),
        "ballots_tally": _tally_ballots(ballots_store["ballots"]),
        "recent_ballots": ballots_store["ballots"][-10:][::-1],
    }


def inspect_studio_package(root: Path, package_dir: str) -> dict[str, Any]:
    """Return full task statuses, lease timers, and previews for one package."""

    resolved_root = root.resolve()
    package = safe_studio_path(resolved_root, package_dir)
    if not package.is_dir():
        raise ValueError("Package directory does not exist.")

    if (package / WRITING_PLAN_FILE).is_file():
        listing = list_writing_tasks(package)
        plan = json.loads((package / WRITING_PLAN_FILE).read_text(encoding="utf-8"))
        state_file = package / WRITING_STATE_FILE
        state = json.loads(state_file.read_text(encoding="utf-8")) if state_file.is_file() else {"entries": {}}
        now_ts = datetime.now(timezone.utc).timestamp()
        enriched: list[dict[str, Any]] = []
        for row in listing["tasks"]:
            tid = row["task_id"]
            entry = state.get("entries", {}).get(tid, {})
            claimed_at = entry.get("claimed_at")
            lease_remaining = (
                max(0, int(LEASE_SECONDS - (now_ts - claimed_at)))
                if row["status"] == "claimed" and isinstance(claimed_at, (int, float))
                else None
            )
            preview = None
            result_rel = entry.get("result")
            if isinstance(result_rel, str):
                result_path = package / result_rel
                if result_path.is_file():
                    try:
                        payload = json.loads(result_path.read_text(encoding="utf-8"))
                        if isinstance(payload, dict):
                            if isinstance(payload.get("text"), str):
                                preview = payload["text"][:800]
                            elif isinstance(payload.get("decision"), str):
                                preview = f"decision={payload['decision']}, issues={len(payload.get('issues', []))}"
                    except (OSError, json.JSONDecodeError):
                        pass
            enriched.append(
                {
                    **row,
                    "revisions": entry.get("revisions", 0),
                    "lease_remaining_seconds": lease_remaining,
                    "preview": preview,
                }
            )
        verification = verify_writing_project(package)
        return {
            "kind": "writing",
            "package_dir": _relative_posix(resolved_root, package),
            "style": plan.get("style"),
            "mode": listing.get("mode"),
            "target_length": plan.get("target_length"),
            "length_unit": plan.get("length_unit"),
            "chunk_count": plan.get("chunk_count"),
            "verification": verification,
            "tasks": enriched,
        }

    if (package / "agent-plan.json").is_file():
        listing = list_audit_tasks(package)
        verification = verify_long_form_package(str(package))
        enriched_audit: list[dict[str, Any]] = []
        for row in listing["tasks"]:
            preview = None
            report_rel = row.get("report")
            if isinstance(report_rel, str):
                report_path = package / report_rel
                if report_path.is_file():
                    preview = report_path.read_text(encoding="utf-8", errors="replace")[:800]
            enriched_audit.append({**row, "preview": preview})
        return {
            "kind": "audit",
            "package_dir": _relative_posix(resolved_root, package),
            "mode": listing.get("mode"),
            "verification": verification,
            "tasks": enriched_audit,
        }

    raise ValueError("Directory is neither a writing package nor an audit package.")


def read_studio_file(root: Path, path: str) -> dict[str, Any]:
    """Read a workspace-local text file for Studio inspection."""

    resolved_root = root.resolve()
    target = safe_studio_path(resolved_root, path)
    if not target.is_file():
        raise ValueError(f"File not found: {path}")
    raw = target.read_text(encoding="utf-8", errors="replace")
    return {
        "path": _relative_posix(resolved_root, target),
        "char_count": len(raw),
        "truncated": len(raw) > MAX_FILE_CHARS,
        "text": raw[:MAX_FILE_CHARS],
    }


def update_studio_config(
    root: Path,
    *,
    style: str | None = None,
    document_type: str | None = None,
    context: str | None = None,
    allow: list[str] | None = None,
    toggle_allow_rule: str | None = None,
) -> dict[str, Any]:
    """Persist workspace defaults into root/.humanwriting.json atomically."""

    resolved_root = root.resolve()
    config_file = resolved_root / CONFIG_NAME
    current: dict[str, Any] = {}
    if config_file.is_file():
        try:
            loaded = json.loads(config_file.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                current = {k: v for k, v in loaded.items() if k in SUPPORTED_KEYS}
        except json.JSONDecodeError:
            current = {}

    valid_styles = {"general", *list_style_skills()}
    valid_doc_types = {"auto", "general", *list_style_skills()}
    if style is not None:
        cleaned = style.strip()
        if cleaned:
            if cleaned not in valid_styles:
                raise ValueError(f"Unsupported style: {cleaned}")
            current["style"] = cleaned
        else:
            current.pop("style", None)
    if document_type is not None:
        cleaned = document_type.strip()
        if cleaned:
            if cleaned not in valid_doc_types:
                raise ValueError(f"Unsupported document_type: {cleaned}")
            current["document_type"] = cleaned
        else:
            current.pop("document_type", None)
    if context is not None:
        cleaned = context.strip()
        if cleaned:
            safe_studio_path(resolved_root, cleaned)
            current["context"] = cleaned
        else:
            current.pop("context", None)
    if allow is not None:
        cleaned_allow = [item.strip() for item in allow if isinstance(item, str) and item.strip()]
        if cleaned_allow:
            current["allow"] = list(dict.fromkeys(cleaned_allow))
        else:
            current.pop("allow", None)
    if toggle_allow_rule is not None:
        rule_id = toggle_allow_rule.strip()
        if not rule_id or not re.fullmatch(r"[A-Za-z0-9_-]{2,32}", rule_id):
            raise ValueError("Invalid rule ID for allowlist toggle.")
        existing_allow = list(current.get("allow", [])) if isinstance(current.get("allow"), list) else []
        if rule_id in existing_allow:
            existing_allow = [item for item in existing_allow if item != rule_id]
        else:
            existing_allow.append(rule_id)
        if existing_allow:
            current["allow"] = existing_allow
        else:
            current.pop("allow", None)

    atomic_write(config_file, json.dumps(current, ensure_ascii=False, indent=2) + "\n")
    return {"config_path": CONFIG_NAME, "config": current}


def run_studio_blind_compare(
    root: Path,
    original_text: str,
    candidate_text: str,
    style: str,
    brief: str = "",
) -> dict[str, Any]:
    """Create a randomized blind A/B pair and store its mapping server-side."""

    resolved_root = root.resolve()
    prompt, mapping = prepare_blind_comparison(original_text, candidate_text, style=style, brief=brief)
    version_a = candidate_text if mapping["A"] == "candidate" else original_text
    version_b = candidate_text if mapping["B"] == "candidate" else original_text
    comparison_id = uuid.uuid4().hex[:12]

    store = _load_ballots_store(resolved_root)
    pending = store.get("pending", {})
    if len(pending) >= 50:
        oldest_keys = list(pending.keys())[:-49]
        for key in oldest_keys:
            pending.pop(key, None)
    pending[comparison_id] = {
        "mapping": mapping,
        "style": style,
        "created_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    }
    store["pending"] = pending
    atomic_write(resolved_root / BALLOTS_FILENAME, json.dumps(store, ensure_ascii=False, indent=2) + "\n")

    return {
        "comparison_id": comparison_id,
        "style": style,
        "version_a": version_a,
        "version_b": version_b,
        "prompt": prompt,
    }


def record_studio_ballot(
    root: Path,
    comparison_id: str,
    verdict: str,
    notes: str = "",
) -> dict[str, Any]:
    """Record a blind A/B vote, unblind the mapping, and return updated tally."""

    if verdict not in VALID_VERDICTS:
        raise ValueError(f"verdict must be one of {sorted(VALID_VERDICTS)}")
    resolved_root = root.resolve()
    store = _load_ballots_store(resolved_root)
    pending_entry = store.get("pending", {}).pop(comparison_id, None)
    if not isinstance(pending_entry, dict) or not isinstance(pending_entry.get("mapping"), dict):
        raise ValueError(f"Unknown or already recorded comparison_id: {comparison_id}")

    mapping = pending_entry["mapping"]
    winner = mapping.get(verdict, verdict)
    ballot = {
        "comparison_id": comparison_id,
        "style": pending_entry.get("style"),
        "verdict": verdict,
        "winner": winner,
        "mapping": mapping,
        "notes": notes.strip(),
        "recorded_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    }
    store["ballots"].append(ballot)
    atomic_write(resolved_root / BALLOTS_FILENAME, json.dumps(store, ensure_ascii=False, indent=2) + "\n")
    return {
        "ballot": ballot,
        "tally": _tally_ballots(store["ballots"]),
        "recent_ballots": store["ballots"][-10:][::-1],
    }


WRITING_GUIDE_SPECS: dict[str, dict[str, Any]] = {
    "human-writing": {
        "default_prompts": ("generation-quality", "editor-loop", "cliche-phrase-audit"),
        "cards": {
            "anti-slop-craft": (
                "cliche-phrase-audit",
                "surface-pattern-audit",
                "translationese-audit",
                "paragraph-rhythm-audit",
                "imperfect-prose",
            ),
            "genres": (
                "style-matrix",
                "academic-paper",
                "formal-document",
                "news-report",
                "argumentative",
                "self-media",
            ),
            "rewrite-fidelity": (
                "rewrite-fidelity",
                "protected-content",
                "source-grounding",
                "reference-style-alignment",
            ),
        },
    },
    "fiction-craft": {
        "default_prompts": ("fiction", "webnovel", "narrative-naturalness-audit"),
        "cards": {
            "character-ledger": (
                "character-consistency-audit",
                "capability-state-audit",
                "relationship-state",
                "relationship-stance-audit",
            ),
            "dialogue-craft": (
                "dialogue-voice-audit",
                "dialogue-performance-audit",
                "speech-register-continuity",
                "vocal-rhythm",
            ),
            "earned-ending": (
                "earned-ending-audit",
                "process-earnedness-audit",
                "embodied-emotion",
            ),
            "opening-anchoring": (
                "opening-anchoring-audit",
                "scene-entry-audit",
                "narrative-bridges",
            ),
            "scene-continuity": (
                "physical-continuity-audit",
                "spatial-blocking",
                "appearance-prop-continuity",
                "forensic-physical-audit",
                "scene-entry-audit",
            ),
        },
    },
    "longform-studio": {
        "default_prompts": ("long-form-writing", "long-form-style-consistency"),
        "cards": {
            "chunked-workflow": (
                "long-form-writing",
                "chapter-momentum-audit",
                "chapter-pattern-audit",
                "serial-reentry",
            ),
            "ledger-protocol": (
                "long-form-style-consistency",
                "logic-causality-audit",
                "story-architecture-audit",
                "world-ontology-audit",
            ),
        },
    },
}
_SAFE_GUIDE_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def load_writing_guide(
    topic: str,
    card: str | None = None,
    *,
    skills_dir: Path | None = None,
) -> dict[str, Any]:
    """Load concise writing rules from sibling skills/ or bundled prompts/ fallback."""

    if topic not in WRITING_GUIDE_SPECS:
        available = ", ".join(sorted(WRITING_GUIDE_SPECS))
        raise ValueError(f"Unknown guide topic '{topic}'. Expected one of: {available}.")

    spec = WRITING_GUIDE_SPECS[topic]
    cards_map: dict[str, tuple[str, ...]] = spec["cards"]
    available_cards = sorted(cards_map)

    normalized_card = card.strip() if isinstance(card, str) else None
    if normalized_card == "":
        normalized_card = None
    if normalized_card is not None:
        if not _SAFE_GUIDE_SLUG.fullmatch(normalized_card) or normalized_card not in cards_map:
            raise ValueError(
                f"Unknown card '{normalized_card}' for '{topic}'. Available cards: {', '.join(available_cards)}."
            )

    repo_skills = skills_dir if skills_dir is not None else Path(__file__).resolve().parent.parent / "skills"
    topic_dir = repo_skills / topic
    target_path = (
        topic_dir / "references" / f"{normalized_card}.md"
        if normalized_card is not None
        else topic_dir / "SKILL.md"
    )
    if target_path.is_file():
        return {
            "topic": topic,
            "card": normalized_card or "overview",
            "source": "skills",
            "available_cards": available_cards,
            "content": target_path.read_text(encoding="utf-8").strip(),
        }

    prompt_names = cards_map[normalized_card] if normalized_card is not None else spec["default_prompts"]
    sections: list[str] = []
    for prompt_name in prompt_names:
        skill = load_skill(prompt_name)
        sections.append(f"## {prompt_name}\n\n{skill.content}")

    return {
        "topic": topic,
        "card": normalized_card or "overview",
        "source": "bundled-prompts",
        "available_cards": available_cards,
        "content": "\n\n---\n\n".join(sections),
    }


_ANCHOR_RULE_IDS = {
    "ANCHOR001",
    "ANCHOR002",
    "ANCHOR003",
    "FLOW001",
    "HEAD001",
    "HEAD002",
    "OPEN002",
    "RESET001",
}
_OWNERSHIP_LEAD_PATTERN = re.compile(
    r"^[\u3000\s]*(?:"
    r"我(?:的|们|公司|单位|妻子|老婆|丈夫|老公|朋友)?|她|他|周[宁某]|林[某]|陈[某]|这间|那间|[\u4e00-\u9fff]{2,3}(?:的|站|走|推|拿|说|看)|"
    r"(?:My|Our|Her|His)\b|"
    r"(?:Mi|Nuestro|Su)\b|"
    r"(?:Mon|Ma|Notre|Son|Sa)\b|"
    r"(?:Meu|Minha|Nosso|Seu|Sua)\b|"
    r"(?:私|僕|俺|彼女|彼)の|"
    r"(?:내|우리|그녀의|그의)\b|"
    r"(?:Benim|Bizim|Onun)\b"
    r")",
    re.IGNORECASE,
)
_BARE_SETTING_CHECK = re.compile(
    r"^[\u3000\s]*(?:"
    r"(?:办公室|写字楼|公司|车间|工位|会议室|病房|诊所|教室|宿舍|公寓|出租屋|客厅|厨房|书房|门店|店里)(?:在|位于|坐落|是|里|外|不大|很小|很暗|设在)|"
    r"(?:The\s+)?(?:office|studio|clinic|apartment|workshop|ward|flat)\s+(?:was|sat|stood|is)\b|"
    r"(?:La\s+|El\s+)?(?:oficina|despacho|cl[ií]nica|taller|piso)\s+(?:estaba|quedaba|era|ten[ií]a)\b|"
    r"(?:Le\s+|La\s+|L')?(?:bureau|appartement|clinique|atelier)\s+(?:[eé]tait|se\s+trouvait|avait)\b|"
    r"(?:O\s+|A\s+)?(?:escrit[oó]rio|cl[ií]nica|apartamento|oficina)\s+(?:ficava|era|estava|tinha)\b|"
    r"(?:オフィス|事務所|病棟|アパート|職場)は|"
    r"(?:사무실|병원|오피스텔|작업실|원룸)(?:은|는)|"
    r"(?:Ofis|Klinik|At[oö]lye|Daire)(?:,\s|\s+[a-zığüşöçİĞÜŞÖÇ]+(?:de|da|ta|te|katta))"
    r")",
    re.IGNORECASE,
)
_TIME_CUE_CHECK = re.compile(
    r"(去年|前年|今年|上个月|上周|那年|那回|年底|年初|清晨|早上|上午|中午|下午|傍晚|晚上|夜里|深夜|次日|年会那天|年会那晚|\d+月|\d+点|"
    r"last\s+(?:year|winter|december|month)|at\s+night|every\s+morning|in\s+the\s+evening|after\s+midnight|"
    r"el\s+a[nñ]o\s+pasado|por\s+la\s+noche|cada\s+ma[nñ]ana|"
    r"l'an\s+dernier|le\s+soir|chaque\s+matin|"
    r"no\s+ano\s+passado|[àa]\s+noite|todas\s+as\s+manh[ãa]s|"
    r"昨年|去年|夜|朝|작년|밤|아침|ge[cç]en\s+y[ıi]l|ak[şs]am|sabah)",
    re.IGNORECASE,
)
_SETTING_CUE_CHECK = re.compile(
    r"(办公室|写字楼|公司|医院|学校|中学|电梯|年会|酒桌|家里|公寓|病房|客厅|咖啡馆|车站|"
    r"office|building|hospital|school|elevator|banquet|party|dinner|clinic|apartment|studio|"
    r"oficina|hospital|escuela|ascensor|cena|fiesta|cl[ií]nica|"
    r"bureau|h[oô]pital|[eé]cole|ascenseur|banquet|clinique|appartement|"
    r"escrit[oó]rio|hospital|escola|elevador|confraterniza[çc][ãa]o|festa|jantar|apartamento|"
    r"オフィス|事務所|病院|中学|エレベーター|忘年会|"
    r"사무실|병원|중학교|엘리베이터|송년회|회식|"
    r"ofis|hastane|ortaokul|asans[oö]r|yeme[ğg]i)",
    re.IGNORECASE,
)


def _recommended_anchor_fixes(rule_ids: list[str]) -> list[str]:
    fixes: list[str] = []
    if "ANCHOR002" in rule_ids:
        fixes.append("人物出场先点明与“我”的关系（如“我妻子……”），避免首段集中罗列年龄/身高/外貌规格表。")
    if "ANCHOR001" in rule_ids:
        fixes.append("从他人视角切入新场所时补全归属与主语（如“我公司的办公室……”），避免裸名词突兀开段。")
    if "ANCHOR003" in rule_ids:
        fixes.append("进入“年会那天/聚餐那晚”等事件前先交代时间坐标与家属/关键人物在场原因。")
    if "FLOW001" in rule_ids:
        fixes.append("将散点式速写收拢到一条连贯因果与视角动线中，切忌因“去 AI 味”而删光主语与过渡。")
    return fixes


def analyze_narrative_anchors(
    text: str,
    style: str = "fiction",
    allow: set[str] | None = None,
) -> dict[str, Any]:
    """Run deterministic lint plus paragraph-level anchor and ownership diagnostics."""

    report = lint_text(text, style=style, allow=allow).to_dict()
    findings = report["findings"]
    paragraphs: list[dict[str, Any]] = []
    para_pattern = re.compile(r"[^\n]+(?:\n(?!\s*\n)[^\n]+)*")
    for index, match in enumerate(para_pattern.finditer(text)):
        start, end = match.start(), match.end()
        para = match.group(0).strip()
        line = text[:start].count("\n") + 1
        para_findings = [
            f
            for f in findings
            if not (f["end"] <= start or f["start"] >= end)
        ]
        if _BARE_SETTING_CHECK.match(para) or any(f["rule_id"] == "ANCHOR001" for f in para_findings):
            anchor_code = "bare_setting"
            subject_anchor = "缺失归属主语（裸场所起笔）"
        elif any(f["rule_id"] == "ANCHOR002" for f in para_findings):
            anchor_code = "spec_sheet_intro"
            subject_anchor = "关系后置 / 规格堆砌"
        elif any(f["rule_id"] == "ANCHOR003" for f in para_findings):
            anchor_code = "ungrounded_event"
            subject_anchor = "缺失事件时间与在场前提"
        elif _OWNERSHIP_LEAD_PATTERN.match(para):
            anchor_code = "anchored"
            subject_anchor = "已锚定（含明确主语/归属）"
        else:
            anchor_code = "narrative_flow"
            subject_anchor = "常规叙述推进"

        time_match = _TIME_CUE_CHECK.search(para[:90])
        setting_match = _SETTING_CUE_CHECK.search(para[:110])
        time_cue_raw = time_match.group(1) if time_match else None
        setting_cue_raw = setting_match.group(1) if setting_match else None
        paragraphs.append(
            {
                "index": index + 1,
                "line": line,
                "excerpt": para[:88] + ("…" if len(para) > 88 else ""),
                "anchor_code": anchor_code,
                "subject_anchor": subject_anchor,
                "time_cue_raw": time_cue_raw,
                "time_cue": time_cue_raw or "未显式标出",
                "setting_cue_raw": setting_cue_raw,
                "setting_cue": setting_cue_raw or "承接前段/无新场景",
                "status": "flagged" if para_findings else "ok",
                "findings": para_findings,
            }
        )

    anchor_rule_ids = sorted({f["rule_id"] for f in findings if f["rule_id"] in _ANCHOR_RULE_IDS})
    recommended_fix_codes = [
        rule_id for rule_id in ("ANCHOR002", "ANCHOR001", "ANCHOR003", "FLOW001") if rule_id in anchor_rule_ids
    ]
    flagged_count = sum(1 for item in paragraphs if item["status"] == "flagged")
    return {
        "lint": report,
        "paragraphs": paragraphs,
        "summary": {
            "total_paragraphs": len(paragraphs),
            "anchored_count": len(paragraphs) - flagged_count,
            "flagged_count": flagged_count,
            "anchor_rule_ids": anchor_rule_ids,
            "recommended_fix_codes": recommended_fix_codes,
            "recommended_fixes": _recommended_anchor_fixes(anchor_rule_ids),
        },
    }


_VOICE_RULE_ORDER = (
    "VOICE001",
    "DIAL002",
    "DIAL001",
    "VOICE002",
    "VOICE003",
    "VOICE004",
    "DIAL003",
)
_VOICE_RULE_IDS = frozenset(_VOICE_RULE_ORDER)


def analyze_dialogue_voice(
    text: str,
    style: str = "fiction",
    allow: set[str] | None = None,
) -> dict[str, Any]:
    """Analyze dialogue spoken cadence, emotional variation, speech tags, and AI narrative shells."""

    report = lint_text(text, style=style, allow=allow).to_dict()
    findings = report.get("findings", [])
    quotes = _iter_dialogue_quotes(text)
    voice_findings = [f for f in findings if f.get("rule_id") in _VOICE_RULE_IDS]
    voice_rule_ids = sorted({f["rule_id"] for f in voice_findings})
    flat_passage = "VOICE004" in voice_rule_ids or "DIAL003" in voice_rule_ids

    turns: list[dict[str, Any]] = []
    lengths: list[float] = []
    marker_hits = 0
    punct_hits = 0

    for idx, (start, end, content) in enumerate(quotes, 1):
        line = text[:start].count("\n") + 1
        units = _dialogue_turn_units(content)
        lengths.append(float(units))
        has_marker = bool(SPOKEN_CADENCE_MARKER_PATTERN.search(content))
        has_punct = bool(DIALOGUE_PUNCT_VARIATION_PATTERN.search(content))
        if has_marker:
            marker_hits += 1
        if has_punct:
            punct_hits += 1

        turn_findings = [
            f
            for f in voice_findings
            if (f.get("start", -1) < end and f.get("end", -1) > start) or f.get("line") == line
        ]
        rule_set = {f.get("rule_id") for f in turn_findings}
        if rule_set & {"VOICE001", "DIAL002"}:
            voice_code = "bookish_line"
        elif "DIAL001" in rule_set:
            voice_code = "stiff_pivot"
        elif (not has_marker and not has_punct) or bool(rule_set & {"VOICE004", "DIAL003"}):
            voice_code = "flat_turn"
        else:
            voice_code = "lively_turn"

        flagged = bool(turn_findings) or (flat_passage and voice_code == "flat_turn")
        turns.append(
            {
                "index": idx,
                "line": line,
                "excerpt": content[:88] + ("…" if len(content) > 88 else ""),
                "length": units,
                "has_spoken_marker": has_marker,
                "has_emotion_punct": has_punct,
                "voice_code": voice_code,
                "status": "flagged" if flagged else "ok",
                "findings": turn_findings,
            }
        )

    total_turns = len(turns)
    flagged_turns = sum(1 for item in turns if item["status"] == "flagged")
    recommended_fix_codes = [code for code in _VOICE_RULE_ORDER if code in voice_rule_ids]
    return {
        "style": style,
        "lint": report,
        "turns": turns,
        "summary": {
            "total_turns": total_turns,
            "flagged_turns": flagged_turns,
            "spoken_marker_ratio": round(marker_hits / total_turns, 3) if total_turns else 0.0,
            "punct_variation_ratio": round(punct_hits / total_turns, 3) if total_turns else 0.0,
            "length_cv": round(_coefficient_of_variation(lengths), 3) if len(lengths) >= 2 else 0.0,
            "voice_rule_ids": voice_rule_ids,
            "recommended_fix_codes": recommended_fix_codes,
            "rewrite_pass_needed": bool(voice_rule_ids),
        },
    }
