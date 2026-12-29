"""Facts a reading needs but a model gets wrong when it derives them: 四害 per palace, where each stem
lands (甲 included), palace-to-palace 五行, 月柱大運, 流年 and 填實/沖實."""
from datetime import datetime, timedelta

import sxtwl

from bazi_compat import CONTROLS, GENERATES
from services.calender_service import jqmc, jq12
from utils.constant import EARTH, HEAVEN
from utils.mapping import earth_branch_qimen_mapping, empty_space_mapping, qimen_grid_mapping, six_jia_mapping
from utils.pattern import door_attack, heaven_in_tomb, six_slaughter

NUMBER = {k: v["grid_name"] for k, v in qimen_grid_mapping.items()}  # 1-9 without 5
ELEMENT = {"坎": "Water", "坤": "Earth", "震": "Wood", "巽": "Wood", "乾": "Metal", "兌": "Metal", "艮": "Earth", "離": "Fire"}
BRANCH_PALACE = {b: NUMBER[n] for n, branches in earth_branch_qimen_mapping.items() for b in branches}
SIXTY = [HEAVEN[i % 10] + EARTH[i % 12] for i in range(60)]
COMBINES = {a: b for pair in ("甲己", "乙庚", "丙辛", "丁壬", "戊癸") for a, b in (pair, pair[::-1])}
RELATION = {
    "same": ("比和", "same element, on equal terms (比和)"),
    "feeds_me": ("生我", "supports me (生我)"),
    "i_feed": ("我生", "I give to it (我生)"),
    "i_control": ("我剋", "I control it (我剋)"),
    "controls_me": ("剋我", "presses on me (剋我)"),
}


def _relation(me: str, other: str, is_zh: bool) -> str:
    """五行 between two palaces, seen from `me`."""
    a, b = ELEMENT[me], ELEMENT[other]
    key = ("same" if a == b else "feeds_me" if GENERATES[b] == a else "i_feed" if GENERATES[a] == b
           else "i_control" if CONTROLS[a] == b else "controls_me")
    return RELATION[key][0 if is_zh else 1]


def _xun_head(pillar: str) -> str:
    return next(head for head, pillars in six_jia_mapping.items() if pillar in pillars)


def _opposite(branch: str) -> str:
    return EARTH[(EARTH.index(branch) + 6) % 12]


def palace_status(pan: dict) -> dict:
    """空亡, 馬星 and 四害 for each palace."""
    _, _, day, hour = pan["干支"].split()
    voids = {"時空": empty_space_mapping[_xun_head(hour)], "日空": empty_space_mapping[_xun_head(day)]}
    status = {}
    for palace in ELEMENT:
        stems = [s for s in (pan["天盤"].get(palace), pan["寄宮天盤"].get(palace)) if s]
        door = (pan["門"].get(palace) or "") + "門"
        void = {kind: hit for kind, branches in voids.items()
                if (hit := [b for b in branches if BRANCH_PALACE[b] == palace])}
        harms = [f"擊刑（{s}）" for row in six_slaughter if row["grid_name"] == palace for s in stems if s in row["heaven"]]
        harms += [f"入墓（{s}）" for row in heaven_in_tomb if row["grid_name"] == palace for s in stems if s in row["heaven"]]
        harms += [f"門迫（{door}）" for row in door_attack if row["grid_name"] == palace and door in row["door"]]
        # 時空 decides in 陰盤; 日空 is listed in `void` as a secondary sign only.
        harms += [f"空亡（{'、'.join(void['時空'])}）"] if "時空" in void else []
        status[palace] = {"void": void, "horse": BRANCH_PALACE.get(pan["馬星"]["驛馬"]) == palace, "harms": harms}
    return status


class Chart:
    def __init__(self, pan: dict, is_zh: bool) -> None:
        self.pan, self.is_zh, self.status = pan, is_zh, palace_status(pan)
        self.year, self.month, self.day, self.hour = pan["干支"].split()
        self.me = self.sky(self.day[0])

    def _find(self, stem: str, *plates: str) -> str:
        return next(p for plate in plates for p, s in self.pan[plate].items() if s == stem)

    def sky(self, stem: str) -> str:
        """天盤 palace of a stem. 甲 is hidden, so it stands where 值符 stands."""
        if stem == "甲":
            return next(p for p, god in self.pan["神"].items() if god == "值")
        return self._find(stem, "天盤", "寄宮天盤")

    def ground(self, stem: str) -> str:
        """地盤 palace of a stem. 甲 hides under the 六儀 that leads the hour's 旬."""
        return self._find(_xun_head(self.hour) if stem == "甲" else stem, "地盤", "寄宮地盤")

    def key_palaces(self) -> list[dict]:
        def at(kind: str, short: str) -> str:
            return next(p for p, value in self.pan[kind].items() if value == short)

        spouse = COMBINES[self.day[0]]
        spots = [
            (f"日干{self.day[0]}（自己）", f"Day stem {self.day[0]} (self)", self.me),
            (f"日干{self.day[0]}地盤（內在根基）", f"Day stem {self.day[0]} on the earth plate (inner root)", self.ground(self.day[0])),
            (f"時干{self.hour[0]}（所問之事、結果）", f"Hour stem {self.hour[0]} (the matter, the outcome)", self.sky(self.hour[0])),
            (f"合干{spouse}（夫妻宮）", f"Combining stem {spouse} (spouse palace)", self.sky(spouse)),
            ("開門（事業）", "開門 (career)", at("門", "開")),
            ("生門（利潤）", "生門 (income)", at("門", "生")),
            ("戊（資本）", "戊 (capital)", self.sky("戊")),
            ("六合（人際、婚姻）", "六合 (relationships)", at("神", "合")),
            ("天芮（健康）", "天芮 (health)", at("星", "芮")),
        ]
        return [{"role": zh if self.is_zh else en, "palace": palace, "to_self": _relation(self.me, palace, self.is_zh),
                 "harms": self.status[palace]["harms"]} for zh, en, palace in spots]

    def enter(self, pillar: str) -> dict:
        """Place a pillar in the chart: stem palace = the theme, branch palace = what happens on the ground."""
        stem, branch = self.sky(pillar[0]), BRANCH_PALACE[pillar[1]]
        return {"pillar": pillar, "stem_palace": stem, "branch_palace": branch, "same_palace": stem == branch,
                "stem_to_self": _relation(self.me, stem, self.is_zh),
                "branch_to_self": _relation(self.me, branch, self.is_zh),
                "branch_to_stem": _relation(stem, branch, self.is_zh),
                "stem_harms": self.status[stem]["harms"], "branch_harms": self.status[branch]["harms"]}

    def triggers(self, branch: str) -> list[dict]:
        """空亡 that this branch fills (填實) or clashes open (沖實), with the harms it wakes up."""
        out = []
        for palace, status in self.status.items():
            for void in (branch, _opposite(branch)):
                kinds = [kind for kind, voids in status["void"].items() if void in voids]
                if kinds:
                    out.append({"type": "填實" if branch == void else "沖實", "void": f"{'/'.join(kinds)}{void}",
                                "palace": palace,
                                "wakes_harms": [h for h in status["harms"] if not h.startswith("空亡")]})
        return out

    def age_stages(self) -> list[dict]:
        ages = ("1-16", "17-32", "33-48", "49+")
        return [{"ages": a, **self.enter(p)} for a, p in zip(ages, (self.year, self.month, self.day, self.hour))]

    def luck_pillars(self, forward: bool, birth_year: int, first_age: int) -> list[dict]:
        """月柱大運 in the chart, with the palace of the 九宮 path (日干宮 onward, one palace per 10 years) beside it."""
        step, month = (1 if forward else -1), SIXTY.index(self.month)
        number = next(n for n, name in NUMBER.items() if name == self.me)
        cycles = []
        for i, age in enumerate(range(first_age, 101, 10)):
            pillar = SIXTY[(month + step * (i + 1)) % 60]
            path = NUMBER.get((number - 1 + step * i) % 9 + 1, "坤")  # 中五寄坤
            cycles.append({"ages": f"{age}-{age + 9}", "years": f"{birth_year + age}-{birth_year + age + 9}",
                           **self.enter(pillar), "void_triggers": self.triggers(pillar[1]), "path_palace": path,
                           "path_harms": self.status[path]["harms"]})
        return cycles

    def annual(self, first_year: int, count: int = 10) -> list[dict]:
        years = range(first_year, first_year + count)
        return [{"year": y, **self.enter(SIXTY[(y - 4) % 60]), "void_triggers": self.triggers(EARTH[(y - 4) % 12])}
                for y in years]


def luck_start(at: datetime, forward: bool) -> tuple[float, str]:
    """起運 age and month: days to the next 節 (forward) or since the last one (backward), 3 days = 1 year.

    ponytail: the 節 is picked by calendar day, like the month pillar, and its time is China time. Births within
    hours of a 節, or outside UTC+8, can be off by a few months; carry a birthplace time zone if that matters.
    """
    day = at + timedelta(days=1) if at.hour >= 23 else at
    for i in (range(1, 40) if forward else range(0, 40)):
        date = day + timedelta(days=i if forward else -i)
        solar = sxtwl.fromSolar(date.year, date.month, date.day)
        if solar.hasJieQi() and jqmc[solar.getJieQi()] in jq12:
            break
    t = sxtwl.JD2DD(solar.getJieQiJD())
    term = datetime(int(t.Y), int(t.M), int(t.D), int(t.h), int(t.m))
    days = max(0.0, ((term - at) if forward else (at - term)).total_seconds() / 86400)
    return round(days / 3, 2), (at + timedelta(days=days / 3 * 365.2425)).strftime("%Y-%m")
