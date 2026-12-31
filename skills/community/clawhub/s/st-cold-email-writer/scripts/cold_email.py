"""Ядро скилла «Холодная рассылка RU».

Три варианта письма на русском (короткое / среднее / мягкий CTA), проверка CTA,
проверка стоп-фраз и подстановка плейсхолдеров вместо выдуманных фактов.
Только стандартная библиотека Python.
"""

from __future__ import annotations
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))

import json
import os
import sys
import re
from typing import Any, Dict, List, Tuple

VERSION = "0.1.3"

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "templates.json"), encoding="utf-8") as fh:
    TEMPLATES = json.load(fh)

# --- поля, которые нужны письму; если их нет — ставим плейсхолдер -----------
FIELD_LABELS = {
    "name": "имя получателя",
    "company": "компания получателя",
    "sender": "имя отправителя",
    "sender_company": "компания отправителя",
    "product": "название продукта",
    "value": "суть предложения",
    "case": "повод для письма",
    "cta": "призыв к действию",
}

# --- стоп-фразы: спам-маркеры и запрещённые обещания ------------------------
STOP_PHRASES = [
    "уважаемый клиент",
    "уважаемый",
    "уважаемая",
    "всем привет",
    "здравствуйте, коллеги",
    "кто в выигрыше",
    "успейте",
    "только сегодня",
    "последний шанс",
    "бесплатно",
    "акция",
    "скидк",
    "пирамид",
    "доход",
    "заработок",
    "крипт",
    "быстрые деньги",
    "вложи",
    "гарантируем",
    "лучшее решение",
    "уникальное предложение",
    "уникальная возможность",
    "мы рады предложить вам",
    "работает и приносит",
    "без риска",
    "100%",
]

CTA_ACTION_WORDS = [
    "ответьте", "ответим", "напишите", "пишите", "позвоните", "перезоните",
    "дайте знать", "скажите", "обсудим", "обсудите", "выберете", "выбрать",
    "ознакомьтесь", "посмотрите", "пришлите", "запросите", "подскажите",
    "выберите время", "свяжитесь",
]

CONTEXT_WORDS = ["ответ", "пиш", "звон", "обсуд", "встреч", "созвон", "вопрос",
                 "дайте знать", "ознаком", "посмотр", "пришл", "запрос", "выбер"]

MAX_CTA_LEN = 220
MAX_BODY_SHORT = 700
MAX_BODY_MEDIUM = 1400
MAX_BODY_SOFT = 1200
MAX_CAPS_WORD = 4  # длина слова, выше которой подозреваем КАПС

PLACEHOLDER_RE = re.compile(r"\[УТОЧНИТЬ: [^\]]+\]")


def _clean(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def _placeholder(key: str) -> str:
    return f"[УТОЧНИТЬ: {FIELD_LABELS.get(key, key)}]"


def collect_values(payload: Dict[str, Any]) -> Dict[str, str]:
    """Достаёт поля из плоского или вложенного описания входных данных."""
    payload = payload or {}
    recipient = payload.get("recipient") or {}
    sender = payload.get("sender") or {}
    product = payload.get("product") or {}
    if not isinstance(recipient, dict):
        recipient = {"name": _clean(recipient)}
    if not isinstance(sender, dict):
        sender = {"name": _clean(sender)}
    if not isinstance(product, dict):
        product = {"name": _clean(product)}
    values = {
        "name": _clean(recipient.get("name") or payload.get("name")),
        "company": _clean(recipient.get("company") or payload.get("company")),
        "sender": _clean(sender.get("name") or payload.get("sender")),
        "sender_company": _clean(sender.get("company") or payload.get("sender_company")),
        "product": _clean(product.get("name") or payload.get("product")),
        "value": _clean(product.get("value") or payload.get("value")),
        "case": _clean(payload.get("case") or product.get("case")),
        "cta": _clean(payload.get("cta")),
    }
    return values


def render(variant_key: str, values: Dict[str, str]) -> Dict[str, Any]:
    """Собирает письмо, подставляя плейсхолдеры вместо неизвестных фактов."""
    tpl = TEMPLATES["variants"][variant_key]
    missing = [k for k, v in values.items() if not v]

    def sub(match: "re.Match[str]") -> str:
        key = match.group(1)
        val = values.get(key, "")
        return val if val else _placeholder(key)

    subject = re.sub(r"\{(\w+)\}", sub, tpl["subject"])
    body = "\n".join(re.sub(r"\{(\w+)\}", sub, line) for line in tpl["body"])
    return {
        "variant": variant_key,
        "label": tpl["label"],
        "subject": subject,
        "body": body,
        "placeholders": [_placeholder(k) for k in missing],
        "missing_fields": missing,
    }


def _numbers(text: str) -> List[str]:
    return re.findall(r"\d[\d\s .,%₽$€]*", text)


def check_cta(cta: str) -> List[Dict[str, Any]]:
    """Проверяет призыв к действию. Возвращает список замечаний."""
    issues: List[Dict[str, Any]] = []
    cta = _clean(cta)
    if not cta:
        issues.append({"level": "error", "code": "cta_missing",
                       "message": "CTA не задан — призыв к действию обязателен"})
        return issues
    low = cta.lower()
    if len(cta) < 15:
        issues.append({"level": "warn", "code": "cta_short",
                       "message": "CTA слишком короткий, получателю может быть непонятно, что делать"})
    if len(cta) > MAX_CTA_LEN:
        issues.append({"level": "warn", "code": "cta_long",
                       "message": f"CTA длиннее {MAX_CTA_LEN} символов — сократите до одного действия"})
    if not any(w in low for w in CTA_ACTION_WORDS):
        issues.append({"level": "error", "code": "cta_no_action",
                       "message": "В CTA нет глагола действия (ответьте, позвоните, пришлите…)"})
    if not any(w in low for w in CONTEXT_WORDS):
        issues.append({"level": "warn", "code": "cta_no_context",
                       "message": "CTA не объясняет, что делать дальше (ответить, созвониться, посмотреть)"})
    if low.count("?") > 1:
        issues.append({"level": "warn", "code": "cta_many_questions",
                       "message": "Больше одного вопроса в CTA — оставьте один"})
    if low.count("!") > 1:
        issues.append({"level": "warn", "code": "cta_exclamation",
                       "message": "Несколько восклицательных знаков — выглядит как спам"})
    return issues


def check_stop_phrases(text: str, cta: str = "") -> List[Dict[str, Any]]:
    """Ищет стоп-фразы и спам-маркеры в готовом тексте."""
    issues: List[Dict[str, Any]] = []
    low = (text or "").lower()
    reported: List[str] = []
    for phrase in STOP_PHRASES:
        if any(phrase in r or r in phrase for r in reported):
            continue
        if phrase in low:
            reported.append(phrase)
            issues.append({"level": "error", "code": "stop_phrase",
                           "message": f"Стоп-фраза «{phrase}» — уберите или переформулируйте"})
    clean_text = re.sub(r"\[УТОЧНИТЬ[^\]]*\]", "", text or "")
    for kw in re.findall(r"[А-ЯЁA-Z]{%d,}" % MAX_CAPS_WORD, cta or ""):
        clean_text = clean_text.replace(kw, "")
    for word in re.findall(r"[А-ЯЁA-Z]{%d,}" % MAX_CAPS_WORD, clean_text):
        issues.append({"level": "warn", "code": "caps",
                       "message": f"Слово капсом «{word}» — замените на обычный регистр"})
    if (text or "").count("!") > 1:
        issues.append({"level": "warn", "code": "exclamation",
                       "message": "Больше одного восклицательного знака"})
    if re.search(r"[🔥🚀💰🎁✅⭐️]", text or ""):
        issues.append({"level": "warn", "code": "emoji",
                       "message": "Эмодзи в деловом письме выглядят несерьёзно"})
    return issues


def check_invented_facts(text: str, payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Любая цифра в письме должна присутствовать во входных данных."""
    known = set()
    for value in _flatten(payload):
        known.update(re.findall(r"\d+", value))
    issues = []
    for num in _numbers(text or ""):
        digits = re.findall(r"\d+", num)
        if digits and not any(d in known for d in digits):
            issues.append({"level": "error", "code": "invented_fact",
                           "message": f"Число «{num.strip()}» отсутствует во входных данных — "
                                      "уберите или подставьте плейсхолдер"})
    return issues


def _flatten(payload: Any) -> List[str]:
    out: List[str] = []
    if isinstance(payload, dict):
        for v in payload.values():
            out.extend(_flatten(v))
    elif isinstance(payload, list):
        for v in payload:
            out.extend(_flatten(v))
    elif payload is not None:
        out.append(str(payload))
    return out


def check_body_length(text: str, variant_key: str) -> List[Dict[str, Any]]:
    limits = {"short": MAX_BODY_SHORT, "medium": MAX_BODY_MEDIUM, "soft": MAX_BODY_SOFT}
    limit = limits.get(variant_key, MAX_BODY_MEDIUM)
    issues = []
    if len(text) > limit:
        issues.append({"level": "warn", "code": "body_long",
                       "message": f"Письмо длиннее {limit} символов для варианта «{variant_key}»"})
    if len(text) < 120:
        issues.append({"level": "warn", "code": "body_short",
                       "message": "Письмо короче 120 символов — добавьте суть предложения"})
    return issues


def generate_all(payload: Dict[str, Any]) -> Dict[str, Any]:
    values = collect_values(payload)
    variants = [render(key, values) for key in ("short", "medium", "soft")]
    for v in variants:
        full = v["subject"] + "\n" + v["body"]
        v["issues"] = (
            check_cta(values["cta"])
            + check_stop_phrases(full, values["cta"])
            + check_invented_facts(full, payload)
            + check_body_length(v["body"], v["variant"])
        )
        v["ok"] = not any(i["level"] == "error" for i in v["issues"])
    return {
        "version": VERSION,
        "input_fields": values,
        "variants": variants,
        "placeholders": sorted({p for v in variants for p in v["placeholders"]}),
        "cta_issues": check_cta(values["cta"]),
        "ok": all(v["ok"] for v in variants),
    }


def run_check(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Настоящая проверка: разбор входа, сборка писем, прогон всех проверок."""
    result = generate_all(payload)
    errors = [i for v in result["variants"] for i in v["issues"] if i["level"] == "error"]
    warns = [i for v in result["variants"] for i in v["issues"] if i["level"] == "warn"]
    result["summary"] = {
        "variants": len(result["variants"]),
        "errors": len(errors),
        "warnings": len(warns),
        "placeholders": len(result["placeholders"]),
        "verdict": "готово к отправке" if not errors else "нужны правки",
    }
    return result


def _demo_payload() -> Dict[str, Any]:
    return {
        "recipient": {"name": "Иван", "company": "Ромашка"},
        "sender": {"name": "Пётр", "company": "ТД-Нова"},
        "product": {"name": "лендинг под запуск", "value": "Делаем страницу за 5 дней"},
        "case": "Видел ваш профиль в Instagram",
        "cta": "Ответьте «да» — покажу один пример похожей страницы.",
    }


def _load_payload(path: str) -> Dict[str, Any]:
    if path == "-":
        return json.load(sys.stdin)
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def main(argv=None) -> int:
    import argparse
    p = argparse.ArgumentParser(prog="cold-email-writer",
                                description="Три варианта холодного письма на русском + проверка перед отправкой.")
    p.add_argument("--check", action="store_true", help="проверить черновик: CTA, стоп-фразы, цифры, длина")
    p.add_argument("--generate", action="store_true", help="собрать три варианта письма")
    p.add_argument("--input", help="JSON с полями письма (или - для stdin)")
    p.add_argument("--demo", action="store_true", help="демо-режим на тестовых данных")
    args = p.parse_args(argv)

    if args.demo and not args.input:
        payload = _demo_payload()
    elif args.input:
        payload = _load_payload(args.input)
    else:
        p.print_help()
        return 2

    result = run_check(payload)
    if args.generate and not args.check:
        result = {"version": result["version"], "variants": result["variants"],
                  "placeholders": result["placeholders"], "ok": result["ok"]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
