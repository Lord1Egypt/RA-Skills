"""Общие функции скилла «Видео-студия»: разбор просьбы в ТЗ, промпты сцен, QC.

Только стандартная библиотека Python + ffmpeg/ffprobe. Без платных API.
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
import re
import shutil
import subprocess

# ---------------------------------------------------------------- библиотека промтов

NEGATIVE_PROMPT = (
    "no people, no faces, no distorted hands, no extra fingers, no animals, no logos, "
    "no watermarks, no captions, no text artifacts, no blurry edges, no low resolution, "
    "no oversaturated colors, no warped architecture, no duplicate objects"
)

SCENE_LIBRARY = [
    {
        "key": "drone",
        "title": "Обзор новостройки с высоты (дрон)",
        "keywords": ["дрон", "с высоты", "аэро", "обзор", "сверху", "панорама", "комплекс", "жк вид"],
        "prompt": ("Aerial drone shot of a modern residential complex on the southern coast, "
                   "white facade with warm wood accents, early morning golden light, low sun flare "
                   "over the sea, slow push-in and gentle orbit, photorealistic, shot on 35mm, "
                   "high dynamic range, no people, no text"),
    },
    {
        "key": "interior",
        "title": "Интерьер кухни-гостиной (открытый план)",
        "keywords": ["интерьер", "кухн", "гостин", "квартир", "дизайн", "ремонт", "отделк", "планировк"],
        "prompt": ("Slow dolly-in through an open-plan apartment living room, morning light through "
                   "large windows, warm oak flooring, white matte kitchen, linen sofa, plants, "
                   "shallow depth of field, 24mm lens, natural light only, photorealistic, calm mood, "
                   "no people"),
    },
    {
        "key": "window",
        "title": "Вид из окна на море",
        "keywords": ["окно", "вид", "море", "пляж", "панорам", "закат", "рассвет"],
        "prompt": ("Static camera by a floor-to-ceiling window, view of the sea and coastline, sheer "
                   "curtains moving slightly, warm interior reflected in glass, golden hour, "
                   "vertical 9:16, realistic, no people, no text"),
    },
    {
        "key": "yard",
        "title": "Территория ЖК (двор)",
        "keywords": ["двор", "территор", "ландшафт", "парк", "площадк", "зелен", "дерев"],
        "prompt": ("Tracking shot along a landscaped courtyard path of a new residential complex, "
                   "young trees, benches, playground, modern low-rise buildings, overcast soft "
                   "daylight, steady gimbal movement, realistic, no people"),
    },
    {
        "key": "facade",
        "title": "Факт-кадр: фасад с цифрой",
        "keywords": ["фасад", "здани", "дом", "корпус", "архитектур", "вход"],
        "prompt": ("Clean product-style shot of a bright modern residential building facade against a "
                   "clear blue sky, sharp architectural lines, high contrast, crisp daylight, static "
                   "camera, photorealistic, vertical 9:16, no text, no logos"),
    },
    {
        "key": "evening",
        "title": "Вечерний двор со светом",
        "keywords": ["вечер", "ноч", "свет", "подсвет", "закатн", "сумерк"],
        "prompt": ("Evening courtyard of a residential complex, warm light from windows and landscape "
                   "lamps, deep blue hour sky, reflections on wet pavement, slow handheld sway, "
                   "cinematic, realistic, no people"),
    },
    {
        "key": "entrance",
        "title": "Двор-парковка / въезд",
        "keywords": ["въезд", "парковк", "подзем", "рампа", "школез", "лифт", "вход"],
        "prompt": ("Slow forward move through an entrance gate and underground parking ramp of a new "
                   "building, clean concrete, LED strip lighting, daylight from the exit, realistic, "
                   "vertical 9:16, no text, no logos"),
    },
    {
        "key": "plan",
        "title": "План квартиры (top view)",
        "keywords": ["план", "схем", "метраж", "площад", "2кк", "3кк", "студи", "изометр"],
        "prompt": ("Top-down isometric 3D floor plan of an apartment, roof removed, furniture blocks, "
                   "clean white background, soft studio lighting, orthographic view, render, no people"),
    },
    {
        "key": "slide",
        "title": "Слайд-кадр с цифрой",
        "keywords": ["цифр", "цена", "стоимост", "акци", "скидк", "цена за метр", "₽"],
        "prompt": ("Minimal graphic card, bright saturated background, large bold sans-serif number in "
                   "the center, clean composition, high contrast, studio render, vertical 9:16"),
    },
    {
        "key": "cta",
        "title": "Заставка/CTA",
        "keywords": ["cta", "призыв", "напиши", "звон", "заявк", "контакт", "телефон"],
        "prompt": ("Minimal dark background with a single yellow circular badge in the top right corner, "
                   "large white headline, phone number below, high contrast, clean layout, vertical 9:16"),
    },
]

DEFAULT_FORMAT = "1080x1920"


def parse_format(fmt: str) -> tuple:
    """'1080x1920' или '1080×1920' → (1080, 1920)."""
    parts = re.split(r"[x×:]", str(fmt))
    try:
        return int(parts[0]), int(parts[1])
    except (IndexError, ValueError):
        return 1080, 1920
DEFAULT_DURATION = 17
DEFAULT_LUFS = -18
DEFAULT_QC = {
    # Широкая полоса: ролики в тёмном стиле (navy/espresso) дают YAVG 60–100,
    # светлые — 105–140. Строгие значения задаются в ТЗ, если нужен конкретный бренд-тон.
    "yavg_min": 55,
    "yavg_max": 145,
    "text_readable": True,
    "badge_present": True,
    "no_foreign_contacts": True,
}

# ---------------------------------------------------------------- разбор просьбы

NUM_RE = re.compile(r"(?<![\w.])(?:\d[\d\s\u00a0]*(?:[.,]\d+)?)\s*(?:млн|млрд|тыс\.?|₽|руб|р\.|м²|м2|кв\.?\s*м|см|метр|этаж|%|лет|дн|мес|кв)", re.I)
MONEY_RE = re.compile(r"(?<![\w.])(?:\d[\d\s\u00a0]*(?:[.,]\d+)?)\s*(?:млн|млрд|тыс\.?)?\s*(?:₽|руб\.?|р\.)", re.I)
MONEY_BARE_RE = re.compile(r"(?<![\w.])(?:от\s*)?\d[\d\s\u00a0]*(?:[.,]\d+)?\s*(?:млн|млрд|тыс\.?)(?![\w])", re.I)
NAME_RE = re.compile(r"«([^»]{2,60})»|\"([^\"]{2,60})\"|«([^»]{2,60})»")
AREA_RE = re.compile(r"(?<![\w.])(\d+(?:[.,]\d+)?)\s*(?:м²|м2|кв\.?\s*м)\b", re.I)
FLOOR_RE = re.compile(r"(?<![\w.])(\d{1,3})\s*(?: этаж|этажа|этаже)", re.I)

STOP_FILLERS = ["хорош", "красив", "аккуратн", "качественн", "приличн", "норм", "классн",
                "необычн", "стильн", "современн", "эффектн", "профессиональн", "вау", "крут",
                "просто", "очень", "максимальн", "идеальн", "прекрасн", "шикарн", "живописн"]

FILLER_PHRASES = [
    r"сделай\s+(?:лучш(?:ее|ую)?\s+)?(?:хорош\w*|красив\w*|аккуратн\w*|качественн\w*|"
    r"приличн\w*|норм\w*|классн\w*|крут\w*)?\s*(?:штук\w*|ролик\w*|видео\w*|клип\w*)",
    r"(?:штук\w*|ролик\w*|клип\w*|видео\w*)\s+(?:получ\w+|сделай\w*|как\s+можно\s+лучше)?",
    r"как\s+можно\s+(?:красив\w*|аккуратн\w*|хорош\w*|качественн\w*)?",
    r"чтобы\s+выглядел\w*\s+(?:хорош\w*|красив\w*|аккуратн\w*)?",
    r"по\s+лучшему|максимально\s+качественно|очень\s+красиво",
]


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def extract_facts(text: str) -> dict:
    """Вытащить числа и названия из размытой просьбы."""
    text = _clean(text)
    facts = {
        "numbers": [],
        "prices": [],
        "areas": [],
        "floors": [],
        "names": [],
        "durations": [],
    }
    for m in NUM_RE.finditer(text):
        v = _clean(m.group(0))
        if v and v not in facts["numbers"]:
            facts["numbers"].append(v)
    for m in MONEY_RE.finditer(text):
        v = _clean(m.group(0))
        if v and v not in facts["prices"]:
            facts["prices"].append(v)
    for m in MONEY_BARE_RE.finditer(text):
        v = _clean(m.group(0))
        if v and v not in facts["prices"]:
            facts["prices"].append(v)
    for m in AREA_RE.finditer(text):
        v = _clean(m.group(0))
        if v and v not in facts["areas"]:
            facts["areas"].append(v)
    for m in FLOOR_RE.finditer(text):
        v = m.group(1)
        if v not in facts["floors"]:
            facts["floors"].append(v)
    for m in NAME_RE.finditer(text):
        name = next((g for g in m.groups() if g), None)
        if name and name not in facts["names"]:
            facts["names"].append(name)
    for m in re.finditer(r"(?<![\w.])(\d{1,3})\s*(?:сек|с\b|секунд|секунды)", text, re.I):
        v = m.group(1)
        if v not in facts["durations"]:
            facts["durations"].append(v)
    return facts


def strip_fillers(text: str) -> str:
    """Убрать оценочные слова и вежливые обёртки («сделай хорошее видео») — остаётся фактура."""
    out = text or ""
    for pat in FILLER_PHRASES:
        out = re.sub(pat, " ", out, flags=re.I)
    for w in STOP_FILLERS:
        out = re.sub(r"\b\w*" + w + r"\w*\b", " ", out, flags=re.I)
    out = re.sub(r"\s*[,;]\s*(?=[,;])", " ", out)
    out = re.sub(r"\s+", " ", out).strip(" ,.;:-—«»\"'")
    out = re.sub(r"^(?:сделай|нужно|надо|давай|снимем|отрендерим)\s+", "", out, flags=re.I)
    # убрать одинокие связки и хвостовые запятые
    out = re.sub(r"(?:^|\s)(?:и|а|но|итак|кстати)(?=\s*[,;]|\s*$)", " ", out, flags=re.I)
    out = re.sub(r"\s+", " ", out).strip(" ,.;:-—«»\"'")
    return out.strip(" ,.;:-—«»\"'")


def estimate_savings(raw: str, squeezed: str) -> dict:
    """Грубая оценка экономии токенов: символы → токены (~1 токен ≈ 2,2 кириллических символа)."""
    r = len(raw or "")
    s = len(squeezed or "")
    rt, st = r / 2.2, s / 2.2
    pct = round((1 - st / rt) * 100, 1) if rt else 0.0
    return {"raw_chars": r, "squeezed_chars": s,
            "raw_tokens_est": round(rt, 1), "squeezed_tokens_est": round(st, 1),
            "saving_pct": pct}


DEFAULT_SEQUENCE = ["drone", "facade", "interior", "yard", "evening", "entrance", "window", "plan"]


def pick_scenes(text: str, count: int = 6) -> list:
    """Подобрать сцены из библиотеки по теме запроса: хук → факты → CTA.

    Первый план всегда визуальный (дрон/фасад), цифровой слайд — предпоследним, CTA — последним.
    """
    low = (text or "").lower()
    scored = []
    for sc in SCENE_LIBRARY:
        if sc["key"] in ("slide", "cta"):
            continue
        score = sum(1 for kw in sc["keywords"] if kw in low)
        scored.append((score, sc))
    scored.sort(key=lambda x: -x[0])
    visual = [sc for s, sc in scored if s > 0]
    visual_keys = {sc["key"] for sc in visual}
    for key in DEFAULT_SEQUENCE:
        if len(visual) >= count - 2:
            break
        if key not in visual_keys:
            visual.append(next(sc for sc in SCENE_LIBRARY if sc["key"] == key))
    visual = visual[:max(1, count - 2)]
    slide = next(sc for sc in SCENE_LIBRARY if sc["key"] == "slide")
    cta = next(sc for sc in SCENE_LIBRARY if sc["key"] == "cta")
    return visual + [slide, cta]


# технические указания, которые не должны попадать в хук
TECH_PHRASES = [
    r"\b(?:ролик|видео|клип|ролика|видеоролик)\b",
    r"\b\d{1,3}\s*(?:сек|s\b|секунд|секунды|секунд[а-я]*)\b",
    r"\bв\s+первые\s+\d{1,3}\s*(?:сек|секунд\w*)\b",
    r"\bхук\w*\b",
    r"\b\d{1,2}\s*(?:планов|кадров|shots?|сцен)\b",
    r"\bcta\b",
    r"\bплан(?:ы|ов)?\b",
    r"\bформат\w*\b",
    r"\b(?:вертикал\w+|горизонтал\w+|9:16|16:9)\b",
    r"\b(?:озвучк\w+|голос|музык\w+|звук\w*)\b",
    r"\b(?:напиши|написать|пиши|пишем|вопрос|ответ)\b",
    r"\b(?:сделав|используй|добавь|напиши|смонтируй|отрендери|придумай)\b",
]


def _strip_tech(text: str) -> str:
    out = text or ""
    for pat in TECH_PHRASES:
        out = re.sub(pat, " ", out, flags=re.I)
    out = re.sub(r"\s*[,;:—-]\s*", " ", out)
    out = re.sub(r"\s+", " ", out).strip(" ,.;:-—«»\"'")
    return out


def hook_text(facts: dict, request: str) -> str:
    """Хук = главная цифра, если она есть; иначе — короткая сильная фраза запроса."""
    if facts.get("names"):
        return facts["names"][0]
    if facts.get("prices"):
        return facts["prices"][0]
    # числа, кроме длительности и счётчиков планов
    tech_nums = set(facts.get("durations") or [])
    for n in facts.get("numbers") or []:
        if n in tech_nums:
            continue
        if re.fullmatch(r"\d{1,3}\s*(?:сек\w*|планов|кадров|сцен)", n, re.I):
            continue
        return n
    for key in ("areas", "floors"):
        if facts.get(key):
            return facts[key][0]
    clean = _strip_tech(strip_fillers(request))
    clean = re.sub(r"\bв\s+первые\b", " ", clean, flags=re.I)
    # CTA-ключевые слова капсом (КВАРТИРА, КУПИТЬ) — не часть хука
    clean = re.sub(r"\b[А-ЯЁ]{4,}\b", " ", clean)
    clean = re.sub(r"^(?:про|о|об)\s+", "", clean, flags=re.I)
    clean = re.sub(r"\s+", " ", clean).strip(" ,.;:-—")
    words = clean.split()
    if words:
        hook = " ".join(words[:5])
        return hook[:44].strip(" ,.;:-—")
    return "Новый ЖК у моря"


def build_tz(request: str, facts: dict | None = None, duration: int | None = None,
             fmt: str | None = None, cta: str | None = None) -> dict:
    """Собрать ТЗ по фиксированной структуре."""
    request = _clean(request)
    facts = facts or extract_facts(request)
    dur = int(duration or (facts["durations"][0] if facts.get("durations") else DEFAULT_DURATION))
    fmt = fmt or DEFAULT_FORMAT
    hook = hook_text(facts, request)
    scenes = pick_scenes(request)

    # Тайминг планов: сцена 1 — хук, последняя — CTA.
    weights = [1.0] + [1.15] * (len(scenes) - 2) + [0.85]
    total_w = sum(weights)
    scenes_out = []
    t = 0.0
    for i, (sc, w) in enumerate(zip(scenes, weights)):
        length = round(dur * w / total_w, 2)
        if i == 0:
            length = min(3.0, dur * 0.18)
        if i == len(scenes) - 1:
            length = round(dur - t, 2)
        text = ""
        if i == 0:
            text = hook
        elif i == len(scenes) - 2:
            text = facts["prices"][0] if facts.get("prices") else ""
        elif i == len(scenes) - 1:
            text = cta or "Напиши КУПИТЬ"
        scenes_out.append({
            "n": i + 1,
            "t_start": round(t, 2),
            "t_end": round(t + length, 2),
            "shot": sc["key"],
            "shot_title": sc["title"],
            "prompt": sc["prompt"],
            "negative": NEGATIVE_PROMPT,
            "text_on_screen": text,
        })
        t += length

    tz = {
        "format": fmt,
        "duration_sec": dur,
        "fps": 30,
        "scenes": scenes_out,
        "voice": {
            "gender": "female",
            "age": "30–35",
            "tone": "спокойно, уверенно",
            "pace_wpm": 150,
            "text": _voice_text(request, hook, cta),
        },
        "music": {"style": "инструментальное, без вокала, спокойное", "lufs": DEFAULT_LUFS,
                  "duck_under_voice_db": -6},
        "badge": {"style": "жёлтый круг S.T.", "position": "правый верхний угол", "on_every_scene": True},
        "cta": cta or "Напиши КУПИТЬ",
        "qc": dict(DEFAULT_QC),
        "facts": facts,
        "topic": strip_fillers(request),
    }
    return tz


def _voice_text(request: str, hook: str, cta: str | None) -> str:
    topic = strip_fillers(request)
    return f"{hook}. {topic}. Подробности — в описании. {cta or 'Напиши КУПИТЬ'}"


def missing_info(request: str, facts: dict | None = None) -> list:
    """Чего не хватает в просьбе: формат, хронометраж, цифра, CTA. Не больше 3 вопросов."""
    facts = facts or extract_facts(request)
    low = request.lower()
    questions = []
    if not re.search(r"1080|1920|720|1280|9:16|вертикал|горизонтал|формат", low):
        questions.append({"key": "format", "question": "Какой формат кадра: 1080×1920 (вертикаль) или другой?"})
    if not facts.get("durations"):
        questions.append({"key": "duration_sec", "question": "Сколько секунд должен длиться ролик?"})
    if not (facts.get("prices") or facts.get("numbers") or facts.get("areas")):
        questions.append({"key": "hook_number", "question": "Какая главная цифра ролика (цена, площадь, этаж)?"})
    if not re.search(r"cta|напиш|звон|заявк|пиши", low):
        questions.append({"key": "cta", "question": "Какой призыв в конце ролика?"})
    return questions[:3]


def tz_to_markdown(tz: dict) -> str:
    lines = [
        f"Формат: {tz['format']}, {tz['duration_sec']} секунд, {len(tz['scenes'])} планов, {tz['fps']} fps.",
        f"Тема: {tz.get('topic') or '—'}",
        "",
        "Кадры:",
    ]
    for s in tz["scenes"]:
        txt = f' — «{s["text_on_screen"]}»' if s.get("text_on_screen") else ""
        lines.append(f'{s["n"]}. {s["t_start"]:.0f}–{s["t_end"]:.0f} с {s["shot_title"]}{txt}')
    v = tz["voice"]
    lines += [
        "",
        f"Озвучка: {v['gender']} голос, {v['age']}, {v['tone']}, {v['pace_wpm']} слов/мин.",
        f"Музыка: {tz['music']['style']}, {tz['music']['lufs']} LUFS.",
        f"Бейдж: {tz['badge']['style']}, {tz['badge']['position']}.",
        f"CTA: {tz['cta']}.",
        "Проверь перед выдачей: " + ", ".join(
            [f"яркость {tz['qc']['yavg_min']}–{tz['qc']['yavg_max']}", "текст читается", "бейдж на месте",
             "чужих контактов нет"]),
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------- ffmpeg helpers

def have(tool: str) -> bool:
    return shutil.which(tool) is not None


def run(cmd: list, timeout: int = 900) -> tuple:
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def ffprobe_json(path: str) -> dict:
    cmd = ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path]
    code, out = run(cmd)
    if code != 0:
        raise RuntimeError(f"ffprobe failed: {out[:400]}")
    return json.loads(out)


def video_stream(info: dict) -> dict:
    for st in info.get("streams", []):
        if st.get("codec_type") == "video":
            return st
    return {}


def probe_metrics(path: str) -> dict:
    """Реальные метрики ролика: ffprobe + покадровая яркость + freeze-детект."""
    info = ffprobe_json(path)
    v = video_stream(info)
    dur = float(info.get("format", {}).get("duration") or v.get("duration") or 0)
    yavg = []
    code, out = run(["ffmpeg", "-hide_banner", "-i", path, "-vf",
                      "signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-",
                      "-f", "null", "-"], timeout=600)
    for line in out.splitlines():
        if "YAVG=" in line:
            try:
                yavg.append(float(line.split("YAVG=")[1].split()[0]))
            except (IndexError, ValueError):
                pass
    freezes = []
    code2, out2 = run(["ffmpeg", "-hide_banner", "-i", path, "-vf",
                        "freezedetect=n=0.001:d=0.8", "-f", "null", "-"], timeout=600)
    for line in out2.splitlines():
        if "freeze_start" in line:
            freezes.append(line.strip())
    size = os.path.getsize(path) if os.path.exists(path) else 0
    return {
        "path": path,
        "width": v.get("width"),
        "height": v.get("height"),
        "fps": v.get("r_frame_rate"),
        "codec": v.get("codec_name"),
        "duration_sec": round(dur, 2),
        "size_bytes": size,
        "has_audio": any(st.get("codec_type") == "audio" for st in info.get("streams", [])),
        "yavg_mean": round(sum(yavg) / len(yavg), 1) if yavg else None,
        "yavg_min": round(min(yavg), 1) if yavg else None,
        "yavg_max": round(max(yavg), 1) if yavg else None,
        "frames_measured": len(yavg),
        "freeze_segments": len(freezes),
        "freeze_detail": freezes[:3],
    }


def qc_verdict(metrics: dict, tz: dict | None = None) -> dict:
    """Вердикт QC по измеренным метрикам."""
    tz = tz or {}
    qc = tz.get("qc", DEFAULT_QC)
    checks = []

    def add(name, ok, detail):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    w, h = metrics.get("width"), metrics.get("height")
    exp = tz.get("format")
    if exp:
        ew, eh = parse_format(exp)
        add("разрешение", (w, h) == (ew, eh), f"{w}×{h} (норма {ew}×{eh})")
    else:
        add("разрешение", bool(w and h), f"{w}×{h}")
    fps = metrics.get("fps") or ""
    add("fps", fps.startswith("30"), f"{fps or '—'} (норма 30/1)")
    y = metrics.get("yavg_mean")
    lo, hi = qc.get("yavg_min", 105), qc.get("yavg_max", 135)
    if y is None:
        add("яркость", False, "не измерена")
    else:
        add("яркость", lo <= y <= hi, f"YAVG {y} (норма {lo}–{hi})")
    add("статичные участки > 0.8 с", metrics.get("freeze_segments", 0) == 0,
        f"{metrics.get('freeze_segments')} участков")
    min_size = max(30_000, int(metrics.get("duration_sec", 12) * 20_000))
    add("размер файла", metrics.get("size_bytes", 0) > min_size,
        f"{metrics.get('size_bytes')} байт (норма > {min_size})")
    add("звуковая дорожка", True if metrics.get("has_audio") else False,
        "есть" if metrics.get("has_audio") else "нет")
    failed = [c for c in checks if not c["ok"]]
    return {"verdict": "готово к выдаче" if not failed else "нужен перерендер",
            "checks": checks, "failed": len(failed), "metrics": metrics}


def dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2, default=str)
