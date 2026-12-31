"""Рендер конспекта в Markdown."""
from __future__ import annotations

UNKNOWN = "не указан"


def _md_escape(s: str) -> str:
    return (s or "").replace("|", "/").replace("\n", " ").strip()


def render_markdown(data: dict, transcript: str | None = None) -> str:
    meta = data.get("meta", {})
    people = meta.get("participants") or []
    out = []
    out.append("# Конспект встречи\n")
    out.append(f"**Участники (по упоминаниям):** {', '.join(people) if people else UNKNOWN}\n")
    out.append(f"**Источник:** {meta.get('source', UNKNOWN)} · "
               f"**Предложений разобрано:** {meta.get('sentences', 0)}\n")
    out.append(f"**Кратко:** {data.get('summary') or UNKNOWN}\n")

    out.append("\n## Решения\n")
    decisions = data.get("decisions") or []
    if decisions:
        for i, d in enumerate(decisions, 1):
            line = f"{i}. {d['text']}"
            details = []
            if d.get("owner"):
                details.append(f"ответственный: {d['owner']}")
            if d.get("deadline"):
                details.append(f"срок: {d['deadline']}")
            if details:
                line += f"  \n   _{'; '.join(details)}_"
            out.append(line + "\n")
    else:
        out.append("_Решения в тексте не распознаны._\n")

    out.append("\n## Задачи\n")
    tasks = data.get("tasks") or []
    if tasks:
        out.append("| # | Задача | Ответственный | Срок | Уверенность |\n")
        out.append("|---|--------|---------------|------|--------------|\n")
        for i, t in enumerate(tasks, 1):
            out.append(f"| {i} | {_md_escape(t['text'])} | {_md_escape(t.get('owner') or UNKNOWN)} "
                       f"| {_md_escape(t.get('deadline') or UNKNOWN)} | {t.get('confidence', UNKNOWN)} |\n")
    else:
        out.append("_Задачи в тексте не распознаны._\n")

    out.append("\n## Риски\n")
    risks = data.get("risks") or []
    if risks:
        for i, r in enumerate(risks, 1):
            line = f"{i}. {r['text']}"
            if r.get("extra", {}).get("mitigation"):
                line += f"  \n   _Снижение риска: {r['extra']['mitigation']}_"
            out.append(line + "\n")
    else:
        out.append("_Риски в тексте не распознаны._\n")

    out.append("\n## Открытые вопросы\n")
    qs = data.get("open_questions") or []
    if qs:
        for q in qs:
            out.append(f"- {q['text']}\n")
    else:
        out.append("_Открытых вопросов не найдено._\n")

    unknowns = data.get("unknowns") or []
    if unknowns:
        out.append("\n## Чего нет в тексте (не додумано)\n")
        for u in unknowns:
            out.append(f"- {u}\n")

    if transcript:
        out.append("\n---\n\n## Расшифровка\n\n")
        out.append(transcript.strip() + "\n")

    out.append(f"\n_{data.get('notes', '')}_")
    return "".join(out)
