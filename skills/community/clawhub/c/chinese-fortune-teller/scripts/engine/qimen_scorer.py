"""
Maps kinqimen pan output to 0-100 energy scores per palace.
kinqimen uses short character names (e.g. '杜' not '杜門', '輔' not '天輔').
"""

# Palace → compass direction mapping (Luo Shu positions)
PALACE_DIRECTION = {
    "坎": "N",
    "坤": "SW",
    "震": "E",
    "巽": "SE",
    "中": "Center",
    "乾": "NW",
    "兌": "W",
    "艮": "NE",
    "離": "S",
}

# Compass abbreviation → full Chinese direction name (used in AI prompts)
DIRECTION_FULL_ZH = {
    "N": "正北方",
    "S": "正南方",
    "E": "正東方",
    "W": "正西方",
    "NE": "東北方",
    "NW": "西北方",
    "SE": "東南方",
    "SW": "西南方",
    "Center": "中央",
}

# Door (門) auspiciousness — short names from kinqimen
DOOR_SCORE: dict[str, int] = {
    "生": +30,
    "開": +25,
    "休": +20,
    "景": +5,
    "杜": -5,
    "傷": -15,
    "驚": -20,
    "死": -30,
}

DOOR_FULL: dict[str, str] = {
    "生": "生門", "開": "開門", "休": "休門", "景": "景門",
    "杜": "杜門", "傷": "傷門", "驚": "驚門", "死": "死門",
}

# Heavenly stem (天干) scores in sky pan
STEM_SCORE: dict[str, int] = {
    "戊": +15,
    "己": +10,
    "庚": -10,
    "辛": -15,
    "壬": +5,
    "癸": +5,
    "丁": +20,
    "丙": +15,
    "乙": +10,
}

# Star (星) short names
STAR_SCORE: dict[str, int] = {
    "輔": +20,   # 天輔
    "英": +15,   # 天英
    "心": +15,   # 天心
    "任": +10,   # 天任
    "沖": +5,    # 天沖
    "衝": +5,    # 天衝 (variant returned by the engine)
    "柱": -5,    # 天柱
    "蓬": -10,   # 天蓬
    "芮": -20,   # 天芮
    "禽": 0,     # 天禽
}

STAR_FULL: dict[str, str] = {
    "輔": "天輔", "英": "天英", "心": "天心", "任": "天任", "沖": "天沖",
    "柱": "天柱", "蓬": "天蓬", "芮": "天芮", "禽": "天禽", "衝": "天衝",
}

# God (神) short names
GOD_SCORE: dict[str, int] = {
    "符": +20,   # 值符
    "值": +20,   # 值符 (variant returned by the engine)
    "天": +15,   # 九天
    "陰": +10,   # 太陰
    "合": +10,   # 六合
    "地": +5,    # 九地
    "蛇": -5,    # 螣蛇
    "騰": -5,    # 騰蛇 (variant returned by the engine)
    "虎": -15,   # 白虎
    "白": -15,   # 白虎 (variant returned by the engine)
    "玄": -20,   # 玄武
    "雀": -10,   # 朱雀
}

GOD_FULL: dict[str, str] = {
    "符": "值符", "值": "值符", "天": "九天", "陰": "太陰", "合": "六合", "地": "九地",
    "蛇": "螣蛇", "騰": "騰蛇", "虎": "白虎", "白": "白虎", "玄": "玄武", "雀": "朱雀",
}


def compute_energy_scores(pan_data: dict) -> list[dict]:
    """Compute 0-100 energy scores per palace from kinqimen pan output."""
    scores = []

    sky_pan = pan_data.get("天盤", {})
    doors = pan_data.get("門", {})
    stars = pan_data.get("星", {})
    gods = pan_data.get("神", {})
    patterns = pan_data.get("格局", {})

    for palace, direction in PALACE_DIRECTION.items():
        base = 50

        door_short = doors.get(palace)
        base += DOOR_SCORE.get(door_short, 0)

        sky_stem = sky_pan.get(palace)
        base += STEM_SCORE.get(sky_stem, 0)

        star_short = stars.get(palace)
        base += STAR_SCORE.get(star_short, 0)

        god_short = gods.get(palace)
        base += GOD_SCORE.get(god_short, 0)

        score = max(0, min(100, base))
        scores.append({
            "palace": palace,
            "direction": direction,
            "score": score,
            "auspicious": score >= 50,
            "door": DOOR_FULL.get(door_short, door_short),
            "star": STAR_FULL.get(star_short, star_short),
            "god": GOD_FULL.get(god_short, god_short),
            "patterns": patterns.get(palace, []),
            "raw": {
                "sky_stem": sky_stem,
                "door": door_short,
                "star": star_short,
                "god": god_short,
            }
        })

    return scores
