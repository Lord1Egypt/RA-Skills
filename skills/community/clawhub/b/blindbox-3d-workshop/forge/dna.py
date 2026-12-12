# -*- coding: utf-8 -*-
"""角色 DNA 生成：姓名 / 性格标签 / 背景故事 / 自我介绍文本。

每个盲盒角色不止是一个 3D 模型，还有自己的"灵魂"——
DNA 决定了 TTS 要念出什么。文本由模板 + 槽位填充生成，
保证同一基因组合可复现，不同基因组合有足够多样性。
"""

from __future__ import annotations

import random

from .gene_engine import THEMES, BlindBoxGenes, RARITY_TABLE

_RARITY_TITLES = {
    "N": "普通级", "R": "稀有级", "SR": "超稀有", "SSR": "传说级", "UR": "神秘级",
}

_PERSONALITIES = [
    "元气满满", "高冷毒舌", "温柔治愈", "中二热血", "慵懒佛系",
    "古灵精怪", "沉稳可靠", "戏精本精", "社恐但嘴硬", "热情过载",
]

_STORY_TEMPLATES = [
    "它来自{place}，因为{reason}意外掉进了盲盒流水线，从此把被抽中当作人生大事。",
    "在{place}经营着一家没人光顾的小店，直到{reason}才踏上寻找主人的旅途。",
    "据说是{place}最后一位守护者，无聊了{reason}，索性把自己打包成了盲盒。",
    "出生时因为{reason}被同伴们围观，一气之下离家出走，流浪到了{place}。",
]

_PLACES = {
    "cyberpunk": ["霓虹市第九区", "数据废墟的角落", "凌晨四点的无人便利店"],
    "xianxia": ["云海深处的无名峰", "万卷藏书阁的顶层", "月亮背面的桂树旁"],
    "pet": ["奶油面包房的后厨", "毛绒玩具城的棉花糖区", "午后的阳光窗台"],
    "space": ["土星环的观景台", "废弃空间站的温室", "流星背面的驿站"],
    "dark": ["老城堡的钟楼里", "午夜图书馆的禁书区", "雾巷尽头的当铺"],
}

_REASONS = [
    "一次离奇的电流实验", "打翻了一锅魔法药水", "追一只发光的蝴蝶",
    "许了个不太严谨的愿望", "睡过了头错过了末班车", "捡到一枚会说话的硬币",
]

_INTRO_TEMPLATES = [
    "叮——盲盒打开啦！我是{title}·{name}，一个{personality}的{subject}。{story}今天被你抽中，就是我们的缘分，请多关照！",
    "你好呀，我叫{name}，{title}稀有度的{subject}。{story}性格嘛，{personality}本{gender}。以后就拜托你收藏我啦！",
    "咳咳，自我介绍一下：{name}，江湖人称{title}{subject}。{story}别看我{personality}，关键时刻还是很靠谱的！",
]

_GENDERS = {"cyberpunk": "机体", "xianxia": "仙", "pet": "毛球", "space": "宇航员", "dark": "小家伙"}


def generate_dna(genes: BlindBoxGenes) -> dict:
    """基于盲盒基因生成完整角色 DNA。"""

    rng = random.Random(genes.seed ^ 0x5EED)  # 与基因同种子但错开，保证可复现
    pool = THEMES.get(genes.theme, THEMES["pet"])

    # 姓名：主题字库取姓 + 名（两字名）
    chars = pool["names"]
    surname = rng.choice(["小", "阿", ""] )
    name = surname + rng.choice(chars) + rng.choice(chars)
    name = name[:3] if len(name) > 3 else name

    personality = rng.choice(_PERSONALITIES)
    place = rng.choice(_PLACES.get(genes.theme, _PLACES["pet"]))
    reason = rng.choice(_REASONS)
    story = rng.choice(_STORY_TEMPLATES).format(place=place, reason=reason)

    intro = rng.choice(_INTRO_TEMPLATES).format(
        title=_RARITY_TITLES[genes.rarity],
        name=name,
        personality=personality,
        subject=genes.subject,
        story=story,
        gender=_GENDERS.get(genes.theme, "家伙"),
    )

    return {
        "name": name,
        "rarity": genes.rarity,
        "rarity_title": _RARITY_TITLES[genes.rarity],
        "personality": personality,
        "voice": RARITY_TABLE[genes.rarity]["voice"],
        "story": story,
        "intro": intro,
        "theme_label": genes.theme_label,
    }
