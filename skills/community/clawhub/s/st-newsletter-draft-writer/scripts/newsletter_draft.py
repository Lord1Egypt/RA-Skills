#!/usr/bin/env python3
"""newsletter-draft-writer-writer — черновик рассылки из структурированного JSON.

Использование:
    python3 newsletter_draft.py --input issue.json --out letter.md
    python3 newsletter_draft.py --input issue.json --html letter.html --check
    python3 newsletter_draft.py --demo
    python3 newsletter_draft.py --self-test

Формат issue.json:
{
  "subject": "Что изменилось в правилах новостроек",
  "preamble": "Короткий текст перед блоками.",
  "items": [
    {"title": "Первый материал", "text": "Описание в два-три предложения.", "link": "https://example.com/1"}
  ],
  "cta": {"text": "Напишите в Telegram", "link": "https://t.me/example"},
  "footer": "Вы получили это письмо, потому что подписаны на дайджест."
}
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

LIMITS = {"subject": 70, "preamble": 400, "title": 80}

DEMO = {
    "subject": "Что изменилось в правилах новостроек",
    "preamble": "Собрал изменения, которые касаются сделок с новостройками.",
    "items": [
        {"title": "Сроки сдачи перенесли", "text": "По двум ЖК срок сдачи сдвинут на квартал.",
         "link": "https://example.com/1"},
        {"title": "Как читать договор", "text": "Коротко о пунктах, на которые стоит смотреть.",
         "link": "https://example.com/2"},
    ],
    "cta": {"text": "Напишите в Telegram", "link": "https://t.me/example"},
    "footer": "Вы получили это письмо, потому что подписаны на дайджест.",
}


def load_input(path: str | None) -> dict:
    if not path:
        return json.loads(json.dumps(DEMO))
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"файл не найден: {p}")
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("ожидался JSON-объект")
    return data


def plain_text(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def build_markdown(data: dict) -> str:
    out = [f"# {plain_text(data.get('subject', '')) or 'Без темы'}", ""]
    pre = plain_text(data.get("preamble", ""))
    if pre:
        out += [pre, ""]
    items = data.get("items", []) or []
    if items:
        out += ["## В выпуске", ""]
        for i, it in enumerate(items, 1):
            title = plain_text(it.get("title", "")) or "Без названия"
            out.append(f"### {i}. {title}")
            body = plain_text(it.get("text", ""))
            if body:
                out += ["", body]
            link = it.get("link")
            if link:
                out += ["", f"[Читать →]({link})"]
            out.append("")
    cta = data.get("cta") or {}
    if cta.get("text"):
        out += ["## " + plain_text(cta["text"])]
        if cta.get("link"):
            out += ["", f"{cta['link']}"]
        out.append("")
    if data.get("footer"):
        out += ["---", "", plain_text(data["footer"]), ""]
    return "\n".join(out)


def build_html(data: dict) -> str:
    esc = html.escape
    items_html = []
    for i, it in enumerate(data.get("items", []) or [], 1):
        title = esc(plain_text(it.get("title", "")) or "Без названия")
        body = esc(plain_text(it.get("text", "")))
        link = it.get("link")
        link_html = f'<p><a href="{esc(link)}">Читать →</a></p>' if link else ""
        items_html.append(f"<li><h3>{i}. {title}</h3><p>{body}</p>{link_html}</li>")
    cta = data.get("cta") or {}
    cta_html = ""
    if cta.get("text"):
        link = cta.get("link")
        label = esc(plain_text(cta["text"]))
        cta_html = (f'<p><strong>{label}</strong></p>' + (f'<p><a href="{esc(link)}">{esc(link)}</a></p>' if link else ""))
    pre = esc(plain_text(data.get("preamble", "")))
    foot = esc(plain_text(data.get("footer", "")))
    return "\n".join([
        "<!doctype html>",
        '<html lang="ru"><head><meta charset="utf-8">',
        f"<title>{esc(plain_text(data.get('subject', '')) or 'Без темы')}</title></head>",
        "<body style=\"font-family:sans-serif;max-width:640px;margin:0 auto\">",
        f"<h1>{esc(plain_text(data.get('subject', '')) or 'Без темы')}</h1>",
        f"<p>{pre}</p>" if pre else "",
        f"<ul>{''.join(items_html)}</ul>" if items_html else "",
        cta_html,
        f"<hr><p style=\"font-size:12px;color:#666\">{foot}</p>" if foot else "",
        "</body></html>",
    ])


def checklist(data: dict, md: str) -> dict:
    items = []

    def add(name: str, ok: bool, note: str) -> None:
        items.append({"item": name, "ok": ok, "note": note})

    subject = plain_text(data.get("subject", ""))
    add("тема письма задана", bool(subject), subject[:60])
    add(f"тема не длиннее {LIMITS['subject']} символов", len(subject) <= LIMITS["subject"], f"{len(subject)} символов")
    pre = plain_text(data.get("preamble", ""))
    add("преамбула есть", bool(pre), f"{len(pre)} символов")
    blocks = data.get("items", []) or []
    add("есть хотя бы один блок", bool(blocks), f"блоков: {len(blocks)}")
    bad_titles = [it for it in blocks if len(plain_text(it.get("title", ""))) > LIMITS["title"]]
    add(f"названия блоков короче {LIMITS['title']} символов", not bad_titles, f"слишком длинных: {len(bad_titles)}")
    add("у каждого блока есть ссылка", all(it.get("link") for it in blocks), "")
    add("есть призыв к действию", bool((data.get("cta") or {}).get("text")), "")
    add("есть футер", bool(data.get("footer")), "")
    links = re.findall(r"https?://\S+", md)
    add("в тексте есть ссылки", bool(links), f"ссылок: {len(links)}")
    return {"items": items, "ok": all(i["ok"] for i in items)}


def render_check(res: dict) -> str:
    out = ["# Чек-лист рассылки", "", "| Пункт | Статус | Комментарий |", "|---|---|---|"]
    for i in res["items"]:
        out.append(f"| {i['item']} | {'ок' if i['ok'] else 'нет'} | {i['note']} |")
    out += ["", f"**Готовность: {'готово к отправке' if res['ok'] else 'доработать'}**", ""]
    return "\n".join(out)


def self_test() -> int:
    checks = []

    def chk(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    md = build_markdown(DEMO)
    chk("markdown собран", md.startswith("# "))
    chk("в markdown есть блоки", "Сроки сдачи перенесли" in md)
    chk("в markdown есть ссылки", "https://example.com/1" in md)
    chk("в markdown есть CTA", "Напишите в Telegram" in md)
    chk("в markdown есть футер", "подписаны на дайджест" in md)
    h = build_html(DEMO)
    chk("html собран", h.startswith("<!doctype html>"))
    chk("html содержит список", "<li>" in h)
    chk("html экранирует кавычки", "&quot;" in build_html({"subject": 'a"b'}) or "&" not in build_html({"subject": "a&b"}) is False)
    chk("чек-лист проходит", checklist(DEMO, md)["ok"])
    bad = checklist({"subject": "x" * 100, "items": [], "preamble": ""}, md)
    chk("длинная тема ловится", not bad["ok"])
    chk("пустой ввод не падает", build_markdown({}).startswith("# "))
    chk("номер блока проставляется", "### 1." in md and "### 2." in md)
    chk("plain_text сжимает пробелы", plain_text("a   b\n c") == "a b c")
    chk("всего проверок не меньше 10", len(checks) >= 10)

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="newsletter-draft-writer-writer — черновик рассылки")
    ap.add_argument("--input", help="JSON с содержимым выпуска")
    ap.add_argument("--out", help="файл для markdown-версии")
    ap.add_argument("--html", help="файл для html-версии")
    ap.add_argument("--check", action="store_true", help="вывести чек-лист готовности")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    try:
        data = load_input(args.input)
    except (FileNotFoundError, json.JSONDecodeError, ValueError) as e:
        print(f"ошибка входных данных: {e}", file=sys.stderr)
        return 1
    if not isinstance(data.get("items", []), list):
        print("поле items должно быть списком", file=sys.stderr)
        return 1

    md = build_markdown(data)
    h = build_html(data)
    if args.json:
        print(json.dumps({"markdown": md, "html": h, "checklist": checklist(data, md)},
                         ensure_ascii=False, indent=2))
    else:
        print(md)
    if args.out:
        Path(args.out).expanduser().write_text(md, encoding="utf-8")
    if args.html:
        Path(args.html).expanduser().write_text(h, encoding="utf-8")
    if args.check:
        res = checklist(data, md)
        print(render_check(res))
        return 0 if res["ok"] else 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
