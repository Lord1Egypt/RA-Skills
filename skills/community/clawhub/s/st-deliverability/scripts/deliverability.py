#!/usr/bin/env python3
"""deliverability — офлайн-аудит почтовой доставляемости: SPF, DKIM, DMARC, риск баунса.

Работает без сети: разбирает текстовые DNS-записи и конфигурацию отправки,
оценивает по шкале 0–100, выводит план исправлений. Только стандартная библиотека.
"""
from __future__ import annotations
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))

import argparse
import json
import re
from dataclasses import dataclass, field, asdict
from pathlib import Path

MAX_PERMISSIONS = 10
MAX_LOOKUPS = 10


@dataclass
class Issue:
    severity: str          # critical | high | medium | low
    code: str
    message: str
    fix: str


@dataclass
class Report:
    score: int
    grade: str
    spf: dict = field(default_factory=dict)
    dkim: dict = field(default_factory=dict)
    dmarc: dict = field(default_factory=dict)
    bounce_risk: dict = field(default_factory=dict)
    issues: list = field(default_factory=list)

    def add(self, severity, code, message, fix):
        self.issues.append(Issue(severity, code, message, fix).__dict__)

    def to_text(self) -> str:
        lines = [f"Оценка доставляемости: {self.score}/100 ({self.grade})", ""]
        lines.append("SPF:")
        lines.append(f"  запись: {self.spf.get('record', '—') or '—'}")
        lines.append(f"  all: {self.spf.get('all_mechanism', '—')}  include: {self.spf.get('includes', 0)}  "
                     f"ip4: {self.spf.get('ip4', 0)}  ip6: {self.spf.get('ip6', 0)}  "
                     f"lookup: {self.spf.get('lookups', 0)}  +all: {'да' if self.spf.get('plus_all') else 'нет'}")
        lines.append("DKIM:")
        lines.append(f"  селектор: {self.dkim.get('selector', '—') or '—'}  ключ: {self.dkim.get('key_type', '—')}")
        lines.append(f"  длина ключа: {self.dkim.get('key_bits', 0)} бит  align: {self.dkim.get('alignment', '—')}")
        lines.append("DMARC:")
        lines.append(f"  запись: {self.dmarc.get('record', '—') or '—'}")
        lines.append(f"  p={self.dmarc.get('p', '—')}  sp={self.dmarc.get('sp', '—')}  "
                     f"adkim={self.dmarc.get('adkim', '—')}  aspf={self.dmarc.get('aspf', '—')}  "
                     f"pct={self.dmarc.get('pct', 100)}")
        lines.append("Риск баунса:")
        br = self.bounce_risk
        lines.append(f"  общий риск: {br.get('risk', '—')}  ({br.get('score', 0)}/100)")
        lines.append(f"  почтовых ящиков: {br.get('mailboxes', 0)}  hard-bounce: {br.get('hard_bounce_rate', 0)}%  "
                     f"soft: {br.get('soft_bounce_rate', 0)}%")
        lines.append(f"  list-unsubscribe: {'да' if br.get('list_unsubscribe') else 'нет'}  "
                     f"PTR: {'да' if br.get('ptr') else 'нет'}  "
                     f"подтверждающий отклик: {'да' if br.get('engagement_tracking') else 'нет'}")
        lines.append("")
        if self.issues:
            lines.append("Что чинить (по приоритету):")
            for i in self.issues:
                lines.append(f"  [{i['severity']}] {i['code']}: {i['message']}")
                lines.append(f"      фикс: {i['fix']}")
        else:
            lines.append("Критичных проблем не найдено.")
        return "\n".join(lines)


def parse_dns_records(text: str) -> dict:
    """Ищет TXT-записи SPF/DKIM/DMARC в тексте (ответы dig или конфиг)."""
    records = {"spf": "", "dkim": [], "dmarc": ""}
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        values = re.findall(r'"([^"]+)"', line)
        value = values[-1] if values else line
        low = value.lower()
        if low.startswith("v=spf1") and not records["spf"]:
            records["spf"] = value
        elif low.startswith("v=dmarc1") and not records["dmarc"]:
            records["dmarc"] = value
        elif low.startswith("v=dkim1") or ("k=rsa" in low and "p=" in low):
            m = re.search(r"([a-z0-9._-]+)\._domainkey", line, re.I)
            if m:
                value = f"{m.group(1)}._domainkey: {value}"
            records["dkim"].append(value)
    return records


def parse_spf(record: str, report: Report) -> dict:
    info = {"record": record, "all_mechanism": "—", "includes": 0, "ip4": 0, "ip6": 0,
            "lookups": 0, "plus_all": False, "present": bool(record)}
    if not record:
        report.add("critical", "SPF_MISSING", "SPF-запись не найдена: почта уходит без подтверждения домена",
                   "Добавьте TXT: v=spf1 ip4:... -all")
        return info
    low = record.lower()
    terms = [t for t in re.split(r"\s+", record.strip()) if t]
    info["all_mechanism"] = next((t for t in terms if t.lower().startswith("~all") or
                                  t.lower().startswith("-all") or t.lower().startswith("?all") or
                                  t.lower() == "+all"), "—")
    info["includes"] = sum(1 for t in terms if t.lower().startswith("include:"))
    info["ip4"] = sum(1 for t in terms if t.lower().startswith("ip4:"))
    info["ip6"] = sum(1 for t in terms if t.lower().startswith("ip6:"))
    lookups = info["includes"] + sum(1 for t in terms if t.lower().startswith(("a:", "mx:", "exists:", "redirect=")))
    info["lookups"] = lookups
    info["plus_all"] = "+all" in [t.lower() for t in terms]
    if "+all" in [t.lower() for t in terms]:
        report.add("critical", "SPF_PLUS_ALL", "SPF стоит на +all: любой сервер может слать от вашего домена",
                   "Замените +all на ~all (мягкая проверка) или -all (строгая)")
    if info["all_mechanism"] == "—":
        report.add("high", "SPF_NO_ALL", "В SPF нет механизма all: результат проверки не определён",
                   "Добавьте -all или ~all в конец записи")
    if lookups > MAX_LOOKUPS:
        report.add("high", "SPF_LOOKUPS", f"SPF: {lookups} DNS-запросов, лимит {MAX_LOOKUPS}",
                   "Сократите include:-цепочки, вынесите часть в один include")
    if not info["includes"] and not info["ip4"] and not info["ip6"]:
        report.add("high", "SPF_EMPTY", "SPF не перечисляет ни одного источника (ip4/ip6/include)",
                   "Добавьте ip4:/ip6: вашего провайдера или include: его SPF")
    return info


def parse_dkim(records: list, report: Report) -> dict:
    info = {"selector": "—", "key_type": "—", "key_bits": 0, "alignment": "—", "present": bool(records)}
    if not records:
        report.add("high", "DKIM_MISSING", "DKIM-запись не найдена: письма не подписываются",
                   "Добавьте селектор._domainkey с RSA-ключом и включите подпись у отправителя")
        return info
    rec = records[0]
    info["record"] = rec
    m = re.search(r"([A-Za-z0-9._-]+)\._domainkey", rec, re.I)
    if m:
        info["selector"] = m.group(1)
    info["record"] = rec
    if "k=rsa" in rec.lower():
        info["key_type"] = "rsa"
    elif "k=ed25519" in rec.lower():
        info["key_type"] = "ed25519"
    b = re.search(r"p=([A-Za-z0-9+/=]{20,})", rec)
    if b:
        info["key_bits"] = int(len(b.group(1)) * 6 / 1024) * 1024 or 1024
    info["alignment"] = "не указан (relaxed по умолчанию)"
    if info["key_bits"] and info["key_bits"] < 2048:
        report.add("medium", "DKIM_SHORT_KEY", f"DKIM-ключ короче 2048 бит ({info['key_bits']})",
                   "Перевыпустите RSA-ключ на 2048 бит")
    return info


def parse_dmarc(record: str, report: Report) -> dict:
    info = {"record": record, "p": "—", "sp": "—", "adkim": "—", "aspf": "—", "pct": 100, "present": bool(record)}
    if not record:
        report.add("critical", "DMARC_MISSING", "DMARC-политика не найдена: нет контроля над spoofing",
                   "Добавьте _dmarc с p=none на старте, затем p=quarantine и p=reject")
        return info
    for part in record.split(";"):
        part = part.strip()
        if not part or "=" not in part:
            continue
        k, v = part.split("=", 1)
        k, v = k.strip().lower(), v.strip()
        if k == "p":
            info["p"] = v
        elif k == "sp":
            info["sp"] = v
        elif k == "adkim":
            info["adkim"] = v
        elif k == "aspf":
            info["aspf"] = v
        elif k == "pct":
            try:
                info["pct"] = int(v)
            except ValueError:
                info["pct"] = 100
    if info["p"] == "none":
        report.add("medium", "DMARC_NONE", "DMARC p=none: политика только наблюдает, но не защищает",
                   "После прогрева переключите на p=quarantine, затем p=reject")
    if info["aspf"] in ("s", "strict"):
        report.add("medium", "DMARC_STRICT_ASPF", "aspf=s требует полного совпадения домена — ломает пересылку",
                   "Используйте aspf=r (relaxed) для массовой рассылки")
    if info["pct"] not in (0, 100):
        report.add("low", "DMARC_PCT", f"pct={info['pct']}: часть писем идёт без политики",
                   "Поднимите pct до 100 после накопления отчётов")
    if info["adkim"] == "s":
        report.add("medium", "DMARC_STRICT_ADKIM", "adkim=s требует точного совпадения DKIM-домена",
                   "Используйте adkim=r, если домен отправки отличается")
    return info


def bounce_risk(cfg: dict, report: Report) -> dict:
    mailboxes = int(cfg.get("mailboxes", 0) or 0)
    hard = float(cfg.get("hard_bounce_rate", 0) or 0)
    soft = float(cfg.get("soft_bounce_rate", 0) or 0)
    res = {"mailboxes": mailboxes, "hard_bounce_rate": hard, "soft_bounce_rate": soft,
           "list_unsubscribe": bool(cfg.get("list_unsubscribe")),
           "ptr": bool(cfg.get("ptr")), "engagement_tracking": bool(cfg.get("engagement_tracking"))}
    risk = 0
    if mailboxes > 10000:
        risk += 30
    elif mailboxes > 1000:
        risk += 18
    elif mailboxes > 100:
        risk += 8
    if hard > 3:
        risk += 30
    elif hard > 1:
        risk += 18
    elif hard > 0.5:
        risk += 8
    if soft > 10:
        risk += 20
    elif soft > 5:
        risk += 10
    if not res["ptr"]:
        risk += 15
    if not res["list_unsubscribe"]:
        risk += 12
    if not res["engagement_tracking"]:
        risk += 5
    risk = min(100, risk)
    res["score"] = risk
    res["risk"] = "высокий" if risk >= 55 else ("средний" if risk >= 25 else "низкий")
    if hard > 3:
        report.add("high", "BOUNCE_HARD", f"Жёсткий баунс {hard}% — выше порога 3%",
                   "Чистите базу: удаляйте несуществующие адреса, отключайте неактивных получателей")
    if mailboxes > 10000:
        report.add("medium", "BOUNCE_VOLUME", f"{mailboxes} почтовых ящиков: нужна прогревающая отправка",
                   "Начните с 50–200 писем в день и наращивайте объём")
    if not res["list_unsubscribe"]:
        report.add("high", "NO_LIST_UNSUBSCRIBE", "Нет list-unsubscribe: риск жалоб и блокировок",
                   "Добавьте List-Unsubscribe и List-Unsubscribe-Post: List-Unsubscribe=One-Click")
    if not res["ptr"]:
        report.add("medium", "NO_PTR", "Нет PTR для IP отправки: почта уходит через shared-серверы",
                   "Настройте PTR и прямую/обратную DNS-запись у провайдера")
    if not res["engagement_tracking"]:
        report.add("low", "NO_ENGAGEMENT", "Нет отслеживания вовлечённости: отписки не видны",
                   "Считайте opens/clicks и отключайте неактивные адреса")
    return res


def grade(score: int) -> str:
    if score >= 85:
        return "отлично"
    if score >= 70:
        return "хорошо"
    if score >= 50:
        return "средне"
    return "плохо"


def analyze(records_text: str = "", config: dict | None = None, dns: dict | None = None) -> Report:
    config = dict(config or {})
    if dns:
        records = dns
    else:
        records = parse_dns_records(records_text)
    report = Report(score=0, grade="")
    report.spf = parse_spf(records.get("spf", ""), report)
    report.dkim = parse_dkim(records.get("dkim", []), report)
    report.dmarc = parse_dmarc(records.get("dmarc", ""), report)
    report.bounce_risk = bounce_risk(config, report)
    score = 100
    penalty = {"critical": 30, "high": 15, "medium": 8, "low": 3}
    for issue in report.issues:
        score -= penalty.get(issue["severity"], 5)
    report.score = max(0, min(100, score))
    report.grade = grade(report.score)
    return report


DEMO_RECORDS = """example.com. IN TXT \"v=spf1 include:_spf.provider.example a:mx.example.net ip4:203.0.113.10 ~all\"
example.com. IN TXT \"v=dmarc1; p=none; sp=none; adkim=r; aspf=r; pct=100\"
default._domainkey.example.com. IN TXT \"v=DKIM1; k=rsa; p=MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8A\"\"

"""

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="deliverability",
        description="Офлайн-аудит SPF/DKIM/DMARC и риска баунса (без сети)",
    )
    ap.add_argument("--records", help="файл с DNS-ответами или конфигом SPF/DKIM/DMARC")
    ap.add_argument("--records-text", help="тот же текст прямо в аргументе")
    ap.add_argument("--mailboxes", type=int, default=0, help="количество почтовых ящиков в базе")
    ap.add_argument("--hard-bounce", type=float, default=0.0, help="жёсткий баунс, %%")
    ap.add_argument("--soft-bounce", type=float, default=0.0, help="мягкий баунс, %%")
    ap.add_argument("--list-unsubscribe", action="store_true", help="есть list-unsubscribe")
    ap.add_argument("--ptr", action="store_true", help="настроен PTR")
    ap.add_argument("--engagement-tracking", action="store_true", help="считается вовлечённость")
    ap.add_argument("--json", action="store_true", help="вывод в JSON")
    ap.add_argument("--demo", action="store_true", help="офлайн-пример")
    args = ap.parse_args(argv)

    if args.demo and not (args.records or args.records_text):
        text = DEMO_RECORDS
        cfg = {"mailboxes": 12000, "hard_bounce_rate": 4.2, "soft_bounce_rate": 12.0}
    else:
        text = args.records_text or ""
        if args.records:
            text = Path(args.records).read_text(encoding="utf-8")
        cfg = {"mailboxes": args.mailboxes, "hard_bounce_rate": args.hard_bounce,
               "soft_bounce_rate": args.soft_bounce, "list_unsubscribe": args.list_unsubscribe,
               "ptr": args.ptr, "engagement_tracking": args.engagement_tracking}

    report = analyze(text, cfg)
    if args.json:
        print(json.dumps(asdict(report), ensure_ascii=False, indent=2))
    else:
        print(report.to_text())
    return 1 if any(i["severity"] == "critical" for i in report.issues) else 0


if __name__ == "__main__":
    raise SystemExit(main())
