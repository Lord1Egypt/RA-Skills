#!/usr/bin/env python3
"""Рецепт «SEO-аудит за 4 шага» — один прогон пятью навыками.

Конвейер:
  1) seo-audit              — технический аудит страницы с приоритетами P0-P2;
  2) landing-page-anatomy + keyword-research — структура страницы и семантика;
  3) content-audit          — что переписать в тексте;
  4) pdf-report-builder     — PDF-отчёт, готовый отдать клиенту.

Каждый шаг — отдельный детерминированный офлайн-навык, без сети и ключей.
Рецепт связывает их в один прогон и собирает итоговый PDF.

Использование:
    python3 seo_audit_4.py --file page.html
    python3 seo_audit_4.py --file page.html --out report.pdf
    python3 seo_audit_4.py --file page.html --out report.md --md-only
    python3 seo_audit_4.py --file page.html --json
    python3 seo_audit_4.py --demo
    python3 seo_audit_4.py --self-test

Код выхода: 0 — критичных замечаний нет, 2 — есть критичные, 1 — ошибка ввода.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_REPO = HERE.parents[2]
REPO = _REPO if (_REPO / "skills").exists() else None
SKILLS = (REPO / "skills") if REPO else HERE.parents[1]

WEIGHTS = {"audit": 30, "semantics": 25, "content": 20, "report": 25}


def _skill_dirs(skill: str) -> list[Path]:
    """Где искать каталог навыка: рядом с рецептом (установленная копия) или в репозитории."""
    out = []
    for base in (HERE.parents[0] / "components" / skill,
                 HERE.parents[1] / "components" / skill,
                 HERE.parents[1] / skill,
                 HERE.parents[2] / skill):
        if base.exists():
            out.append(base)
    if REPO is not None and (REPO / "skills" / skill).exists():
        out.append(REPO / "skills" / skill)
    return out


def _entry_script(skill: str, module: str) -> Path:
    """Входной скрипт навыка: по имени модуля, иначе по skill.yaml."""
    import re as _re
    for base in _skill_dirs(skill):
        cand = base / "scripts" / module
        if cand.exists():
            return cand
    for base in _skill_dirs(skill):
        mf = base / "skill.yaml"
        if mf.exists():
            m = _re.search(r"^script:\s*\"?([^\"\n]+)\"?", mf.read_text(encoding="utf-8"), _re.M)
            if m:
                cand = base / "scripts" / m.group(1).strip('"\'')
                if cand.exists():
                    return cand
    raise FileNotFoundError(f"не найден скрипт навыка {skill}")


def _load(skill: str, module: str):
    """Загрузить бизнес-модуль навыка по пути (без установки пакетов)."""
    path = _entry_script(skill, module)
    spec = importlib.util.spec_from_file_location(f"st_{skill.replace('-', '_')}", path)
    if spec is None or spec.loader is None:
        raise ImportError(str(path))
    mod = importlib.util.module_from_spec(spec)
    saved_argv = list(sys.argv)
    # навыки ловят --self-test на уровне модуля: убираем флаг на время импорта
    sys.argv = [a for a in saved_argv if a != "--self-test"]
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.path.remove(str(path.parent))
        sys.argv = saved_argv
    return mod


def _strip_tags(html: str) -> str:
    import re
    text = re.sub(r"<(script|style)\b.*?</\1>", " ", html, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = text.replace("&nbsp;", " ").replace("&amp;", "&")
    return re.sub(r"\s+", " ", text).strip()


def _text_blocks(html: str) -> str:
    """Видимый текст страницы по абзацам — для читаемости."""
    import re
    parts = re.findall(r"<(?:p|li|h1|h2|h3|h4|td|th)\b[^>]*>(.*?)</(?:p|li|h1|h2|h3|h4|td|th)>",
                       html, flags=re.S | re.I)
    out = [t for t in (_strip_tags(p) for p in parts) if t]
    return "\n".join(out) if out else _strip_tags(html)


def _step_audit(html: str) -> dict:
    mod = _load("seo-audit", "seo_audit.py")
    res = mod.audit(html)
    issues = res.get("issues", [])
    p0 = sum(1 for i in issues if i["priority"] == "P0")
    p1 = sum(1 for i in issues if i["priority"] == "P1")
    p2 = sum(1 for i in issues if i["priority"] == "P2")
    score = max(0, 100 - 20 * p0 - 6 * p1 - 2 * p2)
    return {"step": 1, "skill": "seo-audit", "name": "Технический аудит",
            "score": score, "critical": p0,
            "p0": p0, "p1": p1, "p2": p2,
            "title": res.get("title", ""),
            "failed": [f"[{i['priority']}] {i['title']} — {i['fix']}" for i in issues]}


def _step_semantics(html: str, task: str) -> dict:
    anat = _load("landing-page-anatomy", "page_anatomy.py")
    kw = _load("keyword-research", "keyword_research.py")
    data = anat.build(task)
    sem = kw.analyze(html)
    checklist = data.get("checklist", [])
    passed = sum(1 for c in checklist if _checklist_ok(c, html))
    total = len(checklist) or 1
    anat_score = round(100 * passed / total)
    terms = sem.get("terms", [])
    sem_score = max(0, 100 - 6 * len(sem.get("overuse", [])) - 2 * len(sem.get("add_to_title", [])))
    score = round(0.5 * anat_score + 0.5 * sem_score)
    failed = [f"[структура] {c}" for c in checklist if not _checklist_ok(c, html)]
    failed += [f"[семантика] перебор плотности: {t}" for t in sem.get("overuse", [])]
    failed += [f"[семантика] вынести в title: {t}" for t in sem.get("add_to_title", [])]
    return {"step": 2, "skill": "landing-page-anatomy + keyword-research",
            "name": "Структура и семантика", "score": score, "critical": 0,
            "anatomy_score": anat_score, "semantics_score": sem_score,
            "core_terms": [t["term"] for t in terms[:8]],
            "blocks": [b["id"] for b in data.get("blocks", [])],
            "failed": failed}


def _checklist_ok(check: str, html: str) -> bool:
    """Консервативная эвристика: пункт пройден, только если признак найден в разметке."""
    h = html.lower()
    if "title" in check:
        return "<title" in h
    if "description" in check:
        return 'name="description"' in h or "name='description'" in h
    if "canonical" in check:
        return 'rel="canonical"' in h
    if "og:image" in check:
        return "og:image" in h
    if "alt у всех img" in check:
        return "<img" not in h or ("alt=" in h and h.count("<img") <= h.count("alt="))
    if "один H1" in check:
        return h.count("<h1") == 1
    if "градиентного текста" in check:
        return "gradient" not in h
    if "контраст текста" in check:
        return "prefers-color-scheme" in h or "color:" in h or "#" in h
    if "CTA" in check:
        return "cta" in h or "button" in h
    if "форма" in check:
        return "<form" in h or "<input" in h
    if "375px" in check:
        return "viewport" in h
    if "reduced-motion" in check:
        return "prefers-reduced-motion" in h
    if "404" in check:
        return "404" in h
    if "privacy" in check:
        return "privacy" in h
    if "schema.org" in check:
        return "schema.org" in h
    return False


def _step_content(html: str, keywords: list[str]) -> dict:
    mod = _load("content-audit", "content_audit.py")
    text = _text_blocks(html)
    out = mod.audit(text, keywords)["data"]
    r = out.get("readability", {})
    k = out.get("keywords", {})
    issues = out.get("issues", [])
    critical = sum(1 for i in issues if i.get("severity") == "high")
    score = max(0, 100 - 5 * len(issues) - 3 * critical)
    return {"step": 3, "skill": "content-audit", "name": "Контент",
            "score": score, "critical": critical,
            "difficulty_index": r.get("difficulty_index"),
            "words": r.get("words"), "sentences": r.get("sentences"),
            "keyword_ratio": k.get("unique_ratio"),
            "failed": [str(i.get("message") or i.get("keyword") or i) for i in issues]}


def render_markdown(result: dict) -> str:
    """Markdown-отчёт: то же, что уходит в PDF."""
    lines = [f"# SEO-аудит за 4 шага — {result['task']}", "",
             f"Итоговый балл: {result['overall_score']}/100, "
             f"критичных замечаний: {result['critical_total']}.", "",
             "| Шаг | Навык | Балл | Критичных |",
             "|---|---|---|---|"]
    for s in result["steps"]:
        lines.append(f"| {s['step']}. {s['name']} | {s['skill']} | "
                     f"{s['score']}/100 | {s['critical']} |")
    lines.append("")
    for s in result["steps"]:
        lines.append(f"## {s['step']}. {s['name']}")
        failed = s.get("failed") or []
        if failed:
            for f in failed:
                lines.append(f"- {f}")
        else:
            lines.append("- Критичных замечаний нет.")
        lines.append("")
    lines.append("Рецепт объединяет пять навыков S.T.; каждый шаг запускается отдельно.")
    lines.append("")
    return "\n".join(lines)


def _build_pdf(md: str, title: str, out_path: Path) -> dict:
    """Шаг 4: PDF-отчёт через навык pdf-report-builder."""
    mod = _load("pdf-report-builder", "pdf-report.py")
    blocks = mod.parse_markdown(md)
    font = mod.load_font(_entry_script("pdf-report-builder", "pdf-report.py").parent)
    pdf = mod.PdfBuilder(font).build(blocks, title)
    out_path.write_bytes(pdf)
    return {"path": str(out_path), "bytes": len(pdf),
            "pages": pdf.count(b"/Type /Page ")}


def run_recipe(html: str, task: str = "проверка лендинга",
               keywords: list[str] | None = None,
               pdf_out: str = "") -> dict:
    keywords = keywords or ["квартира", "цена", "ипотека"]
    steps = [
        _step_audit(html),
        _step_semantics(html, task),
        _step_content(html, keywords),
    ]
    total = sum(s["score"] * WEIGHTS[k] for s, k in
                zip(steps, ["audit", "semantics", "content"]))
    weight_sum = sum(WEIGHTS[k] for k in ("audit", "semantics", "content"))
    overall = round(total / weight_sum) if weight_sum else 0
    critical = sum(s["critical"] for s in steps)
    md = render_markdown({"task": task, "overall_score": overall,
                           "critical_total": critical, "steps": steps})
    pdf_info = None
    if pdf_out:
        pdf_info = _build_pdf(md, f"SEO-аудит: {task}", Path(pdf_out))
    report_step = {"step": 4, "skill": "pdf-report-builder", "name": "Отчёт",
                   "score": 100 if pdf_info else 0, "critical": 0,
                   "pdf": pdf_info,
                   "failed": [] if pdf_info else ["PDF не собран"]}
    steps_full = steps + [report_step]
    return {
        "ok": True,
        "recipe": "seo-audit-4",
        "task": task,
        "overall_score": overall,
        "critical_total": critical,
        "steps": steps_full,
        "markdown": md,
        "pdf": pdf_info,
    }


DEMO_HTML = """<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Квартира 46,9 м2 в Ялте у моря — новостройка ЖК Крокус</title>
  <link rel="canonical" href="https://example.com/flat">
  <link rel="stylesheet" href="/style.css">
</head>
<body>
  <h1>Квартира 46,9 м2 в Ялте у моря</h1>
  <p>Цена квартиры известна. Ипотека подходит. Квартира в Ялте у моря — лучший вариант.
  Цена квартиры 8 900 000 рублей. Квартира в Ялте у моря ипотека 8 процентов.</p>
  <img src="/plan.jpg" alt="Планировка квартиры" width="800" height="600" loading="lazy">
  <img src="/decor.jpg">
  <h3>Подбор по цене</h3>
  <form>
    <input type="text" id="phone" aria-label="Телефон">
    <input type="text" id="email" aria-label="Электронная почта">
    <label for="name">Имя</label>
    <input type="text" id="name">
    <button class="btn">Отправить</button>
  </form>
</body>
</html>
"""


def self_test() -> int:
    checks: list[tuple[str, bool]] = []
    res = run_recipe(DEMO_HTML, "тест", ["квартира"])
    checks.append(("рецепт отработал", res.get("ok") is True))
    checks.append(("4 шага", len(res.get("steps", [])) == 4))
    checks.append(("итоговый балл 0..100", 0 <= res.get("overall_score", -1) <= 100))
    checks.append(("критичные посчитаны", res.get("critical_total", 0) > 0))
    names = [s["skill"] for s in res.get("steps", [])]
    checks.append(("состав конвейера", names == [
        "seo-audit", "landing-page-anatomy + keyword-research",
        "content-audit", "pdf-report-builder"]))
    checks.append(("все шаги с баллом", all(
        isinstance(s.get("score"), int) for s in res.get("steps", []))))
    checks.append(("есть находки аудита", any(
        s.get("failed") for s in res["steps"][:3])))
    checks.append(("ядро запросов найдено", len(res["steps"][1].get("core_terms", [])) > 0))
    checks.append(("отчёт содержит таблицу", "| Шаг |" in res["markdown"]))
    checks.append(("детерминированно", run_recipe(DEMO_HTML, "тест", ["квартира"]) == res))
    ok = sum(1 for _, v in checks if v)
    print(f"self-test: {ok}/{len(checks)}")
    for name, v in checks:
        if not v:
            print(f"  FAIL: {name}")
    return 0 if ok == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="SEO-аудит за 4 шага (рецепт)")
    ap.add_argument("--file", help="HTML-файл страницы")
    ap.add_argument("--task", default="проверка лендинга", help="задача страницы")
    ap.add_argument("--keywords", default="", help="ключевые слова через запятую")
    ap.add_argument("--out", help="файл для отчёта (.pdf или .md)")
    ap.add_argument("--md-only", action="store_true", help="сохранить только Markdown")
    ap.add_argument("--json", action="store_true", help="вывести JSON")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    ap.add_argument("--self-test", action="store_true", help="самопроверка")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()

    if args.demo:
        html = DEMO_HTML
        task = "демонстрационный аудит лендинга"
    elif args.file:
        p = Path(args.file)
        if not p.exists():
            print(f"Файл не найден: {p}", file=sys.stderr)
            return 1
        html = p.read_text(encoding="utf-8", errors="ignore")
        task = args.task
    else:
        ap.print_help()
        return 1

    kws = [k.strip() for k in args.keywords.split(",") if k.strip()]
    out = args.out
    pdf_out = ""
    if out and not args.md_only:
        pdf_out = out
    res = run_recipe(html, task, kws or None, pdf_out)

    if out and args.md_only:
        Path(out).write_text(res["markdown"], encoding="utf-8")
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(res["markdown"])
        if res.get("pdf"):
            print(f"PDF: {res['pdf']['path']} ({res['pdf']['bytes']} байт, "
                  f"страниц: {res['pdf']['pages']})")
    return 2 if res["critical_total"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
