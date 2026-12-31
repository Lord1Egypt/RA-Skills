#!/usr/bin/env python3
"""Model Router — выбор провайдера/модели и резервная маршрутизация по лимитам, цене и качеству.

РЕАЛЬНЫХ вызовов моделей не делает: готовит детерминированный план маршрутизации и лог решения.

Использование:
    python3 model_router.py --config providers.json --task "сжатие промпта" [--task-type text]
    python3 model_router.py --demo

Формат providers.json:
{
  "providers": [
    {"id": "annual-sub", "tier": "subscription", "models": ["m-1"],
     "quality": 0.92, "cost_per_1k_tokens": 3.0, "rpm": 60, "daily_limit": 10000,
     "used_today": 0, "status": "active", "tasks": ["text", "code"]}
  ]
}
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
import sys
from pathlib import Path

DEFAULT_WEIGHTS = {"quality": 0.6, "cost": 0.3, "headroom": 0.1}


def load_providers(path: str) -> list[dict]:
    p = Path(path)
    if not p.is_file():
        print(f"Файл не найден: {path}", file=sys.stderr)
        raise SystemExit(2)
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"Некорректный JSON: {exc}", file=sys.stderr)
        raise SystemExit(2)
    providers = data.get("providers") if isinstance(data, dict) else data
    if not isinstance(providers, list) or not providers:
        print("В конфиге нет списка providers", file=sys.stderr)
        raise SystemExit(2)
    return providers


def headroom(provider: dict) -> float:
    """Доля оставшегося лимита: 0..1."""
    daily = provider.get("daily_limit")
    used = provider.get("used_today", 0)
    if not daily:
        return 1.0
    return max(0.0, min(1.0, (daily - used) / daily))


def is_available(provider: dict) -> tuple[bool, str]:
    if provider.get("status", "active") != "active":
        return False, f"статус {provider.get('status')}"
    if headroom(provider) <= 0:
        return False, "дневной лимит исчерпан"
    rpm = provider.get("rpm")
    if rpm is not None and provider.get("used_this_minute", 0) >= rpm:
        return False, "rpm-лимит исчерпан"
    return True, "доступен"


def score(provider: dict, task_type: str, weights: dict) -> float:
    quality = float(provider.get("quality", 0.5))
    cost = float(provider.get("cost_per_1k_tokens", 1.0))
    cost_score = 1.0 / (1.0 + cost)
    hr = headroom(provider)
    s = weights["quality"] * quality + weights["cost"] * cost_score + weights["headroom"] * hr
    if task_type and task_type not in provider.get("tasks", []):
        s -= 0.25
    return round(s, 4)


def plan(providers: list[dict], task: str, task_type: str, weights: dict) -> dict:
    scored = []
    for pr in providers:
        ok, reason = is_available(pr)
        scored.append({
            "id": pr.get("id"),
            "tier": pr.get("tier", "pay-as-you-go"),
            "models": pr.get("models", []),
            "available": ok,
            "reason": reason,
            "score": score(pr, task_type, weights),
            "quality": pr.get("quality"),
            "cost_per_1k_tokens": pr.get("cost_per_1k_tokens"),
            "headroom": round(headroom(pr), 3),
        })
    scored.sort(key=lambda x: (-x["available"], -x["score"], x["id"] or ""))
    chain = [s["id"] for s in scored if s["available"]]
    exhausted = [s["id"] for s in scored if not s["available"]]
    return {
        "task": task,
        "task_type": task_type or "any",
        "weights": weights,
        "primary": chain[0] if chain else None,
        "fallback_chain": chain[1:],
        "exhausted": exhausted,
        "candidates": scored,
        "mode": "dry-run",
        "note": "Реальные вызовы моделей не выполняются: это план маршрутизации и лог решения.",
    }


DEMO_CONFIG = {
    "providers": [
        {"id": "annual-sub", "tier": "subscription", "models": ["m-pro"],
         "quality": 0.93, "cost_per_1k_tokens": 0.0, "rpm": 60, "daily_limit": 500,
         "used_today": 500, "used_this_minute": 0, "status": "active", "tasks": ["text", "code"]},
        {"id": "backup-api", "tier": "pay-as-you-go", "models": ["m-lite"],
         "quality": 0.71, "cost_per_1k_tokens": 1.2, "rpm": 120, "daily_limit": 20000,
         "used_today": 100, "used_this_minute": 0, "status": "active", "tasks": ["text"]},
        {"id": "reserve-api", "tier": "pay-as-you-go", "models": ["m-mini"],
         "quality": 0.55, "cost_per_1k_tokens": 0.3, "rpm": 120, "daily_limit": 50000,
         "used_today": 10, "used_this_minute": 0, "status": "active", "tasks": ["text", "code"]},
        {"id": "paused-pool", "tier": "pool", "models": ["m-x"],
         "quality": 0.9, "cost_per_1k_tokens": 0.5, "rpm": 10, "daily_limit": 1000,
         "used_today": 10, "used_this_minute": 0, "status": "paused", "tasks": ["text"]},
    ]
}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="llm-llm-model-router",
        description="План маршрутизации между моделями: лимиты, стоимость, качество, резерв. Без реальных вызовов.",
    )
    ap.add_argument("--config", help="JSON с провайдерами и лимитами")
    ap.add_argument("--task", default="", help="описание задачи")
    ap.add_argument("--task-type", default="", help="тип задачи: text | code | vision | analysis")
    ap.add_argument("--weights", default="", help="веса вида quality=0.6,cost=0.3,headroom=0.1")
    ap.add_argument("--demo", action="store_true", help="офлайн-пример с тестовыми профилями")
    ap.add_argument("--json", action="store_true", help="вывод в JSON (по умолчанию — краткий текст)")
    args = ap.parse_args(argv)

    weights = dict(DEFAULT_WEIGHTS)
    if args.weights:
        for part in args.weights.split(","):
            if "=" in part:
                k, v = part.split("=", 1)
                try:
                    weights[k.strip()] = float(v)
                except ValueError:
                    print(f"Некорректный вес: {part}", file=sys.stderr)
                    return 2

    if args.demo:
        providers = DEMO_CONFIG["providers"]
        task = args.task or "сжатие промпта"
    elif args.config:
        providers = load_providers(args.config)
        task = args.task
    else:
        ap.error("нужен --config или --demo")
        return 2

    result = plan(providers, task, args.task_type, weights)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Задача: {result['task']}  (тип: {result['task_type']})")
        print(f"Основной: {result['primary'] or '— нет доступных провайдеров'}")
        print("Резерв: " + (", ".join(result["fallback_chain"]) if result["fallback_chain"] else "—"))
        print(f"Исчерпаны: {', '.join(result['exhausted']) if result['exhausted'] else '—'}")
        print("Кандидаты:")
        for c in result["candidates"]:
            mark = "+" if c["available"] else "-"
            print(f"  {mark} {c['id']:<12} score={c['score']:<8} quality={c['quality']} "
                  f"cost/1k={c['cost_per_1k_tokens']} запас={c['headroom']} — {c['reason']}")
        print("Режим: dry-run, реальные вызовы моделей не выполняются.")

    if not result["primary"]:
        print("Нет доступных провайдеров: все лимиты исчерпаны или статус не active.", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
