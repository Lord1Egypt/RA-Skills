# -*- coding: utf-8 -*-
"""盲盒随机基因引擎：主题基因池 + 稀有度分层 prompt 组装。

设计原则（继承云端版经验并本地化）：
1. 纯随机会生成乱七八糟的东西 -> 每个主题预设一个"基因池"，
   包含颜色 / 配件 / 材质 / 风格修饰词四个维度；
2. 稀有度控制 prompt 复杂度与推理参数：N/R 用低步数快速出模，
   SR 以上叠加纹理生成与更细的八叉树分辨率，让稀有度同时体现在
   概率与模型质量上；
3. 支持固定随机种子，便于测试与复现。
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# 稀有度定义：概率、生成参数（本地版对云端 3.0/3.1+PBR+面数 的映射）
# ---------------------------------------------------------------------------

RARITY_TABLE: dict[str, dict] = {
    # 概率权重 | DiT 步数 | 八叉树分辨率 | 是否生成纹理 | TTS 音色
    "N":   {"weight": 42, "steps": 15, "octree": 128, "texture": False, "voice": "zf_xiaobei"},
    "R":   {"weight": 30, "steps": 25, "octree": 192, "texture": False, "voice": "zf_xiaoni"},
    "SR":  {"weight": 18, "steps": 30, "octree": 256, "texture": True,  "voice": "zf_xiaoxiao"},
    "SSR": {"weight": 8,  "steps": 40, "octree": 320, "texture": True,  "voice": "zf_xiaoyi"},
    "UR":  {"weight": 2,  "steps": 50, "octree": 384, "texture": True,  "voice": "zf_yunjian"},
}

RARITY_ORDER = ["N", "R", "SR", "SSR", "UR"]

# ---------------------------------------------------------------------------
# 主题基因池：五个预设系列 + custom 关键词模式
# ---------------------------------------------------------------------------

THEMES: dict[str, dict] = {
    "cyberpunk": {
        "label": "赛博朋克",
        "subject": ["机甲猫娘", "仿生人偶像", "霓虹无人机", "机械义体小狐狸",
                    "街头黑客骇客蛙", "全息投影精灵", "改造装甲犬"],
        "colors": ["霓虹紫+电光蓝", "赛博青+品红", "哑光黑+荧光绿", "暗银+橙红",
                   "全息彩虹镀层"],
        "accessories": ["发光机械耳", "可拆卸霓虹尾巴", "悬浮滑板", "AR 目镜",
                        "背部散热翼", "线缆辫子", "能量核心挂坠"],
        "materials": ["拉丝金属", "半透明亚克力", "碳纤维", "液态金属", "磨砂塑料"],
        "styles": ["赛博朋克", "未来都市风", "机能风", "工业机械风"],
        "names": ["零", "霓", "闪", "夜", "电", "晶", "弦", "刃"],
    },
    "xianxia": {
        "label": "古风仙侠",
        "subject": ["白衣剑修", "灵狐仙子", "御剑童子", "丹炉小道童",
                    "月宫玉兔仙", "山海经小妖", "执灯侍女"],
        "colors": ["月白+黛青", "绯红+鎏金", "烟灰紫+银", "竹青+象牙白", "玄黑+朱砂"],
        "accessories": ["飘带拂尘", "背后发光剑阵", "流云发簪", "灵蝶环绕",
                        "玉佩葫芦", "水墨披帛", "掌心莲花灯"],
        "materials": ["丝绸", "宣纸质感", "玉质", "鎏金铜", "云纱"],
        "styles": ["国风仙侠", "水墨画风", "工笔画风", "敦煌风"],
        "names": ["云", "澈", "瑶", "尘", "墨", "澜", "霜", "歌"],
    },
    "pet": {
        "label": "萌宠乐园",
        "subject": ["圆滚滚橘猫", "奶油柯基", "棉花糖仓鼠", "糯米团子小熊猫",
                    "布丁鸭", "草莓奶昔兔", "焦糖刺猬"],
        "colors": ["奶油白+焦糖棕", "樱花粉+奶白", "薄荷绿+鹅黄", "雾霾蓝+灰白",
                   "蜜桃橙+香草色"],
        "accessories": ["迷你蝴蝶结", "小蛋糕帽子", "背上的小背包", "头顶呆毛",
                        "围兜餐巾", "爪爪肉垫手套", "尾巴铃铛"],
        "materials": ["软糯橡胶", "奶油质感", "毛绒", "果冻半透明", "磨砂陶瓷"],
        "styles": ["治愈系可爱", "Q 版盲盒风", "日系软萌", "糖果玩具风"],
        "names": ["团", "糯", "布", "奶", "糖", "泡", "麻", "薯"],
    },
    "space": {
        "label": "星际探索",
        "subject": ["宇航员小象", "外星触手团子", "探测机器人", "星环水母",
                    "陨石寄居蟹", "戴头盔的宇航仓鼠", "虫洞信使"],
        "colors": ["深空蓝+星光银", "暗紫+荧光粉", "陨石灰+能量橙", "银河渐变紫蓝",
                   "冷白+科技青"],
        "accessories": ["透明球形头盔", "迷你喷气背包", "漂浮星环", "天线触角",
                        "悬浮护盾", "抓着的小行星", "发光氧气管"],
        "materials": ["宇航服尼龙", "磨砂合金", "荧光树脂", "碳纤维", "玻璃质感"],
        "styles": ["科幻玩具风", "皮克斯风", "太空歌剧", "复古未来主义"],
        "names": ["星", "辰", "远", "航", "洛", "卡", "比", "奥"],
    },
    "dark": {
        "label": "暗黑奇幻",
        "subject": ["小恶魔书童", "暗影乌鸦先生", "南瓜魂灵", "荆棘玫瑰精灵",
                    "烛台幽灵", "月下狼人少年", "锁链小恶魔"],
        "colors": ["哥特黑+血红", "暗紫+幽绿", "深灰+烛光金", "墨黑+雾蓝",
                   "酒红+银白"],
        "accessories": ["弯曲羊角", "破损小披风", "手持烛台", "缠绕锁链",
                        "蝙蝠翅膀", "半截面具", "发光红瞳"],
        "materials": ["古旧皮革", "铸铁", "黑曜石", "蜡质", "雾面石材"],
        "styles": ["哥特暗黑风", "蒂姆伯顿风", "黑暗童话", "蒸汽朋克哥特"],
        "names": ["夜", "鸦", "薇", "墨", "冥", "烬", "隐", "渊"],
    },
}


@dataclass
class BlindBoxGenes:
    """一次开盒抽取到的全部基因。"""

    theme: str
    theme_label: str
    subject: str
    color: str
    accessory: str
    material: str
    style: str
    rarity: str
    seed: int
    prompt: str = field(default="", init=False)

    def __post_init__(self):
        r = RARITY_TABLE[self.rarity]
        # 稀有度越高，叠加越多的细节描述（SR 起加双配件，SSR 起加品质词）
        detail = f"{self.style}的{self.subject}，{self.color}配色，佩戴{self.accessory}，{self.material}质感"
        if self.rarity in ("SR", "SSR", "UR"):
            detail += "，附带悬浮装饰粒子"
        if self.rarity in ("SSR", "UR"):
            detail += "，带发光细节与精致浮雕纹样"
        if self.rarity == "UR":
            detail += "，传说级收藏品质，细节极其丰富"
        detail += "。3D 盲盒手办，单一主体，干净背景，适合 360 度欣赏"
        self.prompt = detail


def roll_rarity(rng: random.Random) -> str:
    """按权重随机稀有度。"""
    weights = [RARITY_TABLE[r]["weight"] for r in RARITY_ORDER]
    return rng.choices(RARITY_ORDER, weights=weights, k=1)[0]


def draw_genes(theme: str, seed: int | None = None,
               rarity: str | None = None) -> BlindBoxGenes:
    """从主题基因池抽取一次盲盒基因。

    Args:
        theme: 主题 key（cyberpunk/xianxia/pet/space/dark）或 "custom:<关键词>"。
        seed: 随机种子，None 则真随机。
        rarity: 指定稀有度（测试用），None 则按概率抽取。
    """
    rng = random.Random(seed)

    if theme.startswith("custom:"):
        keyword = theme.split(":", 1)[1].strip()
        pool = THEMES["pet"]  # 借用基因池维度，风格词换成用户关键词
        theme_label = f"自定义·{keyword}"
        style = f"{keyword}风格"
        subject = f"{keyword}小精灵"
    else:
        pool = THEMES.get(theme)
        if pool is None:
            raise ValueError(
                f"未知主题: {theme}（支持: {', '.join(THEMES)} 或 custom:<关键词>）")
        theme_label = pool["label"]
        style = rng.choice(pool["styles"])
        subject = rng.choice(pool["subject"])

    genes = BlindBoxGenes(
        theme=theme if not theme.startswith("custom:") else theme,
        theme_label=theme_label,
        subject=subject,
        color=rng.choice(pool["colors"]),
        accessory=rng.choice(pool["accessories"]),
        material=rng.choice(pool["materials"]),
        style=style,
        rarity=rarity if rarity in RARITY_TABLE else roll_rarity(rng),
        seed=seed if seed is not None else rng.randint(0, 2**31 - 1),
    )
    return genes


def generation_params(rarity: str) -> dict:
    """稀有度 -> 本地 3D 推理参数（对应云端版 3.0/3.1+PBR+面数策略）。"""
    r = RARITY_TABLE[rarity]
    return {
        "steps": r["steps"],
        "octree_resolution": r["octree"],
        "texture": r["texture"],
    }
