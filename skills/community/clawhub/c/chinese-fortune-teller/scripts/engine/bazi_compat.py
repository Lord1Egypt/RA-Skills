"""Deterministic Bazi compatibility scoring for the Galaxy match feature.

# ponytail: scores only the day pillar + day master element, not the full
# 4-pillar / Ten-Gods interaction matrix classical Bazi compatibility uses.
# Upgrade path: fold in year/month/hour pillar interactions if matches feel
# too shallow once there's real usage data.
"""

STEM_ELEMENT = {
    "甲": "Wood", "乙": "Wood",
    "丙": "Fire", "丁": "Fire",
    "戊": "Earth", "己": "Earth",
    "庚": "Metal", "辛": "Metal",
    "壬": "Water", "癸": "Water",
}

# Five-element generating cycle: key generates value (相生)
GENERATES = {"Wood": "Fire", "Fire": "Earth", "Earth": "Metal", "Metal": "Water", "Water": "Wood"}
# Five-element controlling cycle: key controls value (相克)
CONTROLS = {"Wood": "Earth", "Earth": "Water", "Water": "Fire", "Fire": "Metal", "Metal": "Wood"}

# 天干五合 (stem combinations) — unordered pairs; combine harmoniously even
# though several pairs are nominally in a controlling (相克) element relation
TIAN_GAN_HE = {frozenset(p) for p in [("甲", "己"), ("乙", "庚"), ("丙", "辛"), ("丁", "壬"), ("戊", "癸")]}

# 地支六合 (six combinations) — unordered pairs
LIU_HE = {frozenset(p) for p in [("子", "丑"), ("寅", "亥"), ("卯", "戌"), ("辰", "酉"), ("巳", "申"), ("午", "未")]}
# 地支六冲 (six clashes) — unordered pairs
LIU_CHONG = {frozenset(p) for p in [("子", "午"), ("丑", "未"), ("寅", "申"), ("卯", "酉"), ("辰", "戌"), ("巳", "亥")]}
# 地支三合 (three-harmony trios) — time-axis bond, stronger than 六合
SAN_HE = [{"申", "子", "辰"}, {"亥", "卯", "未"}, {"寅", "午", "戌"}, {"巳", "酉", "丑"}]
# 地支三會 (directional assembly trios) — space-axis bond, strongest of the branch groups
SAN_HUI = [{"寅", "卯", "辰"}, {"巳", "午", "未"}, {"申", "酉", "戌"}, {"亥", "子", "丑"}]

MATCH_THRESHOLD = 60


def _day_pillar(bazi: str) -> str:
    parts = bazi.split(" ")
    return parts[2] if len(parts) >= 3 else ""


def day_master_element(bazi: str) -> str:
    day = _day_pillar(bazi)
    stem = day[0] if day else ""
    return STEM_ELEMENT.get(stem, "Earth")


def _trio_containing(branch: str, trios: list[set]) -> set | None:
    for trio in trios:
        if branch in trio:
            return trio
    return None


def score(bazi_a: str, bazi_b: str) -> int:
    day_a, day_b = _day_pillar(bazi_a), _day_pillar(bazi_b)
    stem_a, branch_a = (day_a[0], day_a[1]) if len(day_a) >= 2 else ("", "")
    stem_b, branch_b = (day_b[0], day_b[1]) if len(day_b) >= 2 else ("", "")

    elem_a, elem_b = STEM_ELEMENT.get(stem_a, ""), STEM_ELEMENT.get(stem_b, "")

    total = 30
    if stem_a and stem_b and frozenset((stem_a, stem_b)) in TIAN_GAN_HE:
        # 天干五合 combines despite the underlying elements' generate/control relation
        total += 35
    elif elem_a and elem_b:
        if elem_a == elem_b:
            total += 10
        elif GENERATES.get(elem_a) == elem_b or GENERATES.get(elem_b) == elem_a:
            total += 20
        elif CONTROLS.get(elem_a) == elem_b or CONTROLS.get(elem_b) == elem_a:
            total -= 15

    if branch_a and branch_b:
        pair = frozenset((branch_a, branch_b))
        hui_trio = _trio_containing(branch_a, SAN_HUI)
        he_trio = _trio_containing(branch_a, SAN_HE)
        if hui_trio and branch_b in hui_trio and branch_a != branch_b:
            total += 20
        elif he_trio and branch_b in he_trio and branch_a != branch_b:
            total += 25
        elif pair in LIU_HE:
            total += 30
        elif pair in LIU_CHONG:
            total -= 25

    return max(0, min(100, total))


def is_match(bazi_a: str, bazi_b: str) -> bool:
    return score(bazi_a, bazi_b) >= MATCH_THRESHOLD


KEYWORD_OVERLAP_POINTS_PER_MATCH = 5
KEYWORD_OVERLAP_MAX_BONUS = 20


def keyword_overlap_score(keywords_a: list[str], keywords_b: list[str]) -> int:
    """Shared-interest bonus added on top of score(): 0 with no overlap at
    all, growing with how many keywords the two profiles share — capped so
    it nudges the BaZi score above rather than dominating it."""
    set_a = {k.strip().lower() for k in keywords_a if k.strip()}
    set_b = {k.strip().lower() for k in keywords_b if k.strip()}
    shared = len(set_a & set_b)
    return min(KEYWORD_OVERLAP_MAX_BONUS, shared * KEYWORD_OVERLAP_POINTS_PER_MATCH)


if __name__ == "__main__":
    # Liu He pair (子丑) with generating elements (甲=Wood day master generates 丙=Fire day master) -> high score
    high = score("甲子 乙丑 甲子 丁卯", "甲子 乙丑 丙丑 丁卯")
    assert high >= MATCH_THRESHOLD, f"expected Liu He + generating pair to match, got {high}"

    # Liu Chong pair (子午) with controlling elements (甲=Wood controls 戊=Earth) -> low score
    low = score("甲子 乙丑 甲子 丁卯", "甲子 乙丑 戊午 丁卯")
    assert low < MATCH_THRESHOLD, f"expected Liu Chong + controlling pair to not match, got {low}"

    # Same day master element, neutral branch -> mild bonus, no clash
    same = score("甲子 乙丑 甲寅 丁卯", "甲子 乙丑 甲子 丁卯")
    assert 55 <= same <= 65, f"expected same-element neutral-branch score around 60, got {same}"

    # Tian Gan He pair (甲己) is nominally Wood-controls-Earth but should combine, not clash
    tian_gan_he = score("甲子 乙丑 甲子 丁卯", "甲子 乙丑 己寅 丁卯")
    assert tian_gan_he == 65, f"expected Tian Gan He pair to combine (65), got {tian_gan_he}"

    # San Hui pair (卯辰, both in 寅卯辰 east-wood assembly) is stronger than San He or Liu He
    san_hui = score("甲子 乙丑 甲卯 丁卯", "甲子 乙丑 甲辰 丁卯")
    assert san_hui == 90, f"expected San Hui branch pair to score 90, got {san_hui}"

    assert day_master_element("甲子 乙丑 丙寅 丁卯") == "Fire"
    assert keyword_overlap_score([], []) == 0
    assert keyword_overlap_score(["hiking"], ["cooking"]) == 0
    assert keyword_overlap_score(["hiking", "art"], ["art", "music"]) == 5

    print("bazi_compat self-check passed")
